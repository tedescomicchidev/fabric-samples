"""Tutorial part 8 (user experiences): the setup notebooks and the files under experiences/.

    notebooks/setup_experiences.ipynb     creates everything that can be scripted (part 8 fast setup)
    notebooks/simulate_line_events.ipynb  streams live line events for the Real-Time Dashboard (part 8.6)
    experiences/                           readable copies of the artifacts, the partner portal (part 8.7),
                                           the Fabric app kit (part 8.4) and the Copilot texts (part 8.5)

The artifacts (model, reports, paginated report, dashboard, scorecard) come from ux_model.py. The static files
(partner portal, Fabric app kit, Copilot texts) live in generator/experience_files/ and are copied as they are,
except for the few {{placeholders}} listed in _static_context().
"""
from __future__ import annotations

import base64
import json
import os
import re
import shutil
from datetime import datetime, timedelta, timezone

import ontology_notebook
import ontology_spec
import ux_model
import ux_plant

FILES_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "experience_files")
SETUP_NB = "setup_experiences.ipynb"
SIM_NB = "simulate_line_events.ipynb"
OUT_DIR = "experiences"
PLACEHOLDER = re.compile(r"\{\{\s*([a-z0-9_]+)\s*\}\}")

# ----------------------------------------------------------------------------- notebook cells

SETTINGS = r'''# Settings. The defaults match the tutorial; set a flag to False to skip that experience.
UX_MODEL_NAME = "{model}"              # semantic model of all experiences (8.1, 8.2, 8.3, 8.5, 8.7)
CREATE_SEMANTIC_MODEL = True           # 8.0  the shared model: shipments, submissions, partners, lines, a Partner role
CREATE_OPERATIONS_REPORT = True        # 8.1  interactive report "{ops}"
CREATE_PAGINATED_REPORT = True         # 8.2  paginated report "{rdl}" (monthly pack per market)
CREATE_SCORECARD = True                # 8.3  scorecard "{sc}" with goals and weekly check-ins
CREATE_REALTIME = True                 # 8.6  live tables in {eh} and the Real-Time Dashboard "{rtd}"
CREATE_PARTNER_REPORT = True           # 8.7  report "{partner}" for the partner portal
REPLACE_SCORECARD = False              # True deletes an existing "{sc}" and creates it again

EVENTHOUSE_NAME = "{eh}"
DASHBOARD_SOURCE_KIND = "kusto-trident"  # "manual-kusto" connects the dashboard by query URI and database name instead

# 8.7 partner portal (optional): the object ID of the service principal (Enterprise application) the portal uses.
# With it, the notebook adds the service principal to this workspace as Member. Leave empty to do it by hand.
EMBED_SERVICE_PRINCIPAL_OBJECT_ID = ""
'''

DATA = '''# The artifacts, generated from the sample data by generator/ux_model.py: the model definition with its rows, the
# report layouts, the paginated report, the dashboard and the scorecard check-ins. Readable copies are in experiences/.
import base64, json

ARTIFACTS = json.loads(base64.b64decode(
    "{payload}"
).decode("utf-8"))
print("Artifacts:", ", ".join(ARTIFACTS))
'''

HELPERS = r'''# Helpers for the Fabric and Power BI REST APIs. They run on the Python or the PySpark kernel, as you.
''' + ontology_notebook.NB_HELPERS + r'''import notebookutils
import requests

pbi = fabric.PowerBIRestClient()
LINKS = {}


def b64(data):
    if not isinstance(data, (bytes, str)):
        data = json.dumps(data)
    if isinstance(data, str):
        data = data.encode("utf-8")
    return base64.b64encode(data).decode("ascii")


def items_of(item_type):
    items, token = [], None
    while True:
        url = f"v1/workspaces/{WORKSPACE_ID}/items?type={item_type}" + (f"&continuationToken={token}" if token else "")
        body = call("get", url, f"List {item_type} items").json()
        items += body.get("value", [])
        token = body.get("continuationToken")
        if not token:
            return items


def find(item_type, name):
    return next((i for i in items_of(item_type) if i["displayName"] == name), None)


def finish(r, what):
    """(ok, result or error) of a create or update call, waiting for long-running operations."""
    if r.status_code >= 400:
        return False, f"HTTP {r.status_code} {r.text[:1500]}"
    return wait(r, what)


def upsert(item_type, name, parts, description="", fmt=None):
    """Create an item with a definition, or update the definition of the existing item. Returns (ok, item, error)."""
    definition = {"parts": [{"path": p, "payload": b64(d), "payloadType": "InlineBase64"} for p, d in parts]}
    if fmt:
        definition["format"] = fmt
    item = find(item_type, name)
    if item:
        r = client.post(f"v1/workspaces/{WORKSPACE_ID}/items/{item['id']}/updateDefinition",
                        json={"definition": definition})
        ok, res = finish(r, f"Update {item_type} {name}")
    else:
        r = client.post(f"v1/workspaces/{WORKSPACE_ID}/items",
                        json={"displayName": name, "type": item_type, "description": description,
                              "definition": definition})
        ok, res = finish(r, f"Create {item_type} {name}")
        for _ in range(20):
            item = find(item_type, name) if ok else None
            if item or not ok:
                break
            time.sleep(3)
    return ok, item, (None if ok else res)


def kusto(uri, database, kind, csl):
    r = requests.post(f"{uri}/v1/rest/{kind}", data=json.dumps({"db": database, "csl": csl}).encode("utf-8"),
                      headers={"Authorization": "Bearer " + notebookutils.credentials.getToken("kusto"),
                               "Content-Type": "application/json; charset=utf-8"}, timeout=600)
    if r.status_code != 200:
        raise RuntimeError(f"{csl.splitlines()[0][:100]}: HTTP {r.status_code} {r.text[:1500]}")
    return r.json()["Tables"][0]


def tenant_id():
    token = notebookutils.credentials.getToken("pbi")
    claims = token.split(".")[1]
    return json.loads(base64.urlsafe_b64decode(claims + "=" * (-len(claims) % 4)))["tid"]


def ux_model_id():
    model = find("SemanticModel", UX_MODEL_NAME)
    if model is None:
        raise RuntimeError(f"No semantic model {UX_MODEL_NAME} in this workspace. Run with CREATE_SEMANTIC_MODEL = True.")
    return model["id"]


def link(kind, item):
    paths = {"SemanticModel": "datasets", "Report": "reports", "PaginatedReport": "rdlreports",
             "KQLDashboard": "kustodashboards"}
    return f"https://app.fabric.microsoft.com/groups/{WORKSPACE_ID}/{paths.get(kind, 'list')}/{item['id']}"
'''

