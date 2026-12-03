"""Writes the Copilot Cowork plugin of the Track & Trace demo (cowork-plugin/), used in tutorial part 5.1.

The plugin is a Microsoft 365 app package: manifest.json, two icons and six skills (one per demo scene), plus
two optional connectors to the Fabric data agents of part 5. The connectors point at tenant-specific URLs and an
OAuth client registration, so the generator writes the skills-only package and a script, build_plugin.py, that
adds the connectors with your values:

    cowork-plugin/
      README.md
      build_plugin.py                              (stdlib only; adds the connectors and zips the package)
      track-and-trace-copilot-skills-only.zip      (installable as is, without connectors)
      package/manifest.json, color.png, outline.png
      package/skills/<skill>/SKILL.md, references/*.md

The skill texts carry the storyline dates and the master data (factories, markets, warehouses, partners,
authorities), never the answers: the numbers come from the data agents at run time, as in the Copilot Studio
variant. Edit the skills here, not in cowork-plugin/, and run generate_data.py again.
"""
from __future__ import annotations

import csv
import io
import json
import os
import re
import shutil
import struct
import uuid
import zipfile
import zlib

PLUGIN_DIR = "cowork-plugin"
PACKAGE_DIR = "package"
SKILLS_ONLY_ZIP = "track-and-trace-copilot-skills-only.zip"
CONNECTED_ZIP = "track-and-trace-copilot.zip"
BUILD_SCRIPT = "build_plugin.py"
VERSION = "1.0.0"
REPO_URL = "https://github.com/tedescomicchidev/fabric-samples"
FOLDER_URL = f"{REPO_URL}/blob/pmi-track-and-trace-ontology/docs-samples/iq/ontology/new-experience/{PLUGIN_DIR}/README.md"
APP_ID = str(uuid.uuid5(uuid.NAMESPACE_URL, f"{REPO_URL}/track-and-trace-copilot"))
ACCENT = "#0F6CBD"
SCHEMA_URL = "https://developer.microsoft.com/json-schemas/teams/vDevPreview/MicrosoftTeams.schema.json"
ZIP_TIME = (2026, 11, 25, 0, 0, 0)
CONTEXT_FILE = "track-and-trace-context.md"
INCIDENT_LIST = "T&T Incidents (mock ITSM)"
TASK_LIST = "T&T Tasks (mock)"
PLAN_NAME = "Track & Trace Operations"
CONNECTORS = [
    {"id": "tt-data-agent", "name": "Track and Trace Data Agent", "arg": "tt"},
    {"id": "supply-chain-agent", "name": "Supply Chain Agent", "arg": "sc"},
]
SOP_014 = "SOP-TT-014_handling_aggregation_mismatches.md"
SOP_021 = "SOP-TT-021_responding_to_authority_trace_requests.md"
BUILT_IN_TOOLS = {  # Cowork's own tools each skill uses, for the tutorial table
    "tt-morning-briefing": ["Outlook mail", "Teams", "Word (optional)"],
    "tt-aggregation-investigation": [],
    "tt-shipment-impact": ["Outlook mail"],
    "tt-authority-trace-request": ["Outlook mail and drafts"],
    "tt-supply-risk": ["Outlook mail"],
    "tt-incident-and-actions": ["SharePoint lists", "Planner (if available)", "Outlook drafts"],
}
PLACEHOLDER = re.compile(r"\{\{\s*([a-z0-9_]+)\s*\}\}")

# ------------------------------------------------------------------------------------------- shared context
CONTEXT = """# Track & Trace demo context

*Fictional demo over synthetic data. No real company, factory, market, partner or authority is meant.*

Read this file before the skill's workflow. Every skill of the T&T Copilot plugin uses it.

## Who you work for

Marta K., Track & Trace Operations Specialist at the regional hub of a fictional tobacco manufacturer, in
Kraków. She looks after three factories and four markets. She monitors serialization and aggregation,
investigates anomalies, answers authority requests, coordinates with logistics partners and escalates
incidents. Help her decide what to do next, not only answer questions.

## Dates: the demo runs on a fixed day

- **Today is {{today_long}}** ({{today_iso}}). The data snapshot is **{{as_of}}**.
- **Yesterday is {{yday_long}}** ({{yday_iso}}). "Overnight" means since {{yday_iso}} 00:00 UTC.
- "This week" means the 7 days from {{today_iso}}.
- Use these dates for "today", "yesterday" and "now", not the real current date. Put explicit dates in every
  question you send to a data agent.
- Data times are UTC. Give local time (Europe/Warsaw) only when Marta asks for it.

## Master data

**Factories and lines.** A line ID is the factory ID plus the line number: "Factory PL-02 Line 3" is `PL-02-L3`.

{{factory_table}}

**Markets and tax authorities.** The SLA is the time an authority allows for a submission after the event.

{{market_table}}

**Warehouses.**

{{warehouse_table}}

**Logistics partners.**

{{partner_table}}

**Products.** Inventory and demand quantities are in shipping cases.

{{product_table}}

## Packaging hierarchy and IDs

pack (`PK-...`) → bundle (`BU-...`) → shipping case (`CS-...`) → pallet (`PAL-...`) → shipment (`SHP-...`) →
warehouse (`WH-...`) → market (`MKT-...`). Other IDs: production order `PO-...`, authority submission
`SUB-...`, maintenance log entry `MNT-...`, consumer scan `SCN-...`. Keep every ID exactly as a tool returns it.

## Business terms

- **Aggregation mismatch:** a shipping case holds fewer bundles in the system than it should (its bundle
  count is below the product's bundles per case). The missing bundles are *orphan bundles* (status
  `NOT_AGGREGATED`).
- **Bypass mode:** an aggregation station runs without its scanner check. A case aggregation scanner below
  98% read rate for more than 15 minutes, or in bypass, is a *scanner degradation*.
- **`MISSING_AGGREGATION_DATA`:** the rejection code an authority uses when a dispatch notification lacks the
  full hierarchy.
- **Submission SLA breach:** a submission that is rejected or not accepted by its SLA due time.
- **Days of cover:** stock on hand divided by daily demand. Daily demand of a warehouse for a SKU is the average
  forecast of the next 7 days for its market, times the warehouse's demand share. Below 3 days is a supply
  risk. A warehouse in the same market with more than 7 days of cover can release the quantity above 7 days,
  in whole pallets.

## Where the information is

| Need | Source |
|---|---|
| Serialization and aggregation, lines, orders, maintenance log, scanner telemetry, shipments, authority submissions, consumer scans, full pack traces | The **Track and Trace Data Agent** connector (Fabric data agent over the ontology) |
| Stock on hand and in transit, demand forecast, days of cover, stock transfers | The **Supply Chain Agent** connector (Fabric data agent over the lakehouse) |
| Emails and Teams messages | Cowork's built-in Outlook and Teams tools, in Marta's mailbox and chats |
| Procedures | SOP-TT-014 and SOP-TT-021 in Marta's OneDrive or SharePoint. Skills that need them also carry a copy in `references/`. |
| Incidents (mocked IT service management) | The SharePoint list **{{incident_list}}**: Title, Priority (P1, P2, P3), Category (Aggregation, Shipment, Authority, Supply), Line, Related IDs, Details, Status (New, In progress, Resolved) |
| Follow-up tasks | The Planner plan **{{plan_name}}** if a Planner tool is available, otherwise the SharePoint list **{{task_list}}**: Title, Owner, Due date, Related incident, Details, Status (Not started, In progress, Done) |

## How to ask the data agents

- Each connector has one tool that takes a question in natural language. Send one clear question per call, with
  the IDs, the line, the market and the date or time window, and ask for the IDs in the answer.
- An answer can take up to a minute. Run independent questions one after the other, and don't repeat a question
  that is still running.
- If a connector isn't available (the plugin was installed without connectors, or Marta isn't signed in to it),
  say which connector is missing and what it would have answered, and continue with the other sources. Never
  estimate or invent numbers, IDs or times.

## What counts as relevant in the mailbox

Relevant: production or aggregation issues (shift leads, maintenance), shipment delays (carriers), authority
requests and rejections (authority addresses), Compliance questions about them, and stock or capacity notes from
logistics partners. Noise: newsletters, canteen menus, HR and security training, IT maintenance, facilities,
travel, expenses, surveys, invoices and general chat. Mention noise only as a count.

## Rules for every skill

- Name the source of each fact: *(T&T Data Agent)*, *(Supply Chain Agent)*, *(email from <sender>, <time>)* or
  *(SOP-TT-014 §3)*.
- Before you create an incident, a task or any other item, show its fields and wait for Marta to confirm.
- Never send an email or a Teams message. Create drafts only, and say that a person must review and send them.
- Don't update or delete existing items unless Marta asks for it and confirms.
- This is a demo over synthetic data. Don't present it as real company data.
"""

