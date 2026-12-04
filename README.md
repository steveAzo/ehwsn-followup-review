# Energy-harvesting wireless sensor networks since 2018: review, evidence audit, and independent re-evaluation

Code, data, and results for the paper "Energy-Harvesting Wireless Sensor Networks since 2018: A Systematic Follow-up Review,
Evidence Audit, and Independent Re-evaluation" by Kofi Sarpong Adu-Manu and Stephen Kwaku Azongo (Department of Computer Science,
University of Ghana).

Archived on Zenodo: doi [10.5281/zenodo.24844793](https://doi.org/10.5281/zenodo.24844793) (all versions; v1.0.0 is
doi 10.5281/zenodo.24844794). Cite as: see `CITATION.cff`. Licence: MIT for the code; CC BY 4.0 for the results, the corpus, screening, and audit records, the slot
traces, and the figures (see `LICENSE`). The harvesting traces derive from public datasets under their own licences (see below).

## In brief

- Part I, review. A systematic follow-up of the 2018 review (ACM TOSN, doi 10.1145/3183338): 1,027 papers from four OpenAlex
  identification streams (citation searching, 58 queries, a year-stratified influence stream, and a random sample of 150 records that
  estimates the field at about 5,200 papers), a scorecard of the 2018 agenda, and an evidence audit of how 100 randomly sampled method
  papers evaluate their methods, coded by two coders.
- Part II, re-evaluation. Classic and learning energy predictors and diurnal and seasonal power managers (Kansal et al., LQ-Tracker,
  RLMan, LT-ENO, FHC), implemented from their papers (every reading of an ambiguous instruction), on 16 outdoor, indoor, and thermal
  traces, scored against a clairvoyant linear-programming bound. Hypotheses and confirmation code were frozen before the confirmation
  data were analysed (`hypotheses/`, checksums in `hypotheses/FREEZE.txt`); each confirmation trace was run once.
- Post-hoc analyses (reported beside the registered verdicts, never in place of them): trace quality control, a known-item test of
  database coverage, and sensitivity to the test year, slot length, storage and leakage, and node variants (storage efficiency,
  converter losses, sleep power).

## Layout

| Path | Contents |
|---|---|
| `docs/PART1_PROTOCOL.md` | Review protocol and every dated amendment |
| `docs/ADJUDICATION_*.md` | Adjudication of screening and audit disagreements, with a reason per decision |
| `hypotheses/` | Part II hypotheses as frozen on 25 November 2026, recorded deviations, and the freeze checksums |
| `src/lit/` | OpenAlex identification streams, screening and audit kits, coder agreement, adjudication, known-item test |
| `src/data/` | Download of the harvesting traces (`fetch_midc.py`, `fetch_indoor.py`, `fetch_thermal.py`); `export_release.py` |
| `src/eval/` | Predictors, node simulator, managers, clairvoyant bound, exploration, frozen confirmation (`confirm.py`, `confirm_other.py`, `confirm_verdicts*.py`), trace quality control (`trace_qc.py`), sensitivity (`sensitivity.py`, `run_sens.sh`) |
| `src/paper/` | Figures, tables, and appendix tables of the paper from the result files |
| `papers/corpus_all.csv` | Every identified record with OpenAlex metadata |
| `papers/screen/` | Screening decisions of both coders and the final decisions (`screening_final_all.csv`) |
| `papers/audit/` | Audit order and sample, coding guide, both coders' sheets, the adjudicated sheet (`audit_final.csv`), replacement log |
| `papers/recall/` | Stream-3 and stream-4 records and the recall check |
| `data/slots/` | 30-minute harvested energy of every trace, one row per day, with a gap flag |
| `data/CHECKSUMS.sha256` | SHA-256 of the processed 1-minute files used (`data/midc`, `data/indoor`, `data/thermal`) |
| `results/` | One file per analysis (see `MANIFEST.md`) |
| `draft/figs/` | Figures of the paper (PDF) |

Full texts of papers are not redistributed.

## Data sources

- Outdoor irradiance: NREL Measurement and Instrumentation Data Center, stations BMS (Golden), UNLV (Las Vegas), UOSMRL (Eugene),
  ULL (Lafayette), UAT (Tucson), NELHA (Kailua-Kona); public data, used with acknowledgement.
- Indoor light: ETH Zurich, long-term tracing of indoor solar harvesting, doi 10.5281/zenodo.3363925 (CC BY 4.0).
- Thermal: University of Virginia residential thermoelectric profiles, doi 10.18130/V3/M9CP9C (CC0 1.0).

## Reproducing

Python 3.13.5 with the packages in `requirements.txt`. From the repository root:

```
python -I src/data/fetch_midc.py            # and fetch_indoor.py, fetch_thermal.py: 1-minute traces into data/
sha256sum -c data/CHECKSUMS.sha256          # check them against the files used
python -I -W ignore src/eval/confirm.py BMS                 # frozen outdoor confirmation, one station (also UNLV UOSMRL ULL UAT NELHA)
python -I -W ignore src/eval/confirm_other.py indoor pos06  # frozen indoor/thermal confirmation, one trace
python -I src/eval/confirm_verdicts.py > results/CONFIRMATION.md
python -I src/eval/confirm_verdicts_other.py > results/CONFIRMATION_ALL_TRACES.md
python -I -W ignore src/eval/trace_qc.py > results/TRACE_QC.md
sh src/eval/run_sens.sh                     # all post-hoc sensitivity runs (resumable)
python -I -W ignore src/eval/sens_report.py # results/SENSITIVITY.md and results/sens/bootstrap.csv (about 1 minute)
python -I src/paper/make_figures.py         # figures; make_tables.py, make_appendix.py, make_qc_table.py for the tables
```

Run times on a 4-core laptop with 3.7 GB of RAM: 5 to 10 minutes per outdoor confirmation station, under 2 minutes per indoor or
thermal trace, and about 10 hours for all sensitivity runs. Run one job at a time on machines with little memory.
