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

## Troubleshooting

| Symptom | What to check |
|---|---|
| `connector add` warns about schema discovery | Expected for semantic models sometimes; the connector still works. Check the workspace and item IDs |
| The queues show an API or 401 error | The user needs Build and Read on **{{ux_model}}**, and the tenant setting *Semantic Model Execute Queries REST API* |
| `rayfin up` refuses `auth.type: application` | Semantic model connectors are delegated only; keep `auth.type: delegated` |
| The agent invents column names | Point it to `tt/workbench-queries.dax` and ask it to query the model metadata first |

## Next steps

> [!div class="nextstepaction"]
> [Part 8.5: Copilot in Power BI](tutorial-8-5-copilot-power-bi.md)