MODEL = r'''# 8.0 The semantic model TrackTraceUX: tables with their rows (import mode, no credentials needed), relationships,
# measures, descriptions for Copilot, and the Partner role of the partner portal.
if CREATE_SEMANTIC_MODEL:
    last_error = None
    for pbism_version in ("4.0", "1.0"):
        parts = [("model.bim", ARTIFACTS["model_bim"]),
                 ("definition.pbism", {"version": pbism_version, "settings": {}})]
        ok, model, last_error = upsert("SemanticModel", UX_MODEL_NAME, parts,
                                       "Synthetic Track & Trace model for the user experiences (demo data).", "TMSL")
        if ok:
            break
        print(f"definition.pbism version {pbism_version} wasn't accepted, trying the next one: {last_error[:300]}")
    if not ok:
        raise RuntimeError(f"Creating {UX_MODEL_NAME} failed: {last_error}")
    model_id = model["id"]
    r = pbi.post(f"v1.0/myorg/groups/{WORKSPACE_ID}/datasets/{model_id}/refreshes",
                 json={"type": "full", "commitMode": "transactional", "retryCount": 1})
    if r.status_code not in (200, 202):
        raise RuntimeError(f"Refresh request failed: HTTP {r.status_code} {r.text}")
    for _ in range(60):
        time.sleep(5)
        latest = pbi.get(f"v1.0/myorg/groups/{WORKSPACE_ID}/datasets/{model_id}/refreshes?$top=1").json()["value"][0]
        if latest["status"] in ("Completed", "Failed", "Disabled"):
            break
    if latest["status"] != "Completed":
        raise RuntimeError("Refresh of the model didn't complete: " + json.dumps(latest, indent=1)[:2000])
    LINKS[f"Semantic model {UX_MODEL_NAME}"] = link("SemanticModel", model)
    check = fabric.evaluate_dax(UX_MODEL_NAME, """
EVALUATE
TOPN(3,
    SUMMARIZECOLUMNS('ProductionLine'[line_label], 'Date'[date], 'LineShift'[shift],
        "Cases With Mismatch", [Cases With Mismatch], "Aggregation Error Rate %", [Aggregation Error Rate %]),
    [Cases With Mismatch], DESC)
""")
    print(f"{UX_MODEL_NAME} is refreshed. The shifts with the most mismatches (expect PL-02 Line 3 on {S1_DAY}):")
    display(check)
'''

REPORTS = r'''# 8.1 and 8.7 The Power BI reports (PBIR-Legacy layout), bound to TrackTraceUX.
def pbir_variants(model_id):
    return [
        {"version": "4.0", "datasetReference": {"byConnection": {"connectionString": f"semanticmodelid={model_id}"}}},
        {"version": "1.0", "datasetReference": {"byPath": None, "byConnection": {
            "connectionString": None, "pbiServiceModelId": None, "pbiModelVirtualServerName": "sobe_wowvirtualserver",
            "pbiModelDatabaseName": model_id, "name": "EntityDataSource", "connectionType": "pbiServiceXmlaStyleLive"}}},
    ]


def deploy_report(name, layout):
    model_id = ux_model_id()
    errors = []
    for pbir in pbir_variants(model_id):
        ok, report, err = upsert("Report", name, [("definition.pbir", pbir), ("report.json", layout)],
                                 "Track & Trace demo report (synthetic data).")
        if ok:
            LINKS[f"Report {name}"] = link("Report", report)
            print(f"Report {name} is ready: {LINKS[f'Report {name}']}")
            return report
        errors.append(err)
    print(f"Couldn't create the report {name}. Build it by hand as the tutorial describes. Errors:\n" +
          "\n".join(e[:600] for e in errors))
    return None


if CREATE_OPERATIONS_REPORT:
    deploy_report(ARTIFACTS["ops_report_name"], ARTIFACTS["ops_report"])
if CREATE_PARTNER_REPORT:
    PARTNER_REPORT_ITEM = deploy_report(ARTIFACTS["partner_report_name"], ARTIFACTS["partner_report"])
'''

