# Deviations from the frozen design (hypotheses/H_PART2.md, frozen 2026-11-25)

Recorded before any indoor or thermal trace was analysed. These do not change any hypothesis; they set how the registered tests are applied to traces whose length does not allow the year-based split.

1. 2026-11-25. Indoor (ETH, 6 positions) and thermal (UVA, 16 deployments) traces are not calendar years. Split rule: if a trace spans at least 400 days, tune/train on its first 365 days and test on the rest; otherwise tune/train on the first half of its days and test on the second half. The WCMA reproduction (H6) and the seasonal tests (H13-H16) are outdoor-only by their wording and are not run on these traces.
2. 2026-11-25. Harvest quantity: indoor = battery-side power V_bat x I_bat after the harvester's converter (negative values, quiescent draw, set to 0); thermal = TEG maximum-power-point power 'teg_mpp_uw' with samples flagged invalid or disconnected removed. Both averaged to 1 minute, then to 30-minute slot energy as for outdoor traces.
3. 2026-11-25. Completeness rule as for outdoor (a day fails if a gap longer than 30 minutes remains after interpolation; a trace is used if at most 10% of its days fail); for these traces the rule is applied to the whole trace rather than per calendar year.
4. 2026-11-25. Hypotheses applied to indoor and thermal traces are those whose wording covers "every confirmation trace": H1, H4 (leakage part), H5, H7, H8 (indoor only), H10. The outdoor-only clauses (H2, H3, H4 plentiful part, H6, H9, H11, H12, H13-H16) are not applied to them.