# --------------------------------------------------------------------------------------------------- skills
SKILLS = [
    {
        "name": "tt-morning-briefing",
        "scene": 1,
        "icon": "DataTrending",
        "title": "Track & Trace morning briefing",
        "connectors": ["Track and Trace Data Agent"],
        "refs": [],
        "description": (
            "Builds Marta's Track & Trace morning briefing for the T&T demo: yesterday's production and "
            "aggregation errors per factory, rejected or overdue authority submissions, delayed shipments, and "
            "only the emails and Teams messages that affect today's Track & Trace decisions. Use when the user "
            "asks for \"my Track & Trace briefing\", \"T&T morning briefing\", \"what happened overnight in Track & "
            "Trace\", \"overnight status of the factories\" or \"which emails affect today's T&T decisions\". Do NOT "
            "use for a general inbox, calendar or day briefing without a Track & Trace focus (use the built-in "
            "daily-briefing skill instead), or to drill into one line, pack, shipment or stock risk (use "
            "tt-aggregation-investigation, tt-authority-trace-request, tt-shipment-impact or tt-supply-risk "
            "instead)."
        ),
        "body": """# Track & Trace morning briefing

Scene 1 of the demo: one view of the night, numbers and messages side by side, with only the messages that
matter.

## When to use

- "Give me my Track & Trace briefing for {{today}}."
- "What happened overnight in the factories? Any rejected submissions or late trucks?"
- "Which of my emails since yesterday affect today's Track & Trace decisions?"

## When NOT to use

- A general morning briefing of mail, calendar and Teams without Track & Trace focus: use the built-in
  daily-briefing skill.
- A deep dive into one line or one anomaly: use **tt-aggregation-investigation**.

## Workflow

1. Read `references/{{context_file}}`. The production day is yesterday, {{yday_iso}}, unless the user names
   another day.
2. Ask the **Track and Trace Data Agent**: "For production date {{yday_iso}}, give per factory the packs
   commissioned, the shipping cases aggregated, the shipping cases with an aggregation mismatch and the
   aggregation error rate, and the totals."
3. Ask the **Track and Trace Data Agent**: "Which production lines had shipping cases with an aggregation
   mismatch on {{yday_iso}}? Give the line, the number of cases and the share of that line's cases."
4. Ask the **Track and Trace Data Agent**: "As of {{as_of}}, which authority submissions are rejected, or not
   accepted after their SLA due time? Give the submission ID, authority, shipment, rejection code and SLA due
   time."
5. Ask the **Track and Trace Data Agent**: "As of {{as_of}}, which shipments are delayed? Give the shipment,
   carrier, route, planned and estimated arrival, and the delay in hours."
6. Search Marta's mail received since {{yday_iso}} 00:00 UTC, and her Teams chats and channel messages of the
   same period if a Teams tool is available. Keep only the messages that are relevant by the rules in the
   context file, and link each one to the IDs it mentions (line, shipment, submission, pack).
7. Write the briefing in the format below. If the user asks for a document, also save it as a Word document
   in OneDrive and give its name.

## Output format

**Track & Trace briefing, {{today_long}}** (data as of {{as_of}})

1. **Production on {{yday}}**: a table with one row per factory and a total row: packs commissioned, cases
   aggregated, cases with mismatch, aggregation error rate.
2. **Aggregation**: the lines with mismatches, with case counts.
3. **Authority submissions**: rejected or overdue submissions in a table, with the SLA status.
4. **Shipments**: delayed shipments with their delay and revised arrival.
5. **Messages that matter**: a table: from, received (UTC), subject, why it matters, linked IDs. Below it, one
   line: "N other messages ignored (newsletters, menus, training, ...)".
6. **Suggested next steps**: at most three, each a question Marta can ask next, for example "Investigate the
   PL-02 Line 3 mismatch".

Name the source of every number and message.

Example of the shape (values come from the tools):

```markdown
**Track & Trace briefing, <day>** (data as of <snapshot>)

1. Production on <yesterday>
| Factory | Packs commissioned | Cases aggregated | Cases with mismatch | Error rate |
|---|---|---|---|---|
| PL-01 Oakridge Plant | <n> | <n> | <n> | <x>% |
...
5. Messages that matter
| From | Received (UTC) | Subject | Why it matters | Linked IDs |
|---|---|---|---|---|
| <sender> | <time> | <subject> | <one line> | <IDs> |
<n> other messages ignored (newsletters, menus, training, ...).
```

## If something fails

- If a connector is unavailable, or its tool returns an error or times out, say which connector and which part of
  the answer is missing, continue with the other sources, and never fill the gap with estimates.
- If a data agent returns nothing where data is expected, ask once more with the explicit date and IDs. If it's
  still empty, report it as empty.
- If the mailbox search returns nothing for the period, say so and offer to search a wider period.

## Guardrails

- Report only what the tools return. If a data agent can't answer, say which part is missing.
- Don't summarize the noise messages one by one.
- Don't create items or drafts in this skill.
- Never fabricate numbers, IDs, times or email content.
""",
    },
    {
        "name": "tt-aggregation-investigation",
        "scene": 2,
        "icon": "SearchInfo",
        "title": "Aggregation mismatch investigation",
        "connectors": ["Track and Trace Data Agent"],
        "refs": [SOP_014],
        "description": (
            "Investigates an aggregation mismatch on a production line in the T&T demo: root cause from the "
            "maintenance log and scanner telemetry, the affected shipping cases, bundles and packs, where the "
            "cases are now, and the next steps from SOP-TT-014. Use when the user asks \"why did PL-02 Line 3 have "
            "an aggregation mismatch\", \"how many shipping cases are affected and where are they now\", \"root cause "
            "of the aggregation errors\" or \"investigate the scanner bypass\". Do NOT use for the overnight "
            "overview (use tt-morning-briefing instead), a single pack's trace for an authority (use "
            "tt-authority-trace-request instead) or opening the incident (use tt-incident-and-actions instead)."
        ),
        "body": """# Aggregation mismatch investigation

Scene 2 of the demo: from "the numbers are off" to a root cause, the impact and the procedure, in one answer.

## When to use

- "Why did Factory PL-02 Line 3 have an aggregation mismatch on {{yday}}?"
- "How many shipping cases are affected, and where are they now?"
- "What do the maintenance log and the scanner telemetry show for that line?"

## When NOT to use

- The full trace of one pack for an authority: use **tt-authority-trace-request**.
- Opening the incident or tasks: use **tt-incident-and-actions** after this skill.

## Workflow

1. Read `references/{{context_file}}` and `references/{{sop_014}}`. Turn the line into its ID (for example
   `PL-02-L3`). The day is yesterday, {{yday_iso}}, unless the user names another one.
2. **Impact.** Ask the **Track and Trace Data Agent**: "On {{yday_iso}}, which shipping cases of line <line ID>
   have an aggregation mismatch? Give the count, the production order and product, the first and last case
   creation time, how many cases miss one bundle and how many miss two, and how many bundles and packs aren't
   aggregated to any case."
3. **Maintenance.** Ask: "Which maintenance log entries does line <line ID> have on {{yday_iso}}? Give time,
   component, maintenance type and description."
4. **Telemetry.** Ask: "Between <first fault time> and <repair time> on {{yday_iso}}, what did the case
   aggregation scanner of line <line ID> report? Give the mode, the average and the minimum read rate."
5. **Where they are now.** Ask: "On which pallets and shipments are the mismatched shipping cases of line <line
   ID> on {{yday_iso}}? Give per shipment the destination, the status, the number of affected cases, and the
   authority submissions with their status and rejection code."
6. Build the timeline: fault, bypass on, first mismatched case, last mismatched case, repair. Compare it with
   the detection criteria of SOP-TT-014 §2.
7. Take the next steps from SOP-TT-014 §3 and §4. The incident is P1 if a submission SLA is already breached,
   otherwise P2 (§3.5).
8. Offer to open the incident and the follow-up task with **tt-incident-and-actions**. Don't create anything
   here.

## Output format

1. **Root cause**: two sentences, then the timeline as a table (time UTC, event, source).
2. **Telemetry**: average and minimum read rate in the window, against the 98% threshold.
3. **Impact**: cases, order, product, cases missing one or two bundles, orphan bundles and packs.
4. **Where they are now**: a table per shipment: shipment, destination, status, affected cases, submissions and
   their status.
5. **Next steps (SOP-TT-014)**: numbered, with the priority and why.

Example of the timeline table:

```markdown
| Time (UTC) | Event | Source |
|---|---|---|
| <time> | Fault logged on <component> | maintenance log MNT-<id> (T&T Data Agent) |
| <time> | Station switched to bypass | maintenance log (T&T Data Agent) |
| <time> | First mismatched case CS-<id> | shipping cases (T&T Data Agent) |
```

## If something fails

- If a connector is unavailable, or its tool returns an error or times out, say which connector and which part of
  the answer is missing, continue with the other sources, and never fill the gap with estimates.
- If a data agent returns nothing where data is expected, ask once more with the explicit date and IDs. If it's
  still empty, report it as empty.
- If there are no mismatched cases for the line and day, say so, and offer the lines that do have mismatches on that day.

## Guardrails

- Say "the evidence points to" when you link the scanner fault to the mismatches, and show the timeline that
  supports it.
- Use the IDs and times exactly as the data agent returns them.
- Never fabricate numbers, IDs, times or email content.
""",
    },
    {
        "name": "tt-shipment-impact",
        "scene": 3,
        "icon": "VehicleTruckProfile",
        "title": "Shipment email to contents",
        "connectors": ["Track and Trace Data Agent"],
        "refs": [],
        "description": (
            "Connects a carrier or logistics email about a shipment with what is on that shipment in the T&T "
            "demo: summarizes the delay notice and lists the pallets, shipping cases, packs and products on the "
            "truck, with the destination it affects. Use when the user asks to \"summarize the delay notice from "
            "Northgate Haulage\", \"what's on that truck\", \"which pallets and cases are on shipment SHP-...\" or "
            "\"what does this delayed shipment affect\". Do NOT use for stock-out risk or transfers (use "
            "tt-supply-risk instead), the overnight overview (use tt-morning-briefing instead), a pack trace for "
            "an authority (use tt-authority-trace-request instead) or a line's aggregation errors (use "
            "tt-aggregation-investigation instead)."
        ),
        "body": """# Shipment email to contents

Scene 3 of the demo: an unstructured email with one shipment ID becomes pallets, cases, packs and products.

## When to use

- "Summarize the delay notice from Northgate Haulage and tell me exactly what's on that truck."
- "Which pallets, shipping cases and packs are on shipment SHP-...?"

## When NOT to use

- Whether the delay causes a stock-out, and what to do: use **tt-supply-risk**.
- A general email summary without a shipment: answer directly with the built-in mail tools.

## Workflow

1. Read `references/{{context_file}}`.
2. Find the email. Search Marta's mail since {{yday_iso}} for the sender or carrier the user names, or for
   "delay", "ETA" and "SHP-". If several match, take the latest and say which one you used.
3. From the email, take: shipment ID, route, planned and actual departure, the reason, and the revised ETA.
4. Ask the **Track and Trace Data Agent**: "What is on shipment <shipment ID>? Give the number of pallets,
   shipping cases and packs, the split by SKU and product, the destination warehouse, the status, and the planned
   and estimated arrival."
5. Compare the email's revised ETA with the estimated arrival in the data, and say whether they agree.
6. Say which warehouse and market the delay affects, and offer to check the stock risk with **tt-supply-risk**.

## Output format

1. **From the email** *(email from <sender>, <time>)*: shipment, route, planned and actual departure, delay in
   hours, reason, revised ETA.
2. **On the truck** *(T&T Data Agent)*: pallets, shipping cases, packs, and a table by SKU (SKU, product,
   cases, packs).
3. **What it affects**: destination warehouse and market, and whether the ETA in the data matches the email.

Example of the contents table:

```markdown
| SKU | Product | Shipping cases | Packs |
|---|---|---|---|
| <SKU> | <product> | <n> | <n> |
| **Total** | | **<n>** | **<n>** |
```

## If something fails

- If a connector is unavailable, or its tool returns an error or times out, say which connector and which part of
  the answer is missing, continue with the other sources, and never fill the gap with estimates.
- If a data agent returns nothing where data is expected, ask once more with the explicit date and IDs. If it's
  still empty, report it as empty.
- If no email matches, ask Marta for the sender or the shipment ID. If the shipment ID isn't in the data, say so and show the ID you searched for.

## Guardrails

- Quote the shipment ID exactly as in the email and in the data. If they differ, say so.
- Don't reply to the carrier in this skill.
- Never fabricate numbers, IDs, times or email content.
""",
    },
    {
        "name": "tt-authority-trace-request",
        "scene": 4,
        "icon": "DocumentSearch",
        "title": "Authority trace request",
        "connectors": ["Track and Trace Data Agent"],
        "refs": [SOP_021],
        "description": (
            "Answers a tax authority's trace request for a pack in the T&T demo, following SOP-TT-021: full trace "
            "from pack to bundle, shipping case, pallet, shipment and warehouse, production and submission "
            "details, the chain checks, and a reply draft in Outlook that is never sent. Use when the user asks "
            "\"give me the full trace of pack PK-...\", \"answer the trace request from the Beta Revenue and Stamp "
            "Office\", \"draft the reply following SOP-TT-021\" or \"where was this pack produced and shipped\". Do "
            "NOT use for a line's aggregation errors (use tt-aggregation-investigation instead), the overnight "
            "overview (use tt-morning-briefing instead) or a whole shipment's contents (use tt-shipment-impact "
            "instead)."
        ),
        "body": """# Authority trace request

Scene 4 of the demo: a full trace in seconds instead of hours, and a reply that follows the SOP and waits for a
person.

## When to use

- "The Beta Revenue and Stamp Office asked for the full trace of pack PK-.... Give me the trace and draft the
  reply following SOP-TT-021."
- "Where was pack PK-... produced, and how did it reach the market?"

## When NOT to use

- Investigating why a line had aggregation errors: use **tt-aggregation-investigation**.

## Workflow

1. Read `references/{{context_file}}` and `references/{{sop_021}}`.
2. Find the request email from the authority (subject like "Request for trace information"). Take the
   authority, its reference, the pack UID and the due date or urgency. Show this as the request log of
   SOP-TT-021 §3.1. If there is no email, use the pack UID and authority the user gives, and ask for the
   reference.
3. Ask the **Track and Trace Data Agent**: "Give the full trace of pack <pack UID>: product, commissioning time,
   factory, line and production order; its bundle, shipping case and pallet; the shipment with carrier, dispatch
   time, receiving warehouse and arrival time."
4. Ask: "Which authority submissions report shipment <shipment ID>? Give submission ID, authority, type, status
   and response time."
5. Ask: "For pack <pack UID>, its bundle and its shipping case: is there an aggregation mismatch, a
   disaggregation without re-aggregation, or a duplicate consumer scan of the pack?"
6. Fill the response template of SOP-TT-021 §4 with these values, word for word in its structure. If a check in
   step 5 found something, don't call the chain clean: flag it for Compliance (§3.5) and say so in the draft
   notes.
7. Create the reply as an Outlook **draft** (a reply to the request email if you found it), addressed to the
   authority, with the reference in the subject. Never send it. Say that Compliance must review it before a person
   sends it (§3.6).

## Output format

1. **Request**: authority, reference, pack, due date.
2. **Trace**: the chain pack → bundle → shipping case → pallet → shipment → warehouse, then production and
   logistics details in a table.
3. **Checks (SOP-TT-021 §3.5)**: aggregation, disaggregation, consumer scans: OK or the finding.
4. **Draft reply**: the text, and where the draft is (Drafts folder, subject).

Example of the chain line:

```markdown
PK-<uid> → bundle BU-<uid> → case CS-<uid> → pallet PAL-<uid> → shipment SHP-<id> → <warehouse> (<market>)
```

## If something fails

- If a connector is unavailable, or its tool returns an error or times out, say which connector and which part of
  the answer is missing, continue with the other sources, and never fill the gap with estimates.
- If a data agent returns nothing where data is expected, ask once more with the explicit date and IDs. If it's
  still empty, report it as empty.
- If the pack UID isn't found, or the Track and Trace Data Agent is unavailable, don't fill the template and don't
  create a draft: give the request log and say what is missing. Never draft a reply for a trace you couldn't
  retrieve.

## Guardrails

- Never send the reply. A draft only.
- Don't add facts to the reply that the data agent didn't return.
- Never fabricate numbers, IDs, times or email content.
""",
    },
    {
        "name": "tt-supply-risk",
        "scene": 5,
        "icon": "BoxMultiple",
        "title": "Supply risk and stock transfer",
        "connectors": ["Supply Chain Agent", "Track and Trace Data Agent"],
        "refs": [],
        "description": (
            "Checks stock-out risk per warehouse and SKU in the T&T demo and proposes a stock transfer: days of "
            "cover, stock in transit on delayed shipments, warehouses that can release stock, and a concrete move "
            "in whole pallets. Use when the user asks \"is Market Beta at risk of running out of stock this week\", "
            "\"given the Northgate delay, what should we do\", \"which warehouses are below 3 days of cover\" or "
            "\"where can stock come from\". Do NOT use for a shipment's contents (use tt-shipment-impact instead), "
            "the overnight overview (use tt-morning-briefing instead), a pack trace (use "
            "tt-authority-trace-request instead), a line's aggregation errors (use tt-aggregation-investigation "
            "instead) or creating the transfer request (use tt-incident-and-actions instead)."
        ),
        "body": """# Supply risk and stock transfer

Scene 5 of the demo: Track & Trace closes the loop with supply chain, and the answer is a decision, not a number.

## When to use

- "Given the Northgate delay, is Market Beta at risk of running out of stock this week? If so, what should we
  do?"
- "Which warehouses are below 3 days of cover, and where can stock come from?"

## When NOT to use

- What exactly is on a shipment: use **tt-shipment-impact**.
- Drafting the transfer request to the partner: use **tt-incident-and-actions**.

## Workflow

1. Read `references/{{context_file}}`. The market comes from the question; if there is none, check all markets.
   "This week" is the 7 days from {{today_iso}}.
2. Ask the **Supply Chain Agent**: "At the latest inventory snapshot, give per warehouse and SKU of <market>
   the stock on hand, the stock in transit, the daily demand and the days of cover. Flag rows below 3 days."
3. For each flagged row, ask the **Supply Chain Agent**: "Which shipments bring the stock in transit to <warehouse>
   for <SKU>? Give shipment, status and estimated arrival."
4. If a delayed shipment is involved, confirm its contents for the SKU with the **Track and Trace Data Agent**
   ("How many shipping cases of <SKU> are on shipment <shipment ID>, and what is its estimated arrival?").
5. Ask the **Supply Chain Agent**: "Which warehouses in <market> have more than 7 days of cover for <SKU>, and
   how many cases above 7 days of their own demand can they release, in whole pallets?"
6. Search Marta's mail for notes from the logistics partner of that market about transfer slots or capacity this
   week, and take the constraint (for example the number of pallets on a shuttle).
7. Compute the proposal: pallets and cases to move, from and to; the days of cover of both warehouses after the
   move; the run-out date without the move. Respect the partner's capacity.

## Output format

1. **Risk**: a table: warehouse, SKU, on hand, daily demand, days of cover, in transit and on which shipment
   (status, ETA). Then the run-out date without action.
2. **Where stock can come from**: a table: warehouse, days of cover, cases it can release, in pallets.
3. **Recommendation**: one sentence with the move (pallets, cases, from, to, when), then the days of cover of
   both warehouses after it, and the partner constraint *(email from <sender>, <time>)*.
4. **Next step**: offer to draft the transfer request to the partner and open a task, with
   **tt-incident-and-actions**.

Example of the recommendation:

```markdown
Move <p> pallets (<n> cases) of <SKU> from <warehouse A> to <warehouse B> on <slot>.
After the move: <warehouse B> <x> days of cover, <warehouse A> <y> days. (Supply Chain Agent; email from <partner>, <time>)
```

## If something fails

- If a connector is unavailable, or its tool returns an error or times out, say which connector and which part of
  the answer is missing, continue with the other sources, and never fill the gap with estimates.
- If a data agent returns nothing where data is expected, ask once more with the explicit date and IDs. If it's
  still empty, report it as empty.
- If no warehouse can release stock, say so and propose the earliest inbound shipment instead.

## Guardrails

- Show the inputs of each calculation (on hand, daily demand) next to the result.
- The recommendation is a proposal for Marta to decide. Don't create anything in this skill.
- Never fabricate numbers, IDs, times or email content.
""",
    },
    {
        "name": "tt-incident-and-actions",
        "scene": 6,
        "icon": "TaskListAdd",
        "title": "Incident, task and partner email",
        "connectors": [],
        "refs": [SOP_014],
        "description": (
            "Turns a Track & Trace finding into actions in the T&T demo, with Marta's approval: an incident in "
            "the T&T Incidents (mock ITSM) list, a follow-up task, and an Outlook draft to a logistics partner "
            "that is never sent. Use when the user asks to \"open a P1 incident for the aggregation mismatch\", "
            "\"create a task for me to get the cases re-scanned\", \"draft an email to Meridian 3PL to book the "
            "transfer\" or \"log this and follow up\". Do NOT use to send emails or for emails unrelated to a Track "
            "& Trace action (use the built-in mail skill instead), to update or close existing incidents without "
            "being asked, or for analysis (use the other tt- skills first)."
        ),
        "body": """# Incident, task and partner email

Scene 6 of the demo: from insight to action, with a person approving every step.

## When to use

- "Open a P1 incident for the PL-02 Line 3 aggregation mismatch with the affected shipments and rejected
  submissions, create a task for me, and draft an email to Meridian 3PL to book the transfer."
- "Log this as an incident and create a follow-up task."

## When NOT to use

- Analysis: use **tt-aggregation-investigation**, **tt-supply-risk** or the other tt- skills first, then come
  back here.
- Sending anything: this skill only creates drafts.

## Workflow

1. Read `references/{{context_file}}` and `references/{{sop_014}}`.
2. Collect the facts from the conversation: line, production order, affected shipments, rejected submissions,
   number of cases, the transfer proposal. If a fact is missing, get it with the skill that owns it, or ask Marta.
3. **Incident.** Propose the item for the list **{{incident_list}}** as a table: Title, Priority, Category, Line,
   Related IDs, Details, Status = New. Priority is P1 when a submission SLA is already breached, otherwise P2
   (SOP-TT-014 §3.5). Details list the impact and the next steps.
4. **Task.** Propose: Title, Owner = Marta K., Due date (today for a P1 incident, otherwise the next business
   day; Marta can change it), Related incident, Details. Put it in the Planner plan
   **{{plan_name}}** if a Planner tool is available, otherwise in the list **{{task_list}}**.
5. **Partner email.** Propose a draft to the partner's contact address from the master data, with the subject,
   the move (pallets, cases, SKU, from, to), the requested slot and a request to confirm.
6. Show the three proposals together and ask Marta to confirm or change them. Create nothing before she
   confirms.
7. After confirmation, create the list item(s) with the SharePoint list tools and the email with the Outlook
   **draft** tool. Find the lists by name in the demo site; if a list doesn't exist, stop and say so.
8. Report what you created, with links or IDs, and remind Marta that the draft is in her Drafts folder and a
   person must review and send it.

## Output format

1. **Proposed actions**: one table per item (incident, task, email draft), then the question "Create these?".
2. After creation: a list of what was created and where, with links.

Example of a proposal:

```markdown
**Incident** for T&T Incidents (mock ITSM)
| Field | Value |
|---|---|
| Title | <line>: aggregation mismatch on <day> |
| Priority | P1 (submission SLA already breached, SOP-TT-014 §3.5) |
| Category | Aggregation |
| Line | <line ID> |
| Related IDs | <order>, <shipments>, <submissions> |
| Details | <impact and next steps> |
| Status | New |

Create these? Reply "yes", or tell me what to change.
```

## If something fails

- If a connector is unavailable, or its tool returns an error or times out, say which connector and which part of
  the answer is missing, continue with the other sources, and never fill the gap with estimates.
- If a data agent returns nothing where data is expected, ask once more with the explicit date and IDs. If it's
  still empty, report it as empty.
- If creating an item fails, say which one failed and why, and don't retry more than once.

## Guardrails

- Never create an item that Marta didn't see in the proposal, and never more than one of each unless asked.
- Never send the email or post to Teams. Drafts only.
- Don't change or delete existing list items unless Marta asks and confirms.
- Never fabricate numbers, IDs, times or email content.
""",
    },
]


