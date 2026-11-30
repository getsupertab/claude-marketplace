# TokenTab: see what Claude Code is spending

**Ever wondered why one prompt cost so much more than the last?** So did we. TokenTab is
a free Claude Code plugin that prices every API call as it happens and shows you where
the money went, tool by tool. Nothing leaves your machine.

```
/plugin install tokentab --marketplace getsupertab/claude-marketplace
```

Start a new session (or run `/reload-plugins`) and it's counting from your first prompt.
That command runs in Claude Code in a terminal; for the Claude desktop app and other
routes, see [Install](#install).

[Privacy](https://github.com/getsupertab/claude-marketplace/tree/main/plugins/tokentab#your-data-stays-yours):
TokenTab collects nothing and sends nothing; what it reads and writes on your machine is
under [Your data stays yours](#your-data-stays-yours).

## Why we built it

It started over Slack. One of us noticed a Claude Code session had burned through far
more than usual, and nobody could say why. Context? Big files? Too many tool calls?
Something in the background? We all had guesses and no answers.

So we built a meter. Once we could see the numbers, a few things surprised us:

- **Going to get coffee can cost you.** The prompt cache expires. Come back after it has
  and your next message re-sends the whole conversation at the expensive rate. TokenTab
  catches that before it's sent and tells you what it'll cost, so you can decide.
- **The "suggested next prompt" isn't free.** After each turn Claude Code makes a
  background call to guess what you'll type next, and that call re-reads your context
  too. You never see it. TokenTab does.
- **Cheaper models aren't always cheaper.** We watched a Haiku helper make four times the
  calls Opus did on the same job, and still not finish.

And the one we didn't expect: **once Claude could see the numbers, it worked
differently.** TokenTab never tells Claude how to save money. It just shows it the bill.
With that in front of it, Claude started handing us commands to run ourselves instead of
churning through the output, and stopped writing essays when a short answer would do.

## "Doesn't `/usage` already do this?"

Sort of! We use both. `/usage` tells you how much is left in the tank. TokenTab tells you
what's using it.

| | `/usage` | TokenTab |
|---|:-:|:-:|
| How much of my plan is left | ✅ | ✅ (as percent budgets) |
| Cost in dollars, per session, day and month | ❌ | ✅ |
| Which tool or call cost what | ❌ | ✅ |
| Always on screen | ❌ you run it | ✅ |
| Warns you *before* you run out | ❌ | ✅ |
| Claude can see the numbers | ❌ | ✅ |
| Dollar limits you pick yourself, that can stop | ❌ | ✅ (Enterprise and API) |

If you're on Pro or Max and just don't want to hit the wall, `/usage` is honestly fine.
If you want to know *why* a session got expensive, or you're paying per token, that's
where TokenTab comes in.

## What you get

- **Every API call, priced.** Including helper agents, web search, prompt suggestions and
  Claude Code's own background calls: the ones you'd never think to count.
- **A live pane beside the chat** with this session's cost, or a status line under the
  prompt in narrow terminals.
- **The breakdown.** Cost by tool, and by type (input, cache writes, cache reads, output,
  thinking), plus today and this month across every session and project.
- **A picture of where the money went.** A flow diagram and cost over time, in your
  browser.
- **Plain answers.** Ask Claude "how much have I spent?" or "where did the money go?" and
  it answers from the same numbers.
- **Budgets, if you want them.** On Pro, Max or Team, a daily budget out of your weekly
  window (or the week or 5-hour window itself), with warnings as it runs down. On
  Enterprise or the API, a daily or session limit in dollars that warns, and can stop
  prompts and tool calls if you ask it to. Your account decides the unit, even when you
  switch between them. Off until you turn them on.
- **An export for expenses.** A month of sessions as a CSV, one row per session.
- **Heads-ups that save money.** A handoff note written before the cache can expire, a
  warning before an expensive resend after it goes cold with a button to continue in a
  new chat from the note, and a nudge to start fresh once a new session would be cheaper
  than carrying on.
- **A card to share** what a session cost, if you're proud of it (or horrified).


## Install

In Claude Code in a terminal (v2.1.304 or later):

```
/plugin install tokentab --marketplace getsupertab/claude-marketplace
```

Confirm the source, then pick a scope ("Install for you" puts it in every project).
Start a new session, or run `/reload-plugins`, and TokenTab is tracking from your first
prompt.

From a shell instead, with the Claude Code CLI installed:

```bash
claude plugin marketplace add getsupertab/claude-marketplace
claude plugin install tokentab@supertab
```

**In the Claude desktop app**, `/plugin` opens the plugins page instead of running the
command, and the app's terminal has no `claude` command. Use one of these instead:

- **Edit your settings.** Add these two entries to `~/.claude/settings.json` (inside its
  outer `{ }`), then start a new session:

  ```json
  "extraKnownMarketplaces": {
    "supertab": { "source": { "source": "github", "repo": "getsupertab/claude-marketplace" } }
  },
  "enabledPlugins": { "tokentab@supertab": true }
  ```

- **Install the CLI** (`curl -fsSL https://claude.ai/install.sh | bash`), open a new
  terminal, and run the two shell commands above.

**In a cloud session** (a Code session on a cloud environment, in the desktop app or on
claude.ai), Claude Code runs remotely and doesn't see the plugins installed on your
computer. Install TokenTab on claude.ai as well. It then prices every call there too, with
two differences:

- **No pane and no status line.** Claude Code doesn't draw plugin panes in cloud sessions
  yet. `/tokentab:status` puts the figures in its reply instead.
- **Its own ledger and settings.** The ledger and `budget.json` live in the cloud
  session's environment, so it starts from the default settings rather than the ones you
  set locally, and its dollar totals don't include your local sessions. Percent figures
  on Pro, Max and Team are your plan's usage windows, which count every session on the
  account, local ones included.


**Requirements:** Claude Code 2.1.304 or later, and Python 3 (standard library only) on
macOS, Linux or Windows. It works in Claude Code (the terminal and the Desktop app's Code
tab), not in Claude chat. Older versions of Claude Code can't load TokenTab; it tells you
so on your first prompt.

There's nothing to set up: no settings, no restart. More detail on how costs are worked
out, how budgets behave and the threat model is in
[`tokentab/README.md`](tokentab/README.md).

## See what you've spent

**The pane.** A live view opens beside the chat when a session starts. In a terminal
narrower than 144 columns it waits for your first prompt instead, and the status line
under the prompt shows the session's and today's cost until then. `/tokentab:status`
opens it at any time. It refreshes after every API call and every 30 seconds.

The pane has two tabs:

- **Spend**: leads with the budget you watch, as what is left, with a bar that drains:
  today's budget, the 5-hour window or the week on Pro, Max and Team; this session's or
  today's dollars against the limit on Enterprise and the API. Dollar figures on Pro, Max
  and Team are what the use would cost at API rates. "Details" shows cost by type (input, cache
  writes, cache reads, output, thinking) and cost per tool. "Sessions" shows today and
  this month across every session, with this month's ten costliest sessions (the full
  report lists them all). "Share" shows the session as a card to copy, or as a page in the
  browser with an image to download and links to post it on X or LinkedIn.
- **Settings**: in three groups. Budget (on or off, what it watches or its limit, Stop at
  limit, Economy mode), Session (Handoff note) and Display (Open automatically).
  "Open full report" sits at the right end of the tab row.

The pane has no keyboard shortcuts. From the keyboard, `ctrl+x tab` moves into the pane,
Tab and Shift+Tab move between its buttons, and Enter presses one.

**In the browser.** "Open full report" opens a status page with everything the pane
shows, from the same report and in your plan's unit, with room for more. It leads with a
summary: the session against its limit, tokens, msgs, a request's average cost and the
context, plus a banner when you're over a limit or the cache has gone cold. Below that come
a flow diagram of where the money went, with every step's cost listed under it
(hover a step, a band or a row to see only the money that passed through it), cost over
time, the cost by rate,
by call source and by model, this month's sessions, and every tool with its breakdown
(Bash → git → status). It keeps updating for 30 minutes; once it stops, the summary dims
and says so.

**Ask Claude.** "How much have I spent?" or "Where did the money go?" gets an answer
from the same numbers.

**In your own terminal:**

```bash
python3 ~/.claude/plugins/cache/supertab/tokentab/*/tokentab/tokentab.py
```

Add `--once` for a single snapshot or `--json` for the raw numbers.

**For an expense report.** "Export my spend" (or "last month's") writes
`tokentab-YYYY-MM.csv` in the current folder: one row per session that month, with its
title, project, models, calls and cost. On the command line it's `--export`, or
`--export 2026-11` for another month. The dollars are TokenTab's estimate at API rates,
not your invoice; on Pro, Max or Team the `basis` column says they're an API-rate
equivalent, since nothing was billed per call.

To stop the pane opening on its own, switch off Open automatically on the Settings tab, or in a terminal
session set `tokentab.autoOpen` in `/config`.

## Budgets

Budgets are off until you turn them on, with `/tokentab:budget` or Enabled under BUDGET on
the Settings tab. You can also just ask: "raise my daily limit to 30", "stop at the limit".

One budget is checked at a time, and the figure that leads the pane, the status line and the
button that brings a closed pane back follows it. TokenTab picks the unit from your account:
percent where Claude Code reports usage windows, dollars otherwise. It's not a setting, and
each unit keeps its own type, so switching accounts and back restores each one's budget.

- **Pro, Max and Team** count percent of the plan's usage windows. Watch picks `today`
  (the daily budget below), `week` or `five_hour`, each against Anthropic's own 100%: there is
  no limit to set and no Stop at limit, since Anthropic stops at 100% itself. (With usage
  credits on, use can go past 100% and be billed; TokenTab does not stop that.)
- **Enterprise and API keys** count dollars at list prices (`prices.json`). Limit applies to
  `today` (every session, every project, resets at midnight, $40 by default) or `session`
  ($25 by default). Stop at limit (`hard_stop`) blocks prompts and tool calls at the limit.

TokenTab warns with 10%, 5% and 2% of the budget left, and at the limit, counted as what is
left ("10% of today's budget left"). Economy mode (`spend_less`, beta, on by default) also asks
Claude to spend less at each warning, or to wrap up when it will be stopped; off, the warnings
are yours alone.

**Changed in 1.14.0.** Budgets are simpler, and `budget.json` has `"version": 2`. A file
without it is renamed `budget.json.old` and the defaults are written in its place, with a
one-line notice; set your budget again on the Settings tab. Gone: the session budget, the week
cap and Stop at limit on Pro and Max, the 5-hour and weekly limit percentages, and Lead with
(`headline`).

### Daily budget

On Pro, Max and Team, Watch `today` spreads what is left of the week (of 100%) over the days
left: a daily allowance, fixed at the start of each local day. The Settings tab shows it under
Watch ("Today: 15.9% of your week · 4 days left"). Carry over (beta) instead gives each day an
even seventh of the week plus what earlier days left unused; a day that starts overspent shows
it ("−2.1% carried").

The status line shows at most two figures: the budget, then the account's next figure
(`today's budget 38% left · week 59% left`, `today 40% left of $40.00 · session $3.10`).

### What it does with budgets off

The limits are off, but these checks run from the start. Each one is set in
`budget.json` (`/tokentab:budget` shows it):

- **Expired cache.** When a long session (100k tokens of context or more) has sat idle
  long enough for its prompt cache to expire, TokenTab holds back your next prompt once
  and asks above the prompt box before sending, with what it will cost: **Continue**
  sends it for you (shown as sent through TokenTab). Where nothing can be shown (`claude -p`), it blocks once; sending again within two minutes goes through. Nothing has been sent at that point, so holding it back costs nothing.
  Turn it off by removing `cold_resume`.
- **Handoff note.** Shortly before a long session's cache would expire while you're away,
  TokenTab asks Claude once for a handoff note (one cheap cache read). It is saved under
  `handoff/` in TokenTab's data folder, named by date and topic (for example
  `2026-11-24-snowfall-backdrop-mod.md`), and the pane and status line show "Handoff saved
  16:06" until you send again. When you come back to a cold cache, the question above the prompt box offers **New chat from handoff**,
  which clears the chat and starts again from the note with your prompt, or **Copy
  handoff** to paste it into a new chat yourself. The session must stay open and the
  computer awake. Turn it off on the pane's Settings tab (Handoff note, under SESSION).
- **Helpers can't start helpers.** A helper agent that tries to start or message another
  agent is stopped. Set `helpers_may_delegate` to `true` to allow it.
- **Notes to Claude.** When a session's context passes 200k and again 350k tokens, Claude
  is told how much each call now costs and mentions it in one line. From 150k tokens on,
  each prompt also carries a note of about 150 words asking Claude to suggest a new
  session if the prompt doesn't need the conversation so far. Turn them off with
  `context_warn_tokens: []` and `new_session.enabled: false`.
- **Tamper check.** If the usage record for a session shrinks, which doesn't happen in
  normal use, TokenTab stops the session and says why.

## Your data stays yours

We think you should be able to see what you're paying for, and that starts with us being
clear about what TokenTab does:

- **No account, no sign-up, no telemetry.** TokenTab sends nothing over the network and
  calls no outside service. The share page's X and LinkedIn links open those sites with
  the card's text only when you click them.
- **It records numbers, not content.** For each API call: the time, model, token counts,
  cost, session id and request id. Never your prompts, Claude's replies or your files.
- **What it reads:** the cost records Claude Code produces for every API call (it reads
  them and passes them on unchanged), and the session's transcript, to count tokens for
  the budget guard and to fill in calls it missed in a resumed session. The transcript is only read, never copied. It reads no credential,
  login or account file.
- **What it runs:** Python 3, to work out costs and draw the views; `open`, `xdg-open` or
  `explorer.exe` when you choose "Open full report" or the share page; and `uname`, to tell
  macOS from Linux. Nothing else.
- **Where it writes:** only `plugins/data/tokentab-supertab/` in your Claude config
  folder, and an export's CSV where you ask for it. Uninstalling leaves that folder; delete it to remove the data.
- **It's open source** (Apache 2.0), so you don't have to take our word for any of this.

### What the hooks module does, call by call

For a reviewer reading `hooks/register.tsx`, each kind of call it makes and why:

- **Programs it starts (`$.process.run`).** Only these, with these arguments:
  - `python3`, `python` or `py -3` with `-c "import sys; print(sys.version_info[0])"`,
    once, to find a Python 3; the launcher found is kept in the plugin's store.
  - That Python with one of the plugin's own files, `tokentab/tokentab.py` (costs, the
    pane's figures, the status page) or `tokentab/budget.py` (a limit you change in the
    Settings tab), and local paths and values as arguments.
  - `uname -s`, to tell macOS from Linux.
  - `open` (macOS), `xdg-open` (Linux) or `explorer.exe` (Windows) with the path of a
    local HTML file, only when you choose "Open full report" or the share page.

  None of these programs is sent anything but those arguments, and none of TokenTab's
  Python opens a network connection.
