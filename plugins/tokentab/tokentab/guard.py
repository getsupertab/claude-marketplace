#!/usr/bin/env python3
"""TokenTab budget guard - a Claude Code hook that warns, and stops if asked to.

One budget at a time, budget.json's budget_type for the account's unit:
  USD (API billing)  session (this conversation) or today (every session, every project).
  percent (Pro, Max) today (a share of the week), week, five_hour, or session (dollars at API rates).

Wired to PreToolUse (the brake inside a turn) and UserPromptSubmit (the stop
between turns). Config: budget.json in the plugin's data folder (/tokentab:budget)
"""
import glob, json, os, re, sys, time
from datetime import datetime

from tokentab import ROOT, WARN_LEFT, data_dir, limit_rows, read_windows, utf8_stdio   # noqa: E402  (same folder; env var, else the folder in use)
CFG   = data_dir()  # plugin: data in the plugin's data folder, shipped files next to this script
HERE  = os.path.dirname(os.path.abspath(__file__))
STATE = os.path.join(CFG, "state")

def load(path, default):
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except Exception:
        return default

def rate(prices, model, key):
    m = prices.get("models", {}).get(model) or prices.get("default", {})
    return float(m.get(key, 0.0))

def local_date(ts):
    try:
        return datetime.fromisoformat(ts.replace("Z", "+00:00")).astimezone().date().isoformat()
    except Exception:
        return datetime.now().astimezone().date().isoformat()

FORMAT = 2   # 2: requests another session already counted are skipped (see claims)

def claims(except_sid):
    """Request ids counted by other sessions. A resumed or forked session's
    transcript repeats its parent's history with the same request ids, so
    without this the daily total counts that history twice. Only current-
    format state files count: older ones never recorded what they skipped."""
    out = set()
    try:
        names = os.listdir(STATE)
    except OSError:
        return out
    for name in names:
        if not name.endswith(".json") or name.startswith("collector") or name == except_sid + ".json":
            continue
        o = load(os.path.join(STATE, name), {})
        if o.get("v") == FORMAT:
            out |= set(o.get("seen") or []) - set(o.get("dup") or [])
    return out