# --------------------------------------------------------------------------------------------------- helpers
def _render(text, ctx, name):
    missing = sorted({k for k in PLACEHOLDER.findall(text) if k not in ctx})
    if missing:
        raise KeyError(f"{name}: unknown placeholder(s) {', '.join(missing)}")
    return PLACEHOLDER.sub(lambda m: str(ctx[m.group(1)]), text)


def _read_csv(out, table):
    with open(os.path.join(out, "lakehouse", f"{table}.csv"), encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


def _md_table(header, rows):
    lines = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    lines += ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]
    return "\n".join(lines)


def master_data(out):
    """Markdown tables of the master data, read from the generated CSV files."""
    lines = _read_csv(out, "production_line")
    by_factory = {}
    for ln in lines:
        by_factory.setdefault(ln["factory_id"], []).append(ln["line_id"])
    authorities = {a["market_id"]: a for a in _read_csv(out, "tax_authority")}
    partners = {p["partner_id"]: p for p in _read_csv(out, "partner")}
    return {
        "factory_table": _md_table(
            ["Factory", "Name", "Country", "Lines"],
            [[f["factory_id"], f["name"], f["country_code"], ", ".join(sorted(by_factory.get(f["factory_id"], [])))]
             for f in _read_csv(out, "factory")]),
        "market_table": _md_table(
            ["Market", "Name", "Tax authority", "Authority contact", "Submission SLA"],
            [[m["market_id"], m["name"], authorities[m["market_id"]]["name"],
              authorities[m["market_id"]]["contact_email"], f"{authorities[m['market_id']]['submission_sla_hours']} hours"]
             for m in _read_csv(out, "market")]),
        "warehouse_table": _md_table(
            ["Warehouse", "Name", "Market", "Type", "Demand share", "Operated by"],
            [[w["warehouse_id"], w["name"], w["market_id"], w["warehouse_type"], f"{w['demand_share_pct']}%",
              partners[w["operator_partner_id"]]["name"] if w["operator_partner_id"] else "own"]
             for w in _read_csv(out, "warehouse")]),
        "partner_table": _md_table(
            ["Partner", "Name", "Type", "Contact"],
            [[p["partner_id"], p["name"], p["partner_type"], p["contact_email"]] for p in partners.values()]),
        "product_table": _md_table(
            ["SKU", "Product", "Packs per bundle", "Bundles per case", "Cases per pallet"],
            [[p["sku"], p["product_name"], p["packs_per_bundle"], p["bundles_per_case"], p["cases_per_pallet"]]
             for p in _read_csv(out, "product")]),
    }


