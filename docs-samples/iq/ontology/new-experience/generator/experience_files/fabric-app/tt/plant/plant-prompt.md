# Prompt for the coding agent: T&T plant screen

Use this prompt after the exception workbench (`tt/copilot-prompt.md`) builds, or on its own in a fresh project.
Paste everything below the line into GitHub Copilot (agent mode) in the project folder. Expect several rounds: start
with the Operations tab, check it against `tt/plant/plant-acceptance.md`, then add Overview and Analytics.

---

Add a **plant screen** to this Fabric app: a designed operations dashboard for one packaging line, with the tabs
Overview, Operations and Analytics, built on the existing `ttmodel` connector (semantic model {{ux_model}}).

Before editing:
1. Read the repository instructions and skills of the template, `rayfin/rayfin.yml`,
   `rayfin/connectors/ttmodel/schema.ts`, and the template's data-access, visualization, formatting and validation
   patterns.
2. Read `tt/plant/plant-design.md` completely. It is the spec: layout, palette, type, behaviour. Follow it closely.
3. Read `tt/plant/plant-queries.dax`. Use queries P0 to P8 as they are, replacing only the tokens `__LINE_ID__`,
   `__Y__`, `__M__`, `__D__` as the file describes. Query the model metadata before you write any other DAX.
4. Look at `tt/plant/plant-scene.svg` and `tt/plant/stations.json`.

Build:
- A route `/plant` (and a link from the app's navigation) with the three tabs. Operations is the default tab and the
  first one to finish.
- Inline the SVG as a component (import it as raw text or convert it once to JSX; keep its ids, classes and
  `<style>`). Colour the status lights by setting their class; place the callouts as HTML at the `stations.json`
  anchors, scaled to the rendered size. Clicking a station selects it and opens its detail panel.
- The shift clock replays the selected day (default {{ux_plant_day_long}}, {{ux_plant_line}}, clock {{ux_plant_clock}}). Everything follows
  the clock as the spec describes. It is a replay of imported data: never label it live.
- *Test a decision* uses `simulateDecision` from `tt/plant/whatIf.ts` unchanged. Copy the file into the source tree
  if the build needs it there, and run `node tt/plant/whatIf.check.mjs` to confirm it still returns the expected
  outcomes.
- Charts: use the template's visualization library if it has one; otherwise draw them with SVG in React (bars,
  ring gauges, the timeline). Don't add a charting dependency only for these.
- Read data only through `client.connectors.ttmodel.executeQuery()` with `resultSetRowCountLimit: 1000`; check
  `result.status` before using rows. Load P0 to P4 when the line or day changes, P5 to P8 when their tab opens;
  reuse results while the clock moves.

Requirements:
- Keep the template's Fabric sign-in flow. No credentials, tokens, other sign-in flows, or direct calls to the
  Execute Queries REST API.
- Times: show factory local time as `hh:mm` (the `*_local` columns); never convert them again.
- Never replace a failed query with mock data; show the error in the panel.
- Desktop and mobile layouts as in the spec; check both with the template's browser validation.

Acceptance (with the sample data, {{ux_plant_line}}, {{ux_plant_day_long}}):
- At clock {{ux_plant_clock}}: the case packer's light is *bypass*, its callout shows BYPASS and {{ux_plant_bypass_rr}}%; cases out so far {{ux_plant_clock_out}}, mismatched {{ux_plant_clock_mismatch}}.
- Shift A: {{ux_plant_a_out}} of {{ux_plant_a_plan}} cases, {{ux_plant_a_mismatch}} with mismatch. Shift B: {{ux_plant_b_out}} of {{ux_plant_b_plan}}, {{ux_plant_b_mismatch}} with mismatch. The timeline shows the bypass band
  {{ux_plant_bypass_from}} to {{ux_plant_bypass_to}} and markers at {{ux_plant_fault}} (fault), {{ux_plant_bypass_log}} (bypass on) and {{ux_plant_repair}} (repair).
- Test a decision, default (actual): {{ux_plant_actual_cases_out}} cases out, {{ux_plant_actual_mismatch_cases}} mismatched, {{ux_plant_actual_short_vs_plan}} short. Bypass, fixed at 09:00, repair stop 30 min:
  {{ux_plant_early_fix_cases_out}} out, {{ux_plant_early_fix_mismatch_cases}} mismatched. Stop line, fixed at 09:00, repair 30 min: {{ux_plant_stop_early_cases_out}} out, 0 mismatched, {{ux_plant_stop_early_short_vs_plan}} short.

Give me a short plan, make the changes, run the existing build and `node tt/plant/whatIf.check.mjs`, and report the
results with a screenshot of the Operations tab at desktop size.
