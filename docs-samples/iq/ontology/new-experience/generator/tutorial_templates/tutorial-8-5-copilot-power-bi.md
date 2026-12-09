# Track & Trace tutorial part 8.5: Copilot in Power BI (and when to use the data agent instead)

**Use Copilot in Power BI when** the question is about the report in front of you: summarize this page, explain this
drop, what drives this number. **Use the Fabric data agent (parts 4 to 6) when** the question spans T&T sources (the
lakehouse, the eventhouse, the semantic models and the ontology) or other agents should reuse it.

| | Copilot in Power BI | Fabric data agent |
|---|---|---|
| Where | The Copilot pane of a Power BI report | Microsoft 365 Copilot, Teams, Copilot Studio, Cowork |
| Scope | One report and its semantic model | Lakehouses, warehouses, KQL databases, semantic models, ontologies |
| Get ready | Prep data for AI: AI data schema, verified answers, AI instructions | Instructions, example queries, the ontology |
| In T&T | "Why did Gamma's acceptance rate fall last week?" | "Which {{s2_ship}} pallets came from PL-02 Line 3?" |

Both answer with each user's own rights: row-level and column security still apply.

## What I want to demonstrate

- **Ask the report.** In **{{ux_ops_report}}**, Copilot explains Gamma's drop to {{ux_gamma_acceptance}} with the two
  rejections and the line behind them, in the report's own numbers.
- **Prepared data gives better answers.** Descriptions, AI instructions and verified answers turn a generic
  assistant into one that knows what an aggregation mismatch is and that a lower error rate is better.
- **The right assistant for the question.** Ask the same cross-source question in the report and in the data agent;
  the report stays in its model, the agent follows the trace across sources.

## Prerequisites

- A workspace on a **paid** capacity: Fabric F2 or higher, or Power BI Premium P1 or higher. Trial capacities don't
  support Copilot. The tenant settings for Copilot and Azure OpenAI must be on.
- **Q&A** turned on for the semantic model (the Prep data for AI tabs stay disabled otherwise).
- The report **{{ux_ops_report}}** (8.1).

> [!NOTE]
> Copilot within reports is generally available and isn't affected by the retirement of standalone Copilot in Power
> BI and app-scoped Copilot. Prep data for AI features are in preview. Copilot answers are nondeterministic.

## What's already done by the notebook

[`{{ux_setup_nb}}`](../{{ux_setup_nb}}) creates **{{ux_model}}** with a description on every table, column and
measure, hides the technical keys, and uses readable names; that's the model-organization part of the Learn guidance.
The rest has no public API and takes about 10 minutes in the service.

## Prep data for AI (manual)

1. Open the semantic model **{{ux_model}}** in the service and select **Prep data for AI**.
1. **Simplify the data schema:** keep the tables Factory, ProductionLine, Market, Partner, LineShift, Shipment,
   Submission and Date; deselect the plant-screen tables (LineHour, StationHour, StationStatus, MaintenanceEvent),
   `Date[day_sort]` and the hidden key columns if they're listed. Select **Apply**.
1. **Add AI instructions:** paste the text from
   [`experiences/copilot-power-bi/ai-instructions.md`](../experiences/copilot-power-bi/ai-instructions.md) (business
   terms, targets, the shift letters, and analysis rules). Select **Apply**.
1. **Verified answers:** open **{{ux_ops_report}}** in edit mode. For each visual in
   [`verified-answers.md`](../experiences/copilot-power-bi/verified-answers.md), select the visual > **...** > **Set up
   a verified answer**, and add the trigger phrases.
1. On the model's settings, mark it **Approved for Copilot**, so Copilot prefers it in search.
1. Wait a few minutes; then close and reopen the Copilot pane before testing.

## Rehearse

Open **{{ux_ops_report}}** > **Copilot** and ask:

| Question | What a good answer contains |
|---|---|
| Why did Gamma's acceptance rate fall last week? | {{ux_gamma_acceptance}} in the week of {{ux_gamma_acceptance_week}}; {{ux_open_rejection_ids}} rejected with MISSING_AGGREGATION_DATA |
| Which line and shift had the most aggregation errors? | PL-02 Line 3, shifts A and B on {{yday_short}}, {{s1_cases}} cases with mismatch |
| Summarize this page | The page's KPIs with the outlier named |
| Which pallets on {{s2_ship}} came from PL-02 Line 3? | Copilot can't answer from this model (no pallet data): the cue to switch to the data agent |

Talking point: "Copilot in the report answers from this report's model, with my rights. When the question leaves the
report, the data agent takes over, and it's grounded in the ontology."

## Troubleshooting

| Symptom | What to check |
|---|---|
| No Copilot button | The workspace isn't on F2+ or P1+, or the Copilot tenant settings are off |
| Prep data for AI tabs are disabled | Turn on Q&A for the model |
| Answers ignore the instructions | Changes can take a few minutes; reopen the Copilot pane |

## Next steps

> [!div class="nextstepaction"]
> [Part 8.6: Real-Time Dashboard](tutorial-8-6-realtime-dashboard.md)
