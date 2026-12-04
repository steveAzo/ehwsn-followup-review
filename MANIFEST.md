# Manifest: figures, tables, and numbers in the paper

Each figure and table, its result file, and the script that produces it. All scripts run from the repository root with
`python -I <script>`. Labels are given so items can be matched after renumbering.

## Figures

| Figure (label) | Content | Result file(s) | Script |
|---|---|---|---|
| Study design (`fig:design`) | Parts I and II | none | `src/paper/make_diagrams.py` |
| PRISMA flow (`fig:prisma`) | Identification, screening, inclusion, audit sample | `papers/screen/screening_final_all.csv`, `papers/recall/stream34_records.csv` | `src/paper/make_diagrams.py` |
| Corpus and random sample (`fig:population`) | Composition by group of areas | `papers/screen/screening_final_all.csv`, `papers/recall/population_sample.jsonl` | `src/paper/make_figures.py` (`fig_population`) |
| Map (`fig:map`), shares (`fig:themes`) | Papers by area and year | `papers/screen/screening_final_all.csv` | `make_figures.py` (`fig_map`, `fig_themes`) |
| Agenda (`fig:agenda`) | Papers per 2018 agenda item | `papers/screen/screening_final_all.csv` | `make_figures.py` (`fig_agenda`) |
| Audit (`fig:audit`) | Audit proportions with Wilson intervals | `papers/audit/audit_final.csv` | `make_figures.py` (`fig_audit`) |
| Traces (`fig:traces`) | Example traces and the Tucson outage | `data/midc`, `data/indoor`, `data/thermal` | `make_figures.py` (`fig_traces`) |
| Node model (`fig:node`), timeline (`fig:timeline`) | Diagrams | none | `src/paper/make_diagrams.py` |
| Predictors (`fig:predictors`) | One-step nMAE per trace | `results/confirm/*.json`, `results/confirm_other/*.json` | `make_figures.py` (`fig_predictors`) |
| Managers (`fig:managers`) | Diurnal managers against the bound | `results/confirm/*.json` | `make_figures.py` (`fig_managers`) |
| Specification defects (`fig:defects`) | Kansal readings, RLMan readings | `results/confirm/*.json`, `results/confirm_other/*.json` | `make_figures.py` (`fig_defects`) |
| Learning predictors (`fig:learning`) | Effect inside Kansal's manager | `results/confirm/*.json`, `results/confirm_other/*.json` | `make_figures.py` (`fig_learning`) |
| Seasonal (`fig:seasonal`) | Seasonal managers, 2021-2023 | `results/confirm/*.json` | `make_figures.py` (`fig_seasonal`) |
| WCMA (`fig:wcma`) | 45-day window errors | `results/confirm/*.json` | `make_figures.py` (`fig_wcma`) |

## Tables

| Table (label) | Result file(s) | Script |
|---|---|---|
| Identification streams (`tab:streams`) | `papers/recall/stream34_records.csv`, `papers/screen/screening_final_all.csv` | counts typed from the files |
| Agenda scorecard (`tab:agenda`) | `results/map_agenda.md`, `results/AGENDA_SCORECARD.md` | `src/paper/make_tables.py` |
| Audit by period (`tab:audit`) | `papers/audit/audit_final.csv`, `results/audit_tables.md` | `make_tables.py`; `src/lit/audit_tables.py` |
| Diurnal managers (`tab:diurnal`) | `results/NOTES_2026-11-23.md`, exploration runs | `make_tables.py` |
| Confirmation verdicts (`tab:confirm`) | `results/CONFIRMATION.md`, `results/CONFIRMATION_ALL_TRACES.md`, `results/SENS_excl_UAT.md` | `make_tables.py` |
| Search report (`tab:queries`), reviews (`tab:reviews`), audited papers (appendix) | `papers/corpus_all.csv`, `papers/audit/audit_final.csv` | `src/paper/make_appendix.py` |
| Trace quality control (`tab:qc`, `tab:qc2`) | `results/TRACE_QC.md` | `src/paper/make_qc_table.py` |
| Sensitivity analyses (`tab:sens`) | `results/SENSITIVITY.md` (Section 2) | typed from the file; `src/eval/sens_report.py` |

## Numbers in the text

| Number | Result file | Script |
|---|---|---|
| Screening agreement (streams 1-2; 3-4) | `results/screen_agreement.txt`, `results/screen_agreement_s3.txt` | `src/lit/screen_agreement.py` |
| Audit agreement | `results/audit_agreement.txt` | `src/lit/audit_agreement.py` |
| Field size (about 5,200; upper about 5,800) | `results/population_abstract_sens.md` | `src/lit/population_abstract_sens.py` |
| OpenAlex coverage (99.8% of post-2018 known items) | `results/known_item_check.md` | `src/lit/known_item_check.py` |
| Post-hoc sensitivity runs | `results/sens/` | `src/eval/sensitivity.py`, `src/eval/run_sens.sh` |
| Sensitivity verdicts, node variants, test year 2023, slot length (Section 6.3, `tab:sens`) | `results/SENSITIVITY.md`, Section 2 | `src/eval/sens_report.py` |
| Finer storage and leakage grid (best managers, leakage reversal, LQ-Tracker, Kansal readings) | `results/SENSITIVITY.md`, Section 3 | `src/eval/sens_report.py` |
| Moving-block bootstrap intervals | `results/SENSITIVITY.md`, Section 4; `results/sens/bootstrap.csv` | `src/eval/sens_report.py` |
| Base node reproduces the registered grids exactly | `results/SENSITIVITY.md`, Section 1 | `src/eval/sens_report.py` |
