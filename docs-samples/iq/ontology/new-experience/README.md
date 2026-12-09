# Ontology tutorial sample data: Track & Trace edition

This folder holds a **synthetic Track & Trace data set** for the
[Fabric IQ ontology (preview) tutorial](https://learn.microsoft.com/fabric/iq/ontology/tutorial-0-introduction),
replacing the Lakeshore Retail sample. It supports a demo storyline: a Track & Trace operations
specialist uses agents over an ontology to connect aggregation errors, authority submissions,
shipments and supply-chain risk.

All data is fictional. No real company, factory, market, customer or tax-authority data is used.

**Start here: [the Track & Trace ontology tutorial](tutorial/README.md).** It follows the Learn tutorial with this
data, adds the demo agents, and ends with the demo script and what each scene demonstrates.

| Folder or file | Use in the tutorial |
|---|---|
| `lakehouse/` | Upload to the lakehouse **TrackTraceLH** and load each file (and the `pack` folder) to a table |
| `eventhouse/` | Load into the eventhouse **TrackTraceEH** as tables `TraceEvent` and `LineScannerTelemetry` |
| `notebooks/create_semantic_model.ipynb` | Run in Fabric to create the semantic model **TrackTraceKPIs** (replaces `SalesReport.pbix`) |
| `notebooks/create_ontology.ipynb` | Optional: run in Fabric to create the ontology **TrackTraceOntology** of parts 1 and 2 in one step ([shortcut](tutorial/tutorial-1-2-shortcut.md)) |
| `notebooks/setup_workspace.ipynb` | Optional: run in Fabric to set up part 0 (lakehouse, eventhouse, semantic model, with the data downloaded from GitHub) and create the ontology of parts 1 and 2 in one run ([shortcut](tutorial/tutorial-0-2-shortcut.md)) |
| `semantic-model/` | Source data of that semantic model, for reference. Don't upload it. |
| `work-context/` | Emails, Teams messages and SOPs for the Work IQ part of the demo |
| [`cowork-plugin/`](cowork-plugin/README.md) | The T&T Copilot plugin for Copilot Cowork ([part 5.1](tutorial/tutorial-5-1-build-cowork-plugin.md)): a skills-only package to upload, and `build_plugin.py` to add the connectors to your data agents |
| `notebooks/setup_experiences.ipynb`, `notebooks/simulate_line_events.ipynb` | Optional: set up the user experiences of [part 8](tutorial/tutorial-8-user-experiences.md) in one run (semantic model **TrackTraceUX**, reports, paginated report, scorecard, Real-Time Dashboard), and stream live line events during the demo |
| [`experiences/`](experiences/) | Part 8: readable copies of the generated artifacts, the partner portal (Power BI Embedded) and the Fabric app kit (Rayfin) |
| [`tutorial/`](tutorial/README.md) | **The tutorial**: parts 0 to 4 follow the Learn ontology tutorial with this data, part 5 builds the demo agents, part 6 is the demo script with what each scene demonstrates, parts 5.1 and 6.1 are the Copilot Cowork variant, part 8 covers the user experiences and when to use which |
| [`README_data.md`](README_data.md) | Row counts, seeded scenarios S1-S6 and design choices |
| `generator/` | `generate_data.py` (fixed seed), `validate_data.py`, the tutorial templates, `ontology_spec.py` (the ontology that the notebooks create), `setup_notebook.py` (writes the setup notebook with its data manifest), `cowork_plugin.py` (writes the Cowork plugin), and `ux_model.py` with `ux_experiences.py` (the part 8 model, artifacts and notebooks; static files in `experience_files/`) |

Data snapshot: **2026-11-25 07:00 UTC**. To move the storyline to another week, run
`python generator/generate_data.py --as-of <a Wednesday>T07:00:00Z`.
