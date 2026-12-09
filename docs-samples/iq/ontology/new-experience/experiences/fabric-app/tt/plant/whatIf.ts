// "Test a decision" for the plant screen (tutorial part 8.4, plant screen).
//
// The question: the case aggregation scanner degrades. Should the line run on in BYPASS (no line stop on missing
// reads) until the technician has fixed it, or STOP until then? And what if the fix came earlier or later?
//
// Inputs are the rows the screen already loaded for one line and one day (queries P1 and P2 in plant-queries.dax),
// all in factory local time. Rules, kept simple on purpose so a presenter can explain them:
//   - The line produces at the rate it actually ran in each hour (the plan rate when it didn't run).
//   - Mismatched cases happen only while the case station is in BYPASS, at the rate observed in that hour
//     (mismatches per bypass minute). Hours without an actual bypass use the day's average rate.
//     Mismatches outside the bypass hours are kept as they happened.
//   - A STOP loses the cases the line would have produced in the stopped minutes, and creates no mismatches.
//   - With the actual decision (BYPASS from the start to the end of the bypass period, no repair stop), the result
//     equals what happened. That is the self-check in plant-acceptance.md.
// This is an illustration for a decision conversation, not a forecast.
//
// No dependencies; times are "yyyy-mm-ddThh:mm:ss" strings in factory local time (no time zone).

export interface HourRow {
  hourLocal: string;          // LineHour[hour_local]
  planCases: number;          // LineHour[plan_cases]
  casesAggregated: number;    // LineHour[cases_aggregated]
  casesWithMismatch: number;  // LineHour[cases_with_mismatch]
  minutesBypass: number;      // StationHour[minutes_bypass] of station CASE_AGGREGATION, 0 when there is no row
}

export type Mode = "BYPASS" | "STOP";

export interface Decision {
  mode: Mode;
  startLocal: string;         // when the station degraded and the decision was taken (StationStatus[from_local])
  fixedLocal: string;         // when the scanner is fixed
  repairStopMinutes: number;  // line stop needed for the repair itself
}

export interface Outcome {
  casesOut: number;
  planCases: number;
  shortVsPlan: number;
  mismatchCases: number;
  casesLostToStop: number;
  bypassMinutes: number;
  stopMinutes: number;
  rejectionRisk: boolean;     // any mismatched case can make the authority reject the shipment's submission
}

function minutesFrom(day: string, local: string): number {
  const t = Date.parse(local + "Z");
  const d = Date.parse(day + "T00:00:00Z");
  return (t - d) / 60000;
}

function overlap(a0: number, a1: number, b0: number, b1: number): number {
  return Math.max(0, Math.min(a1, b1) - Math.max(a0, b0));
}

export function simulateDecision(day: string, hours: HourRow[], decision: Decision): Outcome {
  const bypassHours = hours.filter((h) => h.minutesBypass > 0);
  const totMismatch = bypassHours.reduce((s, h) => s + h.casesWithMismatch, 0);
  const totBypass = hours.reduce((s, h) => s + h.minutesBypass, 0);
  const globalRate = totBypass ? totMismatch / totBypass : 0;

  const start = minutesFrom(day, decision.startLocal);
  const fixed = Math.max(start, minutesFrom(day, decision.fixedLocal));
  const rep = decision.repairStopMinutes ?? 0;
  const wb: [number, number] = decision.mode === "BYPASS" ? [start, fixed] : [start, start];
  const ws: [number, number] = decision.mode === "BYPASS" ? [fixed, fixed + rep] : [start, fixed + rep];

  let out = 0, mism = 0, lost = 0, plan = 0, byp = 0, stop = 0;
  for (const h of hours) {
    const h0 = minutesFrom(day, h.hourLocal);
    const h1 = h0 + 60;
    const cases = h.casesAggregated;
    const rate = (cases ? cases : h.planCases) / 60;
    const bNew = overlap(wb[0], wb[1], h0, h1);
    const sNew = overlap(ws[0], ws[1], h0, h1);
    const base = h.minutesBypass > 0 ? 0 : h.casesWithMismatch;
    const perMin = h.minutesBypass > 0 ? h.casesWithMismatch / h.minutesBypass : globalRate;
    const lostH = Math.min(cases, rate * sNew);
    const casesNew = cases - lostH;
    mism += Math.min(casesNew, base + perMin * bNew);
    out += casesNew;
    lost += lostH;
    plan += h.planCases;
    byp += bNew;
    stop += sNew;
  }
  // Math.round (half up); the generator that computed the acceptance numbers rounds the same way.
  const r = (v: number) => Math.round(v);
  return {
    casesOut: r(out),
    planCases: r(plan),
    shortVsPlan: Math.max(0, r(plan) - r(out)),
    mismatchCases: r(mism),
    casesLostToStop: r(lost),
    bypassMinutes: r(byp),
    stopMinutes: r(stop),
    rejectionRisk: r(mism) > 0,
  };
}
