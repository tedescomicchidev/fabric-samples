// Checks whatIf.ts against the expected outcomes in s1-day.sample.json.
// Run: node tt/plant/whatIf.check.mjs   (Node.js 22.18 or later loads the .ts file directly)
import { readFileSync } from "node:fs";
import { simulateDecision } from "./whatIf.ts";

const fixture = JSON.parse(readFileSync(new URL("./s1-day.sample.json", import.meta.url), "utf8"));
let ok = 0;
for (const s of fixture.scenarios) {
  const got = simulateDecision(fixture.day, fixture.hours, s.decision);
  const diff = Object.keys(s.expected).filter((k) => got[k] !== s.expected[k]);
  if (diff.length === 0) {
    ok += 1;
    console.log(`ok    ${s.label}`);
  } else {
    console.log(`FAIL  ${s.label}: ` + diff.map((k) => `${k} ${got[k]} (expected ${s.expected[k]})`).join(", "));
  }
}
console.log(`${ok} of ${fixture.scenarios.length} scenarios match`);
process.exit(ok === fixture.scenarios.length ? 0 : 1);
