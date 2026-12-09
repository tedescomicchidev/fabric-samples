# Track & Trace tutorial part 8.2: Paginated report

**Use it when** the output must be printed, exported or filed, for example a monthly pack for an authority or an
auditor. **Why:** a paginated report prints every row on exact pages, repeats headers, breaks pages where you say, and
exports to PDF, Excel, Word, PowerPoint, CSV and XML. Subscriptions can e-mail it as an attachment.

In this part you create **{{ux_rdl}}**: every rejected trace submission of a month, one page per market, with its
rejection code and reason. It reads the same semantic model **{{ux_model}}** as the interactive report.

## What I want to demonstrate

- **The same data, as a document.** Export the {{ux_month_long}} pack as PDF: one page per market ({{ux_month_rejections_by_market}}),
  every rejection listed, page numbers and a print time stamp.
- **Interactive versus paginated.** The interactive report (8.1) is for finding the problem; the paginated report is
  for filing it. Same measure, same model, different job.
- **Scheduled delivery.** A subscription e-mails the PDF to the market's compliance owner on the first of the month.

## Prerequisites

- The semantic model **{{ux_model}}** (8.0).
- Authoring paginated reports needs a Power BI Pro (or PPU) licence. With the workspace on F64 or P1 and higher,
  viewers with a free licence can open it.
- To edit it: [Power BI Report Builder](https://learn.microsoft.com/power-bi/paginated-reports/report-builder-power-bi)
  (Windows).

## Shortcut

Run [`{{ux_setup_nb}}`](../{{ux_setup_nb}}) with `CREATE_PAGINATED_REPORT = True`. It fills in your tenant and the
model ID in [`experiences/paginated-report/{{ux_rdl}}.rdl`](../experiences/paginated-report/{{ux_rdl}}.rdl) and
creates the paginated report through the Fabric REST API. Open it, keep **Month** = {{ux_month}}, and select
**View report**.

## Build it by hand

1. Open Power BI Report Builder and sign in with your work account.
1. Either open [`{{ux_rdl}}.rdl`](../experiences/paginated-report/{{ux_rdl}}.rdl) and replace its data source
   (step 3), or create a new blank report and follow steps 2 to 6.
1. **Data source:** right-click **Data Sources** > **Add Power BI Semantic Model Connection** > select the workspace
   and **{{ux_model}}**. Name it `TrackTraceUX`.
1. **Data set:** right-click **Datasets** > **Add Dataset**, choose the data source, select **Query Designer** >
   switch to DAX text mode, and paste the query:

   ```dax
   EVALUATE
   SELECTCOLUMNS(
       FILTER('Submission', 'Submission'[status] = "REJECTED"),
       "Month", 'Submission'[month],
       "Market", RELATED('Market'[market_name]),
       "Authority", RELATED('Market'[authority_name]),
       "Submission", 'Submission'[submission_id],
       "Shipment", 'Submission'[shipment_id],
       "Type", 'Submission'[submission_type],
       "Submitted", 'Submission'[submitted_ts],
       "Code", 'Submission'[rejection_code],
       "Reason", 'Submission'[rejection_reason],
       "Resubmitted", 'Submission'[resubmitted]
   )
   ORDER BY [Market], [Submitted]
   ```

1. **Parameter:** add a report parameter `Month` (Text, default `{{ux_month}}`), and on the data set a filter
   `[Month] = [@Month]`.
1. **Layout:** insert a table with the columns Submission, Shipment, Type, Submitted, Code, Reason, Resubmitted. Add
   a parent row group on **Market** with a group header row (`=Fields!Market.Value & " - " & Fields!Authority.Value`)
   and, in the group properties, **Page breaks > Between each instance of a group**. Set the table header to repeat on
   each page. Add a page header with the title and a footer with `Page [&PageNumber] of [&TotalPages]`. Use A4
   landscape.
1. **File > Publish > Power BI service**, select the workspace, and save it as **{{ux_rdl}}**.

## Subscribe (manual)

1. Open **{{ux_rdl}}** in the service and select **Subscribe to report** > **Create a subscription**.
1. Recipients: yourself for the demo (in production the compliance owner of each market). Format: **PDF**. Schedule:
   **Monthly**, day 1, 07:00. Parameter **Month**: {{ux_month}} (for a real subscription, give the parameter a
   default expression such as the previous month).
1. Select **Save and close**. Use **Run now** before the demo to have the e-mail in your inbox.

## Rehearse

| Step | Expected |
|---|---|
| View the report with Month = {{ux_month}} | {{ux_month_rejections}} rejected submissions on one page per market: {{ux_month_rejections_by_market}} |
| Market Gamma page | {{ux_open_rejection_ids}}, MISSING_AGGREGATION_DATA, not resubmitted |
| **Export > PDF** | The same pages, with page numbers and the print time |

Talking point: "Finding the problem is interactive; filing it is paginated. The pack the authority asks for is the
same data, on fixed pages, sent automatically."

## Troubleshooting

| Symptom | What to check |
|---|---|
| The notebook couldn't create the paginated report | Upload the RDL with Report Builder (steps 3 and 7); the file in `experiences/` has a placeholder data source |
| *Data source credentials* error when viewing | Open **Manage > Data sources**, sign in with OAuth2 (single sign-on) to the semantic model |
| Empty report | Month must match `yyyy-mm` exactly; the data ends on {{today}} |

## Next steps

> [!div class="nextstepaction"]
> [Part 8.3: Scorecard](tutorial-8-3-scorecard.md)
