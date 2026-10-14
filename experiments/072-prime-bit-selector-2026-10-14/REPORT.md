# Continuation 072 — residual order and prime-selected bits

Date: 2026-10-14. **NOT SOLVED. No prize key recovered.**

The promising result is that the previously observed order structure survives
removal of both known marker prefixes, including the whole segment through the
sole Z. It also survives a stricter shuffle that preserves the aligned
B/C/D/E selector and all its letter constraints. This makes the ordering in the
remaining source a better target for investigation than an explanation based
only on the planted header words or four-symbol Bifid support.

A separate concrete prime interpretation was completed: the four odd symbols
select bit positions 2/3/5/7 from the aligned even letters. All 5,328 distinct
materials miss both prize addresses and the open door, with both public-key
serializations checked. There is no structured decrypted plaintext. These are
bounded negatives, not an exhaustive rejection of position-dependent decoding.

## What changed in the route

Snapshot 071 establishes a promising arithmetic correspondence:
`BTCSEED7 | block91 ending Z | suffix472`, header plus suffix =479, and
Architect boundaries 472/479. It does not specify a prime-placement operation.
Review of saved primary instructions and the earlier attempt ledger found no
unambiguous placement rule that would justify inventing a new reinsertion grid.

The new prime test interprets the four explicitly named primes as bit positions
rather than arithmetic operands. This is a testable hypothesis, not a literal
instruction. The order audit checks whether the old sequential lead is explained
by known headers or by the forced relationship between the Bifid rails.

## Confirmed residual order

Original even256 is the even285 rail with I/O removed, retaining its aligned
odd B/C/D/E selector. The three objects are fixed by existing marker locations:

- Full even256.
- Remove the first ten even positions that supply the reversed SHAKMODEST
  endpoint: nine retained letters are removed, leaving 247.
- Remove the first 49 pairs through the only Z: 45 retained letters are
  removed, leaving 211. The underlying even rail suffix has 236 letters;
  removing its 25 I/O letters gives this diagnostic object.

The original 16-column row labels and original first128/last128 labels remain
fixed. Indices are not reset after a cut, and no change point is scanned.
These deletions are diagnostic controls; they do not establish that the same
letters should be removed to derive a key.

Two permutation models are used. The unrestricted model preserves only the
object's letter bag. The conditional model shuffles letters only within their
aligned B/C/D/E class. It preserves the selector sequence, the exact
selector/letter contingency, legal nine-symbol Bifid support, and I/O omissions.
All outputs of the conditional shuffle remain compatible with the original
source alphabet. Both models use 100,000 trials per object, fixed seeds.

| Object | Row statistic | Unrestricted row p | Within-selector row p | Within-selector half p |
| --- | ---: | ---: | ---: | ---: |
| full256 | 414.9998 | 0.000780 | 0.000590 | 0.004540 |
| after SHA header, 247 | 418.3309 | 0.000570 | 0.000810 | 0.004440 |
| after Z, 211 | 350.7997 | 0.001690 | **0.000650** | 0.005310 |

For the final conditional row comparison, 64 of 100,000 trials exceed or equal
the observed score: reported `p=(64+1)/(100000+1)`, Monte Carlo standard error
approximately 0.000081. The conditional null row mean is 270.76, standard
deviation 21.17. The original half sizes after removing the prefix are 83/128.

All six row comparisons remain below 0.05/12 for the twelve declared local
comparisons. The illustrative Bonferroni value for the final conditional row
comparison is 0.00780. This is **not** a globally corrected significance claim:
the 16-column representation, earlier drift observation and puzzle route were
chosen in prior exploratory research. Nested cuts and the two null models are
correlated; their p-values must not be multiplied. Half comparisons are weaker
and do not pass that twelve-comparison threshold.

The full unrestricted row statistic independently reproduces discovery #40's
415.0. The new Monte Carlo estimate has finer resolution than its earlier
2,000-shuffle result. The new evidence is the prefix-removal and conditional-null
control, not a claim that order structure itself was first found today.

