"""Plant screen of the Fabric app (tutorial part 8.4, variant B).

One source for:
- the four plant tables added to the semantic model TrackTraceUX (LineHour, StationHour, StationStatus,
  MaintenanceEvent), built from the lakehouse and eventhouse CSV files,
- the isometric scene of a packaging line (plant-scene.svg) and the anchor points of its stations (stations.json),
- the "test a decision" calculation (what_if), mirrored by the TypeScript file the app uses (whatIf.ts), so the
  acceptance numbers in the kit are computed, not typed.

Times: the tables carry UTC and factory-local columns. The plant screen shows factory-local time.
"""
from __future__ import annotations

import csv
import math
import os
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from xml.sax.saxutils import escape

UTC = timezone.utc
CASE_STATION = "CASE_AGGREGATION"
BUNDLE_STATION = "BUNDLE_AGGREGATION"


# ----------------------------------------------------------------------------- data

def _csv(root, *parts):
    with open(os.path.join(root, *parts), encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


def _ts(text):
    return datetime.fromisoformat(text.replace("Z", "+00:00")).astimezone(UTC) if text else None


def _naive(dt):
    return dt.strftime("%Y-%m-%dT%H:%M:%S") if dt else None


def plant_tables(root, local, shift, shift_label, col):
    """The plant tables as {name: {description, columns, rows}}. local/shift/shift_label/col are ux_model helpers."""
    lines = _csv(root, "lakehouse", "production_line.csv")
    factories = {f["factory_id"]: f for f in _csv(root, "lakehouse", "factory.csv")}
    tz = {l["line_id"]: factories[l["factory_id"]]["timezone"] for l in lines}
    rated = {l["line_id"]: int(l["rated_cases_per_hour"]) for l in lines}

    def loc(line_id, dt):
        return local(dt, tz[line_id])

    def lnaive(line_id, dt):
        return _naive(loc(line_id, dt).replace(tzinfo=None)) if dt else None

    # LineHour: plan, output and mismatches per line and hour.
    hours = defaultdict(lambda: {"plan": 0, "cases": 0, "mismatch": 0})
    for o in _csv(root, "lakehouse", "production_order.csv"):
        start, end = _ts(o["start_ts"]), _ts(o["end_ts"])
        h = start.replace(minute=0, second=0)
        while h < end:
            hours[(o["line_id"], h)]["plan"] += rated[o["line_id"]]
            h += timedelta(hours=1)
    for c in _csv(root, "lakehouse", "shipping_case.csv"):
        h = _ts(c["created_ts"]).replace(minute=0, second=0)
        hours[(c["line_id"], h)]["cases"] += 1
        if c["aggregation_status"] in ("MISMATCH", "REWORKED"):
            hours[(c["line_id"], h)]["mismatch"] += 1
    lh_rows = []
    for (line_id, h), v in sorted(hours.items()):
        lt = loc(line_id, h)
        sday, sh = shift(lt)
        lh_rows.append({"line_id": line_id, "hour_utc": _naive(h), "hour_local": lnaive(line_id, h),
                        "hour_date": lt.date().isoformat(), "local_hour": lt.hour, "shift_date": sday.isoformat(),
                        "shift": shift_label[sh], "plan_cases": v["plan"], "cases_aggregated": v["cases"],
                        "cases_with_mismatch": v["mismatch"]})

    # StationHour and StationStatus from the 5-minute scanner telemetry.
    tel = _csv(root, "eventhouse", "line_scanner_telemetry.csv")
    tel.sort(key=lambda r: (r["line_id"], r["station"], r["ts"]))
    sh_acc = defaultdict(lambda: {"exp": 0, "read": 0, "noread": 0, "deg": 0, "byp": 0, "idle": 0, "rr": []})
    runs = []
    by_series = defaultdict(list)
    for r in tel:
        by_series[(r["line_id"], r["station"])].append(r)
    for (line_id, station), rows in by_series.items():
        cur = None
        for r in rows:
            t = _ts(r["ts"])
            a = sh_acc[(line_id, station, t.replace(minute=0, second=0))]
            a["exp"] += int(r["codes_expected"]); a["read"] += int(r["codes_read"]); a["noread"] += int(r["no_reads"])
            a["deg"] += 5 if r["scanner_status"] == "DEGRADED" else 0
            a["byp"] += 5 if r["station_mode"] == "BYPASS" else 0
            a["idle"] += 5 if r["scanner_status"] == "IDLE" else 0
            if r["read_rate_pct"]:
                a["rr"].append(float(r["read_rate_pct"]))
            key = (r["scanner_status"], r["station_mode"])
            if cur is None or cur["key"] != key:
                if cur:
                    cur["to"] = t
                    runs.append(cur)
                cur = {"line_id": line_id, "station": station, "key": key, "from": t, "to": None, "rr": []}
            if r["read_rate_pct"]:
                cur["rr"].append(float(r["read_rate_pct"]))
        cur["to"] = _ts(rows[-1]["ts"]) + timedelta(minutes=5)
        runs.append(cur)
    sth_rows = []
    for (line_id, station, h), a in sorted(sh_acc.items()):
        lt = loc(line_id, h)
        sth_rows.append({"line_id": line_id, "station": station, "hour_utc": _naive(h),
                         "hour_local": lnaive(line_id, h), "hour_date": lt.date().isoformat(), "local_hour": lt.hour,
                         "codes_expected": a["exp"], "codes_read": a["read"], "no_reads": a["noread"],
                         "read_rate_pct": round(sum(a["rr"]) / len(a["rr"]), 2) if a["rr"] else None,
                         "minutes_degraded": a["deg"], "minutes_bypass": a["byp"], "minutes_idle": a["idle"]})
    run_rows = []
    for r in sorted(runs, key=lambda r: (r["line_id"], r["station"], r["from"])):
        run_rows.append({"line_id": r["line_id"], "station": r["station"], "from_utc": _naive(r["from"]),
                         "to_utc": _naive(r["to"]), "from_local": lnaive(r["line_id"], r["from"]),
                         "to_local": lnaive(r["line_id"], r["to"]), "scanner_status": r["key"][0],
                         "station_mode": r["key"][1], "minutes": int((r["to"] - r["from"]).total_seconds() // 60),
                         "read_rate_pct": round(sum(r["rr"]) / len(r["rr"]), 2) if r["rr"] else None})

    mnt_rows = []
    for m in _csv(root, "lakehouse", "maintenance_log.csv"):
        t = _ts(m["ts"])
        mnt_rows.append({"log_id": m["log_id"], "line_id": m["line_id"], "ts_utc": _naive(t),
                         "ts_local": lnaive(m["line_id"], t), "event_date": loc(m["line_id"], t).date().isoformat(),
                         "maintenance_type": m["maintenance_type"], "component": m["component"],
                         "description": m["description"], "technician": m["technician"],
                         "downtime_minutes": int(m["downtime_minutes"] or 0)})

    dt_fmt = "yyyy-mm-dd hh:nn"
    return {
        "LineHour": {
            "description": "Plan, output and aggregation mismatches per production line and hour. The plan is the "
                           "line's rated cases per hour while a production order runs. Feeds the plant screen.",
            "columns": [col("line_id", "string", "Production line.", hidden=True),
                        col("hour_utc", "dateTime", "Start of the hour (UTC).", fmt=dt_fmt),
                        col("hour_local", "dateTime", "Start of the hour in factory local time.", fmt=dt_fmt),
                        col("hour_date", "date", "Day of hour_local.", hidden=True),
                        col("local_hour", "int64", "Hour of the day in factory local time, 0-23."),
                        col("shift_date", "date", "Day the shift started (factory local time)."),
                        col("shift", "string", "Shift in factory local time: A (06-14), B (14-22) or C (22-06)."),
                        col("plan_cases", "int64", "Planned shipping cases in the hour.", summarize="sum"),
                        col("cases_aggregated", "int64", "Shipping cases aggregated in the hour.", summarize="sum"),
                        col("cases_with_mismatch", "int64", "Shipping cases with an aggregation mismatch or rework.",
                            summarize="sum")],
            "rows": lh_rows,
        },
        "StationHour": {
            "description": "Aggregation scanner readings per line, station and hour, from the 5-minute telemetry: "
                           "codes expected and read, and the minutes the station was degraded, in bypass or idle.",
            "columns": [col("line_id", "string", "Production line.", hidden=True),
                        col("station", "string", "BUNDLE_AGGREGATION or CASE_AGGREGATION."),
                        col("hour_utc", "dateTime", "Start of the hour (UTC).", fmt=dt_fmt),
                        col("hour_local", "dateTime", "Start of the hour in factory local time.", fmt=dt_fmt),
                        col("hour_date", "date", "Day of hour_local."),
                        col("local_hour", "int64", "Hour of the day in factory local time, 0-23."),
                        col("codes_expected", "int64", "Codes the scanner should have read.", summarize="sum"),
                        col("codes_read", "int64", "Codes the scanner read.", summarize="sum"),
                        col("no_reads", "int64", "Codes the scanner missed.", summarize="sum"),
                        col("read_rate_pct", "double", "Average read rate the scanner reported in the hour, in percent; "
                            "empty when idle.",
                            fmt="0.0"),
                        col("minutes_degraded", "int64", "Minutes with scanner_status DEGRADED.", summarize="sum"),
                        col("minutes_bypass", "int64", "Minutes in BYPASS mode (the line runs on without a read).",
                            summarize="sum"),
                        col("minutes_idle", "int64", "Minutes with the scanner IDLE (line not producing).",
                            summarize="sum")],
            "rows": sth_rows,
        },
        "StationStatus": {
            "description": "Status periods of the aggregation scanners: from when to when a station had a given "
                           "scanner status (OK, DEGRADED, IDLE) and mode (NORMAL, BYPASS).",
            "columns": [col("line_id", "string", "Production line.", hidden=True),
                        col("station", "string", "BUNDLE_AGGREGATION or CASE_AGGREGATION."),
                        col("from_utc", "dateTime", "Start of the period (UTC).", fmt=dt_fmt),
                        col("to_utc", "dateTime", "End of the period (UTC), exclusive.", fmt=dt_fmt),
                        col("from_local", "dateTime", "Start in factory local time.", fmt=dt_fmt),
                        col("to_local", "dateTime", "End in factory local time, exclusive.", fmt=dt_fmt),
                        col("scanner_status", "string", "OK, DEGRADED or IDLE."),
                        col("station_mode", "string", "NORMAL or BYPASS."),
                        col("minutes", "int64", "Length of the period in minutes.", summarize="sum"),
                        col("read_rate_pct", "double", "Average read rate the scanner reported in the period, in percent; "
                            "empty when idle.",
                            fmt="0.0")],
            "rows": run_rows,
        },
        "MaintenanceEvent": {
            "description": "Maintenance log of the lines: scanner faults, operating mode changes (bypass) and "
                           "repairs.",
            "columns": [col("log_id", "string", "Log entry, for example MNT-00056."),
                        col("line_id", "string", "Production line.", hidden=True),
                        col("ts_utc", "dateTime", "When it was logged (UTC).", fmt=dt_fmt),
                        col("ts_local", "dateTime", "When it was logged, factory local time.", fmt=dt_fmt),
                        col("event_date", "date", "Day of ts_local."),
                        col("maintenance_type", "string", "SCANNER_FAULT, OPERATING_MODE_CHANGE, REPAIR, "
                            "CORRECTIVE or PREVENTIVE."),
                        col("component", "string", "Component, for example Case aggregation scanner (camera 2)."),
                        col("description", "string", "What happened."),
                        col("technician", "string", "Who logged it."),
                        col("downtime_minutes", "int64", "Line stop caused, in minutes.", summarize="sum")],
            "rows": mnt_rows,
        },
    }


RELATIONSHIPS = [
    ("LineHour", "line_id", "ProductionLine", "line_id"),
    ("LineHour", "hour_date", "Date", "date"),
    ("StationHour", "line_id", "ProductionLine", "line_id"),
    ("StationStatus", "line_id", "ProductionLine", "line_id"),
    ("MaintenanceEvent", "line_id", "ProductionLine", "line_id"),
]

MEASURES = {
    "LineHour": [
        ("Plan Cases", "SUM('LineHour'[plan_cases])", "#,0", "Planned shipping cases (rated speed while an order "
         "runs)."),
        ("Line Output Cases", "SUM('LineHour'[cases_aggregated])", "#,0", "Shipping cases the line aggregated."),
        ("Line Mismatch Cases", "SUM('LineHour'[cases_with_mismatch])", "#,0",
         "Shipping cases with an aggregation mismatch or rework."),
        ("Output vs Plan", "[Line Output Cases] - [Plan Cases]", "+#,0;-#,0;0", "Cases above (+) or below (-) plan."),
    ],
    "StationHour": [
        ("Station Read Rate %", "DIVIDE(AVERAGE('StationHour'[read_rate_pct]), 100)",
         "0.0%", "Average read rate the aggregation scanners reported. Below 98% is a degradation."),
        ("Minutes In Bypass", "SUM('StationHour'[minutes_bypass])", "#,0",
         "Minutes an aggregation station ran in BYPASS mode."),
    ],
}

ROLE_FILTERS = {"LineHour": "FALSE()", "StationHour": "FALSE()", "StationStatus": "FALSE()",
                "MaintenanceEvent": "FALSE()"}


# ----------------------------------------------------------------------------- test a decision (mirrors whatIf.ts)

def _minutes(local_iso, day):
    t = datetime.fromisoformat(local_iso)
    return (t - datetime.fromisoformat(day + "T00:00:00")).total_seconds() / 60


def _overlap(a0, a1, b0, b1):
    return max(0.0, min(a1, b1) - max(a0, b0))


def what_if(day, hours, decision):
    """day 'yyyy-mm-dd'; hours: [{hour_local, plan_cases, cases_aggregated, cases_with_mismatch, minutes_bypass}]
    (minutes_bypass of CASE_AGGREGATION); decision: {mode BYPASS|STOP, start_local, fixed_local, repair_stop_minutes}.
    Same rules as whatIf.ts (see its header)."""
    tot_m = sum(h["cases_with_mismatch"] for h in hours if h["minutes_bypass"] > 0)
    tot_b = sum(h["minutes_bypass"] for h in hours)
    global_rate = tot_m / tot_b if tot_b else 0.0
    start = _minutes(decision["start_local"], day)
    fixed = max(start, _minutes(decision["fixed_local"], day))
    rep = decision.get("repair_stop_minutes", 0)
    if decision["mode"] == "BYPASS":
        wb, ws = (start, fixed), (fixed, fixed + rep)
    else:
        wb, ws = (start, start), (start, fixed + rep)
    out = mism = lost = plan = byp = stop = 0.0
    for h in hours:
        h0 = _minutes(h["hour_local"], day)
        h1 = h0 + 60
        cases, plan_h = h["cases_aggregated"], h["plan_cases"]
        rate = (cases if cases else plan_h) / 60
        b_new, s_new = _overlap(*wb, h0, h1), _overlap(*ws, h0, h1)
        if h["minutes_bypass"] > 0:
            base, per_min = 0.0, h["cases_with_mismatch"] / h["minutes_bypass"]
        else:
            base, per_min = float(h["cases_with_mismatch"]), global_rate
        lost_h = min(cases, rate * s_new)
        cases_new = cases - lost_h
        mism += min(cases_new, base + per_min * b_new)
        out += cases_new
        lost += lost_h
        plan += plan_h
        byp += b_new
        stop += s_new
    r = _round  # same rounding as Math.round in whatIf.ts
    return {"cases_out": r(out), "plan_cases": r(plan), "short_vs_plan": max(0, r(plan) - r(out)),
            "mismatch_cases": r(mism), "cases_lost_to_stop": r(lost), "bypass_minutes": r(byp),
            "stop_minutes": r(stop), "rejection_risk": r(mism) > 0}


def _round(v):
    return int(math.floor(v + 0.5))


def s1_day_inputs(tables, line_id, day):
    """The rows the plant screen loads for one line-day, and the actual bypass period of its case station."""
    byp = {r["hour_local"]: r["minutes_bypass"] for r in tables["StationHour"]["rows"]
           if r["line_id"] == line_id and r["station"] == CASE_STATION and r["hour_date"] == day}
    hours = [dict(hour_local=r["hour_local"], local_hour=r["local_hour"], shift=r["shift"],
                  plan_cases=r["plan_cases"], cases_aggregated=r["cases_aggregated"],
                  cases_with_mismatch=r["cases_with_mismatch"], minutes_bypass=byp.get(r["hour_local"], 0))
             for r in tables["LineHour"]["rows"] if r["line_id"] == line_id and r["hour_date"] == day]
    runs = [r for r in tables["StationStatus"]["rows"] if r["line_id"] == line_id and r["station"] == CASE_STATION
            and r["station_mode"] == "BYPASS" and r["from_local"][:10] <= day <= r["to_local"][:10]]
    events = [r for r in tables["MaintenanceEvent"]["rows"] if r["line_id"] == line_id and r["event_date"] == day]
    return sorted(hours, key=lambda h: h["hour_local"]), runs, events


def _hhmm(local_iso):
    return local_iso[11:16]


def _at(day, hhmm):
    return f"{day}T{hhmm}:00"


def scenarios(tables, line_id, day):
    """The four decisions the acceptance checks and the tutorial use, with their computed outcomes."""
    hours, runs, _ = s1_day_inputs(tables, line_id, day)
    run = runs[0]
    start, fixed = run["from_local"], run["to_local"]
    early = _at(day, "09:00")
    specs = [
        ("actual", "What happened: bypass until the repair", dict(mode="BYPASS", start_local=start, fixed_local=fixed,
                                                                 repair_stop_minutes=0)),
        ("early_fix", f"Bypass, technician fixes it at 09:00 (30 min repair stop)",
         dict(mode="BYPASS", start_local=start, fixed_local=early, repair_stop_minutes=30)),
        ("stop_early", f"Stop the line instead of bypass, fixed at 09:00 (30 min repair)",
         dict(mode="STOP", start_local=start, fixed_local=early, repair_stop_minutes=30)),
        ("stop_late", "Stop the line until the actual repair", dict(mode="STOP", start_local=start, fixed_local=fixed,
                                                                    repair_stop_minutes=0)),
    ]
    return [{"key": k, "label": lbl, "decision": d, "outcome": what_if(day, hours, d)} for k, lbl, d in specs]


# ----------------------------------------------------------------------------- isometric scene

PALETTE = {
    "bg": "#F6F1EA", "floor": "#EFE8DE", "grid": "#E4DBCE", "wall_top": "#FBF8F4", "wall_l": "#E9E1D5",
    "wall_r": "#DDD3C5", "body_top": "#F4EFE8", "body_x": "#8A5530", "body_y": "#6B3F22", "belt_top": "#5A3A26",
    "belt_x": "#4A2E1D", "belt_y": "#3D2617", "amber": "#F2B233", "amber_d": "#C98E1C", "orange": "#E8743B",
    "case_top": "#FFFFFF", "case_x": "#E7E2DA", "case_y": "#D3CCC1", "lane": "#E9A23B", "text": "#3B2A1E",
    "muted": "#8C7B6B", "truck_top": "#FFFFFF", "truck_x": "#E2DDD5", "truck_y": "#CFC8BD", "cage": "#D9573B",
}
SCALE, OX, OY = 26.0, 300.0, 150.0
VIEW_W, VIEW_H = 1400, 820

# id, label, number, footprint (x0, y0, x1, y1), height, telemetry station or None
STATIONS = [
    ("PACKER", "Packer · pack serialization", "01", (0, 0, 4, 3), 3.0, None),
    ("BUNDLER", "Bundler · bundle aggregation", "02", (7, 0, 10.5, 3), 2.6, BUNDLE_STATION),
    ("CASE_PACKER", "Case packer · case aggregation", "03", (13.5, 0, 17.5, 3), 3.2, CASE_STATION),
    ("PALLETIZER", "Palletizer · pallet label", "04", (21, 0, 24, 3), 2.4, None),
    ("REWORK", "Rework", "05", (13.5, 7, 17.5, 10), 0.0, None),
    ("DOCK", "Outbound dock", "06", (28, 5, 33, 11), 0.0, None),
]


def iso(x, y, z=0.0):
    return (OX + (x - y) * 0.866 * SCALE, OY + (x + y) * 0.5 * SCALE - z * SCALE)


def _fit(margin=30):
    """Scale and place the floor (with its walls) so the scene fills the view box."""
    global SCALE, OX, OY
    corners = [(-3.6, -4.6, 4.2), (36, -4.6, 4.2), (36, 13, 0), (-3.6, 13, 0), (-3.6, -4.6, 0), (36, -4.6, 0)]
    pts = [((x - y) * 0.866, (x + y) * 0.5 - z) for x, y, z in corners]
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    SCALE = min((VIEW_W - 2 * margin) / (max(xs) - min(xs)), (VIEW_H - 2 * margin) / (max(ys) - min(ys)))
    OX = margin - min(xs) * SCALE + ((VIEW_W - 2 * margin) - (max(xs) - min(xs)) * SCALE) / 2
    OY = margin - min(ys) * SCALE + ((VIEW_H - 2 * margin) - (max(ys) - min(ys)) * SCALE) / 2


_fit()


class Scene:
    """Flat shape list, rendered to SVG (shipped) and to PNG with Pillow (preview while developing)."""

    def __init__(self):
        self.items = []  # (depth, kind, data)

    def poly(self, pts, fill, stroke=None, depth=0.0, group=None, cls=None):
        self.items.append((depth, "poly", dict(pts=pts, fill=fill, stroke=stroke, group=group, cls=cls)))

    def box(self, x0, y0, x1, y1, z0, z1, top, xf, yf, depth=None, group=None, stroke=None):
        d = (x0 + x1 + y0 + y1) / 2 + z0 * 0.01 if depth is None else depth
        p = [iso(x1, y0, z0), iso(x1, y1, z0), iso(x1, y1, z1), iso(x1, y0, z1)]
        q = [iso(x0, y1, z0), iso(x1, y1, z0), iso(x1, y1, z1), iso(x0, y1, z1)]
        t = [iso(x0, y0, z1), iso(x1, y0, z1), iso(x1, y1, z1), iso(x0, y1, z1)]
        self.poly(p, xf, stroke, d, group)
        self.poly(q, yf, stroke, d, group)
        self.poly(t, top, stroke, d, group)

    def text(self, x, y, s, size=12, fill=None, weight="normal", anchor="start", depth=1e6, spacing=0, group=None):
        self.items.append((depth, "text", dict(x=x, y=y, s=s, size=size, fill=fill or PALETTE["text"],
                                               weight=weight, anchor=anchor, spacing=spacing, group=group)))

    def circle(self, x, y, r, fill, depth=1e6, group=None, cls=None, ident=None, stroke=None):
        self.items.append((depth, "circle", dict(x=x, y=y, r=r, fill=fill, group=group, cls=cls, ident=ident,
                                                 stroke=stroke)))

    def ordered(self):
        return sorted(self.items, key=lambda it: it[0])


def build_scene():
    P = PALETTE
    s = Scene()
    # floor and grid
    s.poly([iso(-3, -4), iso(36, -4), iso(36, 13), iso(-3, 13)], P["floor"], depth=-100)
    for gx in range(-3, 37, 2):
        s.poly([iso(gx, -4), iso(gx + 0.04, -4), iso(gx + 0.04, 13), iso(gx, 13)], P["grid"], depth=-99)
    for gy in range(-4, 14, 2):
        s.poly([iso(-3, gy), iso(36, gy), iso(36, gy + 0.04), iso(-3, gy + 0.04)], P["grid"], depth=-99)
    # back walls
    s.box(-3, -4.6, 36, -4, 0, 4.2, P["wall_top"], P["wall_l"], P["wall_l"], depth=-90)
    s.box(-3.6, -4.6, -3, 13, 0, 4.2, P["wall_top"], P["wall_r"], P["wall_r"], depth=-89)
    # AGV lane (dashed) and its label
    for x in range(-2, 34, 3):
        s.poly([iso(x, 12), iso(x + 1.6, 12), iso(x + 1.6, 12.25), iso(x, 12.25)], P["lane"], depth=-80)
    lx, ly = iso(4, 12.9)
    s.text(lx, ly, "AGV LANE", 12, P["amber_d"], "bold", depth=-79, spacing=3)
    # conveyor from the packer to the palletizer, split in segments for depth sorting
    x = 0.0
    while x < 24:
        x1 = min(24, x + 1)
        s.box(x, 0.8, x1, 2.2, 0.75, 1.05, P["belt_top"], P["belt_x"], P["belt_y"], depth=x + 1.5 + 0.5)
        s.poly([iso(x + 0.45, 0.85, 1.051), iso(x + 0.55, 0.85, 1.051), iso(x + 0.55, 2.15, 1.051),
                iso(x + 0.45, 2.15, 1.051)], "#6E4A33", depth=x + 2.01)
        s.box(x + 0.1, 2.0, x + 0.22, 2.12, 0, 0.75, P["belt_y"], P["belt_y"], P["belt_y"], depth=x + 2.05)
        x = x1
    # cases on the belt between the case packer and the palletizer
    for cx in (18.2, 19.3, 20.2):
        s.box(cx, 1.1, cx + 0.8, 1.9, 1.05, 1.65, P["case_top"], P["case_x"], P["case_y"], depth=cx + 2.2)
    # stations
    for sid, label, num, (x0, y0, x1, y1), hgt, _tel in STATIONS:
        g = f"st-{sid}"
        if sid == "REWORK":
            s.poly([iso(x0, y0), iso(x1, y0), iso(x1, y1), iso(x0, y1)], "#F3D9CF", depth=-70, group=g)
            for i in range(4):
                for j in range(3):
                    cx, cy = x0 + 0.4 + i * 0.9, y0 + 0.4 + j * 0.9
                    top = P["orange"] if (i + j) % 2 == 0 else P["case_top"]
                    s.box(cx, cy, cx + 0.6, cy + 0.6, 0, 0.5, top, P["case_x"], P["case_y"], group=g)
            for (ax, ay, bx, by) in ((x0, y1, x1, y1), (x1, y0, x1, y1)):
                s.poly([iso(ax, ay, 0), iso(bx, by, 0), iso(bx, by, 1.0), iso(ax, ay, 1.0)], "none",
                       P["cage"], depth=x1 + y1 + 1, group=g)
            continue
        if sid == "DOCK":
            s.poly([iso(x0, y0), iso(x1, y0), iso(x1, y1), iso(x0, y1)], "#E6DCCD", depth=-70, group=g)
            # pallets waiting on the dock
            for px in (x0 + 0.4, x0 + 1.9, x0 + 3.4):
                py = y0 + 0.4
                s.box(px, py, px + 1.2, py + 1.2, 0, 0.2, "#C9A27A", "#A57F58", "#8E6A47", group=g)
                s.box(px + 0.1, py + 0.1, px + 1.1, py + 1.1, 0.2, 1.2, P["case_top"], P["case_x"], P["case_y"],
                      group=g)
            # truck: trailer along x, cab at the far end
            ty0, ty1 = y1 - 3.0, y1 - 0.6
            for wx in (x0 + 1.0, x0 + 2.0, x1 - 0.4):
                s.box(wx, ty1 - 0.05, wx + 0.6, ty1 + 0.05, 0, 0.5, "#2E2A27", "#2E2A27", "#2E2A27",
                      depth=60, group=g)
            s.box(x0 + 0.4, ty0, x1 - 1.2, ty1, 0.5, 2.9, P["truck_top"], P["truck_x"], P["truck_y"], depth=61,
                  group=g)
            s.box(x1 - 1.1, ty0 + 0.2, x1 + 0.4, ty1 - 0.2, 0.5, 2.2, "#F7F3EE", P["body_x"], P["body_y"],
                  depth=62, group=g)
            continue
        s.box(x0, y0, x1, y1, 0, 0.15, P["body_y"], P["body_y"], P["body_y"], group=g)
        s.box(x0 + 0.1, y0 + 0.1, x1 - 0.1, y1 - 0.1, 0.15, hgt, P["body_top"], P["body_x"], P["body_y"], group=g)
        # window on the x face
        wy0, wy1 = y0 + 0.6, y1 - 0.6
        s.poly([iso(x1 - 0.1, wy0, hgt * 0.35), iso(x1 - 0.1, wy1, hgt * 0.35), iso(x1 - 0.1, wy1, hgt * 0.8),
                iso(x1 - 0.1, wy0, hgt * 0.8)], "#C9D3D6", depth=(x0 + x1 + y0 + y1) / 2 + 0.01, group=g)
        # scanner camera head for the aggregation stations
        if _tel:
            cx = (x0 + x1) / 2
            s.box(cx - 0.3, 1.0, cx + 0.3, 1.9, hgt, hgt + 0.5, P["amber"], P["amber_d"], P["amber_d"],
                  depth=(x0 + x1 + y0 + y1) / 2 + 0.02, group=g)
        if sid == "PALLETIZER":  # robot arm next to the palletizer
            s.box(x1 + 0.5, 3.6, x1 + 1.3, 4.4, 0, 0.4, P["body_y"], P["body_y"], P["body_y"], group=g)
            s.box(x1 + 0.7, 3.8, x1 + 1.1, 4.2, 0.4, 2.6, P["amber"], P["amber_d"], P["amber_d"], group=g)
            s.box(x1 - 0.6, 3.8, x1 + 1.1, 4.2, 2.6, 3.0, P["amber"], P["amber_d"], P["amber_d"],
                  depth=x1 + 4.0 + 0.3, group=g)
        # floor label in front of the station
        fx, fy = iso(x1 + 0.6, y1 + 1.4)
        s.text(fx, fy, f"{num}  {label.split(' · ')[0].upper()}", 11, P["muted"], "bold", "middle", depth=1e5,
               spacing=1.5)
    # labels for rework and dock
    for sid, label, num, (x0, y0, x1, y1), _h, _t in STATIONS:
        if sid in ("REWORK", "DOCK"):
            fx, fy = iso((x0 + x1) / 2, y1 + 0.8)
            s.text(fx, fy, f"{num}  {label.upper()}", 11, P["muted"], "bold", "middle", depth=1e5, spacing=1.5)
    # status lights (the app colours them by class)
    anchors = []
    for sid, label, num, (x0, y0, x1, y1), hgt, tel in STATIONS:
        ax, ay = iso((x0 + x1) / 2, (y0 + y1) / 2, max(hgt, 1.0) + (0.8 if tel else 0.4))
        s.circle(ax, ay, 7, PALETTE["amber"], cls="status-light status-running", ident=f"light-{sid}",
                 stroke="#FFFFFF")
        anchors.append({"id": sid, "label": label, "number": num, "telemetry_station": tel,
                        "anchor": {"x": round(ax, 1), "y": round(ay, 1)},
                        "svg_group": f"st-{sid}", "status_light": f"light-{sid}"})
    return s, anchors


STATUS_CSS = """
  .status-light { stroke: #FFFFFF; stroke-width: 2; }
  .status-running { fill: #F2B233; }   /* OK, producing */
  .status-degraded { fill: #E8743B; }  /* DEGRADED: read rate below target */
  .status-bypass { fill: #D9573B; }    /* BYPASS: line runs on without aggregation reads */
  .status-idle { fill: #BDB3A6; }      /* IDLE: no production */
  g.station { cursor: pointer; }
  g.station:hover polygon { filter: brightness(1.05); }
  g.station.selected polygon { stroke: #F2B233; stroke-width: 1.5; }
"""


def _stream(s):
    """Items in drawing order. A station group is drawn as one block, at the depth of its first item; the SVG and
    the PNG preview use the same order."""
    groups, order, loose = {}, [], []
    for depth, kind, d in s.ordered():
        g = d.get("group")
        if g:
            if g not in groups:
                groups[g] = []
                order.append((depth, g))
            groups[g].append((kind, d))
        else:
            loose.append((depth, (kind, d)))
    stream = loose + [(dep, ("G", g)) for dep, g in order]
    stream.sort(key=lambda t: t[0])
    out = []
    for _dep, item in stream:
        if item[0] == "G":
            out.append(("open", item[1]))
            out += groups[item[1]]
            out.append(("close", item[1]))
        else:
            out.append(item)
    return out


def scene_svg():
    s, anchors = build_scene()
    lines = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {VIEW_W} {VIEW_H}" '
             f'font-family="Segoe UI, Inter, Arial, sans-serif" role="img" '
             f'aria-label="Isometric view of a packaging line with serialization and aggregation stations">',
             f"<style>{STATUS_CSS}</style>",
             f'<rect width="{VIEW_W}" height="{VIEW_H}" fill="{PALETTE["bg"]}"/>']
    ind = ""
    for kind, d in _stream(s):
        if kind == "open":
            lines.append(f'<g id="{d}" class="station" data-station="{d[3:]}">')
            ind = "  "
        elif kind == "close":
            lines.append("</g>")
            ind = ""
        else:
            lines.append(ind + _svg_item(kind, d))
    lines.append("</svg>")
    return "\n".join(lines) + "\n", anchors


def _svg_item(kind, d):
    if kind == "poly":
        pts = " ".join(f"{x:.1f},{y:.1f}" for x, y in d["pts"])
        stroke = f' stroke="{d["stroke"]}" stroke-width="1.2"' if d["stroke"] else ""
        return f'<polygon points="{pts}" fill="{d["fill"]}"{stroke}/>'
    if kind == "text":
        sp = f' letter-spacing="{d["spacing"]}"' if d["spacing"] else ""
        return (f'<text x="{d["x"]:.1f}" y="{d["y"]:.1f}" font-size="{d["size"]}" fill="{d["fill"]}" '
                f'font-weight="{d["weight"]}" text-anchor="{d["anchor"]}"{sp}>{escape(d["s"])}</text>')
    ident = f' id="{d["ident"]}"' if d.get("ident") else ""
    cls = f' class="{d["cls"]}"' if d.get("cls") else ""
    data = f' data-station="{d["ident"][6:]}"' if d.get("ident") else ""
    return f'<circle{ident}{cls}{data} cx="{d["x"]:.1f}" cy="{d["y"]:.1f}" r="{d["r"]}" fill="{d["fill"]}"/>'


def scene_png(path, statuses=None, factor=3):
    """Preview of the scene with Pillow (not shipped). statuses: {station id: css class suffix}."""
    from PIL import Image, ImageDraw, ImageFont
    s, anchors = build_scene()
    colours = {"running": "#F2B233", "degraded": "#E8743B", "bypass": "#D9573B", "idle": "#BDB3A6"}
    img = Image.new("RGB", (VIEW_W * factor, VIEW_H * factor), PALETTE["bg"])
    dr = ImageDraw.Draw(img)
    try:
        font_cache = {}

        def font(size, bold):
            key = (size, bold)
            if key not in font_cache:
                name = "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"
                font_cache[key] = ImageFont.truetype(name, size * factor)
            return font_cache[key]
    except Exception:  # noqa: BLE001
        def font(size, bold):
            return ImageFont.load_default()
    for kind, d in _stream(s):
        if kind in ("open", "close"):
            continue
        if kind == "poly":
            pts = [(x * factor, y * factor) for x, y in d["pts"]]
            fill = None if d["fill"] == "none" else d["fill"]
            dr.polygon(pts, fill=fill, outline=d["stroke"], width=factor if d["stroke"] else 0)
        elif kind == "text":
            f = font(d["size"], d["weight"] == "bold")
            w = dr.textlength(d["s"], font=f)
            x = d["x"] * factor - (w / 2 if d["anchor"] == "middle" else 0)
            dr.text((x, d["y"] * factor - d["size"] * factor), d["s"], fill=d["fill"], font=f)
        else:
            sid = (d.get("ident") or "")[6:]
            fill = colours.get((statuses or {}).get(sid, "running"), d["fill"])
            r = d["r"] * factor
            dr.ellipse([d["x"] * factor - r, d["y"] * factor - r, d["x"] * factor + r, d["y"] * factor + r],
                       fill=fill, outline="#FFFFFF", width=2 * factor)
    img = img.resize((VIEW_W, VIEW_H), Image.LANCZOS)
    img.save(path)
    return anchors


# ----------------------------------------------------------------------------- kit files and tutorial values

SCENARIO_KEYS = ("actual", "early_fix", "stop_early", "stop_late")
DEFAULT_CLOCK = "08:00"


def _camel_hours(hours):
    return [{"hourLocal": h["hour_local"], "planCases": h["plan_cases"], "casesAggregated": h["cases_aggregated"],
             "casesWithMismatch": h["cases_with_mismatch"], "minutesBypass": h["minutes_bypass"]} for h in hours]


def _camel_decision(d):
    return {"mode": d["mode"], "startLocal": d["start_local"], "fixedLocal": d["fixed_local"],
            "repairStopMinutes": d["repair_stop_minutes"]}


def _camel_outcome(o):
    return {"casesOut": o["cases_out"], "planCases": o["plan_cases"], "shortVsPlan": o["short_vs_plan"],
            "mismatchCases": o["mismatch_cases"], "casesLostToStop": o["cases_lost_to_stop"],
            "bypassMinutes": o["bypass_minutes"], "stopMinutes": o["stop_minutes"],
            "rejectionRisk": o["rejection_risk"]}


def sample_fixture(tables, line_id, day):
    """s1-day.sample.json: the rows of queries P1/P2 for the S1 line-day and the expected what-if outcomes."""
    hours, runs, _ = s1_day_inputs(tables, line_id, day)
    return {
        "about": "Rows of plant-queries.dax P1 (LineHour) with minutes_bypass from P2 (StationHour, "
                 "CASE_AGGREGATION) for the S1 line-day, and the outcomes whatIf.ts must return. Generated from the "
                 "sample data; use it in a unit test (node tt/plant/whatIf.check.mjs).",
        "lineId": line_id, "day": day,
        "bypassPeriod": {"fromLocal": runs[0]["from_local"], "toLocal": runs[0]["to_local"]},
        "hours": _camel_hours(hours),
        "scenarios": [{"key": s["key"], "label": s["label"], "decision": _camel_decision(s["decision"]),
                       "expected": _camel_outcome(s["outcome"])} for s in scenarios(tables, line_id, day)],
    }


def s1_line_day(tables):
    """(line_id, line_label, day) of the line-day with the most mismatched cases (scenario S1)."""
    per = defaultdict(int)
    for r in tables["LineHour"]["rows"]:
        per[(r["line_id"], r["hour_date"])] += r["cases_with_mismatch"]
    (line_id, day), _ = max(per.items(), key=lambda kv: kv[1])
    label = next(l["line_label"] for l in tables["ProductionLine"]["rows"] if l["line_id"] == line_id)
    return line_id, label, day


def write_kit_files(tables, out_dir):
    """Generated plant files next to the static ones: plant-scene.svg, stations.json, s1-day.sample.json."""
    import json
    line_id, label, day = s1_line_day(tables)
    svg, anchors = scene_svg()
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "plant-scene.svg"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write(svg)
    stations = {"viewBox": {"width": VIEW_W, "height": VIEW_H}, "stations": anchors,
                "statusClasses": {"OK": "status-running", "DEGRADED": "status-degraded", "BYPASS": "status-bypass",
                                  "IDLE": "status-idle"},
                "rule": "BYPASS wins over DEGRADED; stations without telemetry are running when the line produced "
                        "cases in that hour, otherwise idle."}
    for name, obj in (("stations.json", stations), ("s1-day.sample.json", sample_fixture(tables, line_id, day))):
        with open(os.path.join(out_dir, name), "w", encoding="utf-8", newline="\n") as fh:
            fh.write(json.dumps(obj, indent=1, ensure_ascii=False) + "\n")
    return ["plant-scene.svg", "stations.json", "s1-day.sample.json"]


def plant_context(tables, line_label, line_id, day):
    hours, runs, events = s1_day_inputs(tables, line_id, day)

    def part(pred):
        rows = [h for h in hours if pred(h)]
        return (sum(h["plan_cases"] for h in rows), sum(h["cases_aggregated"] for h in rows),
                sum(h["cases_with_mismatch"] for h in rows))
    a = part(lambda h: h["shift"].startswith("A"))
    b = part(lambda h: h["shift"].startswith("B"))
    d = part(lambda h: True)
    ev = {e["maintenance_type"]: _hhmm(e["ts_local"]) for e in events}
    bundle = [r["read_rate_pct"] for r in tables["StationHour"]["rows"]
              if r["line_id"] == line_id and r["station"] == BUNDLE_STATION and r["hour_date"] == day
              and r["read_rate_pct"] is not None]
    clock_h = int(DEFAULT_CLOCK[:2])
    so_far = sum(h["cases_aggregated"] for h in hours if h["local_hour"] < clock_h)
    mism_so_far = sum(h["cases_with_mismatch"] for h in hours if h["local_hour"] < clock_h)
    ctx = {
        "ux_plant_line_id": line_id, "ux_plant_line": line_label, "ux_plant_day": day,
        "ux_plant_day_long": datetime.fromisoformat(day).strftime("%A %d %B %Y").replace(" 0", " "),
        "ux_plant_plan": d[0], "ux_plant_out": d[1], "ux_plant_mismatch": d[2],
        "ux_plant_a_plan": a[0], "ux_plant_a_out": a[1], "ux_plant_a_mismatch": a[2],
        "ux_plant_b_plan": b[0], "ux_plant_b_out": b[1], "ux_plant_b_mismatch": b[2],
        "ux_plant_fault": ev.get("SCANNER_FAULT", ""), "ux_plant_bypass_log": ev.get("OPERATING_MODE_CHANGE", ""),
        "ux_plant_repair": ev.get("REPAIR", ""),
        "ux_plant_bypass_from": _hhmm(runs[0]["from_local"]), "ux_plant_bypass_to": _hhmm(runs[0]["to_local"]),
        "ux_plant_bypass_rr": f"{runs[0]['read_rate_pct']:.1f}",
        "ux_plant_bundle_rr": f"{sum(bundle) / len(bundle):.1f}",
        "ux_plant_clock": DEFAULT_CLOCK, "ux_plant_clock_out": so_far, "ux_plant_clock_mismatch": mism_so_far,
    }
    for s in scenarios(tables, line_id, day):
        o = s["outcome"]
        for k in ("cases_out", "mismatch_cases", "cases_lost_to_stop", "short_vs_plan", "stop_minutes",
                  "bypass_minutes"):
            ctx[f"ux_plant_{s['key']}_{k}"] = o[k]
    return ctx


if __name__ == "__main__":  # python3 ux_plant.py: refresh the preview image shipped with the kit (needs Pillow)
    here = os.path.dirname(os.path.abspath(__file__))
    target = os.path.join(here, "experience_files", "fabric-app", "tt", "plant", "plant-scene-preview.png")
    scene_png(target, {"CASE_PACKER": "bypass"})
    print("wrote", target)
