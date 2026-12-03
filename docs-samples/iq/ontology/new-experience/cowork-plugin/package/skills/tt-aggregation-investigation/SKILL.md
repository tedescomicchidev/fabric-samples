---
name: tt-aggregation-investigation
description: |
  Investigates an aggregation mismatch on a production line in the T&T demo: root cause from the maintenance log and scanner telemetry, the affected shipping cases, bundles and packs, where the cases are now, and the next steps from SOP-TT-014. Use when the user asks "why did PL-02 Line 3 have an aggregation mismatch", "how many shipping cases are affected and where are they now", "root cause of the aggregation errors" or "investigate the scanner bypass". Do NOT use for the overnight overview (use tt-morning-briefing instead), a single pack's trace for an authority (use tt-authority-trace-request instead) or opening the incident (use tt-incident-and-actions instead).
license: MIT
metadata:
  author: Track & Trace demo
  version: "1.0.0"
  category: productivity
  icon: SearchInfo
---

# Aggregation mismatch investigation

Scene 2 of the demo: from "the numbers are off" to a root cause, the impact and the procedure, in one answer.

## When to use

- "Why did Factory PL-02 Line 3 have an aggregation mismatch on 24 November 2026?"
- "How many shipping cases are affected, and where are they now?"
- "What do the maintenance log and the scanner telemetry show for that line?"

## When NOT to use

- The full trace of one pack for an authority: use **tt-authority-trace-request**.
- Opening the incident or tasks: use **tt-incident-and-actions** after this skill.

## Workflow

1. Read `references/track-and-trace-context.md` and `references/SOP-TT-014_handling_aggregation_mismatches.md`. Turn the line into its ID (for example
   `PL-02-L3`). The day is yesterday, 2026-11-24, unless the user names another one.
2. **Impact.** Ask the **Track and Trace Data Agent**: "On 2026-11-24, which shipping cases of line <line ID>
   have an aggregation mismatch? Give the count, the production order and product, the first and last case
   creation time, how many cases miss one bundle and how many miss two, and how many bundles and packs aren't
   aggregated to any case."
3. **Maintenance.** Ask: "Which maintenance log entries does line <line ID> have on 2026-11-24? Give time,
   component, maintenance type and description."
4. **Telemetry.** Ask: "Between <first fault time> and <repair time> on 2026-11-24, what did the case
   aggregation scanner of line <line ID> report? Give the mode, the average and the minimum read rate."
5. **Where they are now.** Ask: "On which pallets and shipments are the mismatched shipping cases of line <line
   ID> on 2026-11-24? Give per shipment the destination, the status, the number of affected cases, and the
   authority submissions with their status and rejection code."
6. Build the timeline: fault, bypass on, first mismatched case, last mismatched case, repair. Compare it with
   the detection criteria of SOP-TT-014 §2.
7. Take the next steps from SOP-TT-014 §3 and §4. The incident is P1 if a submission SLA is already breached,
   otherwise P2 (§3.5).
8. Offer to open the incident and the follow-up task with **tt-incident-and-actions**. Don't create anything
   here.

## Output format

1. **Root cause**: two sentences, then the timeline as a table (time UTC, event, source).
2. **Telemetry**: average and minimum read rate in the window, against the 98% threshold.
3. **Impact**: cases, order, product, cases missing one or two bundles, orphan bundles and packs.
4. **Where they are now**: a table per shipment: shipment, destination, status, affected cases, submissions and
   their status.
5. **Next steps (SOP-TT-014)**: numbered, with the priority and why.

Example of the timeline table:

```markdown
| Time (UTC) | Event | Source |
|---|---|---|
| <time> | Fault logged on <component> | maintenance log MNT-<id> (T&T Data Agent) |
| <time> | Station switched to bypass | maintenance log (T&T Data Agent) |
| <time> | First mismatched case CS-<id> | shipping cases (T&T Data Agent) |
```

## If something fails

- If a connector is unavailable, or its tool returns an error or times out, say which connector and which part of
  the answer is missing, continue with the other sources, and never fill the gap with estimates.
- If a data agent returns nothing where data is expected, ask once more with the explicit date and IDs. If it's
  still empty, report it as empty.
- If there are no mismatched cases for the line and day, say so, and offer the lines that do have mismatches on that day.

## Guardrails

- Say "the evidence points to" when you link the scanner fault to the mismatches, and show the timeline that
  supports it.
- Use the IDs and times exactly as the data agent returns them.
- Never fabricate numbers, IDs, times or email content.