PAGINATED = r'''# 8.2 The paginated report: every rejected submission of a month, one page per market, ready to print or e-mail.
if CREATE_PAGINATED_REPORT:
    name = ARTIFACTS["rdl_name"]
    connect = ('Data Source=pbiazure://api.powerbi.com/;Identity Provider="https://login.microsoftonline.com/organizations, '
               f'https://analysis.windows.net/powerbi/api, {tenant_id()}";Initial Catalog=sobe_wowvirtualserver-{ux_model_id()};'
               'Integrated Security=ClaimsToken')
    rdl = ARTIFACTS["rdl"].replace("{{CONNECT_STRING}}", connect.replace("&", "&amp;").replace('"', "&quot;"))
    ok, item, err = upsert("PaginatedReport", name, [(f"{name}.rdl", rdl)],
                           "Monthly pack per market: rejected trace submissions (synthetic data).",
                           "PaginatedReportDefinition")
    if ok:
        LINKS[f"Paginated report {name}"] = link("PaginatedReport", item)
        print(f"Paginated report {name} is ready: {LINKS[f'Paginated report {name}']}")
    else:
        print(f"Couldn't create the paginated report ({err[:800]}).\nUpload experiences/paginated-report/{name}.rdl "
              "with Power BI Report Builder instead, as the tutorial describes.")
'''

SCORECARD = r'''# 8.3 The scorecard: one goal per market and KPI, with weekly check-ins computed from the data (Power BI scorecards
# REST API, preview). Linking goals to report values and assigning owners stay manual steps.
if CREATE_SCORECARD:
    spec = ARTIFACTS["scorecard"]
    base = f"v1.0/myorg/groups/{WORKSPACE_ID}/scorecards"

    def pbi_call(method, url, what, **kw):
        r = getattr(pbi, method)(url, **kw)
        if r.status_code not in (200, 201, 202, 204):
            raise RuntimeError(f"{what}: HTTP {r.status_code} {r.text[:800]}")
        return r

    try:
        existing = [s for s in pbi_call("get", base, "List scorecards").json().get("value", [])
                    if s.get("name") == spec["name"]]
        if existing and REPLACE_SCORECARD:
            for s in existing:
                pbi_call("delete", f"{base}({s['id']})", "Delete scorecard")
            existing = []
        if existing:
            print(f"The scorecard {spec['name']} exists; set REPLACE_SCORECARD = True to create it again.")
            scorecard = existing[0]
        else:
            scorecard = pbi_call("post", base, "Create scorecard", json={
                "name": spec["name"], "description": "Track & Trace health per market (synthetic data)."}).json()
            for g in spec["goals"]:
                goal = pbi_call("post", f"{base}({scorecard['id']})/goals", "Create goal", json={
                    "name": g["name"], "startDate": spec["start"] + "T00:00:00Z",
                    "completionDate": spec["end"] + "T00:00:00Z", "valuesFormatString": g["format"],
                    "description": ("Lower is better. " if g["lower_is_better"] else "Higher is better. ")
                                   + f"Target {g['target']:.1%}."}).json()
                for v in g["values"]:
                    pbi_call("post", f"{base}({scorecard['id']})/goals({goal['id']})/goalValues", "Check in", json=v)
            print(f"Created the scorecard {spec['name']} with {len(spec['goals'])} goals.")
        LINKS[f"Scorecard {spec['name']}"] = f"https://app.powerbi.com/groups/{WORKSPACE_ID}/scorecards/{scorecard['id']}"
    except RuntimeError as e:
        print(f"The scorecards API (preview) didn't accept the request: {e}\n"
              "Create the scorecard by hand as the tutorial describes; the values are in "
              "experiences/scorecard/tt-health-scorecard.json.")
'''

