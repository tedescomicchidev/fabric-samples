# T&T exception workbench: Fabric app kit (tutorial part 8.4)

A Fabric app is a full custom application that runs next to the data. You build it with the open-source **Rayfin**
SDK and CLI (TypeScript), usually together with a coding agent such as GitHub Copilot. This kit gives the agent
everything that is specific to Track & Trace, so you only describe the app once.

| File | What it is |
|---|---|
| `setup_workbench.sh`, `setup_workbench.ps1` | Create the project from the Rayfin data app template, add the **TrackTraceUX** connector, copy the kit into the project |
| `tt/copilot-prompt.md` | The prompt for the coding agent: screens, data, actions, acceptance checks |
| `tt/workbench-queries.dax` | The DAX queries of the three exception queues, checked against **TrackTraceUX** |
| `tt/ExceptionAction.ts` | The app's own table: who assigned what, root causes and notes (Rayfin data model) |
| `tt/acceptance.md` | What to check before the demo |

## What the app does

Marta's queue shows three kinds of exceptions, read from **TrackTraceUX** with each user's own permissions:
aggregation mismatches per line and day, rejected authority submissions without a resubmission, and delayed
shipments. She assigns an exception, records the root cause, adds a note and attaches the maintenance log. Those
actions are stored in the app's own SQL database (Rayfin data), and the attachment in the app's file storage.

## Prerequisites

- Node.js (current LTS or later) and npm, Git, and Visual Studio Code with GitHub Copilot (or another coding agent).
- A Fabric workspace on a capacity, with the tenant settings **Fabric Apps** and **Semantic Model Execute Queries REST
  API** turned on, and contributor rights or higher.
- The semantic model **TrackTraceUX** (run `notebooks/setup_experiences.ipynb`), and its workspace and item IDs; the
  notebook prints both.

## Steps

```bash
# 1. Scaffold, connect and copy the kit (about 3 minutes). Bash (macOS, Linux, WSL):
./setup_workbench.sh tt-workbench "<workspace name>" <workspace-id> <semantic-model-id>
#    or PowerShell:
#    ./setup_workbench.ps1 -AppName tt-workbench -WorkspaceName "<workspace name>" -WorkspaceId <id> -ModelId <id>

# 2. Build the app with the coding agent: open the project and give it tt/copilot-prompt.md.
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
