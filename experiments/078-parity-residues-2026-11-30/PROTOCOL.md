# Protocol — Batch 006 / Experiment 078

## Assignments

| Agent | Assignment |
|---|---|
| F01 | Independent verification of E08's 4 signal-carrying units: fresh permutation seed (20261130), 20,000 perms, plus exact enumeration where the unit size (≤4) makes it feasible; verdict per unit: CONFIRMED / NOT CONFIRMED |
| F02 | Full column × row-parity census: 16 columns × {even row, odd row} on full256 and after_Z, D04-pattern LOO, Bonferroni over the family; report every signal-carrying cell |
| F03 | Class × parity census: selector classes {A..E as present} × row parity, same machinery; plus column × class × parity three-way cells for columns {4,6,9} only (pre-registered subset) |
| F04 | Union-set extraction: Batch 004 set (cols {4,9} ∪ classes {B,D}) ∪ Batch 005 residues {25 mod 32, 22 mod 32, 54 mod 64} — census of the union (size, positions, letters), statistic reproduction on the union |
| F05 | Union-set readings: direct/A1Z26/oracle (E02 pattern), Bifid (E03 pattern), plaintext gate on every ≥128-char stream |
| F06 | Residue-ordered readings: letters ordered by residue class (22, 25, 54 groups concatenated in numeric order, and by position), digraph pairs across residues → bytes → oracle |
| F07 | Key material: union set + residue sets as passwords (E07 forms) vs the 6 C03 blobs |
| F08 | Third-order statistics: refined null on the union set; if residual remains, one more LOO level (mod 128) on the union only |
| F09 | Controls: synthetic payload with a planted column × parity ordered structure — F02/F03 machinery must recover exactly the planted cells; shuffled payload must yield none |
| F10 | Oracle guard (E10 pattern incl. alias fix + scipy ban) + explicit-expectation census, phase 2 |

## Acceptance gates

Program gates unchanged. F01 NOT CONFIRMED on a unit retires that unit
from all later sets in this batch's readings (recorded, not hidden).

## Exclusions

Batches 001–005 families at enumerated parameters; fitted offsets;
residues other than {22, 25} mod 32 / {54} mod 64 except as they arise
inside F02/F03's pre-registered full censuses.