REALTIME = r'''# 8.6 Live tables in the eventhouse and the Real-Time Dashboard. Run simulate_line_events.ipynb to stream events.
if CREATE_REALTIME:
    eventhouse = find("Eventhouse", EVENTHOUSE_NAME)
    if eventhouse is None:
        raise RuntimeError(f"No eventhouse {EVENTHOUSE_NAME}. Complete tutorial part 0 first.")
    eh_props = call("get", f"v1/workspaces/{WORKSPACE_ID}/eventhouses/{eventhouse['id']}", "Get eventhouse").json()
    eh_props = eh_props.get("properties") or {}
    KUSTO_URI = eh_props["queryServiceUri"]
    database = next(d for d in (call("get", f"v1/workspaces/{WORKSPACE_ID}/kqlDatabases/{i}", "Get KQL database").json()
                                for i in eh_props.get("databasesItemIds") or []))
    KQL_DB = database["displayName"]
    for table, columns in ARTIFACTS["live_tables"].items():
        kusto(KUSTO_URI, KQL_DB, "mgmt", f".create-merge table {table} (" +
              ", ".join(f"{c}:{t}" for c, t in columns) + ")")
        kusto(KUSTO_URI, KQL_DB, "mgmt", f".alter-merge table {table} policy retention softdelete = 7d")
    print(f"Tables {', '.join(ARTIFACTS['live_tables'])} are ready in {KQL_DB}.")

    dashboard = json.dumps(ARTIFACTS["dashboard"])
    source = {"{{CLUSTER_URI}}": KUSTO_URI, "{{WORKSPACE_ID}}": WORKSPACE_ID,
              "{{DATABASE_ID}}": database["id"] if DASHBOARD_SOURCE_KIND == "kusto-trident" else KQL_DB}
    for key, value in source.items():
        dashboard = dashboard.replace(key, value)
    dashboard = json.loads(dashboard)
    for ds in dashboard["dataSources"]:
        if DASHBOARD_SOURCE_KIND != "kusto-trident":
            ds.update({"kind": "manual-kusto", "scopeId": "KustoDatabaseResource"})
            ds.pop("workspace", None)
    ok, item, err = upsert("KQLDashboard", ARTIFACTS["dashboard_name"], [("RealTimeDashboard.json", dashboard)],
                           "PL-02 line monitor (synthetic data).")
    if ok:
        LINKS[f"Real-Time Dashboard {ARTIFACTS['dashboard_name']}"] = link("KQLDashboard", item)
        print(f"Real-Time Dashboard {ARTIFACTS['dashboard_name']} is ready.")
    else:
        print(f"Couldn't create the dashboard ({err[:800]}).\nCreate it by hand as the tutorial describes; the queries "
              "are in experiences/realtime-dashboard/.")
'''

EMBED = r'''# 8.7 The partner portal: give its service principal access to this workspace, and print the values for its .env file.
if CREATE_PARTNER_REPORT:
    if EMBED_SERVICE_PRINCIPAL_OBJECT_ID:
        r = client.post(f"v1/workspaces/{WORKSPACE_ID}/roleAssignments", json={
            "principal": {"id": EMBED_SERVICE_PRINCIPAL_OBJECT_ID, "type": "ServicePrincipal"}, "role": "Member"})
        if r.status_code in (200, 201):
            print("Added the service principal to the workspace as Member.")
        elif r.status_code == 409 or "already" in r.text.lower():
            print("The service principal already has a role in this workspace.")
        else:
            print(f"Couldn't add the service principal (HTTP {r.status_code} {r.text[:300]}). Add it by hand: "
                  "Manage access > Add people or groups > Member.")
    report = find("Report", ARTIFACTS["partner_report_name"])
    print("\nValues for experiences/partner-portal/.env (the client ID and secret come from your app registration):")
    print(f"TENANT_ID={tenant_id()}")
    print(f"WORKSPACE_ID={WORKSPACE_ID}")
    print(f"REPORT_ID={report['id'] if report else '<create the report first>'}")
    print(f"DATASET_ID={ux_model_id()}")
'''

SUMMARY = r'''# Summary: what this run created, with links. The tutorial page of each experience continues from here.
print(f"Workspace {WORKSPACE_ID}")
for what, url in LINKS.items():
    print(f"  {what}: {url}")
if CREATE_SEMANTIC_MODEL or CREATE_PARTNER_REPORT:
    print(f"\nFor the Fabric app kit (8.4): workspace ID {WORKSPACE_ID}, semantic model ID {ux_model_id()}")
print("\nManual steps left: see tutorial part 8, 'What stays manual'.")
'''

SIM_SETTINGS = r'''# Settings. Run this notebook during the demo; the Real-Time Dashboard "{rtd}" refreshes every 30 seconds.
EVENTHOUSE_NAME = "{eh}"
FACTORY = "PL-02"
STALL_LINE = "PL-02-L3"          # the line whose case aggregation stalls
STALL_AFTER_MINUTES = 3          # minutes of normal running before the stall
RECOVER_AFTER_MINUTES = None     # minutes after the start when the line recovers; None keeps it stalled
DURATION_MINUTES = 20            # how long the notebook streams
INTERVAL_SECONDS = 10            # one batch of events per interval
CASES_PER_MINUTE = 3             # cases aggregated per minute on a running line
CLEAR_TABLES_FIRST = True        # empty {events} and {scanner} before streaming
'''

