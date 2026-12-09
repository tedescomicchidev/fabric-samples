# T&T partner portal (tutorial part 8.7)

A minimal website that embeds the Power BI report **TT Partner Portal** for logistics partners. Each partner
signs in to the site and sees only its own shipments. Partners need no Power BI licence: the site's service
principal asks Power BI for an embed token per partner ("embed for your customers", also called *app owns data*).

```text
Partner's browser ──sign in──> portal.py ──client credentials──> Microsoft Entra ID
        │                          │
        │                          └──GenerateToken (username = partner ID, role Partner)──> Power BI REST API
        └──Power BI JavaScript client, embed token──> report TT Partner Portal ──> model TrackTraceUX
                                                       role Partner: Partner[partner_id] = USERNAME()
```

| File | What it is |
|---|---|
| `portal.py` | The website and its back end. Python 3.9 or later, standard library only (no `pip install`). |
| `static/login.html`, `static/portal.html` | The sign-in page and the page that embeds the report |
| `partners.json` | The partners that can sign in (generated from the sample data): PRT-01 (Vistaline Freight), PRT-02 (Northgate Haulage), PRT-03 (Blueway Transport) |
| `.env.example` | The settings to copy into `.env` |

## Run it

1. Do the one-time setup of tutorial part 8.7: an app registration with a client secret, the tenant setting
   *Service principals can call Fabric public APIs*, and the service principal as **Member** of the workspace.
1. Run `notebooks/setup_experiences.ipynb` (or build the report by hand). Its last cells print the tenant, workspace,
   report and semantic model IDs.
1. Copy `.env.example` to `.env` and fill it in. Keep `.env` out of source control; `.gitignore` already excludes it.
1. Start the site and open <http://127.0.0.1:8000>:

   ```bash
   python portal.py
   ```

1. Sign in as one partner, then sign out and sign in as another one: the cards, the chart and the table change.

## Security notes

- The client secret stays on the server. The browser only receives a short-lived embed token for one report, limited
  to one partner's rows.
- The demo sign-in (a partner list and one passcode) is for the demo only. A real portal uses its own identity
  provider, for example Microsoft Entra External ID, and maps each signed-in user to a partner ID on the server.
- Never use **Publish to web** for this data: anyone with the link could see every partner's rows.
- The site binds to 127.0.0.1. To host it, put it behind HTTPS (for example Azure App Service) and keep the secret in
  a secret store or use a managed identity.

> The data is synthetic. Tested against a local stand-in for Entra and Power BI; run it against your tenant before the demo.
