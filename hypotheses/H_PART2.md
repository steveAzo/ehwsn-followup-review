# Part II hypotheses (version 1, 2026-11-23)

Status: written after the exploration runs and before any confirmation run. Amendments are allowed only before the first confirmation run and must be logged at the end of this file with date and reason. After the first confirmation run this file is frozen.

## 1. Data split

Exploration set (already examined; hypotheses come from here):
- NREL MIDC SRRL BMS (Golden, CO), 2018-2019; UNLV (Las Vegas, NV), 2018-2019. Global horizontal irradiance, 1-minute, 30-minute slots.

Confirmation set (sealed; no outcome may be computed on it before this file is frozen):
- Outdoor: at least three further MIDC stations from different climates, years 2021-2023, chosen by data availability only (completeness of the GHI column), before any outcome is computed. Candidate list: UO SRML (Eugene, OR; cloudy maritime), UA OASIS (Tucson, AZ; desert), UF (Gainesville, FL; humid subtropical), UL Lafayette (LA; humid subtropical), UW Seattle (WA; cloudy). Plus BMS and UNLV for 2021-2023 (new years, same sites).
- Indoor light: ETH Zurich indoor harvesting traces (doi 10.5281/zenodo.3363925), power files of the five monitoring positions.
- Thermal: University of Virginia residential TEG profiles (doi 10.18130/V3/M9CP9C).
Checking that a file exists and is complete is not an outcome and is allowed before freezing.

## 2. Fixed settings

- Slots: 30 minutes outdoors (as in the original papers); the same for indoor and thermal unless the trace resolution forbids it.
- Predictor parameters: the published defaults, and parameters tuned on the first year of each confirmation trace and scored on the following year(s). In-sample tuning is used only for the reproduction test (H6).
- Node model: simulator v2 (src/eval/sim2.py), Kansal energy-flow model, eta 0.8, finite capacity, leakage as stated, d_min 0.01, sleep power neglected.
- Harvest ratio (mean daily harvest divided by daily full-load demand): 0.3, 0.6, 1.2. Storage: 2, 8, 24, 72 hours of full-load operation. Leakage: 0 and 1% per hour.
- Prediction error metrics, all reported: MAPE above 1% and above 10% of the maximum, nMAE, nRMSE, and each paper's own definition where it differs.

## 3. Hypotheses

H1 (no universal best predictor). On the confirmation traces, no single predictor has the lowest nMAE on every trace (paper defaults and tuned versions considered separately).

H2 (diminishing value of prediction). For the Kansal manager with at least 24 hours of storage and no leakage, at harvest ratios 0.3 and 0.6, the mean duty cycle with oracle prediction exceeds that with EWMA prediction by less than 5% (relative) on every outdoor confirmation trace.

H3 (the storage assumption dominates prediction). For the Kansal manager with 2 hours of storage at harvest ratios 0.6 and 1.2, downtime with oracle prediction is at least 5% on every outdoor confirmation trace.

H4 (leakage reverses the manager ranking). At harvest ratio 0.3 with 72 hours of storage and 1% per hour leakage, the reactive state-of-charge manager achieves a lower mean duty cycle than the Kansal manager (EWMA prediction) on every confirmation trace; at harvest ratio 1.2 with 72 hours of storage and no leakage, it achieves a higher one on every outdoor confirmation trace.

H5 (specification ambiguity matters). On every confirmation trace there is at least one setting in the grid where the two readings of Kansal's Algorithm 1 (listing and text) differ by at least 5% (relative) in mean duty cycle.

H6 (published accuracy is a property of site and procedure). Under Piorno et al.'s own error definition, with the published parameters, the median WCMA error over 45-day windows exceeds 0.098 on every outdoor confirmation trace.

H7 (learning predictors do not repay their cost at the node). Registered now, tested once the learning predictors are implemented (gradient-boosted trees and random forest at minimum): with at least 8 hours of storage, replacing WCMA by the best learning predictor changes Kansal-manager downtime by less than 1 percentage point and mean duty cycle by less than 5% (relative) on every confirmation trace.

H8 (indoor persistence). Prior-based (no indoor data examined): on the indoor traces, the last-slot persistence predictor's nMAE is within 10% (relative) of the best predictor's.

Managers still to be implemented (LT-ENO, FHC, ENO-Max/LQ-Tracker, RLMan): hypotheses on them, if any, must be added here before the first confirmation run.

## 4. Decision rules

- A hypothesis is supported if its condition holds on every trace named; otherwise it is not supported, and the failing traces are reported.
- All hypotheses are reported, whatever the outcome. No hypothesis is dropped or reworded after the first confirmation run.

## Amendment log

