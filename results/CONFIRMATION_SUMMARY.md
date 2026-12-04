# Confirmation summary (all traces; final 2026-11-25)

Registered result: results/CONFIRMATION.md (frozen code, frozen hypotheses, six outdoor stations, each run once). Indoor and thermal traces are still downloading; H8 and the indoor/thermal parts of H1, H4, H5, H7, H10 are pending (src/eval/confirm_other.py, confirm_verdicts_other.py).

## Registered verdicts (outdoor)

| H | Verdict | Failing traces | Reading |
|---|---|---|---|
| H1 no universal best predictor | not supported | all six | The random forest had the lowest one-step error on every station, with default and tuned classic predictors alike. The opposite of the hypothesis: post-2018 learning predictors consistently win one-step accuracy outdoors. |
| H2 diminishing value of prediction | supported | - | Oracle over EWMA, Kansal, >= 24 h: at most +4.6% duty (Eugene). |
| H3 storage assumption dominates | not supported | UAT | Holds on five stations (downtime 12-44% with perfect prediction; a no-downtime schedule with equal throughput exists). UAT fails because of the instrument outage (below). |
| H4 leakage reverses the ranking | supported | - | All six. |
| H5 Kansal's ambiguity matters | supported | - | 10-19% difference between readings. |
| H6 published WCMA accuracy not reached | not supported | UAT | Median error 0.205-0.274 on five stations against the published 0.098; UAT undefined (outage). |
| H7 learning does not change control outcomes | not supported | UAT, ULL | Holds on four stations; at Lafayette the learning day-ahead predictor changed downtime by 1.4 percentage points (threshold 1), duty by 3.5%. |
| H9 small storage defeats LQ-Tracker | supported | - | Downtime 30-56% at every ratio. |
| H10 leakage defeats LQ-Tracker | supported | - | 0.04-0.07 of the bound. |
| H11 best manager depends on regime | supported | - | All six, both parts. |
| H12 RLMan's ambiguous line decides | supported | - | Downtime spread across readings 0.27-0.43 at 2 h. |
| H13 FHC protects the worst day | not supported | UAT | Holds on five stations; at UAT the Fig. 6 variant was best during the outage. |
| H14 Kansal maximises usable energy | supported | - | All six; Kansal's worst day 0.01-0.07 against FHC's 0.16-0.34. |
| H15 LT-ENO is conservative | not supported | NELHA, UAT, ULL | Below 75% of the bound everywhere (0.54-0.70), but wasted less than 10% of the harvest at Kailua-Kona (7.1%), Tucson (4.5%), and Lafayette (8.2%): conservative, but the waste depends on the climate. |
| H16 FHC's winter scaling does not help | not supported | UAT | Holds on five stations (scaling lowered the worst day slightly); at UAT it helped during the outage. |

Supported: 8 of the 15 hypotheses tested on outdoor traces (H2, H4, H5, H9, H10, H11, H12, H14). Not supported: 7 (H1, H3, H6, H7, H13, H15, H16). H8 (indoor) is pending.

## Data defect found after the run: UAT 2022 instrument outage

The UAT (Tucson) platform pyranometer recorded exactly 0.0 W/m^2 at solar noon on 105 consecutive days (20 May to 1 September 2022), together with MIDC missing-value codes (-7999) and impossible values down to about -1,170 W/m^2 on 64 days. The frozen loader clips negative irradiance to zero, so the outage entered the analysis as 105 days without sun. The registered completeness rule, which looks for missing data, does not detect an outage logged as zeros, and with the missing-value codes read correctly UAT 2022 still passes it (4.7% gap days). The outage alone explains every UAT-only failure (H3, H6, H13, H16) and the UAT part of H7.

Post-hoc sensitivity, excluding UAT (results/SENS_excl_UAT.md; labelled as post hoc): H3, H6, H13, and H16 become supported; H1, H7 (Lafayette), and H15 (Kailua-Kona, Lafayette) remain not supported. The registered verdicts above remain the primary result.

Sentinel robustness (done): every station was rerun with MIDC missing-value codes read as missing (src/eval/confirm_sentinel_fix.py; results/confirm_sentinel_fixed; verdicts in results/SENS_sentinel_fixed.md and SENS_sentinel_fixed_excl_UAT.md). No verdict and no failing trace changed, with or without UAT.

## What the confirmation established

- Robust across stations: prediction quality adds little once storage covers a day (H2); leakage, storage size, and harvest level decide which manager is best (H4, H11); the two readings of Kansal's algorithm and the three of RLMan's line 8 change outcomes materially (H5, H12); LQ-Tracker fails with small or leaky storage (H9, H10); Kansal maximises usable energy while FHC protects the worst day (H14, H13 on five stations).
- Refuted or qualified: learning predictors are not merely competitive but the most accurate one-step predictor on every station (H1 refuted); their effect on control stays small but exceeded the 1-percentage-point threshold at one humid site (H7); LT-ENO's waste is climate-dependent (H15).
- Methodological finding: a public reference dataset contained an undeclared 105-day outage logged as valid zeros, which no missing-data rule would catch. Evaluations that use a single trace without plausibility checks can be distorted silently.

## Final verdicts over all 16 traces (6 outdoor, 6 indoor, 4 thermal)

Indoor and thermal results: results/CONFIRMATION_ALL_TRACES.md (frozen confirm_verdicts_other.py). Thermal: 11 of 16 deployments failed the completeness rule (real recording gaps, e.g. TP001_env1 has six gaps up to 6 days) and 1 was under 20 days; 4 used.

Changes from the outdoor-only reading:
- H1 SUPPORTED over all traces: the random forest wins all six outdoor stations, but persistence, Pro-Energy, or WCMA win 7 of the 10 indoor/thermal traces.
- H4 and H10 supported on all 16 traces.
- H5 NOT supported: the two readings of Kansal differ by 10-23% outdoors and at five indoor positions, but only 2-3% at one indoor position and three thermal deployments.
- H7 NOT supported, more strongly: learning day-ahead predictors change Kansal's duty by up to 16% (indoor pos16) and 58% (thermal TP007_env1); downtime changes > 1 pp on 8 of 16 traces.
- H8 NOT supported: persistence within 10% of the best predictor at 3 of 6 indoor positions.

Final registered tally: 8 of 16 supported (H1, H2, H4, H9, H10, H11, H12, H14); not supported: H3, H5, H6, H7, H8, H13, H15, H16. Post hoc, excluding Tucson: 12 of 16 supported (H5, H7, H8, H15 remain unsupported). Table: draft/tab_confirm_body.tex (generated by src/paper/make_tables.py).

## Descriptive addition (2026-11-25, not registered): direction of the H7 effect

H7 registered only the size of the change when the best learning day-ahead predictor replaces the best classic one inside Kansal's manager (storage >= 8 h). Direction, counted over the settings of each trace (duty change > 0.001): outdoors the learning predictor raised mean duty in most settings at BMS, NELHA, ULL, and UNLV and lowered it at UAT and UOSMRL; on 8 of the 10 indoor and thermal traces it lowered it (better only at pos13 and TP010_env1). Day-ahead nMAE: the best learning predictor was no more accurate than the best classic one on 11 of 16 traces (learning better only at pos06, pos17, TP007_env1, TP007_env2, TP010_env1). Reported in the manuscript as descriptive, beside the registered H7 verdict.
