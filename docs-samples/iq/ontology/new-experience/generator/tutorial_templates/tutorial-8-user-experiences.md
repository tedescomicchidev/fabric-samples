# Track & Trace ontology tutorial part 8: User experiences, and when to use which

Parts 0 to 7 build one governed Track & Trace foundation: the data in OneLake, the semantic models, the ontology
**{{onto_name}}** and the agents on top. This part is about the last mile: **how each person consumes that
foundation**. The same data reaches analysts, managers, operations teams, line operators and logistics partners
through different surfaces, and the question decides the surface, not the other way around.

| Part | Experience | Family | You build | Scripted? |
|---|---|---|---|---|
| [8.1](tutorial-8-1-interactive-report.md) | Interactive Power BI report | Visual analytics | Report **{{ux_ops_report}}** | Yes |
| [8.2](tutorial-8-2-paginated-report.md) | Paginated report | Visual analytics | Paginated report **{{ux_rdl}}** | Yes, except the e-mail subscription |
| [8.3](tutorial-8-3-scorecard.md) | Scorecard (and dashboard) | Visual analytics | Scorecard **{{ux_scorecard}}** | Partly: goals and check-ins; owners and connected values are manual. Dashboard: manual |
| [8.4](tutorial-8-4-fabric-app.md) | Fabric app built with Rayfin | Custom applications | The T&T exception workbench, and a designed plant screen with *test a decision* | Partly: scaffold and connection by script, app code with a coding agent |
| [8.5](tutorial-8-5-copilot-power-bi.md) | Copilot in Power BI (and the data agent) | Conversational AI | A Copilot-ready model | Partly: descriptions; AI instructions and verified answers are manual |
| [8.6](tutorial-8-6-realtime-dashboard.md) | Real-Time Dashboard | Real-time | Dashboard **{{ux_dashboard}}** and a live event stream | Yes, except the Activator alert |
| [8.7](tutorial-8-7-partner-portal.md) | Power BI Embedded for partners | Systems and partners | The partner portal | Mostly: the app registration and one tenant setting are manual |

All seven read the semantic model **{{ux_model}}** (8.1 to 8.5 and 8.7) or the eventhouse **TrackTraceEH** (8.6).
The data agent of part 5 is the eighth experience; it's already in the demo.

## What I want to demonstrate

- **Govern once, consume many ways.** One semantic model and one eventhouse serve a report, a printable pack, a
  scorecard, an app, Copilot, a live wall screen and a partner website. The aggregation error rate is the same number
  on every surface because it's one measure.
- **The question picks the surface.** "Is Line 3 stalling right now?" needs a live tile, not a chat. "Who fixes these
  120 cases?" needs an app, not a report. Showing the wrong tool for a question is as instructive as showing the right one.
- **Security travels with the data.** Row-level security in the model limits the partner portal to each partner's
  shipments; the Fabric app and Copilot query with each user's own permissions.
- **Fast to stand up.** Most of this part is created by one notebook; you spend your time on the story.

## When to use which experience, and why

Read the questions from top to bottom; **the first test that fits decides the surface**. The order matters: freshness
first, then who the viewer is, then whether someone must act, whether the output must be filed, whether people steer
to targets, and finally whether the question is ad hoc or recurring.

| If the T&T question is ... | Test | Use | Why this one |
|---|---|---|---|
| Is Line 3 stalling right now? | Seconds matter | **Real-Time Dashboard** (8.6) | KQL on the eventhouse refreshes as events land; a report refreshes on a schedule |
| Can our carrier see only its own delays? | Viewer is outside the company | **Power BI Embedded** (8.7) | The partner signs in to your site and needs no Power BI licence; row-level security limits the rows |
| Who fixes these {{s1_cases}} cases, and how? | Someone must act and record | **Fabric app** (8.4) | Reports read; an app writes: assignments, root causes, attachments |
| Should Line 3 run on in bypass or stop? | A decision with trade-offs, shown to the floor | **Fabric app, plant screen** (8.4) | A designed view of the line with a what-if the shift lead can play with; beyond what report visuals and what-if parameters lay out |
| Send the month's rejections as a PDF | It must print or be filed | **Paginated report** (8.2) | Every row on exact pages; PDF, Excel, Word export and e-mail subscriptions |
| Is every market on target? | Targets with owners | **Scorecard** (8.3) | Goals with targets, status, owners and check-ins |
| Why did Gamma's acceptance rate fall? | Ad hoc, in one report | **Copilot in Power BI** (8.5) | Answers next to the report, from the model, with the user's rights |
| Which pallets on {{s2_ship}} left Line 3? | Ad hoc, across sources | **Fabric data agent** (parts 4 to 6) | Spans the lakehouse, eventhouse, semantic model and ontology |
| Where are aggregation errors rising? | Recurring, to explore | **Interactive report** (8.1) | Slice and drill the same KPIs every week |