- **Files it writes (`$.fs.write`).** Only under `plugins/data/tokentab-supertab/` in your
  Claude config folder:
  - `ledger/<day>/<session>.jsonl`: one line per API call (the numbers listed above).
    The budget guard (`tokentab/guard.py`, run by the plugin's `PreToolUse` and
    `UserPromptSubmit` hooks) reads these files and warns or stops on what they add up to;
    nothing else runs or obeys them.
  - `budget.json`: your limits, copied from the plugin's default on first run; a pre-1.14
    file is kept beside it as `budget.json.old`.
  - `handoff/<date>-<heading>.md` and `handoff/.index/<session>`: the handoff note, and
    which session it belongs to.
  - `state/loaded/<session>`, `state/windows/<session>.json` and
    `state/rate_limits.json`: that the module is loaded, and your plan's usage-window
    percentages, for the guard; `state/week_baseline.json`, where the week stood at the
    start of the day, for the daily budget.
  - `status/<session>.html` and `.js`, and the share page: the pages "Open full report"
    shows.
- **What it reads.** The files above, `prices.json` and `budget.json`, the API usage
  records (see the telemetry hook below). No credential, login or account file.
  Environment variables: `CLAUDE_CONFIG_DIR`, `HOME`, `USERPROFILE`, `OS`,
  to find the config folder and the platform.
