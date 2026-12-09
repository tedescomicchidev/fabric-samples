# Prompt for the coding agent: T&T exception workbench

Paste everything below the line into GitHub Copilot (agent mode) in the project folder.

---

Build an operational Fabric app called **T&T exception workbench** that uses the existing `ttmodel` connector (the
semantic model TrackTraceUX) and the app's own data service.

Before editing:
1. Read the repository instructions and skills of the template.
2. Inspect `rayfin/rayfin.yml`, `rayfin/connectors/ttmodel/schema.ts`, and the template's data-access, visualization,
   data grid, formatting and validation patterns.
3. Read `tt/workbench-queries.dax`. Use these three queries as they are; don't guess table, measure or column names.
   Query the model metadata before you write any other DAX.

Who uses it: Marta K., Track & Trace operations specialist in Kraków, and her colleagues. They must act on exceptions,
not just read them.

Screens:
1. **My queue** (start page): three sections, one per query in `tt/workbench-queries.dax`:
   - *Aggregation mismatches*: line, day, market, cases with mismatch, cases aggregated.
   - *Rejected submissions*: submission, shipment, market, rejection code and reason, SLA due time.
   - *Delayed shipments*: shipment, partner, destination, planned and estimated arrival, delay in hours, cases.
   Each row shows its status from the app data: Open, Assigned (with the assignee) or Closed, and a count badge per
   section shows the open items. Include loading, empty and error states.
2. **Exception detail** (select a row): the row's fields, its action history (newest first), and four actions:
   - *Assign* to a person (free text, default: the signed-in user),
   - *Record root cause* (SCANNER_FAULT, BYPASS_MODE, OPERATOR_ERROR, DATA_SUBMISSION, CARRIER_DELAY, OTHER),
   - *Add note*, with an optional file attachment stored in the app's file storage (for example the maintenance log),
   - *Close*.

Data:
- Read exceptions only through `client.connectors.ttmodel.executeQuery()`, with `resultSetRowCountLimit: 500`.
  Check `result.status` before using rows. Reuse results; refresh them when the user selects Refresh.
- Store actions in the entity in `tt/ExceptionAction.ts`. Move it to the folder that `services.data.path` in
  `rayfin/rayfin.yml` points to, register it as the template describes (enable the data service if the template
  hasn't), and apply the schema with `npx rayfin up db apply`.
- The exception key is `MISMATCH|<line_id>|<yyyy-mm-dd>`, `REJECTION|<submission_id>` or `DELAY|<shipment_id>`.
  The status of an exception is derived from its latest `assign` or `close` action.
- Set `user_id` from the auth claims (`claims.sub`) and `user_name` from the signed-in user's name.

Requirements:
- Keep the template's Fabric sign-in flow. Don't add credentials, tokens, another sign-in flow, or direct calls to
  the Execute Queries REST API.
- Use the semantic model's format strings for numbers and dates. Times are UTC; show them as `yyyy-mm-dd hh:mm UTC`.
- Never replace a failed connector query with mock data; show the error.
- Use the template's browser validation at desktop and mobile sizes.

Acceptance (with the sample data):
- *Aggregation mismatches* lists PL-02 Line 3 on Tuesday 24 November 2026 with 120 cases (Market Gamma).
- *Rejected submissions* lists SUB-000163 and SUB-000167.
- *Delayed shipments* lists SHP-20261123-PL01-BETD1.
- Assigning the PL-02 Line 3 mismatch, recording SCANNER_FAULT and attaching a file shows all three in its history
  after a page reload.

Give me a short implementation plan, make the changes, run the existing build, and report the results.