And when **not** to use them:

| Experience | Avoid when |
|---|---|
| Real-Time Dashboard | The KPI is periodic (daily or weekly): use a Power BI report |
| Power BI Embedded | The viewers are your own employees: share the report or an org app. And never **Publish to web** for this data |
| Fabric app | A report or an org app already covers the need, no team will own the code, or the app needs sign-in providers other than Microsoft Entra ID |
| Paginated report | People want to explore and drill: use an interactive report |
| Scorecard | Nobody owns the targets. Don't promise cascading hierarchies: scorecard hierarchies were retired in April 2026 |
| Copilot in Power BI | The question spans several sources: use the data agent. Copilot needs a paid capacity (F2 or higher, or P1); trials aren't supported |
| Data agent | The answer must be the same pixel-perfect table every month: use a report |

## Fast setup: one notebook

If you need to focus on the demo rather than the clicks, run
[`{{ux_setup_nb}}`](../{{ux_setup_nb}}) in the tutorial workspace after part 0 (or after `setup_workspace.ipynb`).
In about 5 minutes it creates:

| Item | Type | Part |
|---|---|---|
| **{{ux_model}}** | Semantic model (import; rows embedded, so no credentials) with {{ux_lineshift_rows}} line-shift rows, shipments, submissions, partners, a date table, 13 measures, descriptions for Copilot and the role **{{ux_role}}** | 8.0 |
| **{{ux_ops_report}}** | Report with the pages *Aggregation errors*, *Authority submissions* and *Shipments* | 8.1 |
| **{{ux_rdl}}** | Paginated report: rejected submissions of a month, one page per market | 8.2 |
| **{{ux_scorecard}}** | Scorecard with {{ux_goal_count}} goals (4 markets × 3 KPIs) and weekly check-ins | 8.3 |
| **{{ux_live_events}}**, **{{ux_live_scanner}}** | Tables in the KQL database of TrackTraceEH | 8.6 |
| **{{ux_dashboard}}** | Real-Time Dashboard with a live page and a replay of {{yday_short}} | 8.6 |
| **{{ux_partner_report}}** | Report for the partner portal | 8.7 |

Each experience has a flag in the first cell (`CREATE_SCORECARD = False`, and so on). The last cells print the links
and the IDs that the partner portal and the Fabric app kit need. During the demo, run
[`{{ux_sim_nb}}`](../{{ux_sim_nb}}) to stream live line events into the dashboard.

Readable copies of everything the notebook creates are in [`experiences/`](../experiences/): the model description,
the report layouts, the RDL file, the dashboard queries and the scorecard values. The partner portal and the Fabric app
kit are there too.

### What stays manual

These steps have no public API, or need an administrator. Each page has the exact clicks.

| Step | Part | Time |
|---|---|---|
| E-mail subscription of the paginated report | 8.2 | 2 min |
| Owners of the scorecard goals; connecting a goal to a report value | 8.3 | 5 min |
| A Power BI dashboard with pinned tiles (optional) | 8.3 | 5 min |
| `setup_workbench.sh`, then the coding agent builds the app; `npx rayfin up` | 8.4 | 30 to 60 min |
| Optional plant screen: the coding agent builds it from `tt/plant/plant-prompt.md`, then two or three design rounds | 8.4 | 1 to 3 hours |
| AI instructions, verified answers, *Approved for Copilot* | 8.5 | 10 min |
| The Activator alert to Teams on the dashboard tile | 8.6 | 5 min |
| App registration with a secret, tenant setting for service principals, `python portal.py` | 8.7 | 10 min, plus an admin |

## Prerequisites

- Parts 0 to 2 (or `setup_workspace.ipynb`). The data agent parts 4 to 6 aren't needed for 8.1 to 8.7.
- A workspace on a **paid** Fabric capacity (F2 or higher) for Copilot in Power BI (8.5); the other experiences also
  work on a trial capacity. Paginated reports need a Power BI Pro licence to author; Fabric Apps (8.4) must be turned
  on by a Fabric administrator.
- Power BI Report Builder (Windows) if you want to edit the paginated report; Node.js for the Fabric app; Python 3.9
  or later for the partner portal.

## Next steps

> [!div class="nextstepaction"]
> [Part 8.1: Interactive Power BI report](tutorial-8-1-interactive-report.md)
