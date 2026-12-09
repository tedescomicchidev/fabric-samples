# Before the demo: checks for the plant screen

{{ux_plant_line}} on {{ux_plant_day_long}}, factory local time. The numbers come from the sample data; the generator
computed them with the same rules as `whatIf.ts`.

| Check | Expected |
|---|---|
| `node tt/plant/whatIf.check.mjs` | `4 of 4 scenarios match` |
| Open `/plant`, tab Operations | {{ux_plant_line}}, {{ux_plant_day_long}}, clock {{ux_plant_clock}}, badge REPLAY |
| Status lights at {{ux_plant_clock}} | Case packer *bypass* (red), callout `BYPASS · {{ux_plant_bypass_rr}}%`; bundler *running*, about {{ux_plant_bundle_rr}}% |
| Left panel, Shift A at {{ux_plant_clock}} | {{ux_plant_clock_out}} cases out so far, {{ux_plant_clock_mismatch}} with mismatch |
| Shift A at the end | {{ux_plant_a_out}} of {{ux_plant_a_plan}} cases, {{ux_plant_a_mismatch}} with mismatch |
| Shift B at the end | {{ux_plant_b_out}} of {{ux_plant_b_plan}} cases, {{ux_plant_b_mismatch}} with mismatch |
| Day | {{ux_plant_out}} of {{ux_plant_plan}} cases, {{ux_plant_mismatch}} with mismatch |
| Timeline | Bypass band {{ux_plant_bypass_from}} to {{ux_plant_bypass_to}}; markers {{ux_plant_fault}} fault, {{ux_plant_bypass_log}} bypass on, {{ux_plant_repair}} repair |
| *Play the day* | The clock runs to 22:00; the case packer turns back to *running* at {{ux_plant_bypass_to}} |
| Click the case packer | Detail panel: the bypass period, the read rate per hour, the three maintenance entries |

## Test a decision

| Decision | Cases out | Mismatched | Short vs plan | Lost to the stop |
|---|---|---|---|---|
| What happened: bypass from {{ux_plant_bypass_from}}, fixed at {{ux_plant_bypass_to}} (default) | {{ux_plant_actual_cases_out}} | {{ux_plant_actual_mismatch_cases}} | {{ux_plant_actual_short_vs_plan}} | {{ux_plant_actual_cases_lost_to_stop}} |
| Bypass, technician fixes it at 09:00, 30 min repair stop | {{ux_plant_early_fix_cases_out}} | {{ux_plant_early_fix_mismatch_cases}} | {{ux_plant_early_fix_short_vs_plan}} | {{ux_plant_early_fix_cases_lost_to_stop}} |
| Stop the line instead, fixed at 09:00, 30 min repair | {{ux_plant_stop_early_cases_out}} | {{ux_plant_stop_early_mismatch_cases}} | {{ux_plant_stop_early_short_vs_plan}} | {{ux_plant_stop_early_cases_lost_to_stop}} |
| Stop the line until the actual repair at {{ux_plant_bypass_to}} | {{ux_plant_stop_late_cases_out}} | {{ux_plant_stop_late_mismatch_cases}} | {{ux_plant_stop_late_short_vs_plan}} | {{ux_plant_stop_late_cases_lost_to_stop}} |

## Overview and Analytics

| Check | Expected |
|---|---|
| Overview, line tiles | {{ux_plant_line}} with an orange border and {{ux_plant_mismatch}} mismatches; the other lines without |
| Overview, KPI cards | Aggregation error rate *behind* its 0.5% target; the values match the operations report (part 8.1) for the same 7 days |
| Analytics | {{ux_plant_line}} stands out in the error rate per line and week; Market Gamma's acceptance drops in the last week |