def tally(transcript, prices, st, others=frozenset()):
    """Incrementally sum usage, skipping requests in others (counted elsewhere).

    Returns (cost, tokens, state, tampered). Totals never decrease: the log is
    append-only in normal operation, so a fall means it was rewritten.
    """
    # State keeps RAW token counts per date and model. Cost and token totals
    # are derived from them at the current prices every time, so a price change
    # re-prices history. The tamper check runs on raw counts, which only grow.
    keep = {k: st.get(k) for k in ("band_session", "band_today", "band_five_hour", "band_seven_day",
                                   "reset_five_hour", "reset_seven_day", "reset_today", "ctx_band", "cold_block_at",
                                   "turn_base_cost", "turn_base_tokens",
                                   "health_warned", "health_warned_at", "recent", "subs")}
    if "raw" not in st or st.get("v") != FORMAT:   # old format: re-read the transcript once
        st = {"offset": 0, "seen": [], "dup": [], "raw": {}, "hwm_raw": 0,
              "tampered": bool(st.get("tampered"))}
    hwm = int(st.get("hwm_raw", 0))
    raw = st.get("raw") or {}
    try:
        size = os.path.getsize(transcript)
    except OSError:
        return (*price_raw(raw, prices), st, bool(st.get("tampered")))
    off = st.get("offset", 0)
    seen = set(st.get("seen", []))
    dup = set(st.get("dup", []))
    counted = st.get("counted") or {}   # request id -> fields already counted
    if size < off:                      # truncated, rotated, or rewritten
        off, seen, dup, raw, counted = 0, set(), set(), {}, {}
    data, new_off = "", off
    if size > off:
        with open(transcript, "r", encoding="utf-8", errors="replace") as fh:
            fh.seek(off)
            data = fh.read()
            new_off = fh.tell()
        if data and not data.endswith("\n"):        # hold back a partial line
            cut = data.rfind("\n")
            data = data[:cut+1] if cut != -1 else ""
            new_off = off + len(data.encode("utf-8", "replace"))

    for line in data.splitlines():
        if '"usage"' not in line:
            continue
        try:
            o = json.loads(line)
        except Exception:
            continue
        if o.get("type") != "assistant":
            continue
        msg = o.get("message") or {}
        u = msg.get("usage")
        if not isinstance(u, dict):
            continue
        key = o.get("requestId") or o.get("uuid")
        if key:
            if key in others:           # already counted by the session it came from
                seen.add(key)
                dup.add(key)
                continue
            if key in seen and key not in counted:
                continue                # counted by an older state format: leave it
            seen.add(key)
        model = msg.get("model") or "unknown"
        cc = u.get("cache_creation") or {}
        w1 = int(cc.get("ephemeral_1h_input_tokens") or 0)
        w5 = int(cc.get("ephemeral_5m_input_tokens") or 0)
        if not (w1 or w5):
            w5 = int(u.get("cache_creation_input_tokens") or 0)
        now = {"input": int(u.get("input_tokens") or 0), "cache_write_5m": w5, "cache_write_1h": w1,
               "cache_read": int(u.get("cache_read_input_tokens") or 0),
               "output": int(u.get("output_tokens") or 0)}
        # One request can be logged on several lines while its output streams in.
        # Count it once and let later lines add only what grew, so the final
        # figure wins instead of the first partial one.
        before = counted.get(key) or {} if key else {}
        d = raw.setdefault(local_date(o.get("timestamp")), {}).setdefault(
            model, {"input": 0, "cache_write_5m": 0, "cache_write_1h": 0, "cache_read": 0, "output": 0})
        for f, n in now.items():
            d[f] += max(0, n - int(before.get(f, 0)))
        if key:
            counted[key] = {f: max(n, int(before.get(f, 0))) for f, n in now.items()}

    total_raw = sum(n for day in raw.values() for m in day.values() for n in m.values())
    tampered = bool(st.get("tampered")) or total_raw < hwm
    st = {"v": FORMAT, "offset": new_off, "seen": sorted(seen), "dup": sorted(dup), "raw": raw,
          "counted": counted,
          "hwm_raw": max(total_raw, hwm), "tampered": tampered}
    st.update({k: v for k, v in keep.items() if v is not None})
    cost, toks = price_raw(raw, prices)
    return cost, toks, st, tampered


def price_raw(raw, prices, only_date=None):
    """(USD, tokens) for raw counts {date: {model: {key: n}}}, at current prices."""
    cost, toks = 0.0, 0
    for day, models in raw.items():
        if only_date and day != only_date:
            continue
        for model, n in models.items():
            toks += sum(n.get(k, 0) for k in ("input", "cache_write_5m", "cache_write_1h", "cache_read", "output"))
            cost += sum(n.get(k, 0) * rate(prices, model, k) for k in
                        ("input", "cache_write_5m", "cache_write_1h", "cache_read", "output")) / 1_000_000.0
    return cost, toks

def day_totals(today, prices):
    """Today across every session's state file, priced now."""
    c, t = 0.0, 0
    try:
        names = os.listdir(STATE)
    except OSError:
        return c, t
    for name in names:
        if not name.endswith(".json") or name.startswith("collector"):
            continue
        s = load(os.path.join(STATE, name), {})
        for raw in [s.get("raw") or {}] + [(x or {}).get("raw") or {} for x in (s.get("subs") or {}).values()]:
            dc, dt = price_raw(raw, prices, only_date=today)
            c += dc; t += dt
    return c, t

def fee(e):
    """Charges that are not tokens (web search is billed per search). Taken from
    Claude Code's own cost figure, which includes them: older ledger lines have no
    fees_usd, so it is worked out from cost_usd_cc for those."""
    if e.get("fees_usd") is not None:
        return float(e["fees_usd"])
    cc = e.get("cost_usd_cc")
    d = float(cc) - float(e.get("cost_usd") or 0.0) if cc is not None else 0.0
    return d if d > 0.0005 else 0.0

