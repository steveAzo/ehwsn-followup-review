# Audit adjudication (2026-11-25)

Reliability on the blind 20-paper subset was computed before adjudication: results/audit_agreement.txt. Adjudication was delegated by the authors to the assistant, applying papers/audit/CODING_GUIDE.md to each paper's text; each decision and its reason are listed below. Applied by src/lit/apply_audit_adjudication.py; the result is papers/audit/audit_final.csv (coder 1's 100 papers with adjudicated values). Both coders' sheets are unchanged.

Field disagreements: 26 across 15 papers. Followed coder 1: 10; coder 2: 16.

| n | Field | Coder 1 | Coder 2 | Adjudicated | Reason |
|---|---|---|---|---|---|
| 18 | A7 | not_stated | yes | yes | Both coders' notes say the policies were fitted to and tested on the same NSRDB data (no split). |
| 89 | A6 | MRE (y); RMSE (y); survival time (n); task completion rate (n) | MRE (y); RMSE (y); survival time (y); task completion rate (y) | MRE (y); RMSE (y); survival time (y); task completion rate (y) | The paper defines both: 'Survival time is the total time when the node is active. Task completion rate is the number of tasks completed in a unit time.' |
| 149 | A5 | own_only | independent | independent | Compared with static and adaptive GPS sampling (generic methods by others) and an offline optimum. |
| 149 | A6 | tracking error (y); energy consumption (n) | tracking error (y); MAPE (y) | tracking error (y); MAPE (y) | MAPE is given with a formula; energy consumption is reported as a measured quantity, not used as a comparison metric. |
| 173 | A2 | outdoor_solar | outdoor_solar; indoor_light | outdoor_solar; indoor_light | The thesis includes an indoor 'extreme test' besides the sundeck field tests. |
| 173 | A10 | 1 | 2 | 2 | Sundeck site plus the indoor test site. |
| 173 | A6 | operation downtime (n); service duty cycle (n) | time dead Td% (y); service duty cycle Ds% (y) | time dead Td% (y); service duty cycle Ds% (y) | The thesis defines its metrics as Td% and Ds%. |
| 248 | A1 | constant | iid_random | iid_random | Eq. 7: HR = rand(EHmin, EHmax), drawn uniformly each round. |
| 302 | A7 | yes | not_stated | yes | 'Results obtained after training and running ACES on the same 15 days of data lighting traces.' |
| 307 | A7 | no | not_stated | no | alpha = 0.7 is taken from another paper [37]; guide: parameters taken from elsewhere are 'no'. |
| 391 | A4 | finite_capacity; efficiency | not_stated | finite_capacity; efficiency | System model states 2,500 mAh capacity and efficiency 0.66 (NiMH) or 80-90% (Li-ion). |
| 511 | A2 | outdoor_solar | outdoor_solar; wind | outdoor_solar | Wind turbines are named in the system description, but the evaluated case study is solar only. |
| 511 | A5 | independent | own_only | own_only | The baseline [19] has the same first author; guide: authors' own earlier methods are 'own_only'. |
| 511 | A9 | yes_with_assumptions | no | yes_with_assumptions | The missing harvest amounts prevent reproducing the evaluation, not implementing the method (A9 concerns the method). |
| 516 | A5 | independent | own_only | own_only | The baseline DCoSG [7] shares authors with this paper. |
| 531 | A1 | none | not_stated | none | Coder 2 coded from the abstract only (full text arrived later); the full text shows harvesting is not modelled. |
| 531 | A4 | not_modelled | not_stated | not_modelled | Full text: no store is modelled (coder 2 had the abstract only). |
| 531 | A5 | none | not_stated | none | Full text: no comparison with other methods (coder 2 had the abstract only). |
| 531 | A8 | code no; data no | code no; data not_applicable | code no; data not_applicable | Sensor readings are generated in the Cooja simulator, i.e. synthetic; guide: synthetic only is 'not_applicable'. |
| 531 | A9 | no | not_stated | no | Full text: the weightage calculation and the ranking rule are not defined (coder 2 had the abstract only). |
| 627 | A10 | 2 | 1 | 1 | Two time windows from one station (NREL MIDC, Oahu) are one site. |
| 652 | A1 | not_stated | none | none | Only node-to-node SWIPT transfer (zero-sum, Eqs. 8-9); no ambient harvest model in the evaluation. |
| 652 | A4 | not_stated | ideal_unbounded | ideal_unbounded | Only an initial energy is given; no capacity limit. |
| 652 | A8 | code no; data no | code no; data not_applicable | code no; data not_applicable | Synthetic simulation only; guide: 'not_applicable'. |
| 895 | A9 | yes_with_assumptions | yes | yes | Coder 1's note lists no assumption; the guide requires listing one for 'yes_with_assumptions'. |
| 920 | A7 | no | not_stated | no | Both coders' notes report a disjoint train/evaluation split. |

Not coded (2 of 100): n 114 (full text not yet obtained) and n 726 (the downloaded file is a different document; OR-AHaD appears only in its reference list). Both need the correct PDF.
