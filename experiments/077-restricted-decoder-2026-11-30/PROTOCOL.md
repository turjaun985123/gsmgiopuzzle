# Protocol — Batch 005 / Experiment 077

## The localised sets (from 076 D04, CI-verified)

- Columns: payload positions with index ≡ 4 or 9 (mod 16).
- Classes: positions whose aligned selector symbol is B or D.
- Objects: full256 and after_Z (211 positions after the sole Z).
- Restricted sets to test: cols-only, classes-only, cols∩classes,
  per-column (4 alone, 9 alone), per-class (B alone, D alone).

## Assignments

| Agent | Assignment |
|---|---|
| E01 | Extraction census: build the restricted subsequences byte-exactly from `order_report.json`; record lengths, letter bags, hashes; assert the D04 statistic reproduces on each restricted set (in-CI) |
| E02 | Direct readings of the restricted subsequences: as text (plaintext gate), A1Z26 digit streams, reversed forms; oracle checks on every 32-byte reading |
| E03 | Bifid readings: the restricted subsequences through the established LEAD-square Bifid machinery (periods as in 073 A05 only), both directions |
| E04 | Order readings: the statistic says these letters are unusually ORDERED — test sorted/near-sorted structure directly: runs, inversions vs the full bag, and whether the subsequence is a known plaintext under the repo's anagram/wordlist scoring |
| E05 | Column-pair interplay: columns 4 and 9 interleaved (4,9,4,9…), column 9 then 4, row-wise pairs as digraphs → A1Z26 pairs → bytes → oracle |
| E06 | Class-restricted payload: full payload with non-{B,D} positions removed vs replaced by the established markers — readings of the resulting stream (direct + Bifid) |
| E07 | Key-material readings: restricted subsequences as AES/password material against the 6 block-aligned blobs (C03 inventory), established EVP forms only |
| E08 | Second-order statistics: does the RESTRICTED set still carry residual signal (rerun D02's refined null on the restricted subsequences)? If the signal is fully explained by the restriction, say so; if residual structure remains, localise it one level deeper (sub-columns mod 32/64) |
| E09 | Controls: planted ordered subsequence in a synthetic payload at columns {4,9}×classes {B,D} — the E01–E06 pipeline must extract and read it; shuffled restricted set must fail the gate |
| E10 | Oracle guard + explicit-expectation census (D10 pattern), phase 2 |

## Acceptance gates

Program gates unchanged. A reading counts only with an exact prize match
or a control-verified sustained structured plaintext (gate + inverse/
planted confirmation).

## Exclusions

All Batch 001–004 families at their enumerated parameters; unrestricted
positional decoders (Batch 001 closed those); fitted offsets; new matrix
shapes beyond the localised restriction.