def ledger_files():
    """The ledger files of the last two days: ledger/<day>/<session-id>.jsonl, written
    by the plugin's hooks module, one line per API request."""
    days = sorted(glob.glob(os.path.join(CFG, "ledger", "*")))[-2:]
    return [p for d in days for p in sorted(glob.glob(os.path.join(d, "*.jsonl")))]

def ledger_totals(sid, today, prices):
    """(session cost, session tokens, day cost, day tokens) from the ledger. Returns zeros
    when there is no ledger."""
    sc = dc = 0.0; st_ = dt = 0
    for p in ledger_files():
        try:
            lines = open(p, encoding="utf-8").read().splitlines()
        except OSError:
            continue
        for line in lines:
            try:
                e = json.loads(line)
            except ValueError:
                continue
            t = e.get("tokens") or {}
            n = sum(int(t.get(k) or 0) for k in ("input", "cache_write", "cache_read", "output"))
            c = float(e.get("cost_usd") or 0.0) + fee(e)
            if e.get("session_id") == sid:
                sc += c; st_ += n
            try:
                d = datetime.fromisoformat(e["ts"].replace("Z", "+00:00")).astimezone().date().isoformat()
            except (KeyError, ValueError):
                d = None
            if d == today:
                dc += c; dt += n
    return sc, st_, dc, dt

def last_call(transcript, sid):
    """(epoch the last API call started, context tokens, model, cache TTL) for
    this session, or None. Context is everything the call sent: fresh input plus
    cache read plus cache write. The transcript gives size and model; the ledger,
    when it has a later call (prompt suggestions run after each turn and read the
    same cache), gives the time. A cache entry's hour runs from the START of the
    last request that touched it, so the ledger's duration is subtracted."""
    found = None
    try:
        size = os.path.getsize(transcript)
        with open(transcript, "rb") as fh:
            for span in (512 * 1024, 8 * 1024 * 1024):   # tool results can be large
                fh.seek(max(0, size - span))
                for line in reversed(fh.read().splitlines()):
                    if b'"usage"' not in line or b'"assistant"' not in line:
                        continue
                    try:
                        o = json.loads(line)
                    except ValueError:
                        continue
                    u = (o.get("message") or {}).get("usage")
                    if o.get("type") != "assistant" or not isinstance(u, dict):
                        continue
                    # Claude Code writes placeholder replies ("No response requested.",
                    # model <synthetic>, all-zero usage), e.g. on resume. They are not
                    # API calls; taking one as the last call hides a cold cache.
                    if (o["message"].get("model") == "<synthetic>"
                            or not any(int(u.get(k) or 0) for k in ("input_tokens", "output_tokens",
                                       "cache_read_input_tokens", "cache_creation_input_tokens"))):
                        continue
                    cc = u.get("cache_creation") or {}
                    w1 = int(cc.get("ephemeral_1h_input_tokens") or 0)
                    w5 = int(cc.get("ephemeral_5m_input_tokens") or 0) or (
                        0 if w1 else int(u.get("cache_creation_input_tokens") or 0))
                    ctx = (int(u.get("input_tokens") or 0) + int(u.get("cache_read_input_tokens") or 0)
                           + w1 + w5)
                    ts = datetime.fromisoformat(o["timestamp"].replace("Z", "+00:00")).timestamp()
                    found = [ts, ctx, o["message"].get("model") or "unknown", "5m" if w5 and not w1 else "1h"]
                    break
                if found or span >= size:
                    break
    except (OSError, KeyError, ValueError):
        return None
    if not found:
        return None
    for p in ledger_files():
        try:
            lines = open(p, encoding="utf-8").read().splitlines()
        except OSError:
            continue
        for line in lines:
            if sid not in line:
                continue
            try:
                e = json.loads(line)
                start = (datetime.fromisoformat(e["ts"].replace("Z", "+00:00")).timestamp()
                         - float(e.get("duration_ms") or 0) / 1000.0)
            except (ValueError, KeyError):
                continue
            if e.get("session_id") == sid and start > found[0]:
                found[0] = start
    return tuple(found)