- **What it sends out.** Nothing. The values it reads go into the local files above, the
  pane, the status line and, for `/tokentab:status`, the command's answer in your session.
  Two web addresses appear in the code, and neither is a way out:
  - `http://www.w3.org/2000/svg` is the SVG namespace in the pane's bars and the share
    card (`barSvg`, `shareCardSvg`). It is an identifier, never fetched; an SVG drawn as an
    image does not render without it.
  - `https://x.com/intent/post` and `https://www.linkedin.com/feed/` are the share page's
    "Share on X" and "Share on LinkedIn" links (`shareLinks`, asserted in
    `register.test.tsx`). Your browser opens one only when you click it, with the card's
    text and nothing else.

  The environment variables it reads are folder paths and the platform name, never a key
  or token.
- **Model calls, prompts and commands.** Only for the handoff note and the cold-cache
  question:
  - `$.model.fork` asks Claude once, in your session, for the handoff note. It is one API
    request on your account that reads the cache; nothing goes anywhere else.
  - `$.prompt.submit` sends *your* prompt when you press Continue, or your prompt with the
    note after New chat from handoff; `$.prompt.read` and `$.prompt.fill` clear the box
    once it has gone.
  - `$.command.run` runs `/clear`, only when you press New chat from handoff.
  - `$.ui.copy` puts the note and your held prompt on your clipboard: when you press Copy
    handoff, or when New chat from handoff cannot clear the chat or send the new prompt,
    so you can paste them yourself.
