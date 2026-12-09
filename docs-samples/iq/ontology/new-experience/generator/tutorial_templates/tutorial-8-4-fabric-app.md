# Track & Trace tutorial part 8.4: Fabric app (custom application with Rayfin)

**Use it when** people must *act* on the data, not just read it: assign an exception, record a root cause, approve,
attach a file. **Why:** a Fabric app is a full custom application that runs next to the data, with a managed back end:
a SQL database with generated APIs and row rules, server-side functions, OneLake file storage, and Microsoft Entra
sign-in. It reads the semantic model with each user's own permissions.

In this part you build the **T&T exception workbench**: Marta's queue of aggregation mismatches, rejected submissions
and delayed shipments, where she assigns the {{s1_cases}} cases of PL-02 Line 3, records the scanner fault as the root
cause and attaches the maintenance log.

## What I want to demonstrate

- **From insight to action in the same governed place.** The queue comes live from **{{ux_model}}**; the actions are
  stored in the app's own database in the workspace. No spreadsheet, no side channel.
- **Each user's own rights.** The semantic model connector supports delegated authentication only: every query runs
  as the signed-in user, so row-level security and permissions still apply.
- **Built with a coding agent.** The kit describes the app once; GitHub Copilot writes it against the Rayfin data app
  template, and `npx rayfin up` deploys it.

Fabric apps became generally available at Microsoft Ignite in November 2026. Don't confuse them with Power BI org
apps (packaged reports); for light write-back from inside a report, translytical task flows may be enough.

**Avoid when** a report or an org app already covers the need, no team will own the code, the app needs sign-in
providers other than Microsoft Entra ID, or it needs complex multi-step transactions or stored procedures.

## Prerequisites

- A Fabric administrator has turned on **Fabric Apps** (Admin portal > Tenant settings > Fabric Apps) and **Semantic
  Model Execute Queries REST API**.
- The semantic model **{{ux_model}}** (8.0), and Build and Read permission on it for every app user.
- Node.js (current LTS or later), Git, and Visual Studio Code with GitHub Copilot in agent mode (or another coding
  agent).
- The workspace ID and the semantic model ID. The last cell of [`{{ux_setup_nb}}`](../{{ux_setup_nb}}) prints both.

## What's scripted and what isn't

The app is code, so there's no item definition to deploy from a notebook. The kit in
[`experiences/fabric-app/`](../experiences/fabric-app/README.md) automates what the Rayfin CLI can do, and gives the
coding agent everything T&T-specific:

