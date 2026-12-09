# Verified answers for the report {{ux_ops_report}} (tutorial part 8.5)

Set these up in the report **{{ux_ops_report}}** in edit mode: select the visual, then **... > Set up a verified
answer**, and add the trigger phrases. The answers are stored on the semantic model {{ux_model}}.

| Page | Visual | Trigger phrases |
|---|---|---|
| Aggregation errors | Error rate by line (drill into PL-02 Line 3) | which line has the most aggregation errors; aggregation error rate by line; where are aggregation errors rising |
| Aggregation errors | Error rate by line and shift | aggregation errors by shift; which shift had the mismatches |
| Authority submissions | Acceptance rate by week | acceptance rate trend; why did acceptance fall; submission acceptance by week |
| Authority submissions | Rejected submissions and their reason | rejected submissions; why were submissions rejected; rejection reasons |
| Shipments | On-time arrival by partner | on-time arrival by partner; which carrier is late most often |

# Questions to test (Copilot pane of the report)

| Question | What a good answer contains |
|---|---|
| Why did Gamma's acceptance rate fall last week? | Acceptance about {{ux_gamma_acceptance}} in the week of {{ux_gamma_acceptance_week}}; the rejections {{ux_open_rejection_ids}} with MISSING_AGGREGATION_DATA, linked to PL-02 Line 3 on {{yday_long}} |
| Which line and shift had the most aggregation errors? | PL-02 Line 3, shifts A and B on {{yday_long}} |
| Summarize this page | The KPIs of the visible page, with the outlier named |
| Which partner has the lowest on-time arrival? | A carrier from the Shipments page, with its rate |
