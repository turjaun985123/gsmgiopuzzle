# Protocol — Batch 007 / Experiment 079

## Assignments

| Agent | Assignment |
|---|---|
| G01 | Extraction census: odd-row stream (128) and even-row stream (128) for full256; odd/even streams for after_Z (rows counted within the object); positions, letters, hashes; statistic of each stream under the refined null |
| G02 | Readings of the ODD-row stream: direct (gate), reversed, A1Z26 forms, oracle checks on all 32-byte readings |
| G03 | Readings of the EVEN-row stream (same battery — the even half is a candidate too, not just a control) |
| G04 | Bifid readings of both parity streams (LEAD square, periods {7,9,91,full} as in 073/077) |
| G05 | Letter-bag composition: odd vs even row bags — chi-square / exact test of bag difference; per-row bag table for all 16 rows; if bags differ compositionally, record the differing letters |
| G06 | Row-level LOO: leave-one-row-out over all 16 rows (D04 pattern) — which rows carry the full-payload signal; pre-registered expectation stated before results: odd rows dominate |
| G07 | Cell-set readings: col9×odd (8 letters), D×odd after_Z (25), B×odd col9, and their unions with the 077 restricted sets — direct/A1Z26/oracle + word scoring |
| G08 | Key material: odd-row and even-row streams (ASCII / sha256-hex / A1Z26 forms) vs the 6 C03 blobs, E07 pattern |
| G09 | Controls: synthetic payload with planted odd-row ordered structure — G01/G06 machinery must localise it to odd rows; shuffled payload must localise nowhere |
| G10 | Oracle guard (F10 pattern, both fixes intact) + explicit-expectation census, phase 2 |

## Acceptance gates

Program gates unchanged. The odd-row stream at 128 chars is
gate-grade: a verbatim A09 pass there is an acceptance candidate
(re-verify before any claim).

## Exclusions

Batches 001–006 families at enumerated parameters; the mod-128
residue ladder (closed in 078 as the last pre-registered level);
fitted offsets; degenerate units of ≤2 positions as standalone
evidence.