| File | Purpose |
|---|---|
| `setup_workbench.sh` / `.ps1` | Scaffold from the data app template, add the **{{ux_model}}** connector `ttmodel`, install the connector packages, copy the kit |
| `tt/copilot-prompt.md` | Screens, data, actions and acceptance checks for the coding agent |
| `tt/workbench-queries.dax` | The three queue queries, checked against **{{ux_model}}** |
| `tt/ExceptionAction.ts` | The app's own table (Rayfin data model) for assignments, root causes, notes and attachments |
| `tt/acceptance.md` | The checks before the demo |
| `tt/plant/` | The optional **plant screen** (see [Plant screen](#plant-screen-a-designed-operations-view) below) |

> [!IMPORTANT]
> The kit follows the Rayfin documentation of November 2026, but it wasn't compiled or deployed by its author. The SDK
> changes quickly: where the CLI or the template says otherwise, follow them. Rehearse the build well before the demo.

## Steps

1. Get the kit: clone the repository (or download the folder `experiences/fabric-app`), and open a terminal in it.
1. Run the setup script with your app name, workspace name, workspace ID and model ID:

   ```bash
   ./setup_workbench.sh tt-workbench "<workspace name>" <workspace-id> <semantic-model-id>
   ```

   It runs `npm create @microsoft/rayfin@latest -- tt-workbench --template dataapp --workspace "<workspace name>"`,
   then `npx rayfin connector add --type fabric-semanticmodel ... --name ttmodel --operations executeQuery`, installs
   the packages the CLI prints, and copies `tt/` into the project. Sign in when the CLI asks.
1. Open the project (`cd tt-workbench`, `code .`), start GitHub Copilot in agent mode, and paste the prompt from
   `tt/copilot-prompt.md`. The agent reads the template's instructions, uses `client.connectors.ttmodel.executeQuery()`
   for the three queues, adds the `ExceptionAction` entity to the data service and builds the two screens.
1. Review the plan and the changes, then run `npm run dev` and check the queues against `tt/acceptance.md`.
1. Apply the schema and deploy: `npx rayfin up db apply`, then `npx rayfin up`. The app appears as an item in the
   workspace; workspace members get *Run and interact* permission by default.

## Rehearse

| Step | Expected |
|---|---|
| Open the app | *My queue* with three sections |
| Aggregation mismatches | PL-02 Line 3, {{yday_long}}, {{s1_cases}} cases, Market Gamma |
| Rejected submissions | {{ux_open_rejection_ids}} |
| Delayed shipments | {{s2_ship}}, {{s2_carrier}} |
| Open the PL-02 Line 3 mismatch: assign to Marta, root cause SCANNER_FAULT, attach the maintenance log | The history shows the three actions; the row turns *Assigned* |

Talking point: "A report would show us the {{s1_cases}} cases. Here Marta owns them: assigned, root cause recorded,
evidence attached, and the next person on shift sees it. It's an app, but it lives in the same workspace and reads
the same model with her own permissions."

## Plant screen: a designed operations view

The workbench is where Marta *acts*. The plant screen is where the shift lead *sees* the line: a designed dashboard
with an isometric drawing of {{ux_plant_line}}, status lights on its stations, a replay of the day, and a panel to
test a decision before the next shift. Three tabs read the same measures: **Overview** for the review,
**Operations** for the shift, **Analytics** for the last four weeks.

![Isometric scene of the packaging line, case packer in bypass](../experiences/fabric-app/tt/plant/plant-scene-preview.png)

### What I want to demonstrate

- **The story at a glance.** At {{ux_plant_clock}} on {{ux_plant_day_long}} the case packer's light is red: its aggregation scanner runs
  in **bypass** at {{ux_plant_bypass_rr}}% read rate, and the line keeps producing. The left panel shows output on plan, the
  timeline shows the bypass band from {{ux_plant_bypass_from}} to {{ux_plant_bypass_to}}, and the mismatched cases grow hour by hour.
- **A decision, not just a chart.** *Test a decision* answers the shift lead's real question: run on in bypass or stop
  the line? Bypass until the repair: {{ux_plant_actual_cases_out}} cases out, **{{ux_plant_actual_mismatch_cases}} mismatched**, and the market's authority rejects the
  submissions. Technician at 09:00: {{ux_plant_early_fix_mismatch_cases}} mismatched, {{ux_plant_early_fix_short_vs_plan}} cases short. Stop the line until 09:30: no mismatches,
  {{ux_plant_stop_early_short_vs_plan}} cases short. Stop until {{ux_plant_bypass_to}}: {{ux_plant_stop_late_short_vs_plan}} cases short.
- **Designed, and still governed.** The look is bespoke, but the numbers come from **{{ux_model}}** with the user's own
  permissions, and the same measures run under all three tabs.

### What's in the kit

| File | Purpose |
|---|---|
| `tt/plant/plant-design.md` | The spec: layout of the three tabs, palette, type, behaviour, mobile |
| `tt/plant/plant-prompt.md` | The prompt for the coding agent, with acceptance numbers |
| `tt/plant/plant-queries.dax` | Queries P0 to P8 with expected values; they use the plant tables of **{{ux_model}}** (`LineHour`, `StationHour`, `StationStatus`, `MaintenanceEvent`) |
| `tt/plant/plant-scene.svg`, `stations.json` | The isometric scene with a group and a status light per station, and the anchor points for callouts |
| `tt/plant/whatIf.ts`, `whatIf.check.mjs`, `s1-day.sample.json` | The *test a decision* calculation, and a check against the expected results |
| `tt/plant/plant-acceptance.md` | The checks before the demo |

The scene is a flat SVG drawing (isometric, like a 3D view seen from one angle), generated by `generator/ux_plant.py`
with the stations of a cigarette packaging line: packer, bundler, case packer, palletizer, rework and the outbound
dock. You can't orbit it; in exchange it looks the same in every browser and costs nothing to render. The rules
of *Test a decision* are in the header of `whatIf.ts`: mismatches happen only in bypass, at the rate observed; a stop
loses the cases the line would have produced. It's an illustration for a decision conversation, not a forecast.

### Steps

1. Build the workbench first (steps above), or at least scaffold the project with the setup script: it copies
   `tt/plant/` too. Run `notebooks/setup_experiences.ipynb` again if you created **{{ux_model}}** before the plant
   tables existed.
1. In the project, run `node tt/plant/whatIf.check.mjs`. Expected: `4 of 4 scenarios match`.
1. Give GitHub Copilot (agent mode) the prompt in `tt/plant/plant-prompt.md`. Let it build the **Operations** tab
   first and check it against `tt/plant/plant-acceptance.md`, then ask for Overview and Analytics.
1. Iterate on the look with screenshots: ask the agent to compare its result with `tt/plant/plant-design.md` and fix
   spacing, hierarchy and colours. Plan two or three rounds.
1. Deploy with `npx rayfin up`.

### Rehearse

| Step | Expected |
|---|---|
| Open `/plant`, Operations, {{ux_plant_day_long}}, clock {{ux_plant_clock}} | Case packer light red, callout `BYPASS · {{ux_plant_bypass_rr}}%`; {{ux_plant_clock_out}} cases out so far, {{ux_plant_clock_mismatch}} mismatched |
| *Play the day* | Bars fill up hour by hour, all orange from 08:00; the light turns amber at {{ux_plant_bypass_to}} |
| End of the day | {{ux_plant_out}} of {{ux_plant_plan}} cases, {{ux_plant_mismatch}} with mismatch (shift A {{ux_plant_a_mismatch}}, shift B {{ux_plant_b_mismatch}}) |
| Test a decision: Bypass, fixed at 09:00, repair stop 30 min | {{ux_plant_early_fix_cases_out}} out, {{ux_plant_early_fix_mismatch_cases}} mismatched, {{ux_plant_early_fix_short_vs_plan}} short |
| Test a decision: Stop line, fixed at 09:00, repair 30 min | {{ux_plant_stop_early_cases_out}} out, 0 mismatched, {{ux_plant_stop_early_short_vs_plan}} short |
| Click the case packer, then *Open exception* | The PL-02 Line 3 mismatch in the workbench |

Talking point: "Running on in bypass looked like the safe choice: the line hit plan. But {{ux_plant_actual_mismatch_cases}} cases left without
complete aggregation data, and the authority rejected the shipments. Calling the technician at 09:00 would have cost
{{ux_plant_early_fix_short_vs_plan}} cases. Same model, same measures as the report; it just answers the question the shift lead actually has."

## Troubleshooting

| Symptom | What to check |
|---|---|
| `connector add` warns about schema discovery | Expected for semantic models sometimes; the connector still works. Check the workspace and item IDs |
| The queues show an API or 401 error | The user needs Build and Read on **{{ux_model}}**, and the tenant setting *Semantic Model Execute Queries REST API* |
| `rayfin up` refuses `auth.type: application` | Semantic model connectors are delegated only; keep `auth.type: delegated` |
| The agent invents column names | Point it to `tt/workbench-queries.dax` and ask it to query the model metadata first |
| The plant queries fail on `LineHour` or `StationHour` | The model is older than the plant tables: run `notebooks/setup_experiences.ipynb` again (it updates **{{ux_model}}**) |
| The scene looks squashed or the callouts are off | Keep the SVG's `viewBox`; scale the `stations.json` anchors by rendered width / 1400 and height / 820 |
| `whatIf.check.mjs` fails with a syntax error | Node.js before 22.18 doesn't load `.ts` files: update Node.js, or run it with `npx tsx` |

## Next steps

> [!div class="nextstepaction"]
> [Part 8.5: Copilot in Power BI](tutorial-8-5-copilot-power-bi.md)