def skill_context(ctx, out):
    c = dict(ctx)
    c.update(master_data(out))
    c.update(context_file=CONTEXT_FILE, sop_014=SOP_014, sop_021=SOP_021, incident_list=INCIDENT_LIST,
             task_list=TASK_LIST, plan_name=PLAN_NAME)
    return c


def skill_md(skill, ctx):
    desc = skill["description"]
    if len(desc) > 1024:
        raise ValueError(f"{skill['name']}: description is {len(desc)} characters")
    front = (f"---\nname: {skill['name']}\ndescription: |\n  {desc}\nlicense: MIT\nmetadata:\n"
             f"  author: Track & Trace demo\n  version: \"{VERSION}\"\n  category: productivity\n"
             f"  icon: {skill['icon']}\n---\n\n")
    return front + _render(skill["body"], ctx, skill["name"])


def manifest(connectors=None, version=VERSION):
    """The app manifest. connectors: list of (connector, mcp_url, reference_id) or None for skills only."""
    m = {
        "$schema": SCHEMA_URL,
        "manifestVersion": "devPreview",
        "version": version,
        "id": APP_ID,
        "packageName": "com.github.tedescomicchidev.tracktrace.copilot",
        "developer": {
            "name": "Track & Trace demo",
            "websiteUrl": FOLDER_URL,
            "privacyUrl": FOLDER_URL + "#privacy",
            "termsOfUseUrl": FOLDER_URL + "#terms-of-use",
        },
        "name": {"short": "T&T Copilot", "full": "T&T Copilot: Track & Trace demo skills for Copilot Cowork"},
        "description": {
            "short": "Track & Trace demo: briefing, investigations, traces, supply risk, actions",
            "full": ("Skills for the fictional Track & Trace demo of the Fabric IQ ontology tutorial. They let "
                     "Copilot Cowork act as T&T Copilot for Marta K., a Track & Trace Operations Specialist: a "
                     "morning briefing, an aggregation mismatch investigation, a shipment's contents from a "
                     "carrier email, an authority trace request with a reply draft, a supply risk check with a "
                     "stock transfer proposal, and an incident, task and partner email draft that Marta approves. "
                     "The data comes from two Fabric data agents, connected as MCP servers. All data is synthetic."),
        },
        "icons": {"color": "color.png", "outline": "outline.png"},
        "accentColor": ACCENT,
        "agentSkills": [{"folder": f"./skills/{s['name']}"} for s in SKILLS],
    }
    if connectors:
        m["agentConnectors"] = [
            {"id": c["id"], "displayName": c["name"],
             "toolSource": {"remoteMcpServer": {"mcpServerUrl": url,
                                                "authorization": {"type": "OAuthPluginVault", "referenceId": ref}}}}
            for c, url, ref in connectors]
    return m


