# Real-Time Dashboard TT Line Monitor: tiles and queries

Use these queries to build the dashboard by hand (tutorial part 8.6), or let `setup_experiences.ipynb` create it from `tt-line-monitor.json`.

## Live: PL-02 line status, last 15 minutes

Visual: **table**

```kusto
let lines = datatable(line: string)["PL-02-L1", "PL-02-L2", "PL-02-L3", "PL-02-L4"];
lines
| join kind=leftouter (
    LineEventLive
    | where ts > ago(15m) and event_type == "AGGREGATE" and object_level == "CASE"
    | summarize cases = count(), last_case = max(ts) by line = location_id
  ) on line
| extend cases = coalesce(cases, 0)
| extend status = iff(cases == 0 or last_case < ago(3m), "🔴 No case aggregation", "🟢 Aggregating normally")
| project line, status, cases_last_15_min = cases, last_case
| order by line asc
```

## Live: Cases aggregated per minute (KQL from the slide)

Visual: **timechart**

```kusto
LineEventLive
| where ts > ago(15m)
| where event_type == 'AGGREGATE' and object_level == 'CASE'
| summarize n = count() by location_id, bin(ts, 1m)
| order by ts asc
```

## Live: Case aggregation scanner read rate (%)

Visual: **timechart**

```kusto
LineScannerLive
| where ts > ago(15m) and station == "CASE_AGGREGATION"
| summarize read_rate_pct = avg(read_rate_pct) by line_id, bin(ts, 1m)
| order by ts asc
```

## Replay 24 Nov: PL-02 Line 3 case aggregation station on 24 Nov (scanner telemetry)

Visual: **timechart**

```kusto
LineScannerTelemetry
| where line_id == "PL-02-L3" and station == "CASE_AGGREGATION"
| where ts between (datetime(2026-11-24T00:00:00Z) .. datetime(2026-11-25T00:00:00Z))
| summarize read_rate_pct = avg(read_rate_pct) by bin(ts, 15m)
| order by ts asc
```

## Replay 24 Nov: Station mode of PL-02 Line 3 on 24 Nov

Visual: **table**

```kusto
LineScannerTelemetry
| where line_id == "PL-02-L3" and station == "CASE_AGGREGATION"
| where ts between (datetime(2026-11-24T00:00:00Z) .. datetime(2026-11-25T00:00:00Z))
| summarize from_utc = min(ts), to_utc = max(ts), readings = count() by station_mode, scanner_status
| order by from_utc asc
```
