---
name: export
description: Export a month of Claude Code spend from TokenTab as a CSV, one row per session, for an expense report or to account for it to a company. Use when the user asks to export, download or report their spend, sessions or costs, e.g. "export my spend", "I need last month's Claude Code costs for my expense report".
---

# TokenTab export

Run this as one Bash call, exactly as written, in the folder the user wants the file in
(the current one unless they say otherwise). Do not chain it with `&&`, pipes or
redirects. Keep the path in double quotes: it may hold a space (Claude Desktop's folder
under `Application Support`).

    python3 "${CLAUDE_PLUGIN_ROOT}/tokentab/tokentab.py" --export

That exports this calendar month. For another month, add it as `YYYY-MM`
(`--export 2026-11`); "last month" is the month before today's. Where `python3` is
missing or is not Python 3 (Windows), run the same with `python`, else `py -3`, in its
place.

It writes `tokentab-YYYY-MM.csv` (replacing one of that name) and prints its path. Give
the user the path and the month's total in one or two lines. Each row is a session with
calls that month: its id, title, project folder, first and last call, models, calls,
`cost_usd` for that month only, and `basis`:

- `subscription, API-rate equivalent`: a Pro, Max or Team plan; nothing was billed per
  call, and the dollars are what the same use would cost at API rates.
- `unknown`: TokenTab can't tell how the session was billed (per call on the API, an
  Enterprise account, or no plan reading yet). The dollars are TokenTab's estimate at
  Anthropic's API rates, not the invoice.

Say what the `basis` column means, so nobody mistakes the figures for a bill. TokenTab
counts only sessions on this computer since it was installed. Older months can be
missing sessions whose transcripts Claude Code has since cleaned up.