def handoff_note(sid):
    """The session's handoff note: the name `handoff/.index/<sid>` gives, else the
    pre-1.15.0 `<sid>.md`."""
    folder = os.path.join(CFG, "handoff")
    try:
        with open(os.path.join(folder, ".index", sid), encoding="utf-8") as fh:
            name = fh.read().strip()
        if re.fullmatch(r"[^/\\]+\.md", name):
            return os.path.join(folder, name)
    except OSError:
        pass
    return os.path.join(folder, sid + ".md")

def handoff_touched(sid, last):
    """`last` with its start moved to the handoff note's write time when that is later:
    the note's fork read the cache and restarted its clock, ledger line or not."""
    if not last:
        return last
    try:
        with open(handoff_note(sid), encoding="utf-8") as fh:
            header = re.match(r"<!-- TokenTab handoff, (\S+) -->", fh.readline())
        written = datetime.fromisoformat(header.group(1).replace("Z", "+00:00")).timestamp() if header else None
    except (OSError, ValueError):
        return last
    return (written,) + tuple(last[1:]) if written and written > last[0] else last

def cold_resume(cold, prices, last):
    """When the cache has expired on a large context, its sentence (`text`) and the figures
    the band above the prompt box shows (`tokens`, `now`, `fresh`), else None."""
    if not cold or not last:
        return None
    started, ctx, model, ttl = last
    idle = time.time() - started
    limit = 60.0 * float(cold.get("idle_minutes_" + ttl, 55 if ttl == "1h" else 4))
    if idle < limit or ctx < int(cold.get("min_context_tokens", 100000)):
        return None
    wr = rate(prices, model, "cache_write_" + ttl)
    fresh = int(cold.get("fresh_session_tokens", 75000))
    now, new = ctx * wr / 1e6, fresh * wr / 1e6
    return {"text": (f"this session's prompt cache has expired (idle {ago(idle)}, {ttl} cache). "
                     f"Sending now re-writes {ctx:,} tokens, about ${now:,.2f}. "
                     f"A new session starts at about ${new:,.2f}."),
            "tokens": ctx, "now": now, "fresh": new}

def cold_cli(args):
    """--cold-check <sid>: the cold-cache sentence as JSON, nothing written.
    --cold-confirm <sid>: the person said go ahead; the guard lets the next prompt through."""
    mode, sid = args[0], args[1]
    spath = os.path.join(STATE, sid + ".json")
    if mode == "--cold-confirm":
        st = load(spath, {})
        st["cold_block_at"] = time.time()
        os.makedirs(STATE, exist_ok=True)
        with open(spath, "w", encoding="utf-8") as fh:
            json.dump(st, fh)
        print("{}")
        return 0
    b = load(os.path.join(CFG, "budget.json"), None) or {}
    tp = glob.glob(os.path.join(ROOT, "*", f"{sid}.jsonl"))
    last = last_call(tp[0], sid) if tp else None
    c = cold_resume(b.get("cold_resume") or {}, load(os.path.join(HERE, "prices.json"), {}),
                    handoff_touched(sid, last))
    # started: a handoff note older than the last call is stale
    print(json.dumps({"cold": c["text"], "tokens": c["tokens"], "now": c["now"], "fresh": c["fresh"],
                      "started": last[0]} if c else {}))
    return 0

def idle_cli(sid):
    """--idle <sid>: the last call's cache for the handoff timer as JSON, {} before one:
    started (epoch seconds), ctx (tokens), ttl_seconds."""
    tp = glob.glob(os.path.join(ROOT, "*", f"{sid}.jsonl"))
    last = last_call(tp[0], sid) if tp else None
    if not last:
        print("{}")
        return 0
    started, ctx, _model, ttl = last
    print(json.dumps({"started": started, "ctx": ctx, "ttl_seconds": 3600 if ttl == "1h" else 300}))
    return 0

