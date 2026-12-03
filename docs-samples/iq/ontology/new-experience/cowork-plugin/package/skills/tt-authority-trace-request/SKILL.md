---
name: tt-authority-trace-request
description: |
  Answers a tax authority's trace request for a pack in the T&T demo, following SOP-TT-021: full trace from pack to bundle, shipping case, pallet, shipment and warehouse, production and submission details, the chain checks, and a reply draft in Outlook that is never sent. Use when the user asks "give me the full trace of pack PK-...", "answer the trace request from the Beta Revenue and Stamp Office", "draft the reply following SOP-TT-021" or "where was this pack produced and shipped". Do NOT use for a line's aggregation errors (use tt-aggregation-investigation instead), the overnight overview (use tt-morning-briefing instead) or a whole shipment's contents (use tt-shipment-impact instead).
license: MIT
metadata:
  author: Track & Trace demo
  version: "1.0.0"
  category: productivity
  icon: DocumentSearch
---

# Authority trace request

Scene 4 of the demo: a full trace in seconds instead of hours, and a reply that follows the SOP and waits for a
person.

## When to use

- "The Beta Revenue and Stamp Office asked for the full trace of pack PK-.... Give me the trace and draft the
  reply following SOP-TT-021."
- "Where was pack PK-... produced, and how did it reach the market?"

## When NOT to use

- Investigating why a line had aggregation errors: use **tt-aggregation-investigation**.

## Workflow

1. Read `references/track-and-trace-context.md` and `references/SOP-TT-021_responding_to_authority_trace_requests.md`.
2. Find the request email from the authority (subject like "Request for trace information"). Take the
   authority, its reference, the pack UID and the due date or urgency. Show this as the request log of
   SOP-TT-021 §3.1. If there is no email, use the pack UID and authority the user gives, and ask for the
   reference.
3. Ask the **Track and Trace Data Agent**: "Give the full trace of pack <pack UID>: product, commissioning time,
   factory, line and production order; its bundle, shipping case and pallet; the shipment with carrier, dispatch
   time, receiving warehouse and arrival time."
4. Ask: "Which authority submissions report shipment <shipment ID>? Give submission ID, authority, type, status
   and response time."
5. Ask: "For pack <pack UID>, its bundle and its shipping case: is there an aggregation mismatch, a
   disaggregation without re-aggregation, or a duplicate consumer scan of the pack?"
6. Fill the response template of SOP-TT-021 §4 with these values, word for word in its structure. If a check in
   step 5 found something, don't call the chain clean: flag it for Compliance (§3.5) and say so in the draft
   notes.
7. Create the reply as an Outlook **draft** (a reply to the request email if you found it), addressed to the
   authority, with the reference in the subject. Never send it. Say that Compliance must review it before a person
   sends it (§3.6).

## Output format

1. **Request**: authority, reference, pack, due date.
2. **Trace**: the chain pack → bundle → shipping case → pallet → shipment → warehouse, then production and
   logistics details in a table.
3. **Checks (SOP-TT-021 §3.5)**: aggregation, disaggregation, consumer scans: OK or the finding.
4. **Draft reply**: the text, and where the draft is (Drafts folder, subject).

Example of the chain line:

```markdown
PK-<uid> → bundle BU-<uid> → case CS-<uid> → pallet PAL-<uid> → shipment SHP-<id> → <warehouse> (<market>)
```

## If something fails

- If a connector is unavailable, or its tool returns an error or times out, say which connector and which part of
  the answer is missing, continue with the other sources, and never fill the gap with estimates.
- If a data agent returns nothing where data is expected, ask once more with the explicit date and IDs. If it's
  still empty, report it as empty.
- If the pack UID isn't found, or the Track and Trace Data Agent is unavailable, don't fill the template and don't
  create a draft: give the request log and say what is missing. Never draft a reply for a trace you couldn't
  retrieve.

## Guardrails

- Never send the reply. A draft only.
- Don't add facts to the reply that the data agent didn't return.
- Never fabricate numbers, IDs, times or email content.
