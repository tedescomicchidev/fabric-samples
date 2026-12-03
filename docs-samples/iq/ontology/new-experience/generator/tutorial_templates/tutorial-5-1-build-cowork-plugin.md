# Track & Trace ontology tutorial part 5.1: Build a Cowork plugin (alternative to Copilot Studio)

In [part 5](tutorial-5-build-demo-agents.md), T&T Copilot is a Copilot Studio agent that runs in Microsoft 365
Copilot Chat. This part builds the same assistant for **Copilot Cowork**, as a plugin: a package of
**skills** (packaged instructions and procedures, one per demo scene) and **connectors** (the two Fabric data
agents, called as MCP servers). Cowork brings the rest itself: mail, Teams, files, SharePoint lists and Outlook
drafts. You then run the demo in Cowork with [part 6.1](tutorial-6-1-run-demo-cowork.md).

Do part 5 up to the Copilot Studio section, then this page. The data agents, the work context and the mock
incident list are the same for both variants.

> [!IMPORTANT]
> Cowork plugins, Fabric data agents as MCP servers and the ontology are in preview, and the plugin hasn't run
> in a real tenant yet. Each step links the Learn article it follows. Where Learn doesn't say what a step needs,
> this page says so, and the troubleshooting table lists what to check.

## Copilot Studio agent and Cowork plugin compared

| T&T Copilot in Copilot Studio (part 5) | T&T Copilot as a Cowork plugin (this part) |
|---|---|
| One agent with one block of instructions | {{plugin_skill_count}} skills, one per scene, each with its own workflow, output format and guardrails, plus a shared context file |
| Data agents added as **Fabric IQ Data MCP** tools | Data agents added as **connectors** (`agentConnectors`) to their MCP endpoints |
| Work IQ added as a tool | Cowork's built-in Outlook, Teams and files tools |
| SharePoint, Planner and Outlook connector actions | Cowork's built-in SharePoint list and Outlook draft tools; Cowork asks for approval before it writes |
| Published to Microsoft 365 Copilot Chat | A `.zip` package uploaded to Cowork |
| Built in a browser, no files | Generated files in [`{{plugin_dir}}/`](../{{plugin_dir}}/README.md); built once with a script |

```mermaid
flowchart TB
    U([Marta in Copilot Cowork]) --> P[T&T Copilot plugin<br/>{{plugin_skill_count}} skills]
    P --> TT[Connector: T&T Data Agent<br/>Fabric data agent MCP]
    P --> SCA[Connector: Supply Chain Agent<br/>Fabric data agent MCP]
    P --> M365[Cowork built-in tools<br/>Outlook, Teams, files, SharePoint lists]
    TT --> O[TrackTraceOntology]
    O --> LH[(TrackTraceLH)]
    O --> EH[(TrackTraceEH)]
    O --> SM[(TrackTraceKPIs)]
    SCA --> LH
```

## What's in the plugin

{{plugin_skill_table}}

Each skill carries `references/{{plugin_context_file}}`: the storyline dates (today is {{today_long}}, data as of
{{as_of}}), the master data, the business terms, where each kind of information is, and the rules for every
skill: name the source of each fact, show items and wait for confirmation before creating them, create email
drafts only, never send. The skills that follow a procedure also carry a copy of SOP-TT-014 or SOP-TT-021. The
skills don't contain the expected answers: the numbers come from the data agents, as in part 5.

The folder [`{{plugin_dir}}/`](../{{plugin_dir}}/README.md) has three things:

- `{{plugin_zip}}`: the plugin without connectors, ready to upload.
- `{{plugin_build_script}}`: adds the two connectors with your values and writes `{{plugin_connected_zip}}`.
- `package/`: the unzipped package (`manifest.json`, `color.png`, `outline.png`, `skills/`), if you want to read
  or change it.