- 2026-11-23, before any confirmation run. H3 sharpened after computing the clairvoyant bound on the exploration data (the original wording stands and is still tested; this adds a second condition). New text of H3: "For the Kansal manager with 2 hours of storage at harvest ratios 0.6 and 1.2, downtime with oracle prediction is at least 5% on every outdoor confirmation trace, while the service-guaranteed clairvoyant bound (duty at least 1% in every slot, no downtime) has a mean duty cycle at least as high as Kansal-oracle's." Reason: the bound showed that Kansal's downtime coexists with near-optimal throughput, so the hypothesis should state that a no-downtime schedule with equal throughput exists.
- 2026-11-23, before any confirmation run. Added metric: every manager result is also reported as a fraction of the free clairvoyant bound (src/eval/bound_lp.py). Descriptive only; no hypothesis attached.
- 2026-11-23, before any confirmation run. LQ-Tracker (Vigorito et al. 2007) implemented and explored on BMS and UNLV 2019. Added:
  H9 (small storage defeats target-tracking). With 2 hours of storage, LQ-Tracker downtime is at least 10% at each harvest ratio (0.3, 0.6, 1.2) on every outdoor confirmation trace.
  H10 (leakage defeats target-tracking). At harvest ratio 0.3 with 72 hours of storage and 1% per hour leakage, LQ-Tracker reaches less than 50% of the free clairvoyant bound on every confirmation trace.
  H11 (the best manager depends on the regime). On every outdoor confirmation trace, both hold: (a) at ratio 1.2, 72 hours, no leakage, the better of the two battery-reactive managers (reactive, LQ-Tracker) reaches a higher fraction of the bound than both Kansal readings with EWMA; (b) at ratio 0.3, 24 hours, 1% per hour leakage, Kansal (text reading, EWMA) reaches a higher fraction of the bound than both battery-reactive managers.
  Reason: exploration results in results/NOTES_2026-11-23.md, section 7.
- 2026-11-23, before any confirmation run. RLMan (Aoudia et al. 2018) implemented from Algorithm 1 (page image) with three readings of line 8 ("Clamp mu"): R1 clamp the sampled mean only; R2 also use the clamped mean in the actor update; R3 clamp psi to [X_min, X_max]. Exploration (BMS 2019) at the paper's 60 s step: R1 diverges (psi to 1e99) and is down 57% (2 h storage) and 21% (24 h); R3 stays bounded with 14% and 0%. Main RLMan in the comparison: R3, run once per 30-minute slot like the other diurnal managers; all three readings and the 60 s step reported. Added:
  H12 (one ambiguous line decides RLMan). At the 60 s step, harvest ratio 0.6, the three readings of line 8 differ by at least 10 percentage points in downtime at 2 hours or at 24 hours of storage, on every outdoor confirmation trace.
  Reason: results/NOTES_2026-11-23.md, section 8.
- 2026-11-24, before any confirmation run and before any learning-predictor result was computed. H7 restated. Reason: Kansal's manager plans a day ahead, so it can only use day-ahead predictors; WCMA is a one-step predictor, and the original wording ("replacing WCMA") was not implementable as stated. New text of H7: "With at least 8 hours of storage, replacing the best classic day-ahead predictor (EWMA or the 4-day mean, whichever is better on the trace) by the best learning day-ahead predictor (random forest, gradient-boosted trees, or a small feed-forward network, trained on the first year of the trace) changes Kansal-manager downtime by less than 1 percentage point and mean duty cycle by less than 5% (relative), on every confirmation trace." One-step accuracy of the learning predictors falls under H1.
- 2026-11-24, before any confirmation run. Seasonal class (LT-ENO, FHC) implemented and explored on BMS and UNLV (calibration 2015, evaluation 2016-2020, 100 Wh store = 2,000 h, panel sized for steady state at 40% duty; results/NOTES_2026-11-23.md section 11). Confirmation design for this class: calibration year 2020 (used only for Omega, panel sizing, FHC factor, history; no outcome computed on it), evaluation 2021-2023 continuously, on every outdoor confirmation trace. Added:
  H13 (FHC protects the worst day). FHC (plain estimator) has the highest minimum daily duty cycle of all non-clairvoyant managers on every outdoor confirmation trace.
  H14 (Kansal maximises usable energy). Kansal (text reading, EWMA) has the highest energy-adjusted mean duty cycle (duty_adj) of all non-clairvoyant managers on every outdoor confirmation trace, and its minimum daily duty cycle is below half of FHC's.
  H15 (LT-ENO is conservative). LT-ENO reaches less than 75% of the free clairvoyant bound and wastes at least 10% of the harvested energy on every outdoor confirmation trace.
  H16 (the published FHC winter scaling does not raise the worst day). FHC with the digitised Fig. 6 scaling applied to the estimate (text reading) does not have a higher minimum daily duty cycle than plain FHC (difference at most 0.005) on any outdoor confirmation trace.
- 2026-11-25, before any confirmation data was downloaded. Confirmation stations fixed by availability only (one-day probe of 15 June 2021 for the GHI column): UOSMRL (Eugene, OR), ULL (Lafayette, LA), UAT (Tucson, AZ), NELHA (Kailua-Kona, HI), plus BMS and UNLV for new years. UWSEA, UFL, UTPASRL, OSUBUR returned no data and are not used. GHI column per station: BMS 'Global CMP22 (vent/cor)', UOSMRL 'Global CMP22', UNLV 'Global Horiz', ULL and NELHA 'Global Horizontal', UAT 'Global Horiz (platform)'. Completeness rule: a station-year is used only if at least 90% of its days have no gap longer than 30 minutes after interpolation; a station enters the diurnal tests if 2021 (calibration/tuning year) and 2022 (test year) pass, and the seasonal tests if 2020 (calibration) and 2021-2023 pass. Diurnal confirmation design (same as exploration): tune or train on 2021, test on 2022.

## FROZEN 2026-11-25

This file is frozen as of 2026-11-25, before the first confirmation run. No hypothesis is added, dropped, or reworded after this point. The confirmation code (src/eval/confirm.py, confirm_verdicts.py and the modules they import) was debugged on exploration years only (--dry-run-exploration: BMS, 2016-2019) and is frozen with this file; checksums in hypotheses/FREEZE.txt. Confirmation traces are run once each, as their data become complete; indoor and thermal traces are added under the same frozen file, and hypotheses worded "on every confirmation trace" are final only after those traces are included.

