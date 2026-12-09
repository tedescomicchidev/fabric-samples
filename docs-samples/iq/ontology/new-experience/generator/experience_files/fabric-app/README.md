# T&T exception workbench: Fabric app kit (tutorial part 8.4)

A Fabric app is a full custom application that runs next to the data. You build it with the open-source **Rayfin**
SDK and CLI (TypeScript), usually together with a coding agent such as GitHub Copilot. This kit gives the agent
everything that is specific to Track & Trace, so you only describe the app once.

| File | What it is |
|---|---|
| `setup_workbench.sh`, `setup_workbench.ps1` | Create the project from the Rayfin data app template, add the **{{ux_model}}** connector, copy the kit into the project |
| `tt/copilot-prompt.md` | The prompt for the coding agent: screens, data, actions, acceptance checks |
| `tt/workbench-queries.dax` | The DAX queries of the three exception queues, checked against **{{ux_model}}** |
| `tt/ExceptionAction.ts` | The app's own table: who assigned what, root causes and notes (Rayfin data model) |
| `tt/acceptance.md` | What to check before the demo |
| `tt/plant/` | The **plant screen**: design spec, coding-agent prompt, DAX queries, isometric scene (SVG), station anchors, the *test a decision* calculation with its self-check, and acceptance checks |

## What the app does

Marta's queue shows three kinds of exceptions, read from **{{ux_model}}** with each user's own permissions:
aggregation mismatches per line and day, rejected authority submissions without a resubmission, and delayed
shipments. She assigns an exception, records the root cause, adds a note and attaches the maintenance log. Those
actions are stored in the app's own SQL database (Rayfin data), and the attachment in the app's file storage.

## Plant screen (optional second build)

A designed operations dashboard on top of the workbench: an isometric drawing of the packaging line with status
lights, a replay of the shift, the hourly output against plan, a shift timeline with the bypass period, station
gauges, and *Test a decision* (bypass or stop the line, and when the scanner is fixed). Three tabs: Overview,
Operations, Analytics.

![Plant scene](tt/plant/plant-scene-preview.png)

After the workbench builds, give the coding agent `tt/plant/plant-prompt.md`. It follows `tt/plant/plant-design.md`,
reads only the queries in `tt/plant/plant-queries.dax`, and uses `tt/plant/whatIf.ts` unchanged; check the calculation
with `node tt/plant/whatIf.check.mjs` and the screen with `tt/plant/plant-acceptance.md`. The scene is a static SVG
generated with the sample (`generator/ux_plant.py`); the status lights and callouts are the live part.

## Prerequisites

- Node.js (current LTS or later) and npm, Git, and Visual Studio Code with GitHub Copilot (or another coding agent).
- A Fabric workspace on a capacity, with the tenant settings **Fabric Apps** and **Semantic Model Execute Queries REST
  API** turned on, and contributor rights or higher.
- The semantic model **{{ux_model}}** (run `notebooks/setup_experiences.ipynb`), and its workspace and item IDs; the
  notebook prints both.

## Steps

```bash
# 1. Scaffold, connect and copy the kit (about 3 minutes). Bash (macOS, Linux, WSL):
./setup_workbench.sh tt-workbench "<workspace name>" <workspace-id> <semantic-model-id>
#    or PowerShell:
#    ./setup_workbench.ps1 -AppName tt-workbench -WorkspaceName "<workspace name>" -WorkspaceId <id> -ModelId <id>

# 2. Build the app with the coding agent: open the project and give it tt/copilot-prompt.md
#    (then, optionally, tt/plant/plant-prompt.md for the plant screen).
cd tt-workbench
code .

# 3. Try it locally, then deploy it to the workspace.
npm run dev
npx rayfin up
```

The setup script runs the documented Rayfin CLI commands (`npm create @microsoft/rayfin@latest`, `npx rayfin connector
add`). The Rayfin SDK changes quickly: if a command or a file path in the template differs from this kit, follow the
CLI and the template's own instructions, and keep the T&T specifics from `tt/`.

> This kit wasn't compiled or deployed by its author: the Rayfin packages weren't reachable from the environment it was
> written in. The DAX queries were checked against the generated model. Rehearse the build before the demo.