The package follows the Microsoft 365 app package format of
[Build plugins for Copilot Cowork](https://learn.microsoft.com/microsoft-365/copilot/cowork/cowork-plugin-development):
a `manifest.json` with `agentSkills` and `agentConnectors`, two icons and the skill folders. The manifest uses the
`devPreview` schema, like the packages that Agents Toolkit generates from a plugin.

## Prerequisites

- Everything for part 5: the published **Track and Trace Data Agent** and **Supply Chain Agent**, the work
  context in the demo user's mailbox and files, and the *{{plugin_incident_list}}* list.
- **Copilot Cowork** for the demo user: a Microsoft 365 Copilot license, and Cowork available in your tenant.
- For the connectors, at the time of writing:
  - Someone who can create an app registration in Microsoft Entra ID and grant admin consent.
  - Access to the [Teams Developer Portal](https://dev.teams.microsoft.com/).
  - An AI Administrator or Global Administrator, if your tenant requires admin approval of plugins with MCP
    connectors. Learn lists admin consent for MCP registration and server-linked plugins.
  - The Fabric data agent MCP prerequisites: an F2 or higher capacity (or P1 or higher), and cross-geo processing
    and storing for AI enabled in the
    [data agent tenant settings](https://learn.microsoft.com/fabric/data-science/data-agent-tenant-settings).
- Python 3.8 or later on your machine to build the package with the connectors. Without Python, edit the manifest
  by hand ([step 4](#step-4-build-the-package-with-the-connectors)).

## Step 1: Prepare the shared items

1. In [part 5](tutorial-5-build-demo-agents.md), do these sections and skip *Build T&T Copilot in Copilot
   Studio*: **Create the T&T Data Agent** (including **Publish**), **Create the Supply Chain Agent** (including
   **Publish**), **Prepare the work context** and **Create the mock incident list**.

   The description you enter when you publish a data agent becomes the description of its MCP tool, and Cowork
   reads it to decide when to call the agent. Use the descriptions from part 5.
1. Create the list for follow-up tasks, in the same SharePoint site as the incident list. Select **+ New > List >
   Blank list**, name it *{{plugin_task_list}}*, and add these columns: **Owner** (single line of text), **Due
   date** (date), **Related incident** (single line of text), **Details** (multiple lines of text) and **Status**
   (choice: Not started, In progress, Done; default Not started). If Cowork can use Planner in your tenant, the
   skill uses the *Track & Trace Operations* plan instead.

## Step 2: Install the plugin without connectors first (optional, 5 minutes)

Check that your Cowork accepts the package and that the skills trigger, before you set up authentication.

1. Download [`{{plugin_zip}}`](../{{plugin_dir}}/{{plugin_zip}}) from the branch.
1. Open Cowork, signed in as the demo user. On the left navigation menu, select **Plugins**, then
   **Add > Upload**, and choose the zip. See
   [Customize Copilot Cowork](https://learn.microsoft.com/copilot/cowork/cowork-customize#upload-a-skill-or-plugin).
1. Open the plugin's detail page and check that it shows {{plugin_skill_count}} skills, all starting with `tt-`.
1. In a new conversation, ask: *Which of my emails since {{yday}} affect today's Track & Trace decisions?* The
   answer should come from **tt-morning-briefing**, list the relevant emails and say that the Track and Trace Data
   Agent isn't connected.

If **Add > Upload** doesn't accept the package in your tenant, use one of the other routes of
[Build plugins for Copilot Cowork](https://learn.microsoft.com/microsoft-365/copilot/cowork/cowork-plugin-development):
sideload it for yourself with the Microsoft 365 Agents Toolkit CLI (`atk install --file-path <zip> --scope
Personal`), or have an administrator upload it in the Microsoft 365 admin center.

## Step 3: Set up sign-in for the data agent connectors

A Fabric data agent's MCP endpoint is protected by Microsoft Entra ID and doesn't support dynamic client
registration, so the connectors need a static OAuth client: an Entra app registration, and an OAuth client
registration in the Teams Developer Portal that stores its credentials. The plugin only references the
registration's ID; no secret goes into the package. See
[Configure OAuth 2.0 authentication](https://learn.microsoft.com/microsoft-365/copilot/extensibility/plugin-authentication-oauth)
and [Data agent as MCP server](https://learn.microsoft.com/fabric/data-science/data-agent-mcp-server).

1. **Get the MCP server URLs.** Open each published data agent, select **Settings**, and go to the **Model Context
   Protocol** tab. Copy the **MCP server URL**. It looks like
   `https://api.fabric.microsoft.com/v1/mcp/workspaces/<workspace ID>/dataagents/<data agent ID>/agent`.
1. **Register an app in Microsoft Entra ID.** In the [Microsoft Entra admin center](https://entra.microsoft.com/),
   go to **App registrations > New registration**:
   - **Name**: *T&T Copilot Cowork connector*. **Supported account types**: this organizational directory only.
   - **Redirect URI**: platform **Web**, `https://teams.microsoft.com/api/platform/v1.0/oAuthRedirect`.
   - After you register, copy the **Application (client) ID** and the **Directory (tenant) ID**.
   - Under **Certificates & secrets**, create a client secret and copy its value into the Teams Developer Portal in
     the next step. Don't save it anywhere else.
   - Under **API permissions**, select **Add a permission > Power BI Service > Delegated permissions**, and add
     **Item.Read.All** and **Item.Execute.All**. Then select **Grant admin consent**.

     Learn documents the token scope for the data agent MCP endpoint (`https://api.fabric.microsoft.com/.default`)
     but not the individual delegated permissions. These two are the ones Learn lists for the Fabric IQ MCP server.
     If a call fails with a missing-permission error, add the permission it names and grant consent again.
1. **Register the OAuth client in the Teams Developer Portal.** Go to **Tools > OAuth client registration > Register
   client** and enter:

   | Field | Value |
   |---|---|
   | Registration name | *T&T Data Agent* |
   | Base URL | The MCP server URL of the Track and Trace Data Agent |
   | Restrict usage by org | Your organization |
   | Restrict usage by app | Any Teams app |
   | Client ID, Client secret | From the app registration |
   | Authorization endpoint | `https://login.microsoftonline.com/<tenant ID>/oauth2/v2.0/authorize` |
   | Token endpoint, Refresh endpoint | `https://login.microsoftonline.com/<tenant ID>/oauth2/v2.0/token` |
   | Scope | `https://api.fabric.microsoft.com/.default offline_access` |
   | PKCE | Enabled |

   Save, and copy the **OAuth client registration ID**. Then register a second client, *Supply Chain Agent*, with
   the same values and the Supply Chain Agent's MCP server URL as the base URL, and copy its ID too.

> [!NOTE]
> Three IDs look alike and aren't interchangeable: the plugin's app ID (`{{plugin_app_id}}`, in the manifest), the
> Entra application (client) ID, and the OAuth client registration ID. Only the registration ID goes into the
> connectors.

## Step 4: Build the package with the connectors

1. Download the [`{{plugin_dir}}`](../{{plugin_dir}}/README.md) folder from the branch, or at least
   `{{plugin_build_script}}` and `{{plugin_zip}}`.
1. Run the script with your values. It reads the skills-only package, adds the two connectors, and writes
   `{{plugin_connected_zip}}`:

   ```bash
   python {{plugin_build_script}} \
       --tt-mcp-url "<MCP server URL of the Track and Trace Data Agent>" \
       --sc-mcp-url "<MCP server URL of the Supply Chain Agent>" \
       --oauth-reference-id "<registration ID of T&T Data Agent>" \
       --sc-oauth-reference-id "<registration ID of Supply Chain Agent>" \
       --version 1.0.1
   ```

   Add `--base {{plugin_zip}}` if you downloaded only the two files. Raise `--version` each time you upload a new
   build of the same plugin.

Without Python: unzip `{{plugin_zip}}`, add this block to `manifest.json` after `agentSkills`, fill in your
values, raise `version`, and zip the contents again with `manifest.json` at the root of the zip:

```json
"agentConnectors": {{plugin_connectors_json}}
```

## Step 5: Install the plugin and sign in

1. If you installed the skills-only plugin in step 2, remove it on its detail page first.
1. In Cowork, select **Plugins > Add > Upload** and choose `{{plugin_connected_zip}}`. If your tenant requires it,
   an administrator approves the plugin and its connectors before you can use them.
1. Open the plugin's detail page. Check that it shows the {{plugin_skill_count}} skills and the two connectors,
   **Track and Trace Data Agent** and **Supply Chain Agent**.
1. Start a new conversation and ask a data question, for example *Using the Track and Trace Data Agent, how many
   packs were commissioned per factory on {{yday}}?* Cowork asks you to sign in to the connector the first time.
   Sign in as the demo user and accept the consent. Do the same for the Supply Chain Agent with *Which warehouses
   are below 3 days of cover?*

Every query runs as the signed-in user, so the data agents return only data that the demo user can access.

## Step 6 (optional): Add custom instructions

The skills carry the context they need, so this step isn't required. If Cowork answers Track & Trace questions
without using the plugin's skills, add a short instruction. On the **Plugins** page, next to **Customize
instructions for Cowork**, select **Edit**, and enter:

```text
I'm Marta K., Track & Trace Operations Specialist. For questions about Track & Trace, factories, aggregation,
shipments, authority submissions or Track & Trace stock risk, use the skills of the T&T Copilot plugin
(the skills that start with tt-). The demo day is {{today_long}}.
```

## Check the plugin

Ask these in a new Cowork conversation. Part 6.1 has the full prompts and the expected answers.

| Check | Prompt | Expect |
|---|---|---|
| Skill and Data Agent | *Give me my Track & Trace briefing for {{today}}.* | **tt-morning-briefing** runs; {{packs_total}} packs on {{yday}}; {{s1_cases}} mismatched cases on {{s1_line}} |
| Supply Chain Agent | *Which warehouses are below 3 days of cover, and where can stock come from?* | **tt-supply-risk** runs; {{s5_d1}} / {{s5_sku}} at {{s5_d1_cover}} days; {{s5_d2}} as the source |
| Approval before writing | *Create a test task "Check plugin" for me.* | **tt-incident-and-actions** shows the task and waits; delete the item after the test |

## Troubleshooting

| What you see | What to check |
|---|---|
| The upload is rejected with a validation code (`ASKILL-...`) | The package was changed by hand: each skill folder needs a `SKILL.md` whose `name` matches the folder. Rebuild it with the script. |
| The upload is rejected because a property isn't allowed | You're on a channel that requires manifest version 1.28: set `manifestVersion` to `1.28` and `$schema` to the v1.28 URL, remove `packageName`, and see the 1.28 connector rules in the Cowork plugin article. |
| The connector keeps asking you to sign in, or sign-in fails | The redirect URI of the app registration, the base URL of the OAuth client registration (exactly the MCP server URL), the scope, and admin consent. |
| The data agent returns 401 or 403 | The demo user's access to the workspace, the data agent and its data sources, the delegated permissions of the app registration, and the data agent tenant settings. The agent must be published. |
| A data question times out | Ask the data agent once in Fabric to warm it up, and ask narrower questions. Learn recommends that connector tools answer within 30 seconds. |
| Cowork answers without the plugin's skills | Name the skill in the prompt ("Use tt-supply-risk to ..."), or add the custom instructions of step 6. |
| A list item can't be created | The list names *{{plugin_incident_list}}* and *{{plugin_task_list}}*, and the demo user's edit rights on the site. |

> [!NOTE]
> When you consume a Fabric data agent through MCP, its answers can leave Fabric's compliance boundary and
> geographic region, and are processed under the terms of the MCP client, here Cowork. That's fine for this
> synthetic data; check it before you use the pattern with real data.

## Checklist before the demo

- [ ] Both data agents are published and answer the part 4 questions in Fabric.
- [ ] The plugin is installed, shows {{plugin_skill_count}} skills and 2 connectors, and the demo user has signed in
      to both connectors.
- [ ] The three checks above return the expected values.
- [ ] The lists *{{plugin_incident_list}}* and *{{plugin_task_list}}* exist and are empty, and there are no old
      drafts in the demo mailbox.

## Next steps

Rehearse the storyline in Cowork: [Run the demo in Cowork](tutorial-6-1-run-demo-cowork.md).
