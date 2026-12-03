# Track & Trace ontology tutorial part 6.1: Run the demo in Copilot Cowork

This is the demo script of [part 6](tutorial-6-run-the-demo.md) for **Copilot Cowork**, with the T&T Copilot
plugin of [part 5.1](tutorial-5-1-build-cowork-plugin.md) instead of the Copilot Studio agent. The storyline, the
data and the expected answers are the same. What changes is how the work happens on screen: in Cowork, each
scene runs a skill that shows its plan and steps, calls the data agents and Microsoft 365, produces results you
can keep as files, and asks for approval before it writes anything.

Show finished results; don't build anything live. Parts 0 to 5.1 are the preparation.

## What the Cowork variant demonstrates

The five takeaways of [part 0](tutorial-0-introduction.md#what-the-audience-should-leave-with) stay the same:
(1) Fabric data agents over Track & Trace data, (2) semantic business context, (3) Copilot as the UI for
composable agents, (4) Track & Trace connected with supply chain and work context, (5) AI that supports
decisions. Cowork adds three points you can make on top of them:

| Cowork point | What the audience sees | Scenes |
|---|---|---|
| **A. Expertise is packaged and shared.** A procedure such as SOP-TT-021 becomes a skill: a reusable workflow with its own steps, output format and rules, installed as one plugin and shared with the team | The skill name in each answer; the plugin detail page with its skills and connectors | 2, 4, 7 |
| **B. Copilot does the work, not only the answer.** Cowork plans several steps, calls several sources in one task, and leaves results behind: a Word briefing, a draft, list items | The step list while a scene runs; the files and items it created | 1, 4, 6 |
| **C. The person stays in control.** Cowork asks before it creates or changes anything, and the skills never send | The approval prompts in scene 6; the draft in the Drafts folder | 4, 6 |

## Before you start

- **Plugin and sign-in.** The plugin is installed, and the demo user has signed in to both connectors (part 5.1,
  step 5).
- **Dates.** The skills fix "today" to {{today}} and "yesterday" to {{yday}}, so the short prompts below work on
  any day.
- **Warm up.** About ten minutes before the session, ask each data agent one question in a Cowork conversation,
  and start a new conversation for the demo.
- **Browser tabs, in this order:** Cowork; the graph path from
  [part 3](tutorial-3-explore-ontology.md#explore-the-graph) (query 1); the ontology canvas; the
  *{{plugin_incident_list}}* and *{{plugin_task_list}}* lists; the demo user's Outlook.
- **Backup.** Take a screenshot of every expected answer during the last rehearsal.
- **Reset.** After each rehearsal, delete the list items, the drafts and the files the demo created, and start a
  new conversation.

## Timing

| Segment | Minutes | Takeaways | Cowork points |
|---|---:|---|---|
| Opening | 2 | | |
| Scene 1: Morning briefing | 5 | 3, 4 | B |
| Scene 2: Anomaly drill-down | 5 | 1, 2 | A |
| Scene 3: Relevant email surfaced | 3 | 4 | |
| Scene 4: Authority request | 4 | 1, 5 | A, B, C |
| Scene 5: Close the loop with supply chain | 5 | 4, 5 | |
| Scene 6: Action | 4 | 3, 5 | B, C |
| Closing | 3 | all | all |
| Scene 7: Governance teaser (optional) | +2 | 3 | A |

## Opening (2 minutes)

As in [part 6](tutorial-6-run-the-demo.md#opening-2-minutes). Add one sentence: "Marta works in Copilot Cowork.
Her team's Track & Trace know-how, the procedures and the way to read the data, is installed as one plugin. The
data comes from two Fabric data agents."

## Scene 1: 08:00 Morning briefing (5 minutes)

**Prompt:**

> Good morning. Give me my Track & Trace briefing for {{today}}, and save it as a Word document.

**Skill:** `tt-morning-briefing`. Point at the steps Cowork shows: four questions to the T&T Data Agent, then the
mailbox.

**Expected answer:**

- Production on {{yday}}: {{packs_total}} packs commissioned.

{{kpi_table}}

- {{s1_cases}} shipping cases with an aggregation mismatch, all on {{s1_line}} ({{s1_line_rate}} of that line's
  cases).
- {{s3_subs}} rejected by Market Gamma for missing aggregation data, both past the {{s3_sla}}-hour SLA.
- `{{s2_ship}}` to {{s2_wh_name}} is {{s2_delay}} hours late, with an estimated arrival of {{s2_eta}}.
- The {{email_relevant}} relevant emails out of {{email_count}}, and one line saying that the {{email_noise}} others
  were ignored.
- A Word document with the briefing in OneDrive.

**Say:** "Copilot didn't summarize {{email_count}} emails. It picked the {{email_relevant}} that touch a Track &
Trace decision, put them next to the numbers, and left me a document I can forward."

**Optional, if scheduled tasks are available in your Cowork:** *Run this briefing every weekday at 07:30 and save
it to my OneDrive.* Then say: "Tomorrow, this is waiting for Marta when she arrives." Delete the schedule after
the demo.

**Fallback:** ask the data part and the email part as two prompts, or name the skill: *Use tt-morning-briefing.*

## Scene 2: 08:15 Anomaly drill-down (5 minutes)

**Prompt:**

> Why did Factory PL-02 Line 3 have an aggregation mismatch on {{yday}}? How many shipping cases are affected,
> and where are they now?

**Skill:** `tt-aggregation-investigation`, which carries SOP-TT-014.

**Expected answer:**

- **Root cause:** the case aggregation scanner (camera 2) on {{s1_line}}. Fault at {{s1_fault}} UTC, bypass at
  {{s1_bypass}}, repaired at {{s1_repair}}. First mismatched case at {{s1_first}}, last at {{s1_last}}, as a
  timeline table.
- **Telemetry:** {{s1_read_avg}} average read rate in bypass, as low as {{s1_read_min}}, against 98%.
- **Impact:** {{s1_cases}} cases of order `{{s1_order}}` ({{s1_product}} for Market Gamma). {{s1_miss1}} miss one
  bundle and {{s1_miss2}} miss two. {{s1_bundles}} bundles, with {{s1_packs}} packs, aren't linked to any case.
- **Where they are:** {{s1_ships}}.
- **Next steps** from SOP-TT-014, with P1 because the SLA is already breached, and an offer to open the incident.

**Say:** "The procedure is part of the skill. The ontology supplies the meaning of the data, the skill supplies
how we work. Both are shared, so the next person on shift gets the same answer."

**Fallback:** the same question in the ontology agent ([part 4](tutorial-4-use-agent.md)), or graph query 2 from
part 3.

## Scene 3: 09:00 Relevant email surfaced (3 minutes)

**Prompt:**

> Summarize the delay notice from Northgate Haulage and tell me exactly what's on that truck.

**Skill:** `tt-shipment-impact`.

**Expected answer:**

- From the email: `{{s2_ship}}`, PL-01 to {{s2_wh_name}}. Planned departure {{s2_planned_dep}}, actual
  {{s2_actual_dep}} ({{s2_delay}} hours late). Revised ETA {{s2_eta}} instead of {{s2_planned_arr}}.
- From the T&T Data Agent: {{s2_pallets}} pallets, {{s2_cases}} shipping cases and {{s2_packs}} packs.
  {{s2_sku_split}}.
- The ETA in the data matches the email.

**Say:** "Notice which product dominates the truck: {{s5_brand}}. Keep that in mind for 11:00."

## Scene 4: 10:00 Authority request (4 minutes)

**Prompt:**

> Answer the trace request from the Beta Revenue and Stamp Office following SOP-TT-021.

**Skill:** `tt-authority-trace-request`. It finds the request email itself, so the prompt doesn't need the pack ID.

**Expected answer:**

- The request log: Beta Revenue and Stamp Office, reference **{{s4_ref}}**, pack `{{s4_pack}}`.
- {{s4_product}}, commissioned {{s4_commissioned}} at {{s4_factory}}, line {{s4_line}}, order `{{s4_order}}`.
- Bundle `{{s4_bundle}}` → shipping case `{{s4_case}}` → pallet `{{s4_pallet}}` → shipment `{{s4_ship}}` with
  {{s4_carrier}}, dispatched {{s4_dispatched}}, received by {{s4_wh}} {{s4_wh_name}} at {{s4_arrived}}.
- Authority submissions {{s4_subs}}.
- The SOP checks: no aggregation mismatch, no disaggregation and no duplicate consumer scan.
- A reply in the SOP's template as an Outlook **draft**. Cowork asks before it creates the draft. It isn't sent.

Open the Drafts folder and show the draft. Then switch to the graph tab and show the same path visually.

**Say:** "From the authority's email to a reply in the format the procedure requires, in one request. And it
stops at a draft: Compliance reviews, a person sends."

## Scene 5: 11:00 Close the loop with supply chain (5 minutes)

**Prompt:**

> Given the Northgate delay, is Market Beta at risk of running out of stock this week? If so, what should we do?

**Skill:** `tt-supply-risk`. It uses the Supply Chain Agent, checks the truck with the T&T Data Agent, and reads the
3PL's email.

**Expected answer:**

- {{s5_d1}} {{s5_d1_name}}, {{s5_sku}} {{s5_brand}}: {{s5_d1_qty}} cases on hand, {{s5_d1_daily}} a day, so
  **{{s5_d1_cover}} days of cover**. Its {{s5_d1_transit}} cases in transit are on `{{s2_ship}}` (ETA {{s2_eta}}).
  Without that truck, it runs out around {{s5_runout}}.
- {{s5_d2}} {{s5_d2_name}}: {{s5_d2_qty}} cases, {{s5_d2_cover}} days of cover, about {{s5_release}} cases above
  7 days.
- **Recommendation:** move {{s5_pallets}} pallets ({{s5_move}} cases) of {{s5_sku}} from {{s5_d2}} to {{s5_d1}}:
  {{s5_d1}} goes to {{s5_d1_after}} days and {{s5_d2}} keeps {{s5_d2_after}}. The 3PL's free shuttle slot this
  Wednesday afternoon takes up to 6 pallets.

**Say:** "Two agents and an email, combined in one task. The same data that proves where a pack went tells us
where stock will run out, and what to do about it."

## Scene 6: 14:00 Action (4 minutes)

**Prompt:**

> Open a P1 incident for the PL-02 Line 3 aggregation mismatch with the affected shipments and rejected
> submissions, create a task for me to get the {{s1_cases}} cases re-scanned and the corrected Gamma submissions
> sent, and draft an email to Meridian 3PL to book the {{s5_pallets}}-pallet transfer from {{s5_d2}} to {{s5_d1}}
> on this afternoon's shuttle.

**Skill:** `tt-incident-and-actions`.

**Expected behavior:**

1. The skill shows the three proposals: the incident (P1, Aggregation, line {{s1_line}}, related IDs
   `{{s1_order}}`, `{{s1_ship1}}`, `{{s1_ship2}}`, {{s3_subs}}), the task, and the email draft to Meridian 3PL
   Services. It asks you to confirm.
1. You confirm. Cowork asks for approval for each write; approve them.
1. The incident is in *{{plugin_incident_list}}*, the task in *{{plugin_task_list}}* (or in Planner), and the draft
   in the demo user's **Drafts** folder. Nothing is sent.

Show the lists and the draft.

**Say:** "The agent proposes, Marta decides, and Cowork asks again before every write. Nothing leaves the building
without her."

## Closing (3 minutes)

- Recap the five takeaways with the scene that showed each one, then the three Cowork points.
- "Same data agents, two front ends: an agent built in Copilot Studio for Copilot Chat, or the team's know-how
  packaged as a plugin for Cowork. The data agents don't change."
- **What's next, in 6 to 12 months:** an operations agent watching the ontology rules would have alerted Marta at
  {{s1_first}} on {{yday}}; the scheduled briefing of scene 1 would already be waiting for her; the plugin could
  carry more procedures as skills.
- Ask the audience about the open points in [part 7](tutorial-7-conclusion.md#open-points-to-validate).

## Scene 7: 16:00 Governance teaser (optional, 2 minutes)

Open the plugin's detail page in Cowork (**Plugins**, then the plugin card) and show:

- The publisher, the {{plugin_skill_count}} skills and the two connectors, and what data they connect to.
- That the connectors signed in as Marta: every data agent query ran with her permissions, and a Fabric data agent
  only returns data she can access.
- That the plugin can be shared with the team or deployed by an administrator, and switched off per conversation.

Then show the *{{plugin_incident_list}}* list's **Created by** column: who approved each action.

## Optional scene: consumer scan anomaly (S6)

There's no skill for it; Cowork calls the T&T Data Agent directly.

> Using the Track and Trace Data Agent: which packs were scanned by consumers in two different countries within
> 24 hours, and which scanned codes don't exist?

Expected: `{{s6_pack}}`, scanned in {{s6_where1}} at {{s6_t1}} and in {{s6_where2}}, {{s6_km}} km away, at {{s6_t2}}
({{s6_hours}} hours later). {{s6_unknown}} scans with codes that don't exist.

## If something goes wrong

- **A skill doesn't run:** name it in the prompt ("Use tt-supply-risk to ..."). Check that the plugin is turned on
  for the conversation on its detail page.
- **A connector asks to sign in again, or fails:** sign in again; see the troubleshooting table in
  [part 5.1](tutorial-5-1-build-cowork-plugin.md#troubleshooting). Then show the backup screenshot.
- **A data question is slow or times out:** ask the narrower question of the skill's workflow directly ("Using the
  Track and Trace Data Agent, ..."), or show the screenshot.
- **Copilot doesn't find an email:** name the sender or the subject in the prompt.
- **A number differs from this page:** compare with [`README_data.md`](../README_data.md), and ask which IDs and
  time window the skill used.

## Next steps

Continue to [Conclude and clean up](tutorial-7-conclusion.md).