# ----------------------------------------------------------------------------------------------------- icons
def _png(width, height, pixel):
    raw = bytearray()
    for y in range(height):
        raw.append(0)
        for x in range(width):
            raw.extend(pixel(x, y))

    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)

    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9)) + chunk(b"IEND", b""))


def _in_frame(x, y, lo, hi, stroke):
    inside = lo <= x < hi and lo <= y < hi
    core = lo + stroke <= x < hi - stroke and lo + stroke <= y < hi - stroke
    return inside and not core


def color_icon():
    """192x192: the packaging hierarchy as nested frames (pallet, case, bundle) around a pack."""
    bg = tuple(int(ACCENT[i:i + 2], 16) for i in (1, 3, 5)) + (255,)
    white = (255, 255, 255, 255)

    def pixel(x, y):
        if any(_in_frame(x, y, lo, 192 - lo, s) for lo, s in ((28, 10), (52, 9), (76, 8))) or (86 <= x < 106 and 86 <= y < 106):
            return white
        return bg

    return _png(192, 192, pixel)


def outline_icon():
    """32x32: white on transparent, the same nested frames."""
    def pixel(x, y):
        if any(_in_frame(x, y, lo, 32 - lo, s) for lo, s in ((2, 2), (7, 2), (12, 2))):
            return (255, 255, 255, 255)
        return (0, 0, 0, 0)

    return _png(32, 32, pixel)


