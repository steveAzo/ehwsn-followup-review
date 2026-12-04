# Part I protocol: systematic follow-up review, agenda scorecard, and evidence audit (version 1, 2026-11-23)

Status: draft for the authors. Fixed before full-text screening starts; changes after that are logged at the end with date and reason.

## 1. Questions

- RQ1 (map). What has been published on energy-harvesting wireless sensor networks since the 2018 TOSN review, organised by that review's sections and by the themes that emerged afterwards?
- RQ2 (scorecard). For each challenge and direction in Section 8 of the 2018 review (C1-C3, F1-F6), how much has been delivered: delivered, partly delivered, or open?
- RQ3 (audit). How do post-2018 papers that propose prediction, power-management, MAC, routing, or cross-layer methods evaluate them: what harvesting model, storage model, baselines, metrics, data, and code do they use, and can the methods be implemented as written?

## 2. Sources and search (done; reproducible)

- All works citing the 2018 review in OpenAlex (complete set, 446 records, retrieved 2026-11-23).
- Structured OpenAlex searches (58 queries that contribute to the corpus, logged in papers/search/*_log.txt and *.jsonl), 2018 onward.
- Merge and deduplication by OpenAlex identifier and normalised title: papers/corpus.csv (src/lit/build_corpus.py).
- Full texts: 346 (open access by script, the rest supplied by the first author).
Limitation stated in the paper: one bibliographic database (OpenAlex), which indexes Scopus-like coverage but is not identical to Scopus or Web of Science; the citing set is complete within OpenAlex.

## 3. Screening

Stage 1 (automated, done): title and abstract keyword screen (a harvesting, battery-free, self-powered, or wireless-power term, and a sensor, IoT, or network context; 2018 onward). Reported as an automated, deliberately loose first pass. Result: 938 of 1,305 records retained.

Stage 2 (full text, human): for each retained paper with full text, the first coder decides include or exclude using the criteria below, helped by an excerpt sheet (title, abstract, section headings, and the evaluation paragraph) prepared by script. Papers without full text are screened on title and abstract only and flagged.

Include if all hold:
- I1. Concerns wireless sensor networks or IoT devices powered (fully or partly) by harvested ambient energy or wireless power transfer.
- I2. Contributes at least one of: a harvesting source or circuit for sensor nodes; storage for such nodes; energy prediction; power or energy management; a PHY, MAC, routing, or cross-layer protocol that uses harvested-energy information; a simulation, emulation, or trace resource; an analytical performance model; a deployment or application; or a survey of these.
- I3. Published 2018 or later, in English, peer reviewed (journal, conference, or workshop) or a dissertation.

Exclude if any holds:
- E1. Harvesting device physics or materials only, with no sensor-node or network context (for example a nanogenerator characterised on a shaker table, with no load or node).
- E2. Large-scale grid, building, or vehicle energy systems.
- E3. Battery-only WSN energy efficiency with harvesting mentioned only in passing.
- E4. Duplicate or superseded version (conference version of an included journal paper).
- E5. Not a research contribution (editorial, abstract only, patent).
- X-I1, X-I2, X-I3. Fails the named inclusion criterion where no E-code applies (for example off-topic, or not in English).
- X-ANCHOR. The 2018 review itself.

Reliability: the second coder (Prof Adu-Manu) screens a random 15% sample blind; agreement and Cohen's kappa are reported, disagreements resolved by discussion and logged.

## 4. Coding

All included papers (RQ1, RQ2):
- F1. Primary section of the 2018 taxonomy (S3 sources ... S7 applications) or a new theme (battery-free/intermittent, learning-based control, wireless charging/UAV, LPWAN, other).
- F2. Agenda items addressed (C1-C3, F1-F6; none, one, or several), with a one-line justification quoting the paper.
- F3. Contribution type: method, system/deployment, resource (simulator, dataset, testbed), model/analysis, survey.

Audit sample (RQ3): method papers (F3 = method) in prediction, power management, MAC, routing, and cross-layer design. If more than 150 qualify, a stratified random sample of 150 (strata: F1 section and year band 2018-2020, 2021-2023, 2024-2026), drawn by script with a fixed seed recorded here before coding starts. Fields:
- A1. Harvest model in the evaluation: constant; Bernoulli or i.i.d. random; Markov or other stochastic; real trace (name the dataset; own or public); hardware experiment; none.
- A2. Harvest source(s) evaluated: outdoor solar, indoor light, thermal, kinetic, RF, wind, other.
- A3. Evaluation length: hours, days, months, years (as stated).
- A4. Storage model: ideal/unbounded; finite capacity; charge or discharge efficiency; leakage; ageing.
- A5. Baselines: none; only the authors' earlier methods; independent methods; at least one independent method run with its published parameters.
- A6. Metrics, with definition stated? (yes/no for each metric used).
- A7. Parameter tuning on the data that results are reported on (yes, no, not stated).
- A8. Code available (link that works), data available.
- A9. Implementable as written: can the method be implemented from the paper alone (yes; yes with assumptions, listed; no, with the missing or contradictory item).
- A10. Number of sites or traces evaluated.

Reliability: the second coder codes a random 20% of the audit sample blind; per-field agreement and kappa are reported.

## 5. Agenda scorecard rule (RQ2)

For each agenda item: count of included papers addressing it (F2), with years; three exemplar papers; a rating by the two authors jointly, using: delivered (a method or result that resolves the item and is reproduced or deployed by others), partly delivered (methods exist but are not reproduced, or cover part of the item), open (little or no work). The rating and its evidence are tabulated.

## 6. What the script does and what people do

| Task | Who |
|---|---|
| Searching, deduplication, keyword screen, full-text download, excerpt sheets, stratified sampling, tabulation | Script (src/lit/), reported as automated |
| Full-text inclusion decisions, all codes F1-F3 and A1-A10 | First coder (Stephen Kwaku Azongo) |
| Blind reliability samples (15% screening, 20% audit) | Second coder (Prof Adu-Manu) |
| Agenda ratings | Both authors jointly |
| Adjudication of screening disagreements (delegated by the authors; reasons recorded) | Assistant, applying the written criteria |

Codes are never generated by the assistant; excerpt sheets show the source text only.

## 7. Kit and workload

Kit (src/lit/make_screening_kit.py, seed 20261123): papers/screen/screening_sheet.csv (938 records, blank decision columns), papers/screen/excerpts_01.md to excerpts_19.md (50 records each), papers/screen/coder2_sample.csv (141 records, 15%, blind).

Estimate: 583 abstract-only records at about 30 seconds each (about 5 hours) and 355 full-text records at about 2 minutes each (about 12 hours), so about 17 hours for the first coder, in sittings of one or two excerpt files. Audit coding of up to 150 papers at about 10 minutes each: about 25 hours. Second coder: about 2.5 hours screening and 5 hours coding.

## Change log

- 2026-11-23, after Stage 2 screening and the blind sample, before any audit coding. Change 1: added exclusion codes X-I1, X-I2, X-I3, and X-ANCHOR (Section 3). Reason: coder 1 excluded seven records for reasons no E-code covered (the anchor review, off-topic records, non-English records) and recorded the reason in the notes; the codes make the PRISMA flow complete. No decision changes.
- 2026-11-23. Screening reliability on the blind 15% sample (n = 141): agreement 95.7%, Cohen's kappa 0.746 (95% bootstrap CI 0.51-0.92), PABAK 0.915, Gwet's AC1 0.949 (results/screen_agreement.txt). Inclusion prevalence is 89%, which depresses kappa; PABAK and AC1 are reported for that reason. Disagreements and one rule question (stand-alone rectenna or harvester designs under E1) go to the authors: docs/ADJUDICATION_SCREENING.md.
- 2026-11-23, before the audit sample was drawn. Change 2 (audit frame and size; Section 4). Frame: included papers with F3 = method and F1 in S4.2, S4.3, S5.2, S5.3, S5.4, or N-learning (learning-based prediction and control are prediction and power-management methods, and Part II evaluates them); 238 papers. Size: a stratified random sample of 100 (strata: F1 by year band 2018-2020, 2021-2023, 2024-2026; proportional allocation, largest remainder), drawn by src/lit/draw_audit_sample.py with seed 2026112302, recorded here before the draw. Full texts missing for sampled papers are obtained by the first author. Replacement rule: if a sampled paper is later excluded at adjudication or its full text cannot be obtained, it is replaced by the next paper in the same stratum's seeded order, and the replacement is logged. Reason: only 80 of the 238 have open full text; auditing only those would bias the audit toward open-access papers. Coder 2 codes a blind random 20% of the sample (20 papers, same seed). Precision: about plus or minus 10 percentage points on each proportion.
- 2026-11-23, after screening reliability was computed, before any audit coding. Change 3 (adjudication). The authors delegated adjudication of disagreements to the assistant, applying the written criteria to each paper's text and recording a reason per decision (docs/ADJUDICATION_SCREENING.md; papers/screen/screening_final.csv). E1 clarified: a harvester, rectenna, or transducer paper is included only if it powers or is evaluated with a sensor node or sensing system; a resistive test load or a stated motivation is not enough. Applied to the six sample disagreements, one code disagreement, and five further records flagged by the same rule. Final: 804 included, 134 excluded. Reliability statistics are those computed before adjudication. Audit replacement: n 55 replaced by n 307 under change 2.
- 2026-11-24, before any audit coding. Replacements under change 2: n 3 and n 386 (Springer book chapters; not available to the first author's institution, no open copy) replaced by n 114 (S5.2 | 2018-2020) and n 531 (S4.3 | 2021-2023), the next papers in their strata's seeded order; n 183 skipped as a Springer book chapter with the same access barrier. Lacking an open copy is not a reason to skip, as that would bias the sample toward open access. Full log: papers/audit/replacement_log.csv.
- 2026-11-24, before any audit coding. Change 4: controlled vocabulary for fields A1-A10 fixed in papers/audit/CODING_GUIDE.md (same fields as Section 4, with listed values so coder agreement can be computed field by field).
- 2026-11-25. Audit coding complete (coder 1: 98 of 100; n 114 and n 726 await the correct full text). Reliability on the blind 20-paper subset, before adjudication (results/audit_agreement.txt): agreement 80-100% and Cohen's kappa 0.58-0.82 on single-label fields (A5 0.66, A7 0.58, A9 0.68, A8 data 0.82, A10 0.81; A8 code 100% agreement, kappa undefined as all were 'no'); exact-set agreement 85-90% on multi-label fields A1, A2, A4; A6 (all metrics defined) kappa 0.70; A3 free-text duration 50% exact. Adjudication of the 26 field disagreements delegated to the assistant under change 3 (docs/ADJUDICATION_AUDIT.md); working file papers/audit/audit_final.csv.

- 2026-11-25, after audit coding, before any synthesis text was written. Change 5 (identification streams 3 and 4). Reason: a recall check against the 200 most-cited works matching a boolean OpenAlex query (energy-harvesting, battery-free, self-powered, or wireless-power terms AND sensor-network, sensor-node, IoT terms; 2018-2026; 11,085 works) found 27 of them in the corpus; most of the rest are materials or device papers that E1 excludes, but approximately 15-25 are in scope (for example, ambient-LoRa backscatter, inference on intermittent systems, wireless-powered sensor networks). Stream 3 (influence): for each publication year 2018-2026, the 60 most-cited works of that query (src/lit/oa_boolean_stream.py; only the top 60 per year are used). Stream 4 (representativeness): a simple random sample of 150 works of the same query, OpenAlex sample seed 2026112501 (src/lit/oa_population_sample.py); it estimates the in-scope size of the population and checks whether the map's distribution holds beyond the citation-anchored corpus. New stream-3 records pass the same automated screen as before; every stream-4 record is screened by people regardless. Kit: src/lit/make_stream3_kit.py, 588 records (papers/screen/stream3_sheet.csv, excerpts_s3_01-12.md); coder 2 screens a blind 15% (88 records, seed 20261125; papers/screen/coder2_sample_s3.csv). Same criteria, codes, and adjudication rule as Stage 2. The audit frame and sample (change 2) stay as drawn; included stream-3 method papers are reported as outside the audit frame.
- 2026-12-03. Streams 3 and 4 screened (coder 1: all 588; coder 2: blind 88). Reliability before adjudication (results/screen_agreement_s3.txt): agreement 80.7%, kappa 0.603 (95% bootstrap CI 0.43-0.76), PABAK 0.614, AC1 0.628. Adjudication under change 3 (docs/ADJUDICATION_STREAM3.md; src/lit/apply_adjudication_s3.py): 17 sample disagreements resolved (7 include, 10 exclude); the same E1 reading applied to 75 flagged records outside the sample, changing 9 decisions. Final: 223 included, 365 excluded; corpus 1,027 (papers/screen/screening_final_all.csv). Stream 4: 70 of 150 in scope (46.7%, Wilson 38.9-54.6%), about 5,200 in-scope papers in the 11,085-record population; composition differs from the streams 1-2 corpus (chi-square 15.9, df 4, p = 0.003: new themes 49% vs 28%, protocols 11% vs 25%). Audit frame and sample unchanged (change 2).
- 2026-12-04, in response to a pre-submission review of draft v0.2. Replacements under change 2: n 114 (Springer journal paper; full text not available to the first author's institution, no open copy) replaced by n 4 (S5.2 | 2018-2020, seeded rank 8); n 726 (the only full text obtained is a different document) replaced by n 919 (S5.3 | 2024-2026, seeded rank 10). Neither is in coder 2's subset. Log: papers/audit/replacement_log.csv.
- 2026-12-04, post-hoc analyses added in response to the same review; none changes a registered verdict or an earlier result, and each is reported as post hoc: (a) known-item test of OpenAlex coverage from the reference lists of the full texts (src/lit/known_item_check.py); (b) sensitivity of the stream-4 field-size estimate to records without an abstract (src/lit/population_abstract_sens.py); (c) quality control of every harvesting trace (src/eval/trace_qc.py); (d) sensitivity of the Part II findings to the test year, slot length, a finer storage and leakage grid, and node variants with other storage efficiencies, converter losses, and a sleep draw, using the frozen modules unchanged (src/eval/sensitivity.py; results/sens/).
- 2026-12-04. Replacement papers n 4 and n 919 coded by coder 1 (neither in coder 2's subset); audit coding complete, 100 of 100 (papers/audit/audit_final.csv; results/audit_tables.md).
