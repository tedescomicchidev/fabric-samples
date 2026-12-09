# Plant screen: design spec

A plant screen for the shift, in the style of a designed operations dashboard: one line, three ways to read it
(**Overview** for the review, **Operations** for the shift, **Analytics** for the last four weeks), the same measures
under all three. The scene is an isometric drawing of the packaging line with live status lights; the panels around
it carry the numbers. The look: warm, light, calm, with one accent colour for what needs attention.

![Plant scene preview](plant-scene-preview.png)

## Data and files

| File | Use |
|---|---|
| `plant-queries.dax` | Queries P0 to P8. Don't write other DAX without querying the model metadata first |
| `plant-scene.svg` | The isometric scene, 1400 x 820 view box. Inline it (don't load it as an `<img>`) so the app can style it |
| `stations.json` | Per station: id, label, SVG group id, status light id, telemetry station, anchor point in SVG coordinates |
| `whatIf.ts` | The *Test a decision* calculation. Use it as it is; it has no dependencies |
| `s1-day.sample.json`, `whatIf.check.mjs` | The expected what-if results; `node tt/plant/whatIf.check.mjs` checks `whatIf.ts` |

The SVG has a `<g class="station" id="st-<ID>" data-station="<ID>">` per station and a status light
`<circle id="light-<ID>" class="status-light status-running">`. Set the light's class to `status-running`,
`status-degraded`, `status-bypass` or `status-idle` (the colours are in the SVG's `<style>`), and add `selected` to the
station group the user clicked. Place HTML callouts with the `anchor` of `stations.json`, scaled from the view box to
the rendered size.

## Palette and type

| Token | Value | Use |
|---|---|---|
| Background | `#F6F1EA` | Page and scene background |
| Surface | `#FFFFFF` at 92% opacity, radius 20 px, soft shadow | Floating panels over the scene |
| Dark surface | `#4A2E1D` | Bottom bar (shift progress, stations) |
| Ink | `#3B2A1E`; muted `#8C7B6B` | Text |
| Accent | `#F2B233` (amber) | Running, produced, selected |
| Alert | `#E8743B` (orange), `#D9573B` (red) | Degraded, bypass, lost, short |
| Idle | `#BDB3A6` | Idle, not producing |

Big numbers (48 to 56 px, light weight) with a small muted unit; labels in 12 px small caps with letter spacing.
One accent per panel. No gridlines, no legends where a label does the job; titles state the finding.

## Layout (desktop, 1440 x 900 and up)

The scene fills the page. Panels float over it:

```
+--------------------------------------------------------------------------------------------------+
| [logo] Riverbend Plant         ( Overview | *Operations* | Analytics )    <day> · <shift>  [Day v] |
|        <LINE> · <SKU>                                                                             |
| +---------------+                                                        +---------------------+ |
| | Shift | Day    |                 isometric scene (plant-scene.svg)      | TEST A DECISION     | |
| | Cases out      |                 status lights + callouts               | case aggregation    | |
| |  out / plan ±n |                                                        | [Bypass | Stop line] | |
| | cases per hour |    ( 03 Case packer · BYPASS · rr% )                 | fixed at  - 09:00 + | |
| |  ||||||||      |                                                        | repair    - 30 min +| |
| | Mismatch | Rwk |                                                        | out · mismatched    | |
| | Shift clock    |                                                        | short vs plan       | |
| |  08:00  REPLAY |                                                        +---------------------+ |
| | [> Play day]   |   legend: running · degraded · bypass · idle                                   | |
| +---------------+                                                                                 |
| +------------------------------------------------------------+ +-------------------------------+ |
| | Shift progress · PL-02 Line 3   produced | to go | mismatched | at end | Stations (read rate)      | |
| | 06:00 ======|bypass band       |==================== 22:00 | |  ( )   ( )   ( )   ( )       | |
| +------------------------------------------------------------+ +-------------------------------+ |
+--------------------------------------------------------------------------------------------------+
```

### Header

- Plant name (`Factory[factory_name]`) and the line label with the SKU of the day if available.
- Tabs **Overview**, **Operations** (default), **Analytics** as a segmented control.
- The selected day and shift, a day picker (default: {{ux_plant_day_long}}), and *Reset view*.

### Operations (the shift)

1. **Left panel**, with a Shift / Day toggle:
   - *Cases out*: cases aggregated against plan (P1), with a chip `+n vs plan` or `-n vs plan`.
   - *Cases per hour*: one rounded bar per hour of the shift (P1 `cases_aggregated`), amber; hours with
     `cases_with_mismatch > 0` in orange; future hours hatched; a dotted line at the plan rate; a marker at the clock.
   - Two small cards: *Cases with mismatch* (P1) and *Read rate, case station* (P2).
   - *Shift clock*: the clock time in large type, with a badge **REPLAY** and a *Play the day* button that moves the
     clock from 06:00 to 22:00 in about 40 seconds. Everything on the screen follows the clock: bars up to the clock,
     the status lights from P3 at the clock time, the timeline marker. The data is imported, not live: don't label it
     *Live*; the Real-Time Dashboard (tutorial part 8.6) is the live view.
2. **Scene** (centre, full bleed): `plant-scene.svg` inline. Status light per station from P3 at the clock time:
   `CASE_AGGREGATION` drives station `CASE_PACKER`, `BUNDLE_AGGREGATION` drives `BUNDLER`; the other stations are
   *running* when the line produced cases in that hour (P1) and *idle* otherwise. A callout pill (white, radius 999)
   at each anchor: `03 Case packer · BYPASS · {{ux_plant_bypass_rr}}%`. Selecting a station opens a detail panel: its P3 periods, its P2
   read rate per hour as a small line, and the P4 maintenance entries for it. Legend at the bottom left of the scene.
3. **Test a decision** (top right): the case aggregation scanner degraded at {{ux_plant_bypass_from}}. Controls: mode
   (*Bypass* or *Stop line*), *fixed at* (minus and plus in steps of 15 minutes), *repair stop* (minus and plus in steps
   of 5 minutes). Result in large type: cases out at the end of the day, mismatched cases, short vs plan, with the
   formula in one muted line (for example `stop {{ux_plant_stop_early_stop_minutes}} min x 10 cases/h = {{ux_plant_stop_early_cases_lost_to_stop}} cases lost`). Use `simulateDecision` from
   `whatIf.ts` with P1 rows (and `minutesBypass` from P2, station `CASE_AGGREGATION`). Default: the actual decision
   (Bypass, fixed at {{ux_plant_bypass_to}}, repair stop 0). When mismatched cases > 0, show in orange: *Cases with
   aggregation gaps: the market's authority can reject the shipment's submission (MISSING_AGGREGATION_DATA).*
4. **Bottom bar, left: Shift progress** (dark surface). Four numbers (produced, to go, mismatched, at end of day)
   and a timeline from 06:00 to 22:00: amber fill up to the clock, an orange band for each bypass period (P3), a
   hatched band for the decision's stop, and small markers for the P4 entries (fault, bypass, repair) with a tooltip.
5. **Bottom bar, right: Stations**: four ring gauges (packer, bundler, case packer, palletizer). The bundler and the
   case packer show the read rate in the hour of the clock (P2); the packer and palletizer show output vs plan for the
   hour (P1). Under each: the status and the read rate or output.

### Overview (the review)

- Four KPI cards from P5 with a status against target (on track, at risk, behind): aggregation error rate (target
  below 0.5%), authority acceptance (98%), submitted within SLA (99%), delayed shipments. Each card: the value, the
  target, and one line of context.
- A tile per line from P0: line label, cases out vs plan as a thin bar, mismatches as a number; orange border when
  mismatches > 0. Clicking a tile opens that line in **Operations**.

### Analytics (the last four weeks)

- Error rate per line and week (P6): small multiples or a slope per line, the worst line highlighted, the rest grey.
- Mismatches per shift and market (P7): horizontal bars, largest first.
- Acceptance per market and week (P8): a line per market against the 98% target line.
- Titles state the finding (for example *PL-02 Line 3 drove the week's errors*), computed from the data.

## Behaviour

- Loading: skeletons in the panels, the scene visible with idle lights. Errors: show the error in the panel, never
  invented data.
- The selected line, day, tab and clock are in the URL, so a link opens the same view.
- Keyboard: tabs, stations and controls are reachable; stations have an accessible name from `stations.json`.
- Mobile (below 900 px): the scene on top at full width, panels stacked below it; the bottom bar becomes two cards.
- The workbench screens of `tt/copilot-prompt.md` stay. From the case packer's detail panel, *Open exception* goes to
  the PL-02 Line 3 mismatch in the exception workbench.
