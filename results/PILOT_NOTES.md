# Pilot (2026-11-23): NREL SRRL BMS, Golden CO, 2018 tuning, 2019 test

Scripts: src/data/fetch_midc.py, src/eval/predictors.py, src/eval/node_sim.py, src/eval/pilot.py. Output: results/pilot.txt, results/pilot_managers.csv.
Data: global horizontal irradiance (CMP22), 1-minute, 30-minute slots; 730 days, no gap days. NREL is now the National Laboratory of the Rockies; API host midcdmz.nlr.gov.

## What the pilot confirms

- The pipeline works end to end: data fetch, predictors, tuning on one year and testing on the next, node simulation with finite and leaky storage.
- It runs fast on this PC (whole pilot in minutes), so the full grid is feasible.

## Predictor error, 2019 (paper defaults)

| Predictor | MAPE, slots above 1% of max | MAPE, above 10% of max | nMAE | nRMSE |
|---|---|---|---|---|
| Last slot (persistence) | 0.457 | 0.276 | 0.223 | 0.315 |
| Same slot yesterday | 0.775 | 0.444 | 0.381 | 0.588 |
| EWMA (Kansal 2007) | 0.745 | 0.391 | 0.339 | 0.497 |
| WCMA (Piorno 2009) | 0.388 | 0.241 | 0.196 | 0.294 |
| Pro-Energy (Cammarano 2012) | 0.385 | 0.233 | 0.191 | 0.299 |

Tuned on 2018, scored on 2019: WCMA alpha 0.3, D 10, K 1 (paper: 0.7, 4, 3) gives nMAE 0.169; Pro-Energy nMAE 0.187.

Readings (provisional):
1. The same predictions give an "error" between 0.20 and 0.39 (WCMA) depending only on the metric and on which low-light slots are excluded. The published WCMA figure (9.8%) is not reproduced under any of these four definitions. Gate not passed yet: we need Piorno et al. 2009 to see their exact error definition and data before concluding anything. If our implementation is right, metric choice alone explains much of why the published numbers cannot be compared.
2. Plain persistence (last slot) is within 3 points of WCMA on nMAE.
3. Tuned parameters differ sharply from the published defaults, so defaults do not transfer across sites or years.

## Managers (2019; harvest scaled to 0.3, 0.6, 1.2 times full-load demand; storage 2 to 72 hours; leakage 0 or 1% per hour)

- Above about 8 hours of storage, the choice of predictor makes almost no difference to downtime or duty cycle.
- At 2 hours of storage it matters: EWMA and yesterday-persistence cause 4-10% downtime; WCMA and Pro-Energy are close to the oracle.
- Large leaky stores perform worst at low harvest (72 h with 1% per hour leakage: duty cycle 0.07 against 0.26 without leakage).
- The simple reactive controller had zero downtime everywhere and equal or higher duty cycle in most settings.

Caveat on the manager results: the pilot's predictive manager is a simplified harvest-following controller written for the pipeline test, not Kansal's day-ahead energy-neutral algorithm, LT-ENO, or OPT. The reactive controller's advantage may come from that simplification. These results only show that the question is worth asking (hypotheses H2 and H3); the faithful implementations come from the original papers.

## Before the full study

1. Get the original method papers (manual list, round 3) and implement Kansal's ENO, LT-ENO, and OPT faithfully; add multi-step (day-ahead) forecasts.
2. Pass the WCMA gate: match the published error under the published definition and data, or document why it cannot be matched.
3. Fix the metric set before the main runs and report all of them (the metric dependence is itself a result).
