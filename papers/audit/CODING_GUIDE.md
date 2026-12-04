# Audit coding guide (fields A1-A10)

What this is: the evidence audit (research question 3). For each of 100 randomly sampled method papers, you record how the paper evaluated its method. These codes become the audit tables in the paper, so they must come from you (the Prof codes 20 of the same papers blind, to measure agreement).

Where:
- Your sheet: `papers/audit/audit_sheet.csv` (100 rows; fill the columns A1 to A10 and notes).
- Help: `papers/audit/audit_excerpts.md` gathers, for each paper, the sentences most likely to answer each field. Use them to find the answer quickly, but open the PDF (`papers/pdf/`, file name ends with the paper's id) when the excerpt is not enough. Usually the answer is in the simulation or experiment section and its parameter table.
- The Prof: `papers/audit/coder2_audit.csv` (20 papers). Send him that file and this guide; he codes without seeing yours.

Time: about 10 minutes per paper. Two papers (n 114, n 531) arrive with the next downloads.

Rules for all fields:
- Use the values listed below, spelled as shown. If several apply, separate them with "; ".
- Code what the paper did in its own evaluation, not what it says in related work.
- If the paper does not say, write `not_stated`. Do not guess.
- Put anything unusual in notes (one line).

## A1 harvest model: how harvested energy enters the evaluation

| Value | Use when |
|---|---|
| `constant` | Harvest is a fixed rate or fixed amount per slot |
| `iid_random` | Random each slot, independent (Bernoulli, uniform, Poisson, Gaussian draws) |
| `stochastic_memory` | Markov chain or other random process with memory |
| `trace_public` | Real measured data from a public source (name it in notes, e.g. NREL) |
| `trace_own` | Real data the authors measured themselves |
| `hardware` | Real harvester on real hardware during the experiment |
| `analytical` | Closed-form analysis only, no simulation |
| `none` | Harvesting is not modelled in the evaluation at all |

Example: "solar energy is generated according to a two-state Markov model" gives `stochastic_memory`.

## A2 harvest source(s) evaluated

`outdoor_solar`, `indoor_light`, `thermal`, `vibration_kinetic`, `RF`, `wind`, `water_flow`, `other` (name it in notes), `unspecified` (harvesting is generic, no source named).

## A3 evaluation length

The simulated or measured duration as stated, with unit: `12 h`, `30 days`, `1 year`, `5000 rounds`, `1000 slots`. Use `analytical` for analysis-only papers and `not_stated` if no duration is given.

## A4 storage model

| Value | Use when |
|---|---|
| `ideal_unbounded` | Battery or store has no capacity limit |
| `finite_capacity` | A maximum capacity is set |
| `efficiency` | Charging or discharging losses are modelled |
| `leakage` | Self-discharge or leakage is modelled |
| `ageing` | Battery degradation is modelled |
| `not_modelled` | No store in the model (energy used directly or not tracked) |

Usually several: e.g. `finite_capacity; efficiency`.

## A5 baselines

| Value | Use when |
|---|---|
| `none` | No comparison with other methods |
| `own_only` | Compared only with the authors' own earlier methods or own variants |
| `independent` | At least one method by other authors |
| `independent_published_params` | At least one method by other authors, run with the parameters its own paper recommends (the paper says so) |

## A6 metrics, and whether each is defined

List each metric with `(y)` if the paper gives a formula or precise definition, `(n)` if it only names it. Example: `lifetime (n); packet delivery ratio (y); throughput (y)`.

## A7 parameters tuned on the data the results are reported on

`yes` (e.g. "we chose alpha = 0.3, which gave the lowest error in our simulations" and those same simulations are reported), `no` (tuned on separate data, or taken from elsewhere), `not_stated`, `not_applicable` (method has no tunable parameters).

## A8 code and data available

Two parts, both required: `code yes` / `code no`, and `data public` (named public dataset), `data shared` (authors share their data, link works), `data no`, `data not_applicable` (synthetic only). Example: `code no; data public`. Count code as available only if a working link is given.

## A9 implementable as written

Could someone implement the method from the paper alone?
- `yes`
- `yes_with_assumptions`: then list in notes what you had to assume (e.g. "initial value of psi not given").
- `no`: then name in notes what is missing or contradictory (e.g. "Algorithm 1 and text disagree on sorting order").

This needs judgement: read the method section once with the question "could I code this?".

## A10 number of sites or traces

How many distinct locations or data traces the method is evaluated on: an integer (e.g. `1`, `3`), `0` if synthetic harvest only.

## Before you start

Code the first five papers, then send them to the assistant, who will check that the values are used consistently (not your judgements, only the format) before you continue.
