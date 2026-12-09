# Track & Trace tutorial part 8.7: Partner portal with Power BI Embedded

**Use it when** the viewer is outside the company: logistics partners and distributors should see their own slice,
in a simple website, without a Power BI licence. **Why:** with *embed for your customers* (also called *app owns
data*), your site signs the partner in, a small back end asks Power BI for an embed token with the partner's identity,
and row-level security in the model filters the rows.

In this part you run the **T&T partner portal**: carriers sign in and see only their own shipments, delays and
estimated arrivals, from the report **{{ux_partner_report}}** on **{{ux_model}}**.

## Choose the embedding option

| Option | Who views | Licence for viewers | Row-level security | For T&T data |
|---|---|---|---|---|
| **Publish to web** | Anyone on the internet, no sign-in | None | Not supported; model detail data is exposed | **Never** |
| **Secure embed** (no-code iframe) | Your own users, signed in | Power BI licence each | Yes | Internal users only |
| **Embed for your customers** | External users of your site | None (the capacity pays) | Yes, with an effective identity per user | **Recommended for partners** |

## What I want to demonstrate

- **Same model, outside the company.** The portal uses the same **{{ux_model}}** as the internal report; nothing is
  copied or exported for partners.
- **Each partner sees only its own rows.** Sign in as {{ux_partner_s2_name}}: {{ux_partner_s2_count}} shipments, among
  them the delayed {{s2_ship}}. Sign out and sign in as {{ux_partner_first_name}}: only its {{ux_partner_first_count}}
  shipments. The filter is the role **{{ux_role}}** (`Partner[partner_id] = USERNAME()`), applied inside Power BI.
- **No licence, no Power BI sign-in for partners.** They use the site's own login.

## Architecture

```mermaid
flowchart LR
    P([Partner]) -->|sign in| W[portal.py<br/>simple website]
    W -->|client credentials| E[Microsoft Entra ID]
    W -->|GenerateToken<br/>username = partner ID<br/>role {{ux_role}}| API[Power BI REST API]
    P -->|embed token| R[Report {{ux_partner_report}}]
    R --> M[(Model {{ux_model}}<br/>role {{ux_role}})]
```

Production needs capacity: a Fabric F SKU or a Power BI Embedded A SKU. Free trial embed tokens are for development
only.

## One-time setup (manual, needs an administrator)

1. **App registration.** In the Microsoft Entra admin center: **App registrations > New registration**, name
   *TT Partner Portal*, single tenant, no redirect URI. Copy the **Application (client) ID**. Under **Certificates &
   secrets**, create a client secret and copy its value. No API permissions are needed for app-only embedding.
1. **Security group (recommended).** Create a security group *TT Embed Apps* and add the app's service principal.
1. **Tenant setting.** In the Fabric admin portal > **Tenant settings > Developer settings**, turn on **Service
   principals can call Fabric public APIs** for the group.
1. **Workspace access.** Add the service principal to the tutorial workspace as **Member**: either in **Manage
   access**, or set `EMBED_SERVICE_PRINCIPAL_OBJECT_ID` in [`{{ux_setup_nb}}`](../{{ux_setup_nb}}) to the object ID of
   the Enterprise application and let the notebook do it.

## Shortcut: the report

Run [`{{ux_setup_nb}}`](../{{ux_setup_nb}}) with `CREATE_PARTNER_REPORT = True`. It creates **{{ux_partner_report}}**
(cards, a delay-by-market chart and the shipment table) and prints the values for the portal's `.env` file.

To build the report by hand instead: on **{{ux_model}}**, create a report with cards *Shipments*, *On-Time Arrival %*,
*Delayed Shipments* and *Avg Arrival Delay (h)*, a column chart of *Avg Arrival Delay (h)* by Market > market_name,
and a table of Shipment columns (shipment_id, destination, status, planned_departure, planned_arrival, arrival,
arrival_is_estimate). Use only Shipment, Partner and Market fields: the role hides LineShift and Submission from
partners.

## Run the portal

The portal in [`experiences/partner-portal/`](../experiences/partner-portal/README.md) is a single Python file with no
dependencies beyond the standard library.

1. Copy `.env.example` to `.env`. Fill in `CLIENT_ID`, `CLIENT_SECRET`, a `DEMO_PASSCODE` of your choice, and the IDs
   the notebook printed. Never commit `.env`.
1. Run `python portal.py` and open <http://127.0.0.1:8000>.
1. Sign in with a partner and the passcode. The partners in the sample data are {{ux_partner_portal_partners}}.

## Check the security before the demo

1. In the service, open **{{ux_model}}** > **...** > **Security** > role **{{ux_role}}** > **Test as role**, with
   *Other user* = `{{ux_partner_s2}}`. The report shows only {{ux_partner_s2_name}}'s shipments.
1. In the portal, sign in as two different partners and compare the shipment counts.

> [!NOTE]
> Workspace members bypass row-level security when they open the report in the service. Partners never do: the
> portal's embed token always carries the partner's identity and role.

## Rehearse

| Step | Expected |
|---|---|
| Sign in as {{ux_partner_s2_name}} ({{ux_partner_s2}}) | {{ux_partner_s2_count}} shipments; {{s2_ship}} is DELAYED with an estimated arrival |
| Sign in as {{ux_partner_first_name}} ({{ux_partner_first}}) | {{ux_partner_first_count}} shipments, none of {{ux_partner_s2_name}}'s |
| Look for submissions or line data | Not available: the role filters LineShift and Submission to nothing |

Talking point: "{{ux_partner_s2_name}} gets the same truth we have about its trucks, in its own portal, without a licence and
without seeing anyone else's shipments. And we didn't copy a single row to give it to them."

## Troubleshooting

| Symptom | What to check |
|---|---|
| HTTP 401 from the token endpoint (server log) | Client ID or secret; the secret value, not its ID |
| HTTP 401 or 403 from Power BI | The tenant setting for service principals, and the service principal as Member of the workspace |
| `GenerateToken` fails with an RLS error | The role name in `.env` (`RLS_ROLE`, default {{ux_role}}) must match the model; the report must be on **{{ux_model}}** |
| The page stays empty | The browser must reach `cdn.jsdelivr.net` for the Power BI JavaScript client |

## Next steps

You've built the eight experiences. To clean them up, see [part 7](tutorial-7-conclusion.md#clean-up-resources).

> [!div class="nextstepaction"]
> [Back to part 8: When to use which experience](tutorial-8-user-experiences.md)
