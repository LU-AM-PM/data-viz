# Question 2 decision log

## Data and measures

Use all 12 instructor-provided 2025 files in `data/raw/`; the existing project log records their provenance and Zenodo mirror. Raw files remain unchanged.

Count scheduled departures at the origin airport, including cancellations and diversions. Identify airports by BTS airport ID and validated code/city labels. Counts measure flights, not passengers or unique routes.

Keep Q1's boundaries: Short <500 miles; Medium 500 to <1,250; Long >=1,250. Airport haul share is band departures divided by all airport departures. Location quotient (LQ) divides that share by the network's share for the same holiday. Holiday change is the airport's holiday share minus its matched baseline, in percentage points.

## Holiday windows, inclusive

| Holiday | 2025 window |
| --- | --- |
| New Year | January 1-5 |
| Memorial Day | May 22-27 |
| Independence Day | July 2-7 |
| Labor Day | August 28-September 2 |
| Thanksgiving | November 25-December 1 |
| Christmas | December 20-28 |

Holiday dates follow the [OPM calendar](https://www.opm.gov/policy-data-oversight/pay-leave/federal-holidays/#url=2025). Surrounding windows are analyst choices covering lead-in and return travel, fixed before inspecting rankings. New Year keeps Q1's window but misses December 2024. Compare shares because window lengths differ.

## Comparison dates

Match each window date to four same-weekday dates within 56 days and 2025. Prefer two before/two after; fill unavailable sides with the nearest eligible dates. Exclude the six windows expanded by two days, other federal holidays +/-2 days, January 1-7, and December 20-31. Exact matches are exported.

Each match has weight 1/4; repeated dates accumulate weights. Calculate baseline shares from weighted counts. New Year uses later-only controls; Christmas uses earlier-only controls, sometimes eight weeks earlier. Differences may reflect seasonal or airline schedules and do not establish causal holiday effects.

## Cleaning

`scripts/question_two.py` selects required fields, normalizes codes, and parses dates/numbers. Checks cover schemas, full date coverage, date/month/weekday agreement, positive finite distances, airport IDs/labels, flight identifiers, scheduled times, and cancellation/diversion flags.

Duplicate keys use date, airline, flight number, origin/destination IDs, and scheduled departure. Unresolved problems stop processing and export candidates; no silent removal or imputation. Same-airport operations are flagged for inspection. Aggregates reconcile with source counts.

**Result:** 7,001,619 operations, 365 dates, 352 origin airports, 14 airlines. No audit failures, code normalizations, or exclusions. Checks concern Q2's fields; arrival-delay blanks do not exclude scheduled departures.

## Selection and sensitivity

Rankings require >=100 holiday and >=100 baseline-equivalent departures per airport/window. All airports remain in network denominators and exported profiles. Zero band counts are valid; zero airport totals give undefined shares.

Repeat at 50/250 departures and widen windows by two days per side, clipped to 2025. Compare window results on common eligible airports. Ties favor higher holiday traffic, then airport code. No automatic significance tests are used.

The heatmap selects three highest median-LQ airports per band, eligible in >=3 windows, plus the five busiest full-year origins. The change chart selects six largest absolute differences per window. These are selected views, not exhaustive rankings or proven anomalies. Geography can explain concentration.

## Outputs and disclosure

Tables and findings: `data/processed/question_two/`. Figures: `figures/question_two/`. No sampling is used. Code creation and review were assisted by codex.
