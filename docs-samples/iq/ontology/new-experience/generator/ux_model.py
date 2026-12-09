"""The TrackTraceUX semantic model and the report artifacts of tutorial part 8 (user experiences).

Everything here is computed from the generated CSV files, so the model, the reports and the scorecard
check-ins always match the data, also after regenerating with another --as-of:

    ux_tables(root)          the model tables (rows computed from lakehouse/*.csv)
    model_bim(root)          the TMSL definition (model.bim) of TrackTraceUX, rows embedded in Power Query
    operations_report()      report.json (PBIR-Legacy) of the report "TT Operations"
    partner_report()         report.json of the report "TT Partner Portal" (embedded for logistics partners)
    rejections_rdl(...)      the paginated report "TTMonthlyRejections" (RDL 2016)
    line_monitor_dashboard() the Real-Time Dashboard "TT Line Monitor" (KQL dashboard JSON)
    scorecard_spec(root)     goals and weekly check-ins of the scorecard "TT Health Scorecard"

Only the standard library is used.
"""
from __future__ import annotations

import base64
import csv
import json
import os
import uuid
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone

try:
    from zoneinfo import ZoneInfo
except ImportError:  # Python < 3.9
    ZoneInfo = None

UTC = timezone.utc
NS = uuid.uuid5(uuid.NAMESPACE_URL, "https://github.com/tedescomicchidev/fabric-samples/track-and-trace-ux")

MODEL_NAME = "TrackTraceUX"
OPS_REPORT = "TT Operations"
PARTNER_REPORT = "TT Partner Portal"
PAGINATED_REPORT = "TTMonthlyRejections"
SCORECARD = "TT Health Scorecard"
DASHBOARD = "TT Line Monitor"
LIVE_EVENTS = "LineEventLive"
LIVE_SCANNER = "LineScannerLive"
PARTNER_ROLE = "Partner"

# Shifts in factory local time. A is the early shift; C starts at 22:00 and belongs to the day it starts.
SHIFTS = [("A", 6, 14), ("B", 14, 22), ("C", 22, 30)]
TARGETS = {  # scorecard targets; the error-rate target matches the TrackTraceKPIs description (below 0.5%)
    "error": 0.005,
    "acceptance": 0.98,
    "sla": 0.99,
}


def gid(*parts):
    """A stable GUID for an object of the generated artifacts."""
    return str(uuid.uuid5(NS, "/".join(str(p) for p in parts)))


def hid(*parts):
    """A stable 20-character hex name (report pages and visuals)."""
    return gid(*parts).replace("-", "")[:20]


# ----------------------------------------------------------------------------- data

