# Before the demo: checks for the plant screen

PL-02 Line 3 on Tuesday 24 November 2026, factory local time. The numbers come from the sample data; the generator
computed them with the same rules as `whatIf.ts`.

| Check | Expected |
|---|---|
| `node tt/plant/whatIf.check.mjs` | `4 of 4 scenarios match` |
| Open `/plant`, tab Operations | PL-02 Line 3, Tuesday 24 November 2026, clock 08:00, badge REPLAY |
| Status lights at 08:00 | Case packer *bypass* (red), callout `BYPASS · 91.9%`; bundler *running*, about 99.9% |
| Left panel, Shift A at 08:00 | 19 cases out so far, 3 with mismatch |
| Shift A at the end | 79 of 80 cases, 63 with mismatch |
| Shift B at the end | 80 of 80 cases, 57 with mismatch |
| Day | 160 of 160 cases, 120 with mismatch |
| Timeline | Bypass band 07:40 to 19:40; markers 07:20 fault, 07:38 bypass on, 19:40 repair |
| *Play the day* | The clock runs to 22:00; the case packer turns back to *running* at 19:40 |
| Click the case packer | Detail panel: the bypass period, the read rate per hour, the three maintenance entries |

## Test a decision

| Decision | Cases out | Mismatched | Short vs plan | Lost to the stop |
|---|---|---|---|---|
| What happened: bypass from 07:40, fixed at 19:40 (default) | 160 | 120 | 0 | 0 |
| Bypass, technician fixes it at 09:00, 30 min repair stop | 155 | 13 | 5 | 5 |
| Stop the line instead, fixed at 09:00, 30 min repair | 142 | 0 | 18 | 18 |
| Stop the line until the actual repair at 19:40 | 40 | 0 | 120 | 120 |

## Overview and Analytics

| Check | Expected |
|---|---|
| Overview, line tiles | PL-02 Line 3 with an orange border and 120 mismatches; the other lines without |
| Overview, KPI cards | Aggregation error rate *behind* its 0.5% target; the values match the operations report (part 8.1) for the same 7 days |
| Analytics | PL-02 Line 3 stands out in the error rate per line and week; Market Gamma's acceptance drops in the last week |