SIM_HELPERS = r'''# Find the eventhouse and its KQL database.
import json, random, string, time, uuid
from datetime import datetime, timedelta, timezone
import notebookutils
import requests
import sempy.fabric as fabric

WORKSPACE_ID = fabric.get_workspace_id()
client = fabric.FabricRestClient()


def kusto(kind, csl):
    r = requests.post(f"{KUSTO_URI}/v1/rest/{kind}", data=json.dumps({"db": KQL_DB, "csl": csl}).encode("utf-8"),
                      headers={"Authorization": "Bearer " + notebookutils.credentials.getToken("kusto"),
                               "Content-Type": "application/json; charset=utf-8"}, timeout=120)
    if r.status_code != 200:
        raise RuntimeError(f"{csl.splitlines()[0][:100]}: HTTP {r.status_code} {r.text[:800]}")
    return r.json()["Tables"][0]


items = client.get(f"v1/workspaces/{WORKSPACE_ID}/items?type=Eventhouse").json().get("value", [])
eventhouse = next((i for i in items if i["displayName"] == EVENTHOUSE_NAME), None)
if eventhouse is None:
    raise RuntimeError(f"No eventhouse {EVENTHOUSE_NAME} in this workspace. Complete tutorial part 0 first.")
props = client.get(f"v1/workspaces/{WORKSPACE_ID}/eventhouses/{eventhouse['id']}").json().get("properties") or {}
KUSTO_URI = props["queryServiceUri"]
KQL_DB = client.get(f"v1/workspaces/{WORKSPACE_ID}/kqlDatabases/{props['databasesItemIds'][0]}").json()["displayName"]
for table in ("{events}", "{scanner}"):
    kusto("query", f"{table} | take 1")  # fails here if setup_experiences.ipynb hasn't created the tables
print(f"Streaming to {KQL_DB} on {KUSTO_URI}")
'''

SIM_LOOP = r'''# Stream line events: every line of the factory aggregates cases, until the stall line's case scanner degrades and
# the station goes into bypass. Stop the cell at any time.
LINES = [f"{FACTORY}-L{n}" for n in range(1, 5)]
rng = random.Random()
if CLEAR_TABLES_FIRST:
    kusto("mgmt", ".clear table {events} data")
    kusto("mgmt", ".clear table {scanner} data")


def uid(prefix):
    return f"{prefix}-{FACTORY}-" + "".join(rng.choice(string.ascii_uppercase + string.digits) for _ in range(8))


def stalled(minute):
    return minute >= STALL_AFTER_MINUTES and (RECOVER_AFTER_MINUTES is None or minute < RECOVER_AFTER_MINUTES)


start = datetime.now(timezone.utc)
seq, ticks = 0, int(DURATION_MINUTES * 60 / INTERVAL_SECONDS)
for tick in range(ticks):
    now = datetime.now(timezone.utc)
    minute = (now - start).total_seconds() / 60
    events, scans = [], []
    for line in LINES:
        down = line == STALL_LINE and stalled(minute)
        expected = CASES_PER_MINUTE * INTERVAL_SECONDS / 60
        n = 0 if down else int(expected) + (1 if rng.random() < expected - int(expected) else 0)
        for _ in range(n):
            seq += 1
            ts = now - timedelta(seconds=rng.uniform(0, INTERVAL_SECONDS))
            events.append(",".join([f"LIVE-{seq:09d}", uid("CS"), "CASE", "AGGREGATE", ts.strftime("%Y-%m-%dT%H:%M:%SZ"),
                                    line, "LINE_SERIALIZATION", str(rng.choice([4, 5])), ""]))
        expected_codes = 40
        rate = rng.uniform(35, 60) if down else rng.uniform(99.2, 100)
        read = round(expected_codes * rate / 100)
        scans.append(",".join([line, "CASE_AGGREGATION", now.strftime("%Y-%m-%dT%H:%M:%SZ"), str(expected_codes),
                               str(read), f"{rate:.1f}", "DEGRADED" if down else "OK", "BYPASS" if down else "NORMAL"]))
    if events:
        kusto("mgmt", ".ingest inline into table {events} <|\n" + "\n".join(events))
    kusto("mgmt", ".ingest inline into table {scanner} <|\n" + "\n".join(scans))
    state = "STALLED" if stalled(minute) else "running"
    print(f"{now:%H:%M:%S} sent {len(events)} case events; {STALL_LINE} {state}", end="\r")
    time.sleep(max(0, INTERVAL_SECONDS - (datetime.now(timezone.utc) - now).total_seconds()))
print(f"\nDone after {DURATION_MINUTES} minutes.")
'''


def _artifacts(root, as_of, s1_day):
    return {
        "model_name": ux_model.MODEL_NAME,
        "model_bim": ux_model.model_bim(root),
        "ops_report_name": ux_model.OPS_REPORT,
        "ops_report": ux_model.operations_report(),
        "partner_report_name": ux_model.PARTNER_REPORT,
        "partner_report": ux_model.partner_report(),
        "rdl_name": ux_model.PAGINATED_REPORT,
        "rdl": ux_model.rejections_rdl(as_of.strftime("%Y-%m")),
        "scorecard": ux_model.scorecard_spec(root, as_of),
        "dashboard_name": ux_model.DASHBOARD,
        "dashboard": ux_model.line_monitor_dashboard(s1_day),
        "live_tables": {ux_model.LIVE_EVENTS: ux_model.LIVE_EVENT_COLUMNS,
                        ux_model.LIVE_SCANNER: ux_model.LIVE_SCANNER_COLUMNS},
    }


def _fill(code, **kw):
    for k, v in kw.items():
        code = code.replace("{" + k + "}", v)
    return code


