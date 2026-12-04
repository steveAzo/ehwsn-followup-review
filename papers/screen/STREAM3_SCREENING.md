# Screening task: streams 3 and 4 (added 2026-11-25)

Why: a recall check showed that the corpus held only 27 of the 200 most-cited papers in the field. Most of the missing ones are materials papers we would exclude anyway, but about 20 are in scope (for example PLoRa, inference on intermittent devices, and wireless-powered sensor networks). Without them, a reviewer can say the review misses the field's most influential work. Stream 3 adds the 60 most-cited papers of each year; stream 4 is a random sample of 150 papers from the whole field (11,085 records), which shows how far the map extends beyond our corpus.

## Stephen (coder 1): all 588 records

- Sheet: `papers/screen/stream3_sheet.csv` (same columns as before, plus `stream`).
- Excerpts: `papers/screen/excerpts_s3_01.md` to `excerpts_s3_12.md` (50 records each; title, venue, abstract).
- Same rules as Stage 2 (docs/PART1_PROTOCOL.md, Section 3): include or exclude; for an exclusion, the code (E1-E5, X-I1, X-I3); for an inclusion, F1 section, F2 agenda items (with a short quote), F3 contribution type.
- Expect many E1 exclusions: nanogenerator, triboelectric, and materials papers with no sensor node or network (E1 rule as clarified in change 3: include only if the harvester powers, or is evaluated with, a sensor node or sensing system).
- Time: title and abstract only, so approximately 20-30 seconds per record; about 4-5 hours in sittings of one or two files.

## Prof (coder 2): 88 records, blind

- Sheet: `papers/screen/coder2_sample_s3.csv` (decision and exclusion code only). Same excerpt files; the `n` column gives the record number.
- About 40 minutes.

When both are done, run the adjudication scripts; adjudication, the agreement statistics, the updated map, PRISMA diagram, and manuscript numbers follow from the scripts.