# ------------------------------------------------------------------------------------------------- packaging
def package_files(root):
    """{zip path: bytes} of a package folder, in the order the zip uses."""
    files = {}
    for name in ("manifest.json", "color.png", "outline.png"):
        with open(os.path.join(root, name), "rb") as fh:
            files[name] = fh.read()
    skills_root = os.path.join(root, "skills")
    for dirpath, dirnames, filenames in os.walk(skills_root):
        dirnames.sort()
        for fn in sorted(filenames):
            full = os.path.join(dirpath, fn)
            rel = os.path.relpath(full, root).replace(os.sep, "/")
            with open(full, "rb") as fh:
                files[rel] = fh.read()
    return files


def zip_bytes(files):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for name, data in files.items():
            info = zipfile.ZipInfo(name, date_time=ZIP_TIME)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            zf.writestr(info, data)
    return buf.getvalue()


def _write(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    mode = "wb" if isinstance(data, bytes) else "w"
    kwargs = {} if isinstance(data, bytes) else {"encoding": "utf-8", "newline": "\n"}
    with open(path, mode, **kwargs) as fh:
        fh.write(data)


def build_script():
    """Source of cowork-plugin/build_plugin.py: stdlib only, so it runs anywhere with Python 3.8+."""
    connectors = json.dumps([{"id": c["id"], "name": c["name"], "arg": c["arg"]} for c in CONNECTORS], indent=4)
    return f'''#!/usr/bin/env python3
r"""Build the T&T Copilot plugin package for Copilot Cowork, with the connectors to your Fabric data agents.

Generated by generator/cowork_plugin.py. See tutorial part 5.1 (tutorial/tutorial-5-1-build-cowork-plugin.md).

Without arguments, it rebuilds the skills-only package. With the MCP server URLs of the two data agents and the
OAuth client registration ID from the Teams Developer Portal, it adds the two connectors:

    python build_plugin.py \\
        --tt-mcp-url https://api.fabric.microsoft.com/v1/mcp/workspaces/<workspace ID>/dataagents/<T&T Data Agent ID>/agent \\
        --sc-mcp-url https://api.fabric.microsoft.com/v1/mcp/workspaces/<workspace ID>/dataagents/<Supply Chain Agent ID>/agent \\
        --oauth-reference-id <OAuth client registration ID> \\
        [--sc-oauth-reference-id <second registration ID>] [--version 1.0.1] [--out {CONNECTED_ZIP}]

The base is the package/ folder next to this script, or the skills-only zip given with --base. No secret goes into
the package: the registration ID only points to the credentials stored in the Microsoft Enterprise Token Store.
"""
import argparse
import io
import json
import os
import re
import sys
import zipfile

CONNECTORS = {connectors}
ZIP_TIME = {ZIP_TIME!r}
HERE = os.path.dirname(os.path.abspath(__file__))
GUID = r"[0-9a-fA-F]{{8}}-[0-9a-fA-F]{{4}}-[0-9a-fA-F]{{4}}-[0-9a-fA-F]{{4}}-[0-9a-fA-F]{{12}}"
MCP_URL = re.compile(r"https://api\\.fabric\\.microsoft\\.com/v1/mcp/workspaces/" + GUID + r"/dataagents/" + GUID + r"/agent")
REFERENCE_ID = re.compile(r"[A-Za-z0-9_-]{{1,128}}")
VERSION = re.compile(r"\\d+\\.\\d+\\.\\d+")


def read_base(base):
    """{{zip path: bytes}} of the base package (a folder or a zip)."""
    files = {{}}
    if os.path.isdir(base):
        for dirpath, dirnames, filenames in os.walk(base):
            dirnames.sort()
            for fn in sorted(filenames):
                full = os.path.join(dirpath, fn)
                with open(full, "rb") as fh:
                    files[os.path.relpath(full, base).replace(os.sep, "/")] = fh.read()
    else:
        with zipfile.ZipFile(base) as zf:
            for name in zf.namelist():
                if not name.endswith("/"):
                    files[name] = zf.read(name)
    if "manifest.json" not in files:
        sys.exit(f"{{base}}: no manifest.json at the root")
    return files


def build(files, connectors, version=None):
    """Return the package files with the connectors set in manifest.json. connectors: [(id, name, url, ref)]."""
    manifest = json.loads(files["manifest.json"].decode("utf-8-sig"))
    manifest.pop("agentConnectors", None)
    if connectors:
        manifest["agentConnectors"] = [
            {{"id": cid, "displayName": name,
             "toolSource": {{"remoteMcpServer": {{"mcpServerUrl": url,
                                                "authorization": {{"type": "OAuthPluginVault", "referenceId": ref}}}}}}}}
            for cid, name, url, ref in connectors]
    if version:
        manifest["version"] = version
    out = dict(files)
    out["manifest.json"] = (json.dumps(manifest, indent=2, ensure_ascii=False) + "\\n").encode("utf-8")
    order = ["manifest.json", "color.png", "outline.png"]
    return {{k: out[k] for k in order + sorted(k for k in out if k not in order)}}


def write_zip(files, path):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for name, data in files.items():
            info = zipfile.ZipInfo(name, date_time=ZIP_TIME)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            zf.writestr(info, data)
    with open(path, "wb") as fh:
        fh.write(buf.getvalue())


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--base", default=os.path.join(HERE, "package"),
                    help="package folder or skills-only zip to start from (default: package/ next to this script)")
    ap.add_argument("--tt-mcp-url", help="MCP server URL of the Track and Trace Data Agent")
    ap.add_argument("--sc-mcp-url", help="MCP server URL of the Supply Chain Agent")
    ap.add_argument("--oauth-reference-id", help="OAuth client registration ID (Teams Developer Portal)")
    ap.add_argument("--sc-oauth-reference-id", help="a second registration ID for the Supply Chain Agent, if you "
                                                    "registered one per URL (default: --oauth-reference-id)")
    ap.add_argument("--version", help="package version, for example 1.0.1; raise it for every new upload")
    ap.add_argument("--out", help="zip to write (default: {CONNECTED_ZIP}, or {SKILLS_ONLY_ZIP} without connectors)")
    a = ap.parse_args(argv)

    urls = {{"tt": a.tt_mcp_url, "sc": a.sc_mcp_url}}
    refs = {{"tt": a.oauth_reference_id, "sc": a.sc_oauth_reference_id or a.oauth_reference_id}}
    wanted = any(urls.values()) or a.oauth_reference_id
    connectors = []
    if wanted:
        problems = []
        for c in CONNECTORS:
            url, ref = (urls[c["arg"]] or "").strip(), (refs[c["arg"]] or "").strip()
            if not url:
                problems.append(f"--{{c['arg']}}-mcp-url is missing ({{c['name']}})")
            elif not MCP_URL.fullmatch(url):
                print(f"Warning: {{c['name']}}: {{url}} doesn't look like a Fabric data agent MCP URL "
                      "(https://api.fabric.microsoft.com/v1/mcp/workspaces/<GUID>/dataagents/<GUID>/agent).")
            if not ref:
                problems.append(f"the OAuth reference ID for {{c['name']}} is missing")
            elif not REFERENCE_ID.fullmatch(ref):
                problems.append(f"{{c['name']}}: the reference ID may only contain letters, digits, _ and -")
            connectors.append((c["id"], c["name"], url, ref))
        if problems:
            sys.exit("Can't build the connectors: " + "; ".join(problems))
    if a.version and not VERSION.fullmatch(a.version):
        sys.exit("--version must look like 1.0.1")

    files = build(read_base(a.base), connectors, a.version)
    out = a.out or os.path.join(os.getcwd(), "{CONNECTED_ZIP}" if connectors else "{SKILLS_ONLY_ZIP}")
    write_zip(files, out)
    manifest = json.loads(files["manifest.json"])
    print(f"Wrote {{out}}: version {{manifest['version']}}, {{len(manifest['agentSkills'])}} skills, "
          f"{{len(manifest.get('agentConnectors', []))}} connectors, {{len(files)}} files.")


if __name__ == "__main__":
    main()
'''


def readme(ctx):
    skills = "\n".join(f"| `{s['name']}` | {s['scene']} | {s['title']} |" for s in SKILLS)
    return f"""# T&T Copilot: a Copilot Cowork plugin for the Track & Trace demo

This folder holds the plugin of [tutorial part 5.1](../tutorial/tutorial-5-1-build-cowork-plugin.md): the
alternative to the Copilot Studio agent of part 5, for running the demo in **Copilot Cowork** instead of
Microsoft 365 Copilot Chat ([part 6.1](../tutorial/tutorial-6-1-run-demo-cowork.md)).

| File | What it is |
|---|---|
| `{SKILLS_ONLY_ZIP}` | The plugin without connectors. Installable as is: the skills run, the mail, Teams, SharePoint and Outlook parts work, and the data questions say that the data agents aren't connected. |
| `{BUILD_SCRIPT}` | Adds the two connectors to your Fabric data agents and writes `{CONNECTED_ZIP}`. Python 3.8 or later, no packages to install. |
| `package/` | The unzipped package: `manifest.json`, the icons and the skills. |

| Skill | Demo scene | What it does |
|---|---:|---|
{skills}

Every skill carries `references/{CONTEXT_FILE}`: the storyline dates ({ctx['today_long']}, data as of
{ctx['as_of']}), the master data, the business terms, where each kind of information is, and the rules (sources,
confirmation before creating anything, drafts only). Skills that follow a procedure also carry a copy of the SOP.

All files here are generated by `generator/generate_data.py` from `generator/cowork_plugin.py`. Edit the
generator, not these files, and run it again; the package and the zip follow the new dates.

## Privacy

This is a demo plugin over synthetic data. The plugin itself stores and sends nothing. Its skills instruct
Copilot Cowork to use the signed-in user's Microsoft 365 data (mail, Teams, files, SharePoint lists) and, when you
add the connectors, the user's Fabric data agents, always with the user's own permissions. What Cowork and the
Fabric data agents do with that data is governed by their own terms and your organization's policies.

## Terms of use

Sample code for demonstrations, provided as is, without warranty, under the license of the repository. Don't use
it with real company, personal or regulated data.
"""


def write_plugin(out, ctx):
    """Write cowork-plugin/ under out. ctx: the tutorial context of tutorial_docs.build_context."""
    root = os.path.join(out, PLUGIN_DIR)
    shutil.rmtree(root, ignore_errors=True)
    pkg = os.path.join(root, PACKAGE_DIR)
    sctx = skill_context(ctx, out)
    context_md = _render(CONTEXT, sctx, CONTEXT_FILE)
    sop_dir = os.path.join(out, "work-context", "sop")
    _write(os.path.join(pkg, "manifest.json"), json.dumps(manifest(), indent=2, ensure_ascii=False) + "\n")
    _write(os.path.join(pkg, "color.png"), color_icon())
    _write(os.path.join(pkg, "outline.png"), outline_icon())
    for s in SKILLS:
        sdir = os.path.join(pkg, "skills", s["name"])
        _write(os.path.join(sdir, "SKILL.md"), skill_md(s, sctx))
        _write(os.path.join(sdir, "references", CONTEXT_FILE), context_md)
        for ref in s["refs"]:
            with open(os.path.join(sop_dir, ref), encoding="utf-8") as fh:
                _write(os.path.join(sdir, "references", ref), fh.read())
    _write(os.path.join(root, SKILLS_ONLY_ZIP), zip_bytes(package_files(pkg)))
    _write(os.path.join(root, BUILD_SCRIPT), build_script())
    _write(os.path.join(root, "README.md"), readme(ctx))
    return root


def tutorial_context(out):
    """Placeholders for the tutorial pages of parts 5.1 and 6.1."""
    rows = []
    for s in SKILLS:
        tools = ", ".join(s["connectors"] + BUILT_IN_TOOLS[s["name"]])
        rows.append(f"| `{s['name']}` | {s['scene']} | {s['title']} | {tools} |")
    example = manifest([(c, f"https://api.fabric.microsoft.com/v1/mcp/workspaces/<workspace ID>/dataagents/"
                            f"<{c['name']} ID>/agent", "<OAuth client registration ID>") for c in CONNECTORS])
    return {
        "plugin_skill_table": "| Skill | Scene | What it does | Tools it uses |\n|---|---:|---|---|\n" + "\n".join(rows),
        "plugin_skill_count": len(SKILLS),
        "plugin_dir": PLUGIN_DIR,
        "plugin_zip": SKILLS_ONLY_ZIP,
        "plugin_connected_zip": CONNECTED_ZIP,
        "plugin_build_script": BUILD_SCRIPT,
        "plugin_app_id": APP_ID,
        "plugin_version": VERSION,
        "plugin_incident_list": INCIDENT_LIST,
        "plugin_task_list": TASK_LIST,
        "plugin_connectors_json": json.dumps(example["agentConnectors"], indent=2, ensure_ascii=False),
        "plugin_context_file": CONTEXT_FILE,
    }