SETUP_INTRO = """# Set up the user experiences of tutorial part 8 in one run

This notebook creates, in the current workspace, everything of tutorial part 8 that can be scripted, so you can
focus on the demo instead of the clicks. It runs as you, with your Fabric sign-in, and needs no keys or passwords.

| Part | What it creates | Left for you (see the tutorial page) |
|---|---|---|
| 8.0 | Semantic model **{model}** (shipments, submissions, partners, lines per shift, a Partner role, descriptions) | Nothing |
| 8.1 | Interactive report **{ops}** (3 pages) | Optional polish |
| 8.2 | Paginated report **{rdl}** (monthly pack per market) | The e-mail subscription |
| 8.3 | Scorecard **{sc}** (12 goals with weekly check-ins) | Owners, and connecting goals to report values |
| 8.4 | Nothing: the Fabric app is code, built with the Rayfin CLI | Run `experiences/fabric-app/setup_workbench.sh` |
| 8.5 | Copilot-ready descriptions in **{model}** | AI instructions, verified answers, Approved for Copilot |
| 8.6 | Tables **{events}** and **{scanner}** in {eh}, Real-Time Dashboard **{rtd}** | The Activator alert to Teams |
| 8.7 | Report **{partner}**, and optionally the portal's service principal as workspace Member | The app registration, the tenant setting, running the portal |

**Before you run it:** complete tutorial part 0 (or `setup_workspace.ipynb`), so that the eventhouse **{eh}** exists.
Use a workspace on a Fabric capacity (F2 or higher for Copilot in Power BI; trials don't support Copilot). You need the
contributor role or higher. Then select **Run all**. The run takes about 5 minutes.

**Running it again** updates the model, the reports and the dashboard in place. It keeps an existing scorecard unless
you set `REPLACE_SCORECARD = True`.

> The data is synthetic. Report and dashboard layouts follow the documented definition formats as of December 2026;
> if the service rejects one, the cell says so and the tutorial page shows how to build that item by hand.
"""

SIM_INTRO = """# Stream live line events for the Real-Time Dashboard (tutorial part 8.6)

This notebook writes live events into the tables **{events}** and **{scanner}** of the eventhouse **{eh}**, which
`setup_experiences.ipynb` created. All lines of factory PL-02 aggregate cases; after a few minutes the case
aggregation scanner of **PL-02 Line 3** degrades, the station goes into bypass, and the line stops aggregating cases.
Open the Real-Time Dashboard **{rtd}** next to it: Line 3 turns red within a minute.

Start it about 5 minutes before the scene, and select **Run all**. Stop the last cell to stop streaming.
"""


def setup_notebook_dict(root, as_of, s1_day):
    md, code = ontology_notebook._md_cell, ontology_notebook._code_cell
    names = dict(model=ux_model.MODEL_NAME, ops=ux_model.OPS_REPORT, rdl=ux_model.PAGINATED_REPORT,
                 sc=ux_model.SCORECARD, rtd=ux_model.DASHBOARD, partner=ux_model.PARTNER_REPORT,
                 eh=ontology_spec.EVENTHOUSE_NAME, events=ux_model.LIVE_EVENTS, scanner=ux_model.LIVE_SCANNER)
    payload = base64.b64encode(json.dumps(_artifacts(root, as_of, s1_day), separators=(",", ":"))
                               .encode("utf-8")).decode("ascii")
    s1 = f"{s1_day.day} {s1_day:%b}"
    cells = [
        md(SETUP_INTRO.format(**names)),
        code(_fill(SETTINGS, **names)),
        code(DATA.replace("{payload}", payload)),
        code(HELPERS + f'S1_DAY = "{s1}"\n'),
        md("## 8.0 Semantic model\n"),
        code(MODEL),
        md("## 8.1 and 8.7 Power BI reports\n"),
        code(REPORTS),
        md("## 8.2 Paginated report\n"),
        code(PAGINATED),
        md("## 8.3 Scorecard\n"),
        code(SCORECARD),
        md("## 8.6 Real-time\n"),
        code(REALTIME),
        md("## 8.7 Partner portal\n"),
        code(EMBED),
        md("## Summary\n"),
        code(SUMMARY),
    ]
    return _nb(cells)


def sim_notebook_dict():
    md, code = ontology_notebook._md_cell, ontology_notebook._code_cell
    names = dict(eh=ontology_spec.EVENTHOUSE_NAME, events=ux_model.LIVE_EVENTS, scanner=ux_model.LIVE_SCANNER,
                 rtd=ux_model.DASHBOARD)
    return _nb([md(SIM_INTRO.format(**names)), code(_fill(SIM_SETTINGS, **names)), code(_fill(SIM_HELPERS, **names)),
                code(_fill(SIM_LOOP, **names))])


def _nb(cells):
    return {"cells": cells,
            "metadata": {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
                         "language_info": {"name": "python"}},
            "nbformat": 4, "nbformat_minor": 5}


# ----------------------------------------------------------------------------- experiences/ folder

