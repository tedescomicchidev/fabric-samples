# Track & Trace tutorial part 8.6: Real-Time Dashboard

**Use it when** seconds matter: line and scanner events stream in, and the person on the line must see a stall now,
not in tomorrow's report. **Why:** each tile of a Real-Time Dashboard is a KQL query on the eventhouse; with live
refresh it updates as new data is ingested, and it supports parameters, cross-filters and drill-through.
**Avoid it** for periodic business KPIs: those belong in a Power BI report (8.1).

In this part you build **{{ux_dashboard}}**, a PL-02 line monitor: Line 3 lights up red when its case aggregation
stalls, and an Activator alert tells the shift lead in Teams. A notebook streams live events so the stall happens
during the demo.

## What I want to demonstrate

- **Caught while the line runs.** In the storyline, the PL-02 Line 3 scanner fault of {{yday_short}} was found the next
  morning. With a live tile, the stall is visible within a minute.
- **The same KQL as the slide.** The tile query is the one the audience saw: `AGGREGATE` events per line per minute.
- **From seeing to acting.** An Activator rule on the tile posts to the shift lead in Teams; the next step would be an
  operations agent proposing "quarantine the affected cases" for approval.

## How the live data works

| Table in TrackTraceEH | Content | Written by |
|---|---|---|
| **{{ux_live_events}}** | Live trace events (same columns as TraceEvent): one `AGGREGATE` event per shipping case | [`{{ux_sim_nb}}`](../{{ux_sim_nb}}) |
| **{{ux_live_scanner}}** | Live scanner readings of the case aggregation station per line: read rate, status, station mode | the same notebook |
| TraceEvent, LineScannerTelemetry | The historical data of part 0 | part 0 |

The simulator lets all four PL-02 lines aggregate about 3 cases a minute. After 3 minutes (`STALL_AFTER_MINUTES`),
Line 3's scanner degrades to a 35 to 60% read rate, the station goes into bypass, and the line stops aggregating
cases. In production, Eventstream would bring the same events from the line systems; the tables and tiles stay the
same.

## Shortcut

1. Run [`{{ux_setup_nb}}`](../{{ux_setup_nb}}) with `CREATE_REALTIME = True`. It creates the two tables (7-day
   retention) and the dashboard from [`experiences/realtime-dashboard/tt-line-monitor.json`](../experiences/realtime-dashboard/tt-line-monitor.json),
   with live refresh every 30 seconds.
1. Open the dashboard. If a tile says it can't find the data source, select **Manage > Data sources**, edit
   *TrackTraceEH* and pick the KQL database **TrackTraceEH** (or run the notebook again with
   `DASHBOARD_SOURCE_KIND = "manual-kusto"`).

## Build it by hand

1. Create the tables: open the KQL database **TrackTraceEH** > **Explore your data**, and run:

   ```kusto
   .create-merge table {{ux_live_events}} (event_id:string, object_uid:string, object_level:string, event_type:string, ts:datetime, location_id:string, source_system:string, child_count:long, shipment_id:string)
   .create-merge table {{ux_live_scanner}} (line_id:string, station:string, ts:datetime, codes_expected:long, codes_read:long, read_rate_pct:real, scanner_status:string, station_mode:string)
   ```

1. In the workspace select **New item** > **Real-Time Dashboard**, name it **{{ux_dashboard}}**, and add the data
   source **TrackTraceEH** (Eventhouse / KQL database).
1. Add the tiles with the queries in [`experiences/realtime-dashboard/queries.md`](../experiences/realtime-dashboard/queries.md):
   page *Live* with the line status table, the cases-per-minute time chart (the query from the slide) and the read
   rate chart; page *Replay {{yday_short}}* with the scanner telemetry of {{yday_short}}.
1. On the line status tile, add **conditional formatting**: column *status* contains "No case aggregation" → red.
1. **Manage > Auto refresh**: on, default 30 seconds.

## Alert the shift lead (manual)

1. On the tile *PL-02 line status, last 15 minutes*, select **...** > **Set alert**.
1. Condition: on each event grouped by *line*, when *status* **is equal to** `🔴 No case aggregation` (or contains
   *No case*). Action: **Message me in Teams** (for the demo: yourself as the shift lead). Save it in a new Activator
   item *TT Line Alerts*.
1. Activator checks the query on a schedule (every few minutes), so the alert follows the red tile with a delay.

## Rehearse

| Step | Expected |
|---|---|
| Start [`{{ux_sim_nb}}`](../{{ux_sim_nb}}) about 5 minutes before the scene | The cell prints the events it sends every 10 seconds |
| Open the dashboard | All four lines 🟢 *Aggregating normally*; four lines in the time chart |
| After `STALL_AFTER_MINUTES` | Line 3's curve drops to zero; within 3 minutes the tile shows 🔴 *No case aggregation*; read rate falls below 60% |
| A few minutes later | The Teams message from Activator |
| Page *Replay {{yday_short}}* | The real PL-02 Line 3 telemetry of {{yday_short}}: degraded read rate and the station in bypass from {{s1_bypass}} UTC |

Talking point: "Yesterday this was an email at 06:47 and a morning of investigation. Live, the line lights up within a
minute, and the shift lead gets a message while the line is still running."

## Next steps

> [!div class="nextstepaction"]
> [Part 8.7: Partner portal with Power BI Embedded](tutorial-8-7-partner-portal.md)