def _read(root, name):
    with open(os.path.join(root, "lakehouse", name), encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


def _ts(text):
    return datetime.fromisoformat(text.replace("Z", "+00:00")).astimezone(UTC) if text else None


def _iso(dt):
    """Naive ISO-8601 (UTC) for Power Query 'type datetime'."""
    return dt.strftime("%Y-%m-%dT%H:%M:%S") if dt else None


def _local(dt, tzname):
    if ZoneInfo is not None:
        try:
            return dt.astimezone(ZoneInfo(tzname))
        except Exception:  # no tz database: fall back to CET, right for the default data window
            pass
    return dt + timedelta(hours=1)


def _shift(local_dt):
    """(shift date, shift) of a factory-local time. 00:00-05:59 belongs to C of the previous day."""
    h = local_dt.hour
    if h < 6:
        return local_dt.date() - timedelta(days=1), "C"
    for name, start, end in SHIFTS:
        if start <= h < end:
            return local_dt.date(), name
    return local_dt.date(), "C"


SHIFT_LABEL = {"A": "A (06-14)", "B": "B (14-22)", "C": "C (22-06)"}


def _col(name, typ, desc, hidden=False, summarize="none", fmt=None):
    c = {"name": name, "type": typ, "description": desc}
    if hidden:
        c["hidden"] = True
    if summarize != "none":
        c["summarize"] = summarize
    if fmt:
        c["format"] = fmt
    return c


def ux_tables(root):
    """The tables of TrackTraceUX as {name: {description, columns, rows}} (rows are dicts)."""
    factories = _read(root, "factory.csv")
    lines = _read(root, "production_line.csv")
    markets = _read(root, "market.csv")
    authorities = {a["market_id"]: a for a in _read(root, "tax_authority.csv")}
    authority_market = {a["authority_id"]: a["market_id"] for a in authorities.values()}
    partners = _read(root, "partner.csv")
    warehouses = {w["warehouse_id"]: w for w in _read(root, "warehouse.csv")}
    orders = {o["order_id"]: o for o in _read(root, "production_order.csv")}
    cases = _read(root, "shipping_case.csv")
    shipments = _read(root, "shipment.csv")
    submissions = _read(root, "authority_submission.csv")
    tz = {f["factory_id"]: f["timezone"] for f in factories}
    line_factory = {l["line_id"]: l["factory_id"] for l in lines}

    t = {}
    t["Factory"] = {
        "description": "Factories that produce, serialize and aggregate the packs.",
        "columns": [_col("factory_id", "string", "Factory identifier, for example PL-02."),
                    _col("factory_name", "string", "Factory name."),
                    _col("country_code", "string", "Country of the factory (ISO code).")],
        "rows": [{"factory_id": f["factory_id"], "factory_name": f["name"], "country_code": f["country_code"]}
                 for f in factories],
    }
    t["ProductionLine"] = {
        "description": "Packaging lines. Each line belongs to one factory.",
        "columns": [_col("line_id", "string", "Line identifier, for example PL-02-L3 (factory PL-02, Line 3)."),
                    _col("factory_id", "string", "Factory of the line.", hidden=True),
                    _col("line_name", "string", "Line name within its factory, for example Line 3."),
                    _col("line_label", "string", "Factory and line, for example PL-02 Line 3.")],
        "rows": [{"line_id": l["line_id"], "factory_id": l["factory_id"], "line_name": l["line_name"],
                  "line_label": f"{l['factory_id']} {l['line_name']}"} for l in lines],
    }
    t["Market"] = {
        "description": "Destination markets, each with one tax authority that receives the trace submissions.",
        "columns": [_col("market_id", "string", "Market identifier, for example MKT-GAMMA."),
                    _col("market_name", "string", "Market name, for example Market Gamma."),
                    _col("authority_name", "string", "Tax authority of the market."),
                    _col("submission_sla_hours", "int64", "Hours the authority allows between a physical event "
                         "(dispatch or arrival) and its submission.")],
        "rows": [{"market_id": m["market_id"], "market_name": m["name"],
                  "authority_name": authorities[m["market_id"]]["name"],
                  "submission_sla_hours": int(authorities[m["market_id"]]["submission_sla_hours"])} for m in markets],
    }
    t["Partner"] = {
        "description": "Logistics partners: carriers, third-party logistics and customs brokers.",
        "columns": [_col("partner_id", "string", "Partner identifier, for example PRT-02. The partner portal "
                         "signs a partner in with this identifier."),
                    _col("partner_name", "string", "Partner name."),
                    _col("partner_type", "string", "CARRIER, THIRD_PARTY_LOGISTICS or CUSTOMS_BROKER.")],
        "rows": [{"partner_id": p["partner_id"], "partner_name": p["name"], "partner_type": p["partner_type"]}
                 for p in partners],
    }

    # LineShift: shipping cases aggregated per line, shift and market of destination.
    agg = defaultdict(lambda: [0, 0])
    for c in cases:
        dt = _local(_ts(c["created_ts"]), tz[line_factory[c["line_id"]]])
        day, shift = _shift(dt)
        key = (c["line_id"], orders[c["order_id"]]["target_market_id"], day, shift)
        agg[key][0] += 1
        if c["aggregation_status"] in ("MISMATCH", "REWORKED"):
            agg[key][1] += 1
    t["LineShift"] = {
        "description": "Shipping cases aggregated per production line, shift and destination market. "
                       "A case with mismatch is a case whose aggregation was incomplete or had to be reworked.",
        "columns": [_col("line_id", "string", "Production line.", hidden=True),
                    _col("market_id", "string", "Destination market of the production order.", hidden=True),
                    _col("shift_date", "date", "Day the shift started (factory local time).", hidden=True),
                    _col("shift", "string", "Shift in factory local time: A (06-14), B (14-22) or C (22-06)."),
                    _col("cases_aggregated", "int64", "Shipping cases aggregated in the shift.", summarize="sum"),
                    _col("cases_with_mismatch", "int64", "Shipping cases with an aggregation mismatch or rework.",
                         summarize="sum")],
        "rows": [{"line_id": k[0], "market_id": k[1], "shift_date": k[2].isoformat(), "shift": SHIFT_LABEL[k[3]],
                  "cases_aggregated": v[0], "cases_with_mismatch": v[1]} for k, v in sorted(agg.items())],
    }

    ship_rows = []
    for s in shipments:
        wh = warehouses[s["to_location"]]
        planned_arr = _ts(s["planned_arrival"])
        arrival = _ts(s["actual_arrival"]) or (_ts(s["estimated_arrival"]) if s["status"] in ("IN_TRANSIT", "DELAYED")
                                               else None)
        delay = max(0.0, (arrival - planned_arr).total_seconds() / 3600) if arrival else None
        dep = _ts(s["planned_departure"])
        ship_rows.append({
            "shipment_id": s["shipment_id"], "partner_id": s["partner_id"], "market_id": wh["market_id"],
            "destination": wh["name"], "origin": s["from_location"], "departure_date": dep.date().isoformat(),
            "planned_departure": _iso(dep), "actual_departure": _iso(_ts(s["actual_departure"])),
            "planned_arrival": _iso(planned_arr), "arrival": _iso(arrival),
            "arrival_is_estimate": not s["actual_arrival"] and bool(arrival),
            "status": s["status"], "pallet_count": int(s["pallet_count"]), "case_count": int(s["case_count"]),
            "arrival_delay_hours": round(delay, 1) if delay is not None else None,
            "is_delayed": s["status"] == "DELAYED" or (delay or 0) > 2,
        })
    t["Shipment"] = {
        "description": "Truck shipments from factories to market warehouses, with the logistics partner that "
                       "carries them and the arrival delay.",
        "columns": [_col("shipment_id", "string", "Shipment identifier, for example SHP-20261123-PL01-BETD1."),
                    _col("partner_id", "string", "Logistics partner carrying the shipment.", hidden=True),
                    _col("market_id", "string", "Market of the destination warehouse.", hidden=True),
                    _col("destination", "string", "Destination warehouse."),
                    _col("origin", "string", "Factory the shipment left from."),
                    _col("departure_date", "date", "Planned departure day (UTC).", hidden=True),
                    _col("planned_departure", "dateTime", "Planned departure (UTC).", fmt="yyyy-mm-dd hh:nn"),
                    _col("actual_departure", "dateTime", "Actual departure (UTC). Empty when not departed yet.",
                         fmt="yyyy-mm-dd hh:nn"),
                    _col("planned_arrival", "dateTime", "Planned arrival (UTC).", fmt="yyyy-mm-dd hh:nn"),
                    _col("arrival", "dateTime", "Actual arrival, or the estimated arrival while in transit or delayed (UTC). Empty for planned shipments.",
                         fmt="yyyy-mm-dd hh:nn"),
                    _col("arrival_is_estimate", "boolean", "True when arrival is an estimate (not arrived yet)."),
                    _col("status", "string", "PLANNED, IN_TRANSIT, DELAYED or DELIVERED."),
                    _col("pallet_count", "int64", "Pallets on the shipment.", summarize="sum"),
                    _col("case_count", "int64", "Shipping cases on the shipment.", summarize="sum"),
                    _col("arrival_delay_hours", "double", "Hours between planned arrival and (estimated) arrival; "
                         "0 when on time or early.", summarize="average", fmt="0.0"),
                    _col("is_delayed", "boolean", "True when the shipment is DELAYED or arrives more than 2 hours "
                         "late.")],
        "rows": ship_rows,
    }

    resubmitted = {s["resubmission_of"] for s in submissions if s["resubmission_of"]}
    sub_rows = []
    for s in submissions:
        submitted, due = _ts(s["submitted_ts"]), _ts(s["sla_due_ts"])
        event = _ts(s["event_ts"])
        sub_rows.append({
            "submission_id": s["submission_id"], "shipment_id": s["shipment_id"],
            "market_id": authority_market[s["authority_id"]], "submission_type": s["submission_type"],
            "event_date": event.date().isoformat(), "month": event.strftime("%Y-%m"),
            "submitted_ts": _iso(submitted), "sla_due_ts": _iso(due), "response_ts": _iso(_ts(s["response_ts"])),
            "status": s["status"], "rejection_code": s["rejection_code"] or None,
            "rejection_reason": s["rejection_reason"] or None,
            "within_sla": bool(submitted and due and submitted <= due),
            "resubmitted": s["submission_id"] in resubmitted,
            "is_open_rejection": s["status"] == "REJECTED" and s["submission_id"] not in resubmitted,
        })
    t["Submission"] = {
        "description": "Trace submissions (dispatch and arrival messages) to the tax authorities, with the "
                       "authority's response.",
        "columns": [_col("submission_id", "string", "Submission identifier, for example SUB-000163."),
                    _col("shipment_id", "string", "Shipment the submission reports."),
                    _col("market_id", "string", "Market of the receiving authority.", hidden=True),
                    _col("submission_type", "string", "DISPATCH or ARRIVAL."),
                    _col("event_date", "date", "Day of the physical event (UTC).", hidden=True),
                    _col("month", "string", "Month of the physical event, yyyy-mm."),
                    _col("submitted_ts", "dateTime", "When the submission was sent (UTC).", fmt="yyyy-mm-dd hh:nn"),
                    _col("sla_due_ts", "dateTime", "Latest submission time allowed by the authority (UTC).",
                         fmt="yyyy-mm-dd hh:nn"),
                    _col("response_ts", "dateTime", "When the authority answered (UTC).", fmt="yyyy-mm-dd hh:nn"),
                    _col("status", "string", "ACCEPTED, REJECTED or PENDING."),
                    _col("rejection_code", "string", "Why the authority rejected it, for example "
                         "MISSING_AGGREGATION_DATA."),
                    _col("rejection_reason", "string", "Rejection text from the authority."),
                    _col("within_sla", "boolean", "True when submitted before the SLA deadline."),
                    _col("resubmitted", "boolean", "True when a corrected submission replaced this one."),
                    _col("is_open_rejection", "boolean", "True for a rejection without a corrected resubmission.")],
        "rows": sub_rows,
    }

    days = sorted({r["shift_date"] for r in t["LineShift"]["rows"]} | {r["event_date"] for r in sub_rows}
                  | {r["departure_date"] for r in ship_rows})
    first, last = date.fromisoformat(days[0]), date.fromisoformat(days[-1])
    date_rows = []
    d = first
    while d <= last:
        date_rows.append({"date": d.isoformat(), "month": d.strftime("%Y-%m"),
                          "week_start": (d - timedelta(days=d.weekday())).isoformat(),
                          "day_label": f"{d.day} {d:%b}", "day_sort": int(d.strftime("%Y%m%d"))})
        d += timedelta(days=1)
    t["Date"] = {
        "description": "Calendar (one row per day). Weeks start on Monday.",
        "columns": [_col("date", "date", "Day."), _col("month", "string", "Month, yyyy-mm."),
                    _col("week_start", "date", "Monday of the week."),
                    _col("day_label", "string", "Short label, for example 24 Nov."),
                    _col("day_sort", "int64", "Sort key of day_label.", hidden=True)],
        "rows": date_rows,
    }
    import ux_plant  # the plant screen of the Fabric app (8.4): LineHour, StationHour, StationStatus, MaintenanceEvent
    t.update(ux_plant.plant_tables(root, _local, _shift, SHIFT_LABEL, _col))
    return t


RELATIONSHIPS = [  # (from table, from column) many-to-one (to table, to column)
    ("LineShift", "line_id", "ProductionLine", "line_id"),
    ("ProductionLine", "factory_id", "Factory", "factory_id"),
    ("LineShift", "market_id", "Market", "market_id"),
    ("LineShift", "shift_date", "Date", "date"),
    ("Shipment", "partner_id", "Partner", "partner_id"),
    ("Shipment", "market_id", "Market", "market_id"),
    ("Shipment", "departure_date", "Date", "date"),
    ("Submission", "market_id", "Market", "market_id"),
    ("Submission", "event_date", "Date", "date"),
]

MEASURES = {
    "LineShift": [
        ("Cases Aggregated", "SUM('LineShift'[cases_aggregated])", "#,0",
         "Shipping cases aggregated."),
        ("Cases With Mismatch", "SUM('LineShift'[cases_with_mismatch])", "#,0",
         "Shipping cases with an aggregation mismatch or rework."),
        ("Aggregation Error Rate %", "DIVIDE([Cases With Mismatch], [Cases Aggregated])", "0.00%",
         "Share of shipping cases with an aggregation mismatch or rework. Target: below 0.5%. Lower is better."),
    ],
    "Submission": [
        ("Submissions", "COUNTROWS('Submission')", "#,0", "Trace submissions sent to tax authorities."),
        ("Rejected Submissions",
         "CALCULATE(COUNTROWS('Submission'), KEEPFILTERS('Submission'[status] = \"REJECTED\"))", "#,0",
         "Submissions the authority rejected."),
        ("Open Rejections",
         "CALCULATE(COUNTROWS('Submission'), KEEPFILTERS('Submission'[is_open_rejection] = TRUE()))", "#,0",
         "Rejected submissions without a corrected resubmission."),
        ("Acceptance Rate %",
         "DIVIDE(CALCULATE(COUNTROWS('Submission'), KEEPFILTERS('Submission'[status] = \"ACCEPTED\")), "
         "CALCULATE(COUNTROWS('Submission'), KEEPFILTERS('Submission'[status] IN {\"ACCEPTED\", \"REJECTED\"})))",
         "0.0%", "Accepted submissions divided by answered (accepted or rejected) submissions. Target: 98%."),
        ("Submitted Within SLA %",
         "DIVIDE(CALCULATE(COUNTROWS('Submission'), KEEPFILTERS('Submission'[within_sla] = TRUE())), "
         "COUNTROWS('Submission'))", "0.0%",
         "Share of submissions sent before the authority's SLA deadline. Target: 99%."),
    ],
    "Shipment": [
        ("Shipments", "COUNTROWS('Shipment')", "#,0", "Shipments."),
        ("Delayed Shipments",
         "CALCULATE(COUNTROWS('Shipment'), KEEPFILTERS('Shipment'[is_delayed] = TRUE()))", "#,0",
         "Shipments with status DELAYED or more than 2 hours late."),
        ("On-Time Arrival %",
         "DIVIDE(CALCULATE(COUNTROWS('Shipment'), KEEPFILTERS('Shipment'[is_delayed] = FALSE()), "
         "KEEPFILTERS(NOT ISBLANK('Shipment'[arrival]))), "
         "CALCULATE(COUNTROWS('Shipment'), KEEPFILTERS(NOT ISBLANK('Shipment'[arrival]))))", "0.0%",
         "Share of shipments with an (estimated) arrival that are not delayed."),
        ("Avg Arrival Delay (h)", "AVERAGE('Shipment'[arrival_delay_hours])", "0.0",
         "Average hours between planned and (estimated) arrival."),
        ("Cases Shipped", "SUM('Shipment'[case_count])", "#,0", "Shipping cases on the shipments."),
    ],
}

ROLE_FILTERS = {  # the Partner role of the partner portal (embed for your customers, app owns data)
    "Partner": "[partner_id] = USERNAME()",
    "LineShift": "FALSE()",
    "Submission": "FALSE()",
}

import ux_plant as _ux_plant  # noqa: E402

RELATIONSHIPS += _ux_plant.RELATIONSHIPS
MEASURES.update(_ux_plant.MEASURES)
ROLE_FILTERS.update(_ux_plant.ROLE_FILTERS)

M_TYPES = {"string": "type text", "int64": "Int64.Type", "double": "type number", "boolean": "type logical",
           "date": "type date", "dateTime": "type datetime"}
TMSL_TYPES = {"string": "string", "int64": "int64", "double": "double", "boolean": "boolean", "date": "dateTime",
              "dateTime": "dateTime"}


def _m_expression(table):
    # Rows as JSON arrays in column order (no repeated keys), base64 so the M string needs no escaping.
    rows = [[r.get(c["name"]) for c in table["columns"]] for r in table["rows"]]
    payload = base64.b64encode(json.dumps(rows, separators=(",", ":")).encode("utf-8")).decode("ascii")
    names = [c["name"] for c in table["columns"]]
    types = ", ".join(f'{{"{c["name"]}", {M_TYPES[c["type"]]}}}' for c in table["columns"])
    return [
        "let",
        f'    Source = Json.Document(Binary.FromText("{payload}", BinaryEncoding.Base64)),',
        f"    AsTable = Table.FromRows(Source, {{{', '.join(json.dumps(n) for n in names)}}}),",
        f"    Typed = Table.TransformColumnTypes(AsTable, {{{types}}})",
        "in",
        "    Typed",
    ]


def model_bim(root):
    tables = ux_tables(root)
    out = []
    for name, t in tables.items():
        cols = []
        for c in t["columns"]:
            col = {"name": c["name"], "dataType": TMSL_TYPES[c["type"]], "sourceColumn": c["name"],
                   "summarizeBy": c.get("summarize", "none"), "description": c["description"]}
            if c.get("hidden"):
                col["isHidden"] = True
            if c["type"] == "date":
                col["formatString"] = "yyyy-mm-dd"
            elif c.get("format"):
                col["formatString"] = c["format"]
            elif c["type"] == "int64":
                col["formatString"] = "#,0"
            if name == "Date" and c["name"] == "date":
                col["isKey"] = True
            if name == "Date" and c["name"] == "day_label":
                col["sortByColumn"] = "day_sort"
            cols.append(col)
        table = {"name": name, "description": t["description"], "columns": cols,
                 "partitions": [{"name": name, "mode": "import",
                                 "source": {"type": "m", "expression": _m_expression(t)}}]}
        if name == "Date":
            table["dataCategory"] = "Time"
        if name in MEASURES:
            table["measures"] = [{"name": n, "expression": e, "formatString": f, "description": d}
                                 for n, e, f, d in MEASURES[name]]
        out.append(table)
    rels = [{"name": gid("rel", *r), "fromTable": r[0], "fromColumn": r[1], "toTable": r[2], "toColumn": r[3]}
            for r in RELATIONSHIPS]
    return {
        "compatibilityLevel": 1604,
        "model": {
            "culture": "en-US",
            "sourceQueryCulture": "en-US",
            "defaultPowerBIDataSourceVersion": "powerBI_V3",
            "dataAccessOptions": {"legacyRedirects": True, "returnErrorValuesAsNull": True},
            "description": "Synthetic Track & Trace model for the user experiences of tutorial part 8: aggregation "
                           "errors per line and shift, authority submissions and partner shipments (demo data).",
            "tables": out,
            "relationships": rels,
            "roles": [{"name": PARTNER_ROLE, "modelPermission": "read",
                       "description": "Logistics partners in the partner portal: each partner sees only its own "
                                      "shipments. The portal passes the partner ID as the effective identity.",
                       "tablePermissions": [{"name": t, "filterExpression": f} for t, f in ROLE_FILTERS.items()]}],
            "annotations": [{"name": "PBI_QueryOrder", "value": json.dumps(list(tables))}],
        },
    }


# ----------------------------------------------------------------------------- Power BI reports (PBIR-Legacy)

def _field(table, prop, measure=False):
    kind = "Measure" if measure else "Column"
    return {"kind": kind, "table": table, "prop": prop, "ref": f"{table}.{prop}"}


def C(table, prop):
    return _field(table, prop)


def M(table, prop):
    return _field(table, prop, True)


def _lit(v):
    return {"expr": {"Literal": {"Value": v}}}


def _visual(report, page, idx, vtype, x, y, w, h, roles=None, title=None, text=None, objects=None):
    vid = hid(report, page, idx)
    z = idx * 1000
    single = {"visualType": vtype, "drillFilterOtherVisuals": True}
    if roles:
        aliases, frm, select, projections = {}, [], [], {}
        for role, fields in roles.items():
            for f in fields:
                if f["table"] not in aliases:
                    aliases[f["table"]] = f"t{len(aliases)}"
                    frm.append({"Name": aliases[f["table"]], "Entity": f["table"], "Type": 0})
                if f["ref"] not in [s["Name"] for s in select]:
                    select.append({f["kind"]: {"Expression": {"SourceRef": {"Source": aliases[f["table"]]}},
                                               "Property": f["prop"]}, "Name": f["ref"]})
                projections.setdefault(role, []).append({"queryRef": f["ref"]})
        single["projections"] = projections
        single["prototypeQuery"] = {"Version": 2, "From": frm, "Select": select}
    if text is not None:
        single["objects"] = {"general": [{"properties": {"paragraphs": [
            {"textRuns": [{"value": text, "textStyle": {"fontSize": "18pt", "fontWeight": "bold"}}]}]}}]}
    if objects:
        single.setdefault("objects", {}).update(objects)
    if title:
        single["vcObjects"] = {"title": [{"properties": {"show": _lit("true"), "text": _lit("'" + title.replace("'", "''") + "'")}}]}
    config = {"name": vid, "layouts": [{"id": 0, "position": {"x": x, "y": y, "z": z, "width": w, "height": h}}],
              "singleVisual": single}
    return {"x": x, "y": y, "z": z, "width": w, "height": h, "config": json.dumps(config, separators=(",", ":")),
            "filters": "[]"}


def _section(report, ordinal, display, visuals):
    return {"name": hid(report, "page", ordinal), "displayName": display, "displayOption": 1, "ordinal": ordinal,
            "width": 1280, "height": 720, "config": "{}", "filters": "[]",
            "visualContainers": [_visual(report, ordinal, i, *v[0], **v[1]) for i, v in enumerate(visuals)]}


def V(vtype, x, y, w, h, **kw):
    return ((vtype, x, y, w, h), kw)


def _report(name, sections):
    return {"config": json.dumps({"version": "5.43", "themeCollection": {}, "activeSectionIndex": 0,
                                  "linguisticSchemaSyncVersion": 0}, separators=(",", ":")),
            "layoutOptimization": 0, "resourcePackages": [], "filters": "[]",
            "sections": [_section(name, i, d, v) for i, (d, v) in enumerate(sections)]}


def operations_report():
    """Interactive report of tutorial part 8.1: explore aggregation errors, submissions and shipments."""
    err, mism, cases = M("LineShift", "Aggregation Error Rate %"), M("LineShift", "Cases With Mismatch"), \
        M("LineShift", "Cases Aggregated")
    page1 = [
        V("textbox", 20, 10, 900, 50, text="Aggregation errors by factory, line and shift"),
        V("slicer", 20, 70, 300, 120, roles={"Values": [C("Factory", "factory_name")]}, title="Factory"),
        V("slicer", 20, 200, 300, 150, roles={"Values": [C("Date", "date")]}, title="Day"),
        V("card", 340, 70, 290, 120, roles={"Values": [err]}, title="Aggregation error rate"),
        V("card", 650, 70, 290, 120, roles={"Values": [mism]}, title="Cases with mismatch"),
        V("card", 960, 70, 300, 120, roles={"Values": [cases]}, title="Cases aggregated"),
        V("clusteredBarChart", 340, 210, 450, 490, roles={"Category": [C("ProductionLine", "line_label")], "Y": [err]},
          title="Error rate by line (drill into PL-02 Line 3)"),
        V("pivotTable", 810, 210, 450, 240, roles={"Rows": [C("ProductionLine", "line_label")],
                                                  "Columns": [C("LineShift", "shift")], "Values": [err]},
          title="Error rate by line and shift"),
        V("lineChart", 810, 460, 450, 240, roles={"Category": [C("Date", "date")], "Y": [err]},
          title="Error rate by day"),
        V("slicer", 20, 360, 300, 340, roles={"Values": [C("ProductionLine", "line_label")]}, title="Line"),
    ]
    page2 = [
        V("textbox", 20, 10, 900, 50, text="Authority submissions by market"),
        V("slicer", 20, 70, 300, 200, roles={"Values": [C("Market", "market_name")]}, title="Market"),
        V("card", 340, 70, 290, 120, roles={"Values": [M("Submission", "Acceptance Rate %")]}, title="Acceptance rate"),
        V("card", 650, 70, 290, 120, roles={"Values": [M("Submission", "Rejected Submissions")]},
          title="Rejected submissions"),
        V("card", 960, 70, 300, 120, roles={"Values": [M("Submission", "Submitted Within SLA %")]},
          title="Submitted within SLA"),
        V("clusteredColumnChart", 20, 290, 600, 410, roles={"Category": [C("Date", "week_start")],
                                                           "Y": [M("Submission", "Acceptance Rate %")]},
          title="Acceptance rate by week"),
        V("tableEx", 640, 210, 620, 490, roles={"Values": [
            C("Submission", "submission_id"), C("Market", "market_name"), C("Submission", "shipment_id"),
            C("Submission", "submitted_ts"), C("Submission", "rejection_code"), C("Submission", "resubmitted"),
            M("Submission", "Rejected Submissions")]}, title="Rejected submissions and their reason"),
    ]
    page3 = [
        V("textbox", 20, 10, 900, 50, text="Shipments and partners"),
        V("slicer", 20, 70, 300, 200, roles={"Values": [C("Partner", "partner_name")]}, title="Partner"),
        V("card", 340, 70, 290, 120, roles={"Values": [M("Shipment", "On-Time Arrival %")]}, title="On-time arrival"),
        V("card", 650, 70, 290, 120, roles={"Values": [M("Shipment", "Delayed Shipments")]}, title="Delayed shipments"),
        V("card", 960, 70, 300, 120, roles={"Values": [M("Shipment", "Avg Arrival Delay (h)")]},
          title="Average arrival delay (h)"),
        V("clusteredBarChart", 20, 290, 500, 410, roles={"Category": [C("Partner", "partner_name")],
                                                        "Y": [M("Shipment", "On-Time Arrival %")]},
          title="On-time arrival by partner"),
        V("tableEx", 540, 210, 720, 490, roles={"Values": [
            C("Shipment", "shipment_id"), C("Partner", "partner_name"), C("Market", "market_name"),
            C("Shipment", "status"), C("Shipment", "planned_arrival"), C("Shipment", "arrival"),
            M("Shipment", "Avg Arrival Delay (h)")]}, title="Shipments"),
    ]
    return _report(OPS_REPORT, [("Aggregation errors", page1), ("Authority submissions", page2),
                                ("Shipments", page3)])


def partner_report():
    """Report of tutorial part 8.7, embedded in the partner portal. The Partner role filters it per partner."""
    page = [
        V("textbox", 20, 10, 900, 50, text="My shipments"),
        V("card", 20, 70, 300, 120, roles={"Values": [M("Shipment", "Shipments")]}, title="Shipments"),
        V("card", 340, 70, 300, 120, roles={"Values": [M("Shipment", "On-Time Arrival %")]}, title="On-time arrival"),
        V("card", 660, 70, 300, 120, roles={"Values": [M("Shipment", "Delayed Shipments")]}, title="Delayed shipments"),
        V("card", 980, 70, 280, 120, roles={"Values": [M("Shipment", "Avg Arrival Delay (h)")]},
          title="Average arrival delay (h)"),
        V("clusteredColumnChart", 20, 210, 420, 490, roles={"Category": [C("Market", "market_name")],
                                                           "Y": [M("Shipment", "Avg Arrival Delay (h)")]},
          title="Average arrival delay by market (h)"),
        V("tableEx", 460, 210, 800, 490, roles={"Values": [
            C("Shipment", "shipment_id"), C("Shipment", "destination"), C("Shipment", "status"),
            C("Shipment", "planned_departure"), C("Shipment", "planned_arrival"), C("Shipment", "arrival"),
            C("Shipment", "arrival_is_estimate"), M("Shipment", "Avg Arrival Delay (h)")]},
          title="Shipments, delays and estimated arrivals"),
    ]
    return _report(PARTNER_REPORT, [("My shipments", page)])


def report_fields(report):
    """(table, property, kind) of every field a report.json uses, for validation."""
    out = set()
    for s in report["sections"]:
        for vc in s["visualContainers"]:
            q = json.loads(vc["config"])["singleVisual"].get("prototypeQuery")
            if not q:
                continue
            alias = {f["Name"]: f["Entity"] for f in q["From"]}
            for sel in q["Select"]:
                kind = next(iter(k for k in sel if k != "Name"))
                out.add((alias[sel[kind]["Expression"]["SourceRef"]["Source"]], sel[kind]["Property"], kind))
    return out


# ----------------------------------------------------------------------------- paginated report (RDL)

RDL_COLUMNS = [  # (field, header, width in inches)
    ("Submission", "Submission", 1.0), ("Shipment", "Shipment", 2.0), ("Type", "Type", 0.8),
    ("Submitted", "Submitted (UTC)", 1.25), ("Code", "Rejection code", 1.75), ("Reason", "Reason", 2.45),
    ("Resubmitted", "Resubmitted", 0.85),
]
RDL_FIELDS = ["Month", "Market", "Authority"] + [c[0] for c in RDL_COLUMNS]
RDL_TYPES = {"Submitted": "System.DateTime", "Resubmitted": "System.Boolean"}
RDL_DAX = """EVALUATE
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
ORDER BY [Market], [Submitted]"""


def _x(text):
    return (str(text).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;"))


def _textbox(name, value, width=None, bold=False, size="9pt", color=None, top=None, left=None, height="0.25in",
             fill=None, align=None, can_grow=True):
    style = f"<FontFamily>Segoe UI</FontFamily><FontSize>{size}</FontSize>"
    if bold:
        style += "<FontWeight>Bold</FontWeight>"
    if color:
        style += f"<Color>{color}</Color>"
    if value.startswith("=Fields!Submitted"):
        style += "<Format>yyyy-MM-dd HH:mm</Format>"
    para_style = f"<Style><TextAlign>{align}</TextAlign></Style>" if align else "<Style />"
    box_style = "<Border><Style>None</Style></Border>" + (f"<BackgroundColor>{fill}</BackgroundColor>" if fill else "")
    box_style += "<PaddingLeft>2pt</PaddingLeft><PaddingRight>2pt</PaddingRight><PaddingTop>2pt</PaddingTop>" \
                 "<PaddingBottom>2pt</PaddingBottom><VerticalAlign>Middle</VerticalAlign>"
    pos = ""
    if top is not None:
        pos += f"<Top>{top}</Top><Left>{left}</Left><Height>{height}</Height><Width>{width}</Width>"
    return (f'<Textbox Name="{name}"><CanGrow>{"true" if can_grow else "false"}</CanGrow><KeepTogether>true</KeepTogether>'
            f"<Paragraphs><Paragraph><TextRuns><TextRun><Value>{_x(value)}</Value><Style>{style}</Style></TextRun>"
            f"</TextRuns>{para_style}</Paragraph></Paragraphs>{pos}<Style>{box_style}</Style></Textbox>")


def _cell(box, colspan=None):
    span = f"<ColSpan>{colspan}</ColSpan>" if colspan else ""
    return f"<TablixCell><CellContents>{box}{span}</CellContents></TablixCell>"


def rejections_rdl(month, data_source_placeholder="{{CONNECT_STRING}}"):
    """RDL of the paginated report: every rejected submission of a month, one page per market."""
    n = len(RDL_COLUMNS)
    width = sum(c[2] for c in RDL_COLUMNS)
    cols = "".join(f"<TablixColumn><Width>{w}in</Width></TablixColumn>" for _, _, w in RDL_COLUMNS)
    header = "".join(_cell(_textbox(f"Hdr{f}", h, bold=True, color="White", fill="#1F3864")) for f, h, _ in RDL_COLUMNS)
    group_box = _textbox("MarketHeader", '=Fields!Market.Value & " - " & Fields!Authority.Value & ": " & '
                         'CountRows("MarketGroup") & " rejected submission(s)"', bold=True, size="11pt",
                         fill="#DDEBF7")
    group_row = _cell(group_box, colspan=n) + "<TablixCell />" * (n - 1)
    detail = "".join(_cell(_textbox(f"Val{f}", f"=Fields!{f}.Value")) for f, _, _ in RDL_COLUMNS)
    tablix = f"""<Tablix Name="Rejections">
<TablixBody><TablixColumns>{cols}</TablixColumns><TablixRows>
<TablixRow><Height>0.3in</Height><TablixCells>{header}</TablixCells></TablixRow>
<TablixRow><Height>0.35in</Height><TablixCells>{group_row}</TablixCells></TablixRow>
<TablixRow><Height>0.3in</Height><TablixCells>{detail}</TablixCells></TablixRow>
</TablixRows></TablixBody>
<TablixColumnHierarchy><TablixMembers>{"<TablixMember />" * n}</TablixMembers></TablixColumnHierarchy>
<TablixRowHierarchy><TablixMembers>
<TablixMember><KeepWithGroup>After</KeepWithGroup><RepeatOnNewPage>true</RepeatOnNewPage></TablixMember>
<TablixMember><Group Name="MarketGroup"><GroupExpressions><GroupExpression>=Fields!Market.Value</GroupExpression></GroupExpressions><PageBreak><BreakLocation>Between</BreakLocation></PageBreak></Group>
<SortExpressions><SortExpression><Value>=Fields!Market.Value</Value></SortExpression></SortExpressions>
<TablixMembers><TablixMember><KeepWithGroup>After</KeepWithGroup><RepeatOnNewPage>true</RepeatOnNewPage></TablixMember>
<TablixMember><Group Name="Details" /></TablixMember></TablixMembers></TablixMember>
</TablixMembers></TablixRowHierarchy>
<DataSetName>Rejections</DataSetName>
<NoRowsMessage>No rejected submissions in this month.</NoRowsMessage>
<Top>0.1in</Top><Left>0in</Left><Height>0.95in</Height><Width>{width}in</Width>
<Style><Border><Style>None</Style></Border></Style>
</Tablix>"""
    fields = "".join(f'<Field Name="{f}"><DataField>[{f}]</DataField><rd:TypeName>{RDL_TYPES.get(f, "System.String")}'
                     f"</rd:TypeName></Field>" for f in RDL_FIELDS)
    title = _textbox("Title", '="Rejected trace submissions, " & Parameters!Month.Value', bold=True, size="16pt",
                     top="0.05in", left="0in", height="0.4in", width=f"{width}in", color="#1F3864")
    sub = _textbox("Subtitle", "Track & Trace monthly pack per market. Synthetic demo data.", size="9pt",
                   top="0.45in", left="0in", height="0.25in", width=f"{width}in", color="#595959")
    footer = _textbox("PageNo", '="Page " & Globals!PageNumber & " of " & Globals!TotalPages & "  |  Printed " & '
                      'Format(Globals!ExecutionTime, "yyyy-MM-dd HH:mm")', size="8pt", top="0.05in", left="0in",
                      height="0.25in", width=f"{width}in", color="#595959", align="Right")
    return f"""<?xml version="1.0" encoding="utf-8"?>
<Report MustUnderstand="df" xmlns="http://schemas.microsoft.com/sqlserver/reporting/2016/01/reportdefinition" xmlns:rd="http://schemas.microsoft.com/SQLServer/reporting/reportdesigner" xmlns:df="http://schemas.microsoft.com/sqlserver/reporting/2016/01/reportdefinition/defaultfontfamily">
<rd:ReportUnitType>Inch</rd:ReportUnitType>
<rd:ReportID>{gid("rdl", PAGINATED_REPORT)}</rd:ReportID>
<df:DefaultFontFamily>Segoe UI</df:DefaultFontFamily>
<AutoRefresh>0</AutoRefresh>
<DataSources><DataSource Name="TrackTraceUX"><ConnectionProperties><DataProvider>PBIDATASET</DataProvider><ConnectString>{_x(data_source_placeholder)}</ConnectString></ConnectionProperties><rd:SecurityType>None</rd:SecurityType><rd:DataSourceID>{gid("rdl", "datasource")}</rd:DataSourceID></DataSource></DataSources>
<DataSets><DataSet Name="Rejections"><Query><DataSourceName>TrackTraceUX</DataSourceName><CommandText>{_x(RDL_DAX)}</CommandText></Query>
<Fields>{fields}</Fields>
<Filters><Filter><FilterExpression>=Fields!Month.Value</FilterExpression><Operator>Equal</Operator><FilterValues><FilterValue>=Parameters!Month.Value</FilterValue></FilterValues></Filter></Filters>
</DataSet></DataSets>
<ReportSections><ReportSection>
<Body><ReportItems>{tablix}</ReportItems><Height>1.2in</Height><Style><Border><Style>None</Style></Border></Style></Body>
<Width>{width}in</Width>
<Page>
<PageHeader><Height>0.75in</Height><PrintOnFirstPage>true</PrintOnFirstPage><PrintOnLastPage>true</PrintOnLastPage><ReportItems>{title}{sub}</ReportItems><Style><Border><Style>None</Style></Border></Style></PageHeader>
<PageFooter><Height>0.35in</Height><PrintOnFirstPage>true</PrintOnFirstPage><PrintOnLastPage>true</PrintOnLastPage><ReportItems>{footer}</ReportItems><Style><Border><Style>None</Style></Border></Style></PageFooter>
<PageHeight>8.27in</PageHeight><PageWidth>11.69in</PageWidth>
<LeftMargin>0.5in</LeftMargin><RightMargin>0.5in</RightMargin><TopMargin>0.4in</TopMargin><BottomMargin>0.4in</BottomMargin>
<Style />
</Page>
</ReportSection></ReportSections>
<ReportParameters><ReportParameter Name="Month"><DataType>String</DataType><DefaultValue><Values><Value>{month}</Value></Values></DefaultValue><Prompt>Month (yyyy-mm)</Prompt></ReportParameter></ReportParameters>
<ReportParametersLayout><GridLayoutDefinition><NumberOfColumns>1</NumberOfColumns><NumberOfRows>1</NumberOfRows><CellDefinitions><CellDefinition><ColumnIndex>0</ColumnIndex><RowIndex>0</RowIndex><ParameterName>Month</ParameterName></CellDefinition></CellDefinitions></GridLayoutDefinition></ReportParametersLayout>
<Language>en-US</Language>
</Report>
"""


# ----------------------------------------------------------------------------- Real-Time Dashboard

LIVE_EVENT_COLUMNS = [("event_id", "string"), ("object_uid", "string"), ("object_level", "string"),
                      ("event_type", "string"), ("ts", "datetime"), ("location_id", "string"),
                      ("source_system", "string"), ("child_count", "long"), ("shipment_id", "string")]
LIVE_SCANNER_COLUMNS = [("line_id", "string"), ("station", "string"), ("ts", "datetime"),
                        ("codes_expected", "long"), ("codes_read", "long"), ("read_rate_pct", "real"),
                        ("scanner_status", "string"), ("station_mode", "string")]

DASHBOARD_QUERIES = [  # (page, title, visual type, layout x, y, w, h, KQL)
    ("Live", "PL-02 line status, last 15 minutes", "table", 0, 0, 12, 8, """let lines = datatable(line: string)["PL-02-L1", "PL-02-L2", "PL-02-L3", "PL-02-L4"];
lines
| join kind=leftouter (
    LineEventLive
    | where ts > ago(15m) and event_type == "AGGREGATE" and object_level == "CASE"
    | summarize cases = count(), last_case = max(ts) by line = location_id
  ) on line
| extend cases = coalesce(cases, 0)
| extend status = iff(cases == 0 or last_case < ago(3m), "🔴 No case aggregation", "🟢 Aggregating normally")
| project line, status, cases_last_15_min = cases, last_case
| order by line asc"""),
    ("Live", "Cases aggregated per minute (KQL from the slide)", "timechart", 12, 0, 12, 8, """LineEventLive
| where ts > ago(15m)
| where event_type == 'AGGREGATE' and object_level == 'CASE'
| summarize n = count() by location_id, bin(ts, 1m)
| order by ts asc"""),
    ("Live", "Case aggregation scanner read rate (%)", "timechart", 0, 8, 24, 7, """LineScannerLive
| where ts > ago(15m) and station == "CASE_AGGREGATION"
| summarize read_rate_pct = avg(read_rate_pct) by line_id, bin(ts, 1m)
| order by ts asc"""),
    ("Replay {s1_day}", "PL-02 Line 3 case aggregation station on {s1_day} (scanner telemetry)", "timechart", 0, 0, 24, 8,
     """LineScannerTelemetry
| where line_id == "PL-02-L3" and station == "CASE_AGGREGATION"
| where ts between (datetime({s1_from}) .. datetime({s1_to}))
| summarize read_rate_pct = avg(read_rate_pct) by bin(ts, 15m)
| order by ts asc"""),
    ("Replay {s1_day}", "Station mode of PL-02 Line 3 on {s1_day}", "table", 0, 8, 24, 7, """LineScannerTelemetry
| where line_id == "PL-02-L3" and station == "CASE_AGGREGATION"
| where ts between (datetime({s1_from}) .. datetime({s1_to}))
| summarize from_utc = min(ts), to_utc = max(ts), readings = count() by station_mode, scanner_status
| order by from_utc asc"""),
]


def line_monitor_dashboard(s1_day, title=DASHBOARD):
    """KQL dashboard JSON. The notebook replaces {{CLUSTER_URI}}, {{DATABASE}}, {{DATABASE_ID}} and {{WORKSPACE_ID}}."""
    pages, tiles, queries = {}, [], []
    ds_id = gid("rtd", "datasource")
    fmt = {"s1_day": f"{s1_day.day} {s1_day:%b}", "s1_from": f"{s1_day.isoformat()}T00:00:00Z",
           "s1_to": f"{(s1_day + timedelta(days=1)).isoformat()}T00:00:00Z"}
    for i, (page, ttl, vtype, x, y, w, h, kql) in enumerate(DASHBOARD_QUERIES):
        page = page.format(**fmt)
        pages.setdefault(page, gid("rtd", "page", page))
        qid, tid = gid("rtd", "query", i), gid("rtd", "tile", i)
        queries.append({"id": qid, "dataSource": {"kind": "inline", "dataSourceId": ds_id},
                        "text": kql.format(**fmt), "usedVariables": []})
        tiles.append({"id": tid, "title": ttl.format(**fmt), "visualType": vtype, "pageId": pages[page],
                      "layout": {"x": x, "y": y, "width": w, "height": h},
                      "queryRef": {"kind": "query", "queryId": qid}, "visualOptions": {}})
    return {
        "$schema": "https://dataexplorer.azure.com/static/d/schema/52/dashboard.json",
        "schema_version": "52",
        "title": title,
        "autoRefresh": {"enabled": True, "defaultInterval": "30s", "minInterval": "30s"},
        "baseQueries": [],
        "tiles": tiles,
        "parameters": [],
        "dataSources": [{"id": ds_id, "name": "TrackTraceEH", "clusterUri": "{{CLUSTER_URI}}",
                         "database": "{{DATABASE_ID}}", "workspace": "{{WORKSPACE_ID}}",
                         "kind": "kusto-trident", "scopeId": "kusto-trident"}],
        "pages": [{"name": p, "id": i} for p, i in pages.items()],
        "queries": queries,
    }


# ----------------------------------------------------------------------------- scorecard

KPIS = [  # (key, goal name, format, lower is better)
    ("error", "Aggregation error rate", "0.00%", True),
    ("acceptance", "Submission acceptance rate", "0.0%", False),
    ("sla", "Submitted within SLA", "0.0%", False),
]


def _status(key, value, target, lower_better):
    if value is None:
        return 0
    if lower_better:
        return 1 if value <= target else (2 if value <= 2 * target else 3)
    return 1 if value >= target else (2 if value >= target - 0.05 else 3)


def scorecard_spec(root, as_of):
    """Goals (one per market and KPI) with weekly check-ins (Mondays) up to the data snapshot."""
    t = ux_tables(root)
    markets = {m["market_id"]: m["market_name"] for m in t["Market"]["rows"]}
    weeks = sorted({r["week_start"] for r in t["Date"]["rows"] if date.fromisoformat(r["week_start"]) <= as_of.date()})
    week_of = {r["date"]: r["week_start"] for r in t["Date"]["rows"]}
    acc = defaultdict(lambda: [0, 0])
    for r in t["LineShift"]["rows"]:
        a = acc[("error", r["market_id"], week_of[r["shift_date"]])]
        a[0] += r["cases_with_mismatch"]
        a[1] += r["cases_aggregated"]
    for r in t["Submission"]["rows"]:
        w = week_of[r["event_date"]]
        if r["status"] in ("ACCEPTED", "REJECTED"):
            a = acc[("acceptance", r["market_id"], w)]
            a[0] += r["status"] == "ACCEPTED"
            a[1] += 1
        a = acc[("sla", r["market_id"], w)]
        a[0] += r["within_sla"]
        a[1] += 1
    goals = []
    for mid, mname in sorted(markets.items()):
        for key, kname, fmt, lower in KPIS:
            target = TARGETS[key]
            values = []
            for w in weeks:
                num, den = acc.get((key, mid, w), (0, 0))
                v = round(num / den, 5) if den else None
                if v is None:
                    continue
                values.append({"timestamp": f"{w}T00:00:00Z", "value": v, "target": target,
                               "status": _status(key, v, target, lower)})
            goals.append({"name": f"{mname}: {kname}", "market": mname, "kpi": kname, "format": fmt,
                          "lower_is_better": lower, "target": target, "values": values})
    return {"name": SCORECARD, "start": weeks[0], "end": (as_of.date() + timedelta(days=35)).isoformat(),
            "goals": goals}
