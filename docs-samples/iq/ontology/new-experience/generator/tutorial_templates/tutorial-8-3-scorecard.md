# Track & Trace tutorial part 8.3: Scorecard (and dashboard)

**Use it when** managers steer to targets: they want to see at a glance which market is on track, who owns the
number, and what was said about it last week. **Why:** a scorecard holds goals with a target, a status, an owner and
check-ins with notes, so steering becomes a routine instead of a meeting.

In this part you create the scorecard **{{ux_scorecard}}**: for each of the four markets, the aggregation error rate,
the submission acceptance rate and the share of submissions sent within the authority's SLA.

## What I want to demonstrate

- **One owner per market and KPI.** Each goal has an owner who checks in weekly; the status (on track, at risk,
  behind) is visible to everyone.
- **The bad week is obvious.** In the week of {{ux_gamma_acceptance_week}}, Market Gamma turns *behind* on two goals at
  once: aggregation error rate and acceptance rate ({{ux_gamma_acceptance}} against a target of 98%). The other markets
  stay on track.
- **Same measures as the report.** Connected goals take their values from the report built on **{{ux_model}}**.

> [!NOTE]
> Scorecard *hierarchies* (cascading a scorecard by market or factory) and the heatmap view were retired on
> 15 April 2026; scorecards themselves continue. This part uses a flat list of goals, one per market and KPI.

## Shortcut

Run [`{{ux_setup_nb}}`](../{{ux_setup_nb}}) with `CREATE_SCORECARD = True`. Through the Power BI scorecards REST API
(preview) it creates **{{ux_scorecard}}** with {{ux_goal_count}} goals and one check-in per week, computed from the
sample data (values in [`experiences/scorecard/tt-health-scorecard.json`](../experiences/scorecard/tt-health-scorecard.json)).
Then do the two manual steps below.

Targets: aggregation error rate below 0.5% (lower is better), acceptance rate 98%, submitted within SLA 99%. Status:
on track at or better than the target; at risk within twice the error-rate target or 5 points below the other targets;
behind beyond that.

## Manual steps

1. **Owners.** Open the scorecard > **Edit**. For each goal, select it and set **Owner** to the person responsible
   for the market (for the demo, yourself or demo users).
1. **Connect a goal to live data (optional).** Select the goal *Market Gamma: Submission acceptance rate* > **Edit** >
   **Current value** > **Connect to data**, choose the report **{{ux_ops_report}}**, the card *Acceptance rate*, and
   filter it to Market Gamma. Do the same for *Target* with a fixed value of 98%. Connected goals refresh with the
   model; the API can't create these connections.

## Build it by hand

1. In the workspace select **New item** > **Scorecard**, name it **{{ux_scorecard}}**.
1. Add a goal per market and KPI: name (for example *Market Gamma: Submission acceptance rate*), owner, start
   {{period_start}}, due date in about a month, current value and target (manual, or connected as above).
1. Add weekly check-ins with the values from `tt-health-scorecard.json`, and a note on the Gamma goals, for example
   *Scanner fault PL-02 Line 3 on {{yday_short}}; two submissions rejected.*

## Optional: a Power BI dashboard

A dashboard is a single canvas of tiles pinned from reports; there's no API to pin tiles, so it's manual. Open
**{{ux_ops_report}}**, hover over a card > **Pin visual** > **New dashboard** *TT Overview*, then pin the bar chart
and the acceptance card. Use it when someone wants one page across several reports on a phone; otherwise the
scorecard is the better steering tool.

## Rehearse

| Step | Expected |
|---|---|
| Open the scorecard | {{ux_goal_count}} goals; latest check-ins: Market Gamma's error-rate and acceptance goals are *behind*, all others on track |
| Select *Market Gamma: Submission acceptance rate* > check-ins | {{ux_gamma_acceptance}} in the week of {{ux_gamma_acceptance_week}}, 100% in the three weeks before |

Talking point: "The report finds the problem; the scorecard makes someone own it. Gamma's owner sees it on Monday
morning without opening a report."

## Troubleshooting

| Symptom | What to check |
|---|---|
| The notebook says the scorecards API didn't accept the request | The scorecards REST API is in preview; create the goals by hand with the values in the JSON file |
| A second scorecard appears after running the notebook again | The notebook keeps an existing scorecard unless `REPLACE_SCORECARD = True`; delete the extra one |

## Next steps

> [!div class="nextstepaction"]
> [Part 8.4: Fabric app](tutorial-8-4-fabric-app.md)