def ago(seconds):
    m = int(seconds // 60)
    return f"{m // 60}h {m % 60:02d}m" if m >= 60 else f"{m}m"

def deny(event, user_msg, model_msg):
    out = {"systemMessage": user_msg}
    if event == "UserPromptSubmit":
        out["decision"] = "block"
        out["reason"] = user_msg
    else:
        out["hookSpecificOutput"] = {"hookEventName": "PreToolUse",
                                     "permissionDecision": "deny",
                                     "permissionDecisionReason": model_msg}
    return out

def note(event, user_msg, model_msg):
    if not model_msg:
        return {"systemMessage": user_msg}
    return {"systemMessage": user_msg,
            "hookSpecificOutput": ({"hookEventName": "UserPromptSubmit",
                                    "additionalContext": model_msg}
                                   if event == "UserPromptSubmit" else
                                   # No permissionDecision: "allow" would skip the
                                   # user's permission prompt just to deliver a warning.
                                   {"hookEventName": "PreToolUse",
                                    "additionalContext": model_msg})}

def main():
    try:
        payload = json.load(sys.stdin)
    except Exception:
        return 0
    if os.environ.get("TOKENTAB_DEBUG") or os.path.exists(os.path.join(CFG, "state", "debug")):
        try:
            with open(os.path.join(CFG, "state", "payloads.log"), "a", encoding="utf-8") as fh:
                fh.write(json.dumps({k: v for k, v in payload.items() if k not in ("tool_input", "prompt", "tool_response")}) + "\n")
        except Exception:
            pass

    bpath = os.path.join(CFG, "budget.json")
    b = load(bpath, None)
    if b is None:
        # A broken budget file must not look like "no limits". Say so every prompt.
        if os.path.exists(bpath) and payload.get("hook_event_name") == "UserPromptSubmit":
            try:
                json.load(open(bpath, encoding="utf-8"))
                why = "unreadable"
            except Exception as e:
                why = str(e)
            print(json.dumps({"systemMessage":
                f"TokenTab: budget.json cannot be read ({why}). No budgets are being "
                f"checked until it is fixed."}))
        return 0
    # budgets_on gates the limits; a file without it predates the switch.
    on = b.get("budgets_on") is True

    transcript = payload.get("transcript_path")
    # A new session's first prompt arrives before Claude Code has written the
    # transcript. Let it through with zero spend, so the first request's baseline is set.
    fresh = not transcript or not os.path.exists(transcript)
    if fresh and payload.get("hook_event_name") != "UserPromptSubmit":
        return 0
    sid = payload.get("session_id") or os.path.basename(transcript or "").replace(".jsonl", "")
    if not sid:
        return 0
    event = payload.get("hook_event_name") or ""
    helper = payload.get("agent_type") if payload.get("agent_id") else None
    if event == "PreToolUse" and payload.get("tool_name") == "Bash":
        cmd = str((payload.get("tool_input") or {}).get("command") or "")
        # Any launcher the hooks find Python with; a path with / or \\, or double-quoted
        # (a Windows profile folder may have a space), with no substitution inside.
        if re.fullmatch(r"\s*(python3?|py\s+-3)\s+(\S*|\"[^\"$`]*)tokentab[/\\](tokentab|sankey)\.py\"?(\s+--?[\w=-]+(\s+[\w-]+)?)*\s*", cmd):
            return 0

    prices = load(os.path.join(HERE, "prices.json"), {})
    os.makedirs(STATE, exist_ok=True)
    spath = os.path.join(STATE, sid + ".json")
    st = load(spath, {})
    cost, toks, st, tampered = (0.0, 0, st, False) if fresh else tally(transcript, prices, st, claims(sid))
    # Helpers write their own transcripts under <session>/subagents. The ledger
    # covers them too; this keeps the guard's own count complete.
    if not fresh:
        subs = st.get("subs") or {}
        for sp in sorted(glob.glob(os.path.join(os.path.dirname(transcript), sid, "subagents", "*.jsonl"))):
            k = os.path.basename(sp)
            c2, t2, subs[k], tam2 = tally(sp, prices, subs.get(k) or {}, claims(sid))
            cost += c2; toks += t2; tampered = tampered or tam2
        st["subs"] = subs

    if tampered:
        msg = (f"TokenTab: the usage record for this session shrank, which cannot happen "
               f"in normal operation. Treating it as tampering, using the recorded "
               f"high-water mark, and refusing to continue. Clear state/{sid}.json to "
               f"reset once you know why.")
        try:
            with open(os.path.join(STATE, "tamper.log"), "a", encoding="utf-8") as fh:
                fh.write(json.dumps({"session": sid, "transcript": transcript,
                                     "hwm_cost": cost, "hwm_tokens": toks}) + "\n")
            with open(spath, "w", encoding="utf-8") as fh:
                json.dump(st, fh)
        except Exception:
            pass
        print(json.dumps(deny(event, msg,
            "The usage record was rewritten. Stop, tell the user the tamper check fired, "
            "and do not modify the transcript, the guard or the budget.")))
        return 0

    # The ledger (the hooks module's record, background calls included) is the
    # total. max() keeps the transcript figure if the ledger is a line behind,
    # so a prompt can never see a total lower than the one before.
    today = datetime.now().astimezone().date().isoformat()
    l_sc, l_st, l_dc, l_dt = ledger_totals(sid, today, prices)
    cost, toks = max(cost, l_sc), max(toks, l_st)

    # A new prompt starts a new turn. Baseline resets here and nowhere else.
    # The request that just ended goes into a short history first: no limit
    # reads it, it only measures what this user's requests cost.
    if event == "UserPromptSubmit" and st.get("turn_base_cost") is not None:
        st["recent"] = (st.get("recent") or [])[-9:] + [round(max(0.0, cost - float(st["turn_base_cost"])), 6)]
    if event == "UserPromptSubmit" or st.get("turn_base_cost") is None:
        st["turn_base_cost"], st["turn_base_tokens"] = cost, toks

    # This session's fresh state is saved first so today's total includes it.
    try:
        with open(spath, "w", encoding="utf-8") as fh:
            json.dump(st, fh)
    except Exception:
        pass
    day_c, day_t = day_totals(today, prices)
    # Other sessions today may send telemetry even if this one does not. Calls the ledger
    # missed count as the pane counts them, from what tokentab.py's backfill wrote.
    backfilled = load(os.path.join(STATE, "backfill.json"), {})
    l_dc += float(backfilled.get(today) or 0.0) if isinstance(backfilled, dict) else 0.0
    day_c, day_t = max(day_c, l_dc), max(day_t, l_dt)

    unit, limits = limit_rows(b, {"session": cost, "today": day_c}, read_windows(sid)) if on else (None, [])

    marks = [100 - left for left in WARN_LEFT]
    # On Pro, Max and Team Anthropic stops at 100% itself; only USD budgets stop
    hard    = unit == "usd" and b.get("hard_stop") is True
    spend_less = b.get("spend_less") is True

    # Each scope is judged on its own and keeps its own warn band, so a scope
    # that is already over (today) cannot hide another's warning (this session).
    def judge(name, frac, detail, reset=None):
        """("deny" | "note", user message, model message) for one scope, or None."""
        pct = int(frac * 100)
        band_key = "band_" + name
        if reset != st.get("reset_" + name):      # a usage window started over: warn afresh
            st[band_key], st["reset_" + name] = 0, reset
        label = {"session": "session", "today": "today's", "five_hour": "the 5-hour window's",
                 "seven_day": "this week's"}[name]
        if frac >= 1.0 and hard:
            st[band_key] = 100
            scope = {"session": "session", "today": "daily", "five_hour": "5-hour", "seven_day": "weekly"}[name]
            fix = f"Raise the {scope} limit in budget.json (/tokentab:budget) to continue."
            return ("deny",
                f"TokenTab: {scope} budget exhausted. {detail} ({pct}%). {fix}",
                f"The {scope} budget is exhausted: {detail}. No further tool calls are "
                f"permitted. Stop work, tell the user, and do not attempt to raise the "
                f"limit or edit the budget file yourself.")
        band = 100 if frac >= 1.0 else max((m for m in marks if frac * 100 >= m), default=0)
        if band <= int(st.get(band_key, 0)):
            return None                           # once per mark
        st[band_key] = band
        # Counted as what is left, as the pane and the status line count it
        left = max(0, 100 - pct)
        if not hard:
            # Warn-only mode: say so, and never ask Claude to cut work short.
            head = f"{label} limit reached" if band == 100 else f"{left}% of {label} budget left"
            told, asked = (f"TokenTab: {head} ({detail}). Warning only, nothing is blocked.",
                "Claude has been asked to use fewer calls.")
            ask = (f"BUDGET NOTICE: {head} ({detail}). This is a soft limit: nothing is "
                f"blocked. Mention it to the user in one line and keep going, using fewer "
                f"calls where you can: every call in this conversation re-reads its whole "
                f"context.")
        else:
            told, asked = (f"TokenTab: {left}% of {label} budget left ({detail}). At the limit tool calls stop.",
                "Claude has been asked to wrap up.")
            ask = (f"BUDGET NOTICE: only {left}% of {label} budget is left ({detail}). Start "
                f"wrapping up. Prefer cheap actions, avoid re-reading large files or "
                f"taking screenshots, keep responses short, and finish what is in "
                f"flight rather than starting new work. At the limit tool calls stop.")
        # Without spend_less the warning is the user's alone; Claude hears nothing.
        if not spend_less:
            return ("note", f"{told} /tokentab:budget changes the budget.", None)
        return ("note", f"{told} {asked} /tokentab:budget changes the budget.", ask)

    verdicts = []
    last = last_call(transcript, sid)

    # Cold resume. UserPromptSubmit runs before anything is sent, so a block
    # here costs nothing. Once the cache has expired, the next call re-writes the
    # whole context at the cache-write rate. Stop once; sending again within the
    # confirm window goes ahead. This blocks even in warn-only mode: a warning
    # that arrives with the prompt arrives after the money is spent.
    cold = b.get("cold_resume") or {}
    c = cold_resume(cold, prices, handoff_touched(sid, last)) if event == "UserPromptSubmit" else None
    if c:
        blocked = st.get("cold_block_at")
        if blocked and time.time() - float(blocked) <= float(cold.get("confirm_seconds", 120)):
            st.pop("cold_block_at", None)            # confirmed: let it through
        else:
            st["cold_block_at"] = time.time()
            try:
                with open(spath, "w", encoding="utf-8") as fh:
                    json.dump(st, fh)
            except Exception:
                pass
            msg = (f"TokenTab: {c['text']} Nothing was sent. Send the prompt again within "
                   f"{int(cold.get('confirm_seconds', 120))}s to go ahead anyway. "
                   f"(/compact does not help here: it reads the whole context once too.)")
            print(json.dumps({"decision": "block", "reason": msg, "systemMessage": msg}))
            return 0

    # Context size. Every call re-reads all of it, so this is the running cost
    # per call. Warn once per threshold; a compact drops below and re-arms it.
    ctx_marks = sorted(int(x) for x in (b.get("context_warn_tokens") or []))
    if ctx_marks and last:
        _, ctx, model, _ = last
        hit = [m for m in ctx_marks if ctx >= m]
        if not hit:
            st["ctx_band"] = 0
        elif hit[-1] > int(st.get("ctx_band") or 0):
            st["ctx_band"] = hit[-1]
            per = ctx * rate(prices, model, "cache_read") / 1e6
            verdicts.append(("note",
                f"TokenTab: context is {ctx:,} tokens, so every call re-reads it for about "
                f"${per:,.3f}. If the next thing is a different task, a new session is cheaper.",
                f"CONTEXT NOTICE: this session's context is {ctx:,} tokens (about ${per:,.3f} per "
                f"call to re-read). Mention it to the user in one line, then carry on as normal."))

    # Context for Claude's own judgment, sent with every prompt. The hook has the
    # numbers; only Claude can tell whether the new prompt needs this context.
    hints = []
    ncfg = b.get("new_session") or {}
    if event == "UserPromptSubmit" and ncfg.get("enabled", True) and last:
        _, ctx, model, ttl = last
        fresh_tok = int(ncfg.get("fresh_session_tokens", cold.get("fresh_session_tokens", 75000)))
        if (ctx >= int(ncfg.get("min_context_tokens", 60000))
                and ctx >= float(ncfg.get("min_ratio", 2.0)) * fresh_tok):
            rr = rate(prices, model, "cache_read")
            per = ctx * rr / 1e6
            fresh = fresh_tok * rate(prices, model, "cache_write_" + ttl) / 1e6
            extra = max(0, ctx - fresh_tok) * rr / 1e6
            be = int(fresh / extra) + 1 if extra > 0 else None
            hints.append(
                f"SESSION CHECK (from TokenTab, not the user): this conversation's context is "
                f"{ctx:,} tokens, about ${per:,.3f} per call to re-read. A new session would start "
                f"at about ${fresh:,.2f}"
                + (f" and pays off after about {be} calls." if be else ".") +
                f" Decide whether the user's new prompt needs what is already in this conversation "
                f"(its files, decisions, drafts). If it clearly does not, and the work will take more "
                f"than a few calls, say in one line at the start that a new session would be cheaper "
                f"and offer a short handoff note to paste into it. Then do the work anyway unless the "
                f"user stops you. If it does need the context, or you already suggested this and the "
                f"user carried on, say nothing about it.")

    if (helper and event == "PreToolUse" and not b.get("helpers_may_delegate", False)
            and payload.get("tool_name") in ("Agent", "Task", "SendMessage")):
        verdicts.append(("deny",
            f"TokenTab: stopped a helper ({helper}) from starting another agent.",
            f"Helpers may not start or message other agents here: each handoff loses "
            f"instructions and adds its own start-up cost. Do the work yourself, or stop and "
            f"report back to the agent that started you."))

    for row in limits:
        v = judge(row["scope"], row["frac"], row["parts"][0], row["reset"])
        if v:
            verdicts.append(v)

    if helper:
        verdicts = [v for v in verdicts if v[0] == "deny"]
        verdicts = [v if v[2].startswith("Helpers may not") else
                    (v[0], v[1], v[2] + " You are a helper: stop and report back to the agent "
                     "that started you what is done and what is left. Do not start other agents.")
                    for v in verdicts]
    out = {}
    denies = [v for v in verdicts if v[0] == "deny"]
    if denies:
        out = deny(event, "\n".join(v[1] for v in verdicts), denies[0][2])
    elif verdicts:
        out = note(event, "\n".join(v[1] for v in verdicts), " ".join(v[2] for v in verdicts if v[2]))
    if not denies and hints and event == "UserPromptSubmit":
        user = out.get("systemMessage", "")
        model = " ".join(([out["hookSpecificOutput"]["additionalContext"]] if out.get("hookSpecificOutput") else [])
                         + hints)
        out = note(event, user, model)
        if not user:
            out.pop("systemMessage")

    try:
        with open(spath, "w", encoding="utf-8") as fh:
            json.dump(st, fh)
    except Exception:
        pass
    if out:
        print(json.dumps(out))
    return 0

def rebuild():
    """One-off: bring every state file to the current format, oldest session
    first, so each request is credited to the session it started in."""
    prices = load(os.path.join(HERE, "prices.json"), {})
    jobs = []
    for name in os.listdir(STATE):
        if not name.endswith(".json") or name.startswith("collector"):
            continue
        sid = name[:-5]
        tp = glob.glob(os.path.join(ROOT, "*", f"{sid}.jsonl"))
        if tp:
            jobs.append((os.stat(tp[0]).st_birthtime, sid, tp[0]))
    for _, sid, tp in sorted(jobs):
        spath = os.path.join(STATE, sid + ".json")
        st = load(spath, {})
        before = price_raw(st.get("raw") or {}, prices)[0]
        st.pop("v", None)                                 # force a re-read
        cost, _, st, _ = tally(tp, prices, st, claims(sid))
        with open(spath, "w", encoding="utf-8") as fh:
            json.dump(st, fh)
        print(f"{sid[:8]}  ${before:>9,.4f} -> ${cost:>9,.4f}   {len(st['dup'])} duplicate requests skipped")

if __name__ == "__main__":
    utf8_stdio()
    if sys.argv[1:] == ["--rebuild"]:
        sys.exit(rebuild())
    if len(sys.argv) == 3 and sys.argv[1] in ("--cold-check", "--cold-confirm"):
        sys.exit(cold_cli(sys.argv[1:]))
    if len(sys.argv) == 3 and sys.argv[1] == "--idle":
        sys.exit(idle_cli(sys.argv[2]))
    sys.exit(main())