This establishes nonhomogeneous letter order within these fixed models. It does
not distinguish a sequential cipher, transposition, constructed numeric stream,
or other generator; it does not prove that residual letters encode plaintext.

## Prime bit-selection family — completed negative

The hypothesis is one bit per aligned pair: assign the four prime values
2/3/5/7 to B/C/D/E, then read that bit from the even letter's numeric value.

Declared parameters:

- All 24 assignments of the four primes to the four selector symbols.
- Eight numeric maps: upper/lower ASCII, A0Z25/A1Z26, observed alphabet
  ranks0/1, and verified Bifid square ranks0/1.
- One-based bit positions in seven-bit MSB, eight-bit MSB, or LSB convention.
- Forward/reversed stream, both polarities, packed32 bytes, hex64 ASCII,
  or ASCII256 bits. No additional bit permutations or offsets.

The 6,912 labeled paths deduplicate to 5,328 distinct materials: 1,776 packed
bitstreams and their hex/bit-text renderings. None overlaps the materials in
the preserved 070 predicate/coupled or 071 source reports. This novelty statement
is limited to those reports; it does not claim that no community solver ever
tested such bytes.

An additional exact audit checks every packed bitstream against the static-map
condition: all occurrences of each even letter must have the same bit, in either
forward or reversed orientation. **Zero of the 1,776 outputs satisfy it.**
Therefore their raw scalars fall outside the exhaustive static-map census in 070.
This does not mean every hypothetical dynamic map has now been tested.

Every material uses the validated byte-preserving oracle on small, p32 and
Cosmic, direct/raw-SHA/hex-SHA passwords, MD5/SHA256 EVP derivations, direct key
forms and fixed plaintext readings. There are 95,904 primary-envelope attempt
paths; they are not claimed to be globally distinct cryptographic keys.
Results: zero exact hits, zero structured plaintexts, 391 padding-only records.
The maximum printable fraction of a padding-valid plaintext is about 51.90%.
Padding alone never passes the acceptance gate.

## Controls and preservation

A plant uses identical payload letters A with alternating B/C/D/E selectors.
Under LSB prime positions it yields repeated bits 0001, i.e. 32 bytes of 0x11.
This exercises a truly selector-dependent rule. Independently computed
compressed/uncompressed bip_utils addresses pass the same production gate.
Binary-string indexing independently checks every shifted-bit result;
integer packing, whole-stream reversal and complement identities pass.

The order statistic agrees with SciPy on every observed table and a known 2×2
fixture. A planted strongly ordered table runs through the same shuffle path.
Conditional shuffle controls verify the exact selector/letter table and the
legal source reconstruction. All twelve comparisons and Monte Carlo errors are
saved, not just the smallest result.

Raw integrity and both puzzle repository tests pass. Historical snapshots 069,
070 and071 retain all 15, 33 and 23 file bindings, respectively. Older root-doc
manifests are historical records; the current root files are separately bound
by snapshot072. The unrelated full-suite codex_accounts collection issue was
not rerun or changed.

Candidate secrets stayed offline. No web research, external submissions,
transactions, signatures or messages were used in this continuation.

Reproduce locally:

```sh
python3 experiments/072-prime-bit-selector-2026-10-14/selector_probe.py
python3 experiments/072-prime-bit-selector-2026-10-14/order_audit.py
python3 experiments/072-prime-bit-selector-2026-10-14/verify_snapshot.py
```

## Route to continue

The residual order survives the strongest controls applied so far. Prioritize
an explicit position-dependent operation on the original paired source rather
than another static map or arbitrary prime-placement grid. Start with the exact
source spans already fixed in071 and keep their original positions. Derive any
key, period or index rule from primary data before testing it. The SHA operand
and the 91/472/479 interpretation remain open; this result does not authenticate
the fitted Cosmic/Chain-4 path. See [CONTINUE.md](CONTINUE.md).