def _write(path, text, binary=False):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    if binary:
        with open(path, "wb") as fh:
            fh.write(text)
    else:
        with open(path, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(text)


def _model_doc(root):
    bim = ux_model.model_bim(root)["model"]
    tables = ux_model.ux_tables(root)
    lines = [f"# Semantic model {ux_model.MODEL_NAME}", "",
             "Generated by `generator/ux_model.py` from the sample data; `notebooks/setup_experiences.ipynb` creates it.",
             "It's an import model whose rows are embedded in its Power Query expressions, so it needs no credentials.",
             "", "## Tables", "", "| Table | Rows | Description |", "|---|---:|---|"]
    lines += [f"| {t['name']} | {len(tables[t['name']]['rows']):,} | {t['description']} |" for t in bim["tables"]]
    lines += ["", "## Measures", "", "| Measure | Table | Format | Description |", "|---|---|---|---|"]
    for t in bim["tables"]:
        for m in t.get("measures", []):
            lines.append(f"| {m['name']} | {t['name']} | `{m['formatString']}` | {m['description']} |")
    lines += ["", "## Relationships (many to one, single direction)", ""]
    lines += [f"- `{r['fromTable']}[{r['fromColumn']}]` to `{r['toTable']}[{r['toColumn']}]`" for r in bim["relationships"]]
    role = bim["roles"][0]
    lines += ["", f"## Role {role['name']}", "", role["description"], "", "| Table | Filter |", "|---|---|"]
    lines += [f"| {p['name']} | `{p['filterExpression']}` |" for p in role["tablePermissions"]]
    lines += ["", "## Columns", ""]
    for t in bim["tables"]:
        lines += [f"### {t['name']}", "", "| Column | Type | Description |", "|---|---|---|"]
        lines += [f"| {c['name']}{' (hidden)' if c.get('isHidden') else ''} | {c['dataType']} | {c['description']} |"
                  for c in t["columns"]]
        lines.append("")
    return "\n".join(lines)


def _dashboard_doc(s1_day):
    d = ux_model.line_monitor_dashboard(s1_day)
    pages = {p["id"]: p["name"] for p in d["pages"]}
    queries = {q["id"]: q["text"] for q in d["queries"]}
    out = [f"# Real-Time Dashboard {ux_model.DASHBOARD}: tiles and queries", "",
           "Use these queries to build the dashboard by hand (tutorial part 8.6), or let `setup_experiences.ipynb`"
           " create it from `tt-line-monitor.json`.", ""]
    for t in d["tiles"]:
        out += [f"## {pages[t['pageId']]}: {t['title']}", "", f"Visual: **{t['visualType']}**", "", "```kusto",
                queries[t["queryRef"]["queryId"]], "```", ""]
    return "\n".join(out)


def _static_context(root, ctx, as_of):
    partners = ux_model.ux_tables(root)["Partner"]["rows"]
    shipments = ux_model.ux_tables(root)["Shipment"]["rows"]
    carriers = sorted({s["partner_id"] for s in shipments})
    c = dict(ctx)
    c.update(tutorial_context(root, as_of))
    c.update({
        "ux_model": ux_model.MODEL_NAME, "ux_ops_report": ux_model.OPS_REPORT,
        "ux_partner_report": ux_model.PARTNER_REPORT, "ux_rdl": ux_model.PAGINATED_REPORT,
        "ux_scorecard": ux_model.SCORECARD, "ux_dashboard": ux_model.DASHBOARD,
        "ux_role": ux_model.PARTNER_ROLE,
        "ux_partner_list": ", ".join(f"{p['partner_id']} ({p['partner_name']})" for p in partners
                                     if p["partner_id"] in carriers),
    })
    return c, [{"partner_id": p["partner_id"], "name": p["partner_name"]} for p in partners
               if p["partner_id"] in carriers]


def _render(text, ctx, name):
    missing = sorted({k for k in PLACEHOLDER.findall(text) if k not in ctx})
    if missing:
        raise KeyError(f"{name}: unknown placeholder(s) {', '.join(missing)}")
    return PLACEHOLDER.sub(lambda m: str(ctx[m.group(1)]), text)


def write_experiences(root, ctx, as_of, s1_day):
    """Write the two notebooks and experiences/. Returns the written experiences/ files (relative paths)."""
    nb_dir = os.path.join(root, "notebooks")
    _write(os.path.join(nb_dir, SETUP_NB),
           json.dumps(setup_notebook_dict(root, as_of, s1_day), indent=1, ensure_ascii=False) + "\n")
    _write(os.path.join(nb_dir, SIM_NB), json.dumps(sim_notebook_dict(), indent=1, ensure_ascii=False) + "\n")

    out = os.path.join(root, OUT_DIR)
    shutil.rmtree(out, ignore_errors=True)
    art = _artifacts(root, as_of, s1_day)
    _write(os.path.join(out, "semantic-model", "TrackTraceUX.md"), _model_doc(root) + "\n")
    _write(os.path.join(out, "reports", "tt-operations.report.json"), json.dumps(art["ops_report"], indent=1) + "\n")
    _write(os.path.join(out, "reports", "tt-partner-portal.report.json"),
           json.dumps(art["partner_report"], indent=1) + "\n")
    _write(os.path.join(out, "paginated-report", f"{ux_model.PAGINATED_REPORT}.rdl"), art["rdl"])
    _write(os.path.join(out, "realtime-dashboard", "tt-line-monitor.json"), json.dumps(art["dashboard"], indent=1) + "\n")
    _write(os.path.join(out, "realtime-dashboard", "queries.md"), _dashboard_doc(s1_day))
    _write(os.path.join(out, "scorecard", "tt-health-scorecard.json"), json.dumps(art["scorecard"], indent=1) + "\n")

    sctx, partners = _static_context(root, ctx, as_of)
    _write(os.path.join(out, "partner-portal", "partners.json"), json.dumps(partners, indent=1) + "\n")
    for dirpath, _, files in os.walk(FILES_DIR):
        for f in sorted(files):
            if f.endswith((".pyc",)) or "__pycache__" in dirpath:
                continue
            src = os.path.join(dirpath, f)
            rel = os.path.relpath(src, FILES_DIR)
            with open(src, "rb") as fh:
                data = fh.read()
            if f.endswith((".md", ".sh", ".ps1", ".ts", ".html", ".example", ".py", ".dax")):
                data = _render(data.decode("utf-8"), sctx, rel).encode("utf-8")
            _write(os.path.join(out, rel), data, binary=True)
            if f.endswith(".sh") or f == "portal.py":
                os.chmod(os.path.join(out, rel), 0o755)
    ux_plant.write_kit_files(ux_model.ux_tables(root), os.path.join(out, "fabric-app", "tt", "plant"))
    written = []
    for dirpath, _, files in os.walk(out):
        written += [os.path.relpath(os.path.join(dirpath, f), root) for f in files]
    return sorted(written)


def _s1_label_id_day(t):
    line_id, label, day = ux_plant.s1_line_day(t)
    return label, line_id, day


def tutorial_context(root, as_of):
    t = ux_model.ux_tables(root)
    plant = ux_plant.plant_context(t, *_s1_label_id_day(t))
    sc = ux_model.scorecard_spec(root, as_of)
    gamma_acc = next(g for g in sc["goals"] if g["market"] == "Market Gamma" and "acceptance" in g["kpi"])
    gamma_last = gamma_acc["values"][-1]
    rejected = [r for r in t["Submission"]["rows"] if r["status"] == "REJECTED"]
    open_rej = [r for r in rejected if r["is_open_rejection"]]
    delayed = [s for s in t["Shipment"]["rows"] if s["is_delayed"]]
    month_rej = [r for r in rejected if r["month"] == as_of.strftime("%Y-%m")]
    by_market = {}
    markets = {m["market_id"]: m["market_name"] for m in t["Market"]["rows"]}
    for r in month_rej:
        by_market[markets[r["market_id"]]] = by_market.get(markets[r["market_id"]], 0) + 1
    shipments = t["Shipment"]["rows"]
    carriers = sorted({s["partner_id"] for s in shipments})
    pname = {p["partner_id"]: p["partner_name"] for p in t["Partner"]["rows"]}
    per_partner = {p: sum(1 for s in shipments if s["partner_id"] == p) for p in carriers}
    s2 = next(s for s in shipments if s["status"] == "DELAYED")
    return {
        "ux_model": ux_model.MODEL_NAME, "ux_ops_report": ux_model.OPS_REPORT,
        "ux_partner_report": ux_model.PARTNER_REPORT, "ux_rdl": ux_model.PAGINATED_REPORT,
        "ux_scorecard": ux_model.SCORECARD, "ux_dashboard": ux_model.DASHBOARD, "ux_role": ux_model.PARTNER_ROLE,
        "ux_live_events": ux_model.LIVE_EVENTS, "ux_live_scanner": ux_model.LIVE_SCANNER,
        "ux_setup_nb": f"notebooks/{SETUP_NB}", "ux_sim_nb": f"notebooks/{SIM_NB}",
        "ux_month": as_of.strftime("%Y-%m"),
        "ux_month_long": f"{as_of:%B %Y}",
        "ux_month_rejections": len(month_rej),
        "ux_month_rejections_by_market": ", ".join(f"{m} {n}" for m, n in sorted(by_market.items())),
        "ux_rejected_total": len(rejected), "ux_open_rejections": len(open_rej),
        "ux_open_rejection_ids": " and ".join(r["submission_id"] for r in open_rej),
        "ux_delayed_shipments": len(delayed),
        "ux_goal_count": len(sc["goals"]),
        "ux_gamma_acceptance_week": gamma_last["timestamp"][:10],
        "ux_gamma_acceptance": f"{gamma_last['value']:.0%}",
        "ux_lineshift_rows": f"{len(t['LineShift']['rows']):,}",
        "ux_partner_portal_partners": ", ".join(f"{pname[p]} ({p}, {per_partner[p]} shipments)" for p in carriers),
        "ux_partner_first": carriers[0], "ux_partner_first_name": pname[carriers[0]],
        "ux_partner_first_count": per_partner[carriers[0]],
        "ux_partner_s2": s2["partner_id"], "ux_partner_s2_name": pname[s2["partner_id"]],
        "ux_partner_s2_count": per_partner[s2["partner_id"]], "ux_s2_shipment": s2["shipment_id"],
        **plant,
    }
