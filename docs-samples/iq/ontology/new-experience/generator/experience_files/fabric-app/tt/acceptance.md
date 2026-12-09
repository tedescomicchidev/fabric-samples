# Before the demo: checks for the T&T exception workbench

| Check | Expected |
|---|---|
| Sign in to the deployed app with the demo user | The *My queue* page opens without a second sign-in |
| Aggregation mismatches | PL-02 Line 3, {{yday_long}}, {{s1_cases}} cases with mismatch, Market Gamma |
| Rejected submissions | {{ux_open_rejection_ids}}, MISSING_AGGREGATION_DATA |
| Delayed shipments | {{s2_ship}}, {{ux_partner_s2_name}}, {{s2_delay}} hours late (departure) |
| Assign, root cause, attachment | Saved, and still there after reload |
| A user without Build permission on {{ux_model}} | The queues show an error, not data (queries run with each user's own permissions) |
