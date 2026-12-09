# Track & Trace tutorial part 8.1: Interactive Power BI report

**Use it when** people come back every week to the same KPIs and want to slice and drill them. **Why:** one semantic
model, row-level security, drill-through and cross-filtering, with nothing to install for the viewer.

In this part you build the report **{{ux_ops_report}}** on the semantic model **{{ux_model}}**: aggregation error
rate by factory, line and shift, drilling into PL-02 Line 3; the authority submissions per market; and the
shipments per partner.

## What I want to demonstrate

- **Exploration in three clicks.** Select factory PL-02: Line 3 stands out. Select it: the error rate by shift shows
  shifts A and B of {{yday_short}}, and the daily trend shows a normal month and one spike.
- **One number everywhere.** The card shows the same aggregation error rate that the data agent quoted in part 6 and
  that the scorecard (8.3) tracks, because all of them use the measure *Aggregation Error Rate %*.
- **From pattern to cause.** The *Authority submissions* page shows Gamma's acceptance dropping to {{ux_gamma_acceptance}}
  in the week of {{ux_gamma_acceptance_week}}, with the rejections {{ux_open_rejection_ids}}: the same line, two days
  later, at the authority.

## Prerequisites

- The semantic model **{{ux_model}}**. Create it with [`{{ux_setup_nb}}`](../{{ux_setup_nb}}) (cell *8.0*, about
  2 minutes), even if you build the report by hand. The page
  [`experiences/semantic-model/TrackTraceUX.md`](../experiences/semantic-model/TrackTraceUX.md) lists its tables,
  measures and relationships.

## Shortcut

Run [`{{ux_setup_nb}}`](../{{ux_setup_nb}}) with `CREATE_OPERATIONS_REPORT = True`. It creates the report with the
three pages below from [`experiences/reports/tt-operations.report.json`](../experiences/reports/tt-operations.report.json).
Open it, check the pages, and continue with [Rehearse](#rehearse).

> [!NOTE]
> The notebook sends the report layout in the PBIR-Legacy format through the Fabric REST API. If the service rejects
> it, the cell says so and the report isn't created; build it by hand instead (15 minutes). Copilot can also
> create a page for you: open the model, create a blank report and ask Copilot to *create a page that shows the
> aggregation error rate by line and shift*.

## Build the report by hand

1. In the workspace, select the semantic model **{{ux_model}}** > **Create a report** > **Start from scratch**.
1. Page **Aggregation errors**:

   | Visual | Fields |
   |---|---|
   | Slicer | Factory > factory_name |
   | Slicer | Date > date (Between) |
   | Slicer | ProductionLine > line_label |
   | Card (3) | LineShift > *Aggregation Error Rate %*, *Cases With Mismatch*, *Cases Aggregated* |
   | Clustered bar chart | Y axis: ProductionLine > line_label; X axis: *Aggregation Error Rate %* |
   | Matrix | Rows: ProductionLine > line_label; Columns: LineShift > shift; Values: *Aggregation Error Rate %* |
   | Line chart | X axis: Date > date; Y axis: *Aggregation Error Rate %* |

1. Page **Authority submissions**: a slicer on Market > market_name; cards *Acceptance Rate %*, *Rejected
   Submissions*, *Submitted Within SLA %*; a column chart of *Acceptance Rate %* by Date > week_start; and a table
   with Submission > submission_id, Market > market_name, Submission > shipment_id, submitted_ts, rejection_code,
   resubmitted and the measure *Rejected Submissions*. The measure is blank for accepted submissions, so the table
   lists only the {{ux_rejected_total}} rejections.
1. Page **Shipments**: a slicer on Partner > partner_name; cards *On-Time Arrival %*, *Delayed Shipments*, *Avg
   Arrival Delay (h)*; a bar chart of *On-Time Arrival %* by partner_name; and a table of shipments with
   shipment_id, partner_name, market_name, status, planned_arrival, arrival and *Avg Arrival Delay (h)*.
1. Save the report as **{{ux_ops_report}}**.

## Rehearse

| Step | Expected |
|---|---|
| Page *Aggregation errors*, no filter | Error rate under 1% for the period; PL-02 Line 3 is by far the longest bar |
| Select PL-02 Line 3 in the bar chart | The matrix and the line chart filter to the line: shifts A and B of {{yday_short}}, {{s1_cases}} cases with mismatch |
| Page *Authority submissions*, select Market Gamma | Acceptance falls to {{ux_gamma_acceptance}} in the week of {{ux_gamma_acceptance_week}}; {{ux_open_rejection_ids}} with MISSING_AGGREGATION_DATA |
| Page *Shipments* | {{ux_delayed_shipments}} delayed shipments, among them {{s2_ship}} of {{s2_carrier}} |

Talking point: "This is the report the T&T team opens every Monday. It's built on the same model as everything else
you'll see, so when the agent said 'PL-02 Line 3' this morning, this is the same number."

## Next steps

> [!div class="nextstepaction"]
> [Part 8.2: Paginated report](tutorial-8-2-paginated-report.md)
