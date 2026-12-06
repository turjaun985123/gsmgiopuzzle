# Protocol — Batch 009 / Experiment 081

## Assignments

| Agent | Assignment |
|---|---|
| J01 | Sorting-permutation anatomy: within-class stable sorting permutation of full256 and after_Z — Lehmer code digits, the Lehmer integer's byte forms, permutation parity, cycle structure; Lehmer bytes read as text (word scoring) and as key material vs the 6 C03 blobs (E07 forms) |
| J02 | Rank stream: each position replaced by its stable rank among same-class occurrences, in payload order — read as numbers (raw, differences, mod 23 → alphabet, mod 26 A1Z26-style), word scoring + oracle checks on derived scalars |
| J03 | Inversion vector: per position, count of later smaller same-class letters — same reading battery as J02 |
| J04 | Permutation key material: sha256/md5 forms of the permutation bytes, Lehmer bytes and rank bytes (both objects, both directions) as passwords vs the 6 C03 blobs (EVP md5/sha256) |
| J05 | Cross-object consistency: is after_Z's within-class order the restriction of full256's order to the surviving positions? Exact test + a shuffle-calibrated statistic; a YES is a structural fact about how after_Z was built, a NO closes that relation |
| J06 | Order signal beyond even256: the 072 statistic + refined permutation null on LEAD91 and suffix472 (never tested) — is the carrier payload-wide or even256-specific? |
| J07 | Bifid on the order objects: rank stream and Lehmer digits through the LEAD Bifid square (periods 5/7/9/full, both directions) — readings scored |
| J08 | Permutation applied: apply the sorting permutation (and its inverse, and the descending variant) to primary strings (LEAD91, BTCSEED7+block91, payload letters themselves) — read the outputs |
| J09 | Planted-carrier controls: synthetic payloads whose Lehmer code / rank stream encode a known word by construction — J01/J02/J03 machinery must recover the word exactly; shuffled payloads must produce no gate pass |
| J10 | Oracle guard (H10 pattern, both fixes intact) + explicit-expectation census, phase 2 |

## Acceptance gates

Program gates unchanged: exact prize-address match, or sustained
structured plaintext through a primary-supported rule with
planted/inverse control. J09's recovery is the control gate for
J01–J03/J07/J08 readings.

## Exclusions

Subset extractions at enumerated parameters from Batches 005–008;
cell-census claims (instrument unvalidated, Batch 008); threshold
changes after the fact.
