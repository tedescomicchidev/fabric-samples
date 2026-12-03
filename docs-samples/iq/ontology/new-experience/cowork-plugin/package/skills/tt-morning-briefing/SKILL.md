---
name: tt-morning-briefing
description: |
  Builds Marta's Track & Trace morning briefing for the T&T demo: yesterday's production and aggregation errors per factory, rejected or overdue authority submissions, delayed shipments, and only the emails and Teams messages that affect today's Track & Trace decisions. Use when the user asks for "my Track & Trace briefing", "T&T morning briefing", "what happened overnight in Track & Trace", "overnight status of the factories" or "which emails affect today's T&T decisions". Do NOT use for a general inbox, calendar or day briefing without a Track & Trace focus (use the built-in daily-briefing skill instead), or to drill into one line, pack, shipment or stock risk (use tt-aggregation-investigation, tt-authority-trace-request, tt-shipment-impact or tt-supply-risk instead).
license: MIT
metadata:
  author: Track & Trace demo
  version: "1.0.0"
  category: productivity
  icon: DataTrending
---

# Track & Trace morning briefing

Scene 1 of the demo: one view of the night, numbers and messages side by side, with only the messages that
matter.

## When to use

- "Give me my Track & Trace briefing for 25 November 2026."
- "What happened overnight in the factories? Any rejected submissions or late trucks?"
- "Which of my emails since yesterday affect today's Track & Trace decisions?"

## When NOT to use

- A general morning briefing of mail, calendar and Teams without Track & Trace focus: use the built-in
  daily-briefing skill.
- A deep dive into one line or one anomaly: use **tt-aggregation-investigation**.

## Workflow

1. Read `references/track-and-trace-context.md`. The production day is yesterday, 2026-11-24, unless the user names
   another day.
2. Ask the **Track and Trace Data Agent**: "For production date 2026-11-24, give per factory the packs
   commissioned, the shipping cases aggregated, the shipping cases with an aggregation mismatch and the
   aggregation error rate, and the totals."
3. Ask the **Track and Trace Data Agent**: "Which production lines had shipping cases with an aggregation
   mismatch on 2026-11-24? Give the line, the number of cases and the share of that line's cases."
4. Ask the **Track and Trace Data Agent**: "As of 2026-11-25 07:00 UTC, which authority submissions are rejected, or not
   accepted after their SLA due time? Give the submission ID, authority, shipment, rejection code and SLA due
   time."
5. Ask the **Track and Trace Data Agent**: "As of 2026-11-25 07:00 UTC, which shipments are delayed? Give the shipment,
   carrier, route, planned and estimated arrival, and the delay in hours."
6. Search Marta's mail received since 2026-11-24 00:00 UTC, and her Teams chats and channel messages of the
   same period if a Teams tool is available. Keep only the messages that are relevant by the rules in the
   context file, and link each one to the IDs it mentions (line, shipment, submission, pack).
7. Write the briefing in the format below. If the user asks for a document, also save it as a Word document
   in OneDrive and give its name.

## Output format

**Track & Trace briefing, Wednesday 25 November 2026** (data as of 2026-11-25 07:00 UTC)

1. **Production on 24 November 2026**: a table with one row per factory and a total row: packs commissioned, cases
   aggregated, cases with mismatch, aggregation error rate.
2. **Aggregation**: the lines with mismatches, with case counts.
3. **Authority submissions**: rejected or overdue submissions in a table, with the SLA status.
4. **Shipments**: delayed shipments with their delay and revised arrival.
5. **Messages that matter**: a table: from, received (UTC), subject, why it matters, linked IDs. Below it, one
   line: "N other messages ignored (newsletters, menus, training, ...)".
6. **Suggested next steps**: at most three, each a question Marta can ask next, for example "Investigate the
   PL-02 Line 3 mismatch".

Name the source of every number and message.

Example of the shape (values come from the tools):

```markdown
**Track & Trace briefing, <day>** (data as of <snapshot>)

1. Production on <yesterday>
| Factory | Packs commissioned | Cases aggregated | Cases with mismatch | Error rate |
|---|---|---|---|---|
| PL-01 Oakridge Plant | <n> | <n> | <n> | <x>% |
...
5. Messages that matter
| From | Received (UTC) | Subject | Why it matters | Linked IDs |
|---|---|---|---|---|
| <sender> | <time> | <subject> | <one line> | <IDs> |
<n> other messages ignored (newsletters, menus, training, ...).
```

## If something fails

- If a connector is unavailable, or its tool returns an error or times out, say which connector and which part of
  the answer is missing, continue with the other sources, and never fill the gap with estimates.
- If a data agent returns nothing where data is expected, ask once more with the explicit date and IDs. If it's
  still empty, report it as empty.
- If the mailbox search returns nothing for the period, say so and offer to search a wider period.

## Guardrails

- Report only what the tools return. If a data agent can't answer, say which part is missing.
- Don't summarize the noise messages one by one.
- Don't create items or drafts in this skill.
- Never fabricate numbers, IDs, times or email content.
