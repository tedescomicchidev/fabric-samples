---
name: tt-supply-risk
description: |
  Checks stock-out risk per warehouse and SKU in the T&T demo and proposes a stock transfer: days of cover, stock in transit on delayed shipments, warehouses that can release stock, and a concrete move in whole pallets. Use when the user asks "is Market Beta at risk of running out of stock this week", "given the Northgate delay, what should we do", "which warehouses are below 3 days of cover" or "where can stock come from". Do NOT use for a shipment's contents (use tt-shipment-impact instead), the overnight overview (use tt-morning-briefing instead), a pack trace (use tt-authority-trace-request instead), a line's aggregation errors (use tt-aggregation-investigation instead) or creating the transfer request (use tt-incident-and-actions instead).
license: MIT
metadata:
  author: Track & Trace demo
  version: "1.0.0"
  category: productivity
  icon: BoxMultiple
---

# Supply risk and stock transfer

Scene 5 of the demo: Track & Trace closes the loop with supply chain, and the answer is a decision, not a number.

## When to use

- "Given the Northgate delay, is Market Beta at risk of running out of stock this week? If so, what should we
  do?"
- "Which warehouses are below 3 days of cover, and where can stock come from?"

## When NOT to use

- What exactly is on a shipment: use **tt-shipment-impact**.
- Drafting the transfer request to the partner: use **tt-incident-and-actions**.

## Workflow

1. Read `references/track-and-trace-context.md`. The market comes from the question; if there is none, check all markets.
   "This week" is the 7 days from 2026-11-25.
2. Ask the **Supply Chain Agent**: "At the latest inventory snapshot, give per warehouse and SKU of <market>
   the stock on hand, the stock in transit, the daily demand and the days of cover. Flag rows below 3 days."
3. For each flagged row, ask the **Supply Chain Agent**: "Which shipments bring the stock in transit to <warehouse>
   for <SKU>? Give shipment, status and estimated arrival."
4. If a delayed shipment is involved, confirm its contents for the SKU with the **Track and Trace Data Agent**
   ("How many shipping cases of <SKU> are on shipment <shipment ID>, and what is its estimated arrival?").
5. Ask the **Supply Chain Agent**: "Which warehouses in <market> have more than 7 days of cover for <SKU>, and
   how many cases above 7 days of their own demand can they release, in whole pallets?"
6. Search Marta's mail for notes from the logistics partner of that market about transfer slots or capacity this
   week, and take the constraint (for example the number of pallets on a shuttle).
7. Compute the proposal: pallets and cases to move, from and to; the days of cover of both warehouses after the
   move; the run-out date without the move. Respect the partner's capacity.

## Output format

1. **Risk**: a table: warehouse, SKU, on hand, daily demand, days of cover, in transit and on which shipment
   (status, ETA). Then the run-out date without action.
2. **Where stock can come from**: a table: warehouse, days of cover, cases it can release, in pallets.
3. **Recommendation**: one sentence with the move (pallets, cases, from, to, when), then the days of cover of
   both warehouses after it, and the partner constraint *(email from <sender>, <time>)*.
4. **Next step**: offer to draft the transfer request to the partner and open a task, with
   **tt-incident-and-actions**.

Example of the recommendation:

```markdown
Move <p> pallets (<n> cases) of <SKU> from <warehouse A> to <warehouse B> on <slot>.
After the move: <warehouse B> <x> days of cover, <warehouse A> <y> days. (Supply Chain Agent; email from <partner>, <time>)
```

## If something fails

- If a connector is unavailable, or its tool returns an error or times out, say which connector and which part of
  the answer is missing, continue with the other sources, and never fill the gap with estimates.
- If a data agent returns nothing where data is expected, ask once more with the explicit date and IDs. If it's
  still empty, report it as empty.
- If no warehouse can release stock, say so and propose the earliest inbound shipment instead.

## Guardrails

- Show the inputs of each calculation (on hand, daily demand) next to the result.
- The recommendation is a proposal for Marta to decide. Don't create anything in this skill.
- Never fabricate numbers, IDs, times or email content.
