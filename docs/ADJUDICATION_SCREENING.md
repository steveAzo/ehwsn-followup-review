# Screening adjudication (completed 2026-11-23)

Screening reliability (15% blind sample, n = 141), computed before adjudication: agreement 95.7%, Cohen's kappa 0.746 (95% bootstrap CI 0.51-0.92), PABAK 0.915, Gwet's AC1 0.949; both excluded, same code in 9 of 10 (src/lit/screen_agreement.py).

Adjudication was delegated by the authors to the assistant, applying the written criteria of docs/PART1_PROTOCOL.md to the paper's own text, with each reason recorded below and in papers/screen/screening_final.csv (columns adjudication, adjudication_reason). Applied by src/lit/apply_adjudication.py. Coder 1's sheet is kept unchanged as papers/screen/screening_sheet_coder1_original.csv. The authors may overturn any decision by editing DECISIONS in that script and rerunning it.

Rule clarified: E1 reading applied: a harvester, rectenna, or transducer paper is included only if it powers or is evaluated with a sensor node or sensing system; a resistive test load or a stated motivation ('to power sensors') is not enough.

| n | Before | After | Reason |
|---|---|---|---|
| 55 | include | exclude E3 | Sample disagreement. 'Harvest' occurs once in the full text, in the title; the protocol is generic underwater routing (E3). |
| 230 | exclude E4 | include | Sample disagreement. Not a superseded version: the same authors' journal paper (n 407) uses cooperative Q-learning and SARSA(lambda), this paper Q-learning and PPO, so its method appears nowhere else. Codes follow coder 1's coding of n 407. |
| 532 | exclude E3 | include | Sample disagreement. The node is designed for harvested supply; 'harvest' occurs 40 times and three harvesting scenarios are analysed (I1, I2). Codes follow coder 1's coding of comparable self-powered monitoring systems (e.g. n 34, 46). |
| 574 | exclude E2 | exclude E1 | Sample, code disagreement only (both excluded). A review of wave-harvester mechanisms with no sensor node: device physics (E1), not a grid energy-system study (E2). |
| 597 | include | exclude E1 | Sample disagreement. Stand-alone rectenna case study, no node. E1 reading applied: a harvester, rectenna, or transducer paper is included only if it powers or is evaluated with a sensor node or sensing system; a resistive test load or a stated motivation ('to power sensors') is not enough. |
| 696 | include | exclude E1 | Sample disagreement. Stand-alone rectenna design with a resistive load, no node. E1 reading applied: a harvester, rectenna, or transducer paper is included only if it powers or is evaluated with a sensor node or sensing system; a resistive test load or a stated motivation ('to power sensors') is not enough. |
| 913 | exclude E2 | include | Sample disagreement. The network's nodes run on on-node harvested energy (I1); the PV plant is the application, and E2 targets grid-scale energy systems themselves. Codes follow coder 1's coding of comparable self-powered monitoring systems. |
| 77 | include | exclude E1 | Outside sample, flagged by the E1 rule. Review of rectenna components; no node. E1 reading applied: a harvester, rectenna, or transducer paper is included only if it powers or is evaluated with a sensor node or sensing system; a resistive test load or a stated motivation ('to power sensors') is not enough. |
| 260 | include | exclude E1 | Outside sample, flagged by the E1 rule. Rectenna with resistive load, 'feasible to power wireless sensors'. E1 reading applied: a harvester, rectenna, or transducer paper is included only if it powers or is evaluated with a sensor node or sensing system; a resistive test load or a stated motivation ('to power sensors') is not enough. |
| 409 | include | exclude E1 | Outside sample, flagged by the E1 rule. Metasurface and rectenna design; nodes named as motivation only. E1 reading applied: a harvester, rectenna, or transducer paper is included only if it powers or is evaluated with a sensor node or sensing system; a resistive test load or a stated motivation ('to power sensors') is not enough. |
| 418 | include | exclude E1 | Outside sample, flagged by the E1 rule. Review of piezoelectric materials and transducers for wearables; no node. E1 reading applied: a harvester, rectenna, or transducer paper is included only if it powers or is evaluated with a sensor node or sensing system; a resistive test load or a stated motivation ('to power sensors') is not enough. |
| 526 | include | exclude E1 | Outside sample, flagged by the E1 rule. Wrist transducer output (0.3-0.5 mV) only; no node. E1 reading applied: a harvester, rectenna, or transducer paper is included only if it powers or is evaluated with a sensor node or sensing system; a resistive test load or a stated motivation ('to power sensors') is not enough. |

Missing exclusion codes entered in coder 1's sheet from coder 1's own notes (protocol change 1): 48 X-ANCHOR, 60 X-I1, 291 X-I1, 638 X-I1, 878 X-I1, 484 X-I3, 522 X-I3.

Result: 804 included, 134 excluded (E1 58, E3 34, E2 14, E4 13, E5 8, X-I1 4, X-I3 2, X-ANCHOR 1).

Audit sample: n 55 (now excluded) replaced by n 307, the next paper in stratum S5.3 | 2018-2020 (rank 16), in both the audit sheet and coder 2's subset, before any audit coding. n 230 joined the audit frame after the draw and is not eligible for sampling (one paper of 239).
