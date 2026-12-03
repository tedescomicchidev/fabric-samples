---
name: tt-shipment-impact
description: |
  Connects a carrier or logistics email about a shipment with what is on that shipment in the T&T demo: summarizes the delay notice and lists the pallets, shipping cases, packs and products on the truck, with the destination it affects. Use when the user asks to "summarize the delay notice from Northgate Haulage", "what's on that truck", "which pallets and cases are on shipment SHP-..." or "what does this delayed shipment affect". Do NOT use for stock-out risk or transfers (use tt-supply-risk instead), the overnight overview (use tt-morning-briefing instead), a pack trace for an authority (use tt-authority-trace-request instead) or a line's aggregation errors (use tt-aggregation-investigation instead).
license: MIT
metadata:
  author: Track & Trace demo
  version: "1.0.0"
  category: productivity
  icon: VehicleTruckProfile
---

# Shipment email to contents

Scene 3 of the demo: an unstructured email with one shipment ID becomes pallets, cases, packs and products.

## When to use

- "Summarize the delay notice from Northgate Haulage and tell me exactly what's on that truck."
- "Which pallets, shipping cases and packs are on shipment SHP-...?"

## When NOT to use

- Whether the delay causes a stock-out, and what to do: use **tt-supply-risk**.
- A general email summary without a shipment: answer directly with the built-in mail tools.

## Workflow

1. Read `references/track-and-trace-context.md`.
2. Find the email. Search Marta's mail since 2026-11-24 for the sender or carrier the user names, or for
   "delay", "ETA" and "SHP-". If several match, take the latest and say which one you used.
3. From the email, take: shipment ID, route, planned and actual departure, the reason, and the revised ETA.
4. Ask the **Track and Trace Data Agent**: "What is on shipment <shipment ID>? Give the number of pallets,
   shipping cases and packs, the split by SKU and product, the destination warehouse, the status, and the planned
   and estimated arrival."
5. Compare the email's revised ETA with the estimated arrival in the data, and say whether they agree.
6. Say which warehouse and market the delay affects, and offer to check the stock risk with **tt-supply-risk**.

## Output format

1. **From the email** *(email from <sender>, <time>)*: shipment, route, planned and actual departure, delay in
   hours, reason, revised ETA.
2. **On the truck** *(T&T Data Agent)*: pallets, shipping cases, packs, and a table by SKU (SKU, product,
   cases, packs).
3. **What it affects**: destination warehouse and market, and whether the ETA in the data matches the email.

Example of the contents table:

```markdown
| SKU | Product | Shipping cases | Packs |
|---|---|---|---|
| <SKU> | <product> | <n> | <n> |
| **Total** | | **<n>** | **<n>** |
```

## If something fails

- If a connector is unavailable, or its tool returns an error or times out, say which connector and which part of
  the answer is missing, continue with the other sources, and never fill the gap with estimates.
- If a data agent returns nothing where data is expected, ask once more with the explicit date and IDs. If it's
  still empty, report it as empty.
- If no email matches, ask Marta for the sender or the shipment ID. If the shipment ID isn't in the data, say so and show the ID you searched for.

## Guardrails

- Quote the shipment ID exactly as in the email and in the data. If they differ, say so.
- Don't reply to the carrier in this skill.
- Never fabricate numbers, IDs, times or email content.
