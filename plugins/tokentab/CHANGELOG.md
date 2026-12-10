# TokenTab changelog

Changes since 1.3.4, the version listed in the
[buildwithclaude](https://github.com/davepoon/buildwithclaude) marketplace (2026-11-11).
The numbers in brackets are pull requests in this repository.

## 1.17.4 (2026-12-10)

- The cold-cache question above the prompt box puts its question and buttons first, under
  a one-line headline, with the costs in one dim line after them. In a terminal the band
  is short, and the buttons, New chat from handoff among them, had scrolled out of view
  under "n more".

## 1.17.3 (2026-12-04)

- After you close the pane, the Claude desktop app shows one TokenTab bar, not three: the
  reopen button above the prompt, which carries the headline. The status line and the
  second reopen button under the prompt are gone until the pane is open again. In the
  terminal the reopen button stays in the hint line and the status line clears the same way.

## 1.17.2 (2026-11-30)

- Spend tab polish: in the Claude desktop app the DETAILS and SESSIONS arrows now fold
  and unfold too, not only the words. Share moves next to "Open full report", with its
  icon after the text. The "% of limit left" badge sits beside the figure, just above the
  bar. The "today, every session" caption is gone. The gaps under the tabs and between
  the Spend tab's sections are 16 px.

## 1.17.1 (2026-11-30)

- The README explains how to turn on automatic updates in the terminal and in the Claude
  desktop app, and how updates reach people who installed through buildwithclaude.
- The README catches up with 1.14–1.17: budgets by account type, the Spend and Settings
  tabs, the export, and every call, file and event the hooks module uses (the handoff
  note's model call, prompts and `/clear` among them). It also names 2.1.304 as the
  minimum Claude Code version in both places.
- This changelog.

## Highlights, 1.3.4 → 1.17.0

- **Export a month as CSV** (1.17.0). `/tokentab:export` writes one row per session for
  an expense report. On a subscription, the basis column marks the dollars as an API-rate
  equivalent, not a bill; otherwise it says unknown. [#119]
- **Simpler budgets** (1.14.0). Pro, Max and Team count in percent of Anthropic's own
  usage windows. These have no limit of their own and no Stop at limit. Enterprise and
  API accounts keep dollar limits and Stop at limit. `budget.json` is now version 2. An
  older file is kept as `budget.json.old`, replaced by the defaults, and you get a
  notice. [#115]
- **A daily budget** (1.5.0–1.11.0). It is carved out of the weekly window and starts
  from the day's first reading, so overnight use elsewhere is not charged to today.
  [#81] [#87] [#89] [#105] A beta carry-over moves unused budget to the next day
  (Pro/Max). [#96] [#101]
- **Handoff notes** (1.6.0, 1.15.0). Before the prompt cache expires, TokenTab writes a
  note on the session. Once the cache has gone cold, it offers a new chat that starts
  from that note. Notes are named by date and heading, and the pane shows a "Handoff
  saved" marker. [#88] [#117]
- **A Settings tab** (1.12.x–1.13.0). It replaces the Budget/Options tab, in three
  groups: Budget, Session and Display. Each setting is an Off | On switch or a dropdown.
  [#99] [#108]–[#113]
- **The Spend hero follows the budget you watch** (1.16.0). It shows what is left.
  Pro/Max/Team no longer get a dollar line. [#102] [#116]

## Fixes

- Pro/Max show plan usage in percent from the first reading, with limits on or off.
  [#74]
- After `/clear`, the cold-cache check follows the new session. Before, it asked about
  the old conversation. [#80]
- A resumed session shows the calls TokenTab did not record, taken from its transcript.
  [#104]
- With SESSIONS and DETAILS both open, the Desktop pane froze on a busy month. It now
  lists the ten costliest sessions and links the rest to the full report. [#86]
- In a cloud session or a `claude -p` run, `/tokentab:status` shows the figures as text.
  These sessions have no pane. [#82]
- In the cost flow chart, hover is faster (77 → 16 ms). The chart has a cost list under
  it and fewer crossing streams. [#67]

## Behaviour changes

- Warnings come when 10%, 5% and 2% of a limit is left. The "Warn at" settings are
  gone. [#95]
- Economy mode (`spend_less`, beta) decides whether TokenTab also asks Claude to spend
  less near a limit; off, only you are warned. It is on by default. [#97] [#103] [#115]
- The status line shows at most two figures. [#102]

## Pane and wording

- When the pane is closed, a button in the hint line under the prompt reopens it. [#79]
  [#100]
- "Open in browser" is now "Open full report". It sits at the right end of the tab row.
  [#84] [#118]
- DETAILS and SESSIONS have chevrons, so you can see they open. [#85]
- Keyboard shortcut letters are gone from the pane. [#83]

## Docs

- Install steps for the Claude desktop app. [#75]
- A note on cloud sessions. [#82]
- A note that hard-stop users get no wrap-up notice without `spend_less`. [#98]