- **Configuration it sets (`$.config.set`).** Only `tokentab.autoOpen`, its own option,
  when you flip "Open automatically" in the Settings tab. It sets no environment variable
  and no other setting, and it does not hook `config.set`.
- **Events it hooks.** `session.start` and `session.attach` (open the pane),
  `ui.render` and `ui.press` (its own pane), `command.run` for `/tokentab:status` only
  (answers it in place of the skill's text), `prompt.submit` (opens a pane the start left
  undrawn, and holds back the first prompt on a cold cache), `session.end` (follows the
  new session after `/clear` or resume), `turn.start` and `turn.complete` (time the
  handoff note while you're away), `ui.close` (offers the closed pane back),
  `session.measure` (the usage windows) and `telemetry.log` (below). Every hook passes its event on, and none takes a permission
  decision.

### The telemetry hook

To see every API call, TokenTab hooks Claude Code's `telemetry.log` event with the
matcher `{ to: 'collector' }` (`hooks/register.tsx`). That hook sees every record
addressed to the telemetry collector, with or without telemetry switched on. This is
what it does with them:

- **It passes every record on first, unchanged.** It never drops, delays, edits or
  denies one, and a failure in TokenTab never touches the record.
- **It reads only `api_request` records** and ignores every other kind.
- **From an `api_request` it keeps** the model, the four token counts, Claude Code's
  `cost_usd`, `query_source`, `request_id`, `duration_ms` and the session id, prices
  them, and appends one line to the local ledger (see below). Every other attribute of
  the record is ignored and not stored.
- **It sends nothing anywhere.** The ledger stays in TokenTab's data folder.

## Tell us what you think

TokenTab is early, and we'd love to hear from you:

- **Budgets:** do you care? Would you actually set one? What number? Or is just seeing
  the spend enough?
- **Your tricks for keeping sessions cheap.** We'll collect the good ones and share them.
- **Anything else,** good or bad.

Email us at [product@supertab.co](mailto:product@supertab.co) or
[open an issue](https://github.com/getsupertab/claude-marketplace/issues). And if you're
curious what Supertab does when it isn't building token meters, it's at
[supertab.co](https://supertab.co/).

## Update

```bash
claude plugin marketplace update supertab
claude plugin update tokentab@supertab
```

Then start a new session; sessions already open keep the old version until they end.
What changed in each version is in [CHANGELOG.md](CHANGELOG.md).

### Get updates automatically

**In a terminal:** run `/plugin`, then Marketplaces → supertab → Enable auto-update.

**In the Claude desktop app,** `/plugin` opens the plugins page, which has no auto-update
switch. Add `"autoUpdate": true` to the `supertab` entry in `~/.claude/settings.json`,
the entry the Desktop install step above adds, then restart Desktop:

```json
"extraKnownMarketplaces": {
  "supertab": {
    "source": { "source": "github", "repo": "getsupertab/claude-marketplace" },
    "autoUpdate": true
  }
}
```

Either way, Claude Code checks a few minutes after a session starts. In Desktop, open
sessions pick up the new version once it lands; in a terminal, the next session does.

**If your organisation manages the `supertab` marketplace** (it arrives with your Claude
sign-in, and `/plugin` shows no auto-update switch for it), only an admin can turn
auto-update on, by adding `"autoUpdate": true` to it in the organisation's managed
settings. Until then, run the two commands at the top of this section now and then.

**Installed through buildwithclaude** (`tokentab@buildwithclaude`)**?** That marketplace
pins one TokenTab version, which we raise after each release. So you update later than
from `supertab`, and only after we bump the version there. To get each release as it
ships, install from this marketplace instead:

```bash
claude plugin uninstall tokentab@buildwithclaude
claude plugin marketplace add getsupertab/claude-marketplace
claude plugin install tokentab@supertab
```

Your ledger lives in `plugins/data/tokentab-supertab/` whichever marketplace you
installed from, so it survives the switch. Your budget settings do not if they come from
before 1.14 (buildwithclaude listed 1.3.4): the first start keeps them as
`budget.json.old` and writes the defaults, which have budgets and Stop at limit off. Set
your budget again on the Settings tab, and switch Stop at limit back on if you had a
dollar limit stop you.

## Uninstall

```bash
claude plugin uninstall tokentab@supertab
```

TokenTab changes nothing outside Claude Code's plugin folders. Your data (the cost
ledger and your limits) stays in `plugins/data/tokentab-supertab/` inside your Claude
config folder (`$CLAUDE_CONFIG_DIR`, or `~/.claude`). Delete that folder to remove it
too.

## How it works

| Part | What it does |
|---|---|
| `hooks/register.tsx` | Runs inside Claude Code. Sees every API request, prices it and writes one line to the ledger. Draws the pane and the status line. |
| `hooks/tokens.ts` | The design tokens (colours and fonts) the pane and the browser status page share. |
| `scripts/guard.sh`, `tokentab/guard.py` | The budget guard. Runs before every prompt and tool call, warns or stops, and tells Claude how much budget is left. |
| `scripts/loaded-check.sh` | Tells you once, on your first prompt, if your Claude Code is too old to load TokenTab. |
| `tokentab/tokentab.py`, `tokentab/sankey.py` | The accounting, the terminal view, and the browser status page. |
| `tokentab/budget.py` | Checks and saves a changed limit. |
| `skills/` | `/tokentab:status`, `/tokentab:budget`, `/tokentab:export`, and the spend answers Claude gives. |

Everything runs from the plugin folder and writes only to its data folder (and an export, where you ask for it):

| In `plugins/data/tokentab-supertab/` | |
|---|---|
| `budget.json` | Your limits. |
| `ledger/<day>/<session>.jsonl` | One line per API request. |
| `state/` | The guard's working state; `scan.pickle`, what TokenTab has read of the transcripts so far, so each run reads only what was added (rebuilt from a full read when it cannot be trusted); `perf.jsonl`, how long each run took. |
| `status/<session>.html` | The browser status page. |
| `handoff/` | Handoff notes, one per session. |

A ledger line:

```json
{"ts": "2026-10-15T15:39:50.069Z", "source": "mod", "session_id": "…", "model": "claude-fable-5-1",
 "tokens": {"input": 10, "output": 40, "cache_read": 21099, "cache_write": 10364},
 "cost_usd": 0.023048, "cost_usd_cc": 0.0230479, "fees_usd": 0, "query_source": "sdk",
 "request_id": "req_…", "prices_verified": true, "duration_ms": 1599}
```

`cost_usd` is the token cost at TokenTab's prices. `cost_usd_cc` is Claude Code's own
figure; anything it charges beyond tokens, such as web searches, is in `fees_usd`.
Telemetry does not say whether a cache write lasts 5 minutes or an hour, so
`cache_write` is priced at the 1-hour rate unless `cost_usd_cc` is below that price:
then it was a 5-minute write (helper agents, SDK calls and compaction write those).

## Development

See [AGENTS.md](../../AGENTS.md) for the edit-and-reload loop and the checks.
