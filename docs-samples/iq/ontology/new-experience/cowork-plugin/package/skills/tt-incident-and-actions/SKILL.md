---
name: tt-incident-and-actions
description: |
  Turns a Track & Trace finding into actions in the T&T demo, with Marta's approval: an incident in the T&T Incidents (mock ITSM) list, a follow-up task, and an Outlook draft to a logistics partner that is never sent. Use when the user asks to "open a P1 incident for the aggregation mismatch", "create a task for me to get the cases re-scanned", "draft an email to Meridian 3PL to book the transfer" or "log this and follow up". Do NOT use to send emails or for emails unrelated to a Track & Trace action (use the built-in mail skill instead), to update or close existing incidents without being asked, or for analysis (use the other tt- skills first).
license: MIT
metadata:
  author: Track & Trace demo
  version: "1.0.0"
  category: productivity
  icon: TaskListAdd
---

# Incident, task and partner email

Scene 6 of the demo: from insight to action, with a person approving every step.

## When to use

- "Open a P1 incident for the PL-02 Line 3 aggregation mismatch with the affected shipments and rejected
  submissions, create a task for me, and draft an email to Meridian 3PL to book the transfer."
- "Log this as an incident and create a follow-up task."

## When NOT to use

- Analysis: use **tt-aggregation-investigation**, **tt-supply-risk** or the other tt- skills first, then come
  back here.
- Sending anything: this skill only creates drafts.

## Workflow

1. Read `references/track-and-trace-context.md` and `references/SOP-TT-014_handling_aggregation_mismatches.md`.
2. Collect the facts from the conversation: line, production order, affected shipments, rejected submissions,
   number of cases, the transfer proposal. If a fact is missing, get it with the skill that owns it, or ask Marta.
3. **Incident.** Propose the item for the list **T&T Incidents (mock ITSM)** as a table: Title, Priority, Category, Line,
   Related IDs, Details, Status = New. Priority is P1 when a submission SLA is already breached, otherwise P2
   (SOP-TT-014 §3.5). Details list the impact and the next steps.
4. **Task.** Propose: Title, Owner = Marta K., Due date (today for a P1 incident, otherwise the next business
   day; Marta can change it), Related incident, Details. Put it in the Planner plan
   **Track & Trace Operations** if a Planner tool is available, otherwise in the list **T&T Tasks (mock)**.
5. **Partner email.** Propose a draft to the partner's contact address from the master data, with the subject,
   the move (pallets, cases, SKU, from, to), the requested slot and a request to confirm.
6. Show the three proposals together and ask Marta to confirm or change them. Create nothing before she
   confirms.
7. After confirmation, create the list item(s) with the SharePoint list tools and the email with the Outlook
   **draft** tool. Find the lists by name in the demo site; if a list doesn't exist, stop and say so.
8. Report what you created, with links or IDs, and remind Marta that the draft is in her Drafts folder and a
   person must review and send it.

## Output format

1. **Proposed actions**: one table per item (incident, task, email draft), then the question "Create these?".
2. After creation: a list of what was created and where, with links.

Example of a proposal:

```markdown
**Incident** for T&T Incidents (mock ITSM)
| Field | Value |
|---|---|
| Title | <line>: aggregation mismatch on <day> |
| Priority | P1 (submission SLA already breached, SOP-TT-014 §3.5) |
| Category | Aggregation |
| Line | <line ID> |
| Related IDs | <order>, <shipments>, <submissions> |
| Details | <impact and next steps> |
| Status | New |

Create these? Reply "yes", or tell me what to change.
```

## If something fails

- If a connector is unavailable, or its tool returns an error or times out, say which connector and which part of
  the answer is missing, continue with the other sources, and never fill the gap with estimates.
- If a data agent returns nothing where data is expected, ask once more with the explicit date and IDs. If it's
  still empty, report it as empty.
- If creating an item fails, say which one failed and why, and don't retry more than once.

## Guardrails

- Never create an item that Marta didn't see in the proposal, and never more than one of each unless asked.
- Never send the email or post to Teams. Drafts only.
- Don't change or delete existing list items unless Marta asks and confirms.
- Never fabricate numbers, IDs, times or email content.
