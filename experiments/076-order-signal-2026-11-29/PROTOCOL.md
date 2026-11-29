# Protocol — Batch 004 / Experiment 076

## Assignments

| Agent | Assignment |
|---|---|
| D01 | Closure record: append the digit-stream/final-blob branch closure to `dead_ends.md` (append-only, citing Batch 003 CI runs and counts); verify Dead End #47 + Discovery #78 + CLM-049 are present exactly once |
| D02 | Order-signal statistics I: reproduce 072's after-Z conditional row statistic (≈414.9998) from `experiments/072-.../order_report.json` byte-identically; then refine the null — permutation nulls within source spans, seeded, ≥10,000 permutations, report the refined p-value |
| D03 | Order-signal localisation by source span: pre-registered spans only (the aligned B/C/D/E segments, TAIL halves, span [49:285] vs [334:570]); the same conditional statistic per span; which span(s) carry the signal |
| D04 | Order-signal localisation by structure: per-column and per-symbol-class decomposition of the 16-column structure; which columns/classes carry the signal; no new decoder proposed |
| D05 | LEAD91↔TAIL570 primary-citation census: search all primary texts for any stated relation between the two digit streams; verdict CITED (quote + location) or NOT CITED (branch (b) then limited to D06's arithmetic relations) |
| D06 | LEAD91↔TAIL570 arithmetic relations: A1Z26/digit sums, concatenation hashes (sha256 of LEAD+TAIL, TAIL+LEAD, interleavings at position 0), difference stream — all readings via oracle_verified only |
| D07 | Chain-4/Cosmic primary-bytes census: every primary byte-level fact about +, operand, 0x77 markers, half/better (file, offset, bytes); the documented-only mystery blob stays excluded |
| D08 | Cosmic combination probes: on the 1327-byte Cosmic payload and the primary-anchored operands from D07 only — addition/subtraction/XOR at position 0, half-split combinations; plaintext gate + oracle readings of any 32-byte output |
| D09 | Controls: synthetic payload with a planted order signal of known span (D03/D04 methods must localise it to the planted span and no other); planted combination for D08 (must recover); negative controls (shuffled payload must show no localisation) |
| D10 | Oracle guard (carried from C10, incl. explicit-expectation census for D02/D03/D06/D08 declared counts) — must run in CI phase 2 |

## Acceptance gates

Program gates unchanged. A localisation result counts as a promising
discovery only if it is CI-verified, survives the refined null (D02), and
points to a testable decoding step; a bare p-value is not a discovery.

## Exclusions

All Batch 001–003 families at their enumerated parameters (see 075
CONTINUE standing constraints); fitted offsets; invented matrix shapes;
the documented-only Chain-4 mystery blob (no bytes in-repo).
