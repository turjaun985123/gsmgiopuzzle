# Continuation audit — 2026-10-13

**Status: NOT SOLVED.** There is a promising, independently reproduced pointer
from the canonical poster to `PRIVATEKEY` in the Architect plaintext. No tested
candidate matches either prize address or the open planted door.

This completes the experiment left unfinished in the forked thread. The original
runner had an import-path error and had not produced a report. The repair, all
new analyses, and their results are contained in this directory. Raw captures
were not edited.

## Most useful result: the 479 pointer

The source is exclusively the canonical poster, SHA-256
`38125bbdf1ea58b9b30b075bc6bf71e4089d04bba37098317e47097e2f2a1830`.
Two pixel classifiers agree on every grid cell. Two spiral implementations agree
on the reading. The results are:

```text
14 × 14 cells; K=86 W=86 B=15 Y=9
down-first inward spiral -> gsmg.io/theseedisplanted + unused 0000
coloured cells            -> BBBBYBBBYYBBBBYBBYYBYYBY
first 24 primes           -> 2,3,5,...,89
blue prime sum            -> 484
yellow prime sum          -> 479
imbalance                 -> 5

Architect[472:489]         -> TAKETHEPRIVATEKEY
Architect[479:]           -> PRIVATEKEYYOUVEEARNEDITBUTPLEASE...
```

**Confirmed:** the pixels, ordering, arithmetic, and zero-based text boundary.
Offset 479 means character 480 under one-based counting. The Architect text was
recovered from primary captured ciphertext, rather than accepted from the new
secondary research snapshot. Its length is 1,539 letters and its SHA-256 is
`56c43a300e28b86bb43b8dcbae74c43c76bde90b3e1190620fb656f2c94b2241`.

**Promising interpretation:** `yellowblueprimes` supplies weights; zeroing
balances the two colour sums; the balanced value points into the Architect.
The leading sentence explicitly discusses the sum, remainder, and an unbalanced
equation. This makes the arithmetic thematically coherent, but is not a further
independent cryptographic check.

**Unconfirmed:** that this is the creator's intended operation or the named
yin-yang milestone. Consecutive primes, zeroing semantics, and zero-based indexing
remain chosen conventions. The lead was previously reported by the secondary
AppleLamps research preserved under `sources/`; this run verifies it independently
and adds tests, rather than claiming priority for the original observation.

There are **two** ways to remove a total of 5 using only blue primes:

```text
zero {5}      -> 479 = 479; 23 active markers
zero {2,3}    -> 479 = 479; 22 active markers
```

Prime 5 is unique only if a single prime must be zeroed. These are not all
possible balancing operations: allowing changes to both colours introduces other
solutions. The text's reference to 23 may favour the first reading, but does not
establish it.

The exact fixed-count null chooses nine yellow slots among 24. Of 1,307,504
assignments, 3,040 give yellow sum 479 (0.2325%); 2,523 also leave prime 5 blue
(0.1930%). These are conditional descriptive probabilities. They do not account
for the historical search over methods, texts, weights, offsets, or milestones,
and must not be reported as a global significance level. Row-major, column-major,
and reverse-spiral sensitivity checks do not reproduce the boundary.
For comparison, balancing with any single blue prime occurs in 33,701 of the
1,307,504 assignments (2.58%); balance by itself is less specific than landing on
the named text boundary.

## Reconstructed chain and confirmation boundary

| Object | Result in this run | Status |
| --- | --- | --- |
| Canonical poster | URL, colour frame, counts reproduced from pixels | CONFIRMED |
| Phase 1 lyric password | Existing repository result retained; no form submitted | PREVIOUSLY REPRODUCED |
| Phase 2 | AES-CBC with SHA-256 hex of `causality`; 648-byte English plaintext | REPRODUCED |
| Phase 3 | Exact seven-part answer; 4,090-byte English plaintext | REPRODUCED |
| Phase 3.2 | Exact Fresco/one-second/uncertainty answer; 2,422-byte plaintext | REPRODUCED |
| Architect | Latin-1 glyphs encoded into CP273, then Beaufort with `thematrixhasyou` | REPRODUCED |
| SalPhaseIon fields | Four exact decodes and two visible instruction strings | CONFIRMED |
| TAIL570 Bifid | First-occurrence key from LEAD91; `BTCSEED...` | REPRODUCED, fitted method |
| Public Cosmic / Chain-4 branches | Existing transformations retained as reproducible secondary constructions | AUTHOR INTENT UNVERIFIED |
| Prize private key | No exact match | NOT FOUND |

The EBCDIC direction matters: the displayed Latin-1 glyphs are **encoded** into
EBCDIC to recover ASCII. CP273 and CP1141 agree on this record because the
currency/euro character on which they differ is absent. `phase2.bin`, `phase3.bin`,
`phase32.bin`, and `architect.bin` preserve the reproduced bytes.

Reproducible downstream binary transformations do not, by themselves, prove an
intended stage. Conversely, unreadable binary alone cannot prove a decryption is
wrong; the intended output might be binary. Cosmic and Chain-4 remain unverified,
and their published candidate keys fail the target-address test.

## The seven-token wording needs a correction

Direct decoding from the primary SalPhaseIon bytes gives exactly these four
fields:

| Field | Transformation | Output |
| --- | --- | --- |
| MID104 | a/b bits to ASCII | `matrixsumlist` |
| R1_63 | a..i/o to decimal integer, then integer bytes | `lastwordsbeforearchichoice` |
| R2_29 | same integer transformation | `thispassword` |
| R4A40 | a/b bits to ASCII | `enter` |

The other visible instruction strings are exactly
`shabefourfirsthintisyourlastcommand` and `shabefanstoo`.
`secondanswer` is not a literal or one of those four decoded fields.

The public assembly into seven password inputs includes resolving references,
reusing `matrixsumlist`, and interpreting the instructions. Earlier descriptions
of all seven as independent verified literal decodes were too strong. The four
decodes are confirmed; the final assembly remains a hypothesis to verify.

## Bifid: specific header, forced four-symbol half

An independent decoder, the existing local decoder, and inverse re-encoding all
agree exactly. The square derived from LEAD91's first-occurrence order is:

```text
D B I F H
C E G A K
L M N O P
Q R S T U
V W X Y Z
```

The result begins `BTCSEEDDEOEMCKEADHBS...`. Exhausting all 362,880 permutations
of the nine-letter key, while fixing the same alphabet completion, direction and
period, yields only eight keys with the `BTCSEED` prefix. The LEAD-derived key is
one of them. Only two of the eight also leave 256 even-position characters after
I/O deletion: `DBIFHCEGA` and `ECGAHBDIF`. Thus neither the header nor the length
alone uniquely recovers the key.

For a fixed key and a shuffle of the actual TAIL letter counts, the exact
probability of this seven-letter header is
`844565865 / 1914387165111736 = 4.4116774e-7`. It fixes six source letters and
requires two further source positions to lie in square row zero. This is another
conditional diagnostic, **not** a correction for all cipher, period, key and
header choices previously searched. The specific header remains useful evidence
for this construction.

The `{B,C,D,E}` half has a different explanation. For paired source letters
`a=TAIL[i]` and `b=TAIL[285+i]`, with square coordinates `(ra,ca)` and `(rb,cb)`:

```text
output[2*i]   = square[ra, rb]
output[2*i+1] = square[ca, cb]
```

All source letters A..I are in rows 0 and 1. Consequently **any** such TAIL input
produces the odd-position alphabet `{D,B,C,E}` from the upper-left 2×2 block.
That restriction is an algebraic consequence, not independent evidence of
prime numbers or yin-yang. The I/O count and header are measured properties;
the restricted half must not be counted as another statistical corroboration.

The 256 retained pairs define two canonical 256-bit row-coordinate streams,
or one 512-bit interleaved stream. This gave a concrete missing direct-key test:
coordinate streams, interleaved halves, XOR, both concatenation orders,
complements, and BIP32 master keys. The BIP32 implementation passes the
[official master-key test vector](https://github.com/bitcoin/bips/blob/master/bip-0032.mediawiki#test-vector-1).
All 32 specified materials were checked against both prize addresses and the
open door; **zero exact hits**. This closes those direct readings, not the Bifid
branch as a whole. Child paths were not searched.

## Verifier and repaired coverage

The new verifier checks both target addresses, both public-key serializations,
raw 32-byte material, SHA-256/double-SHA-256, explicit reversals, hex/WIF parsing,
and both 96-byte AES envelopes under three password forms and two EVP digests.
Padding events are recorded separately from exact address matches.

Fifteen controls pass, including independent python-ecdsa versus coincurve,
OpenSSL versus Python AES/EVP, six known planted-address witnesses, wrong-password
and invalid-scalar checks, and a synthetic password→AES→key→address positive
test for both serializations. Synthetic controls are not puzzle solutions.

The reversal witness is precise: the URL's **entire 192-bit stream** must be
reversed to derive `13HGhjkmKUkP8sk9k63BLmhkxRjy7uK4Rp`. Reversing bits in each
byte without reversing byte order does not reach it. The legacy `dual_oracle.py`
calls its per-byte operation `bits-reversed`; that name must not be mistaken for
validation of the whole-stream witness.

Some old batteries check only the uncompressed original target after AES.
The old aligned-selector door helper also transcodes Latin-1 text through UTF-8,
which changes binary material. Such results are retained within their actual
scope; they do not establish all direct binary or second-target negatives.
Future work on this route should use `offline_oracle.py` here.

The replay recovered every candidate-bearing record in the five recent reports:
201 initially unrecoverable records were reconstructed from local generators
and checked against their saved SHA-256 hashes, including all 180 binary records.
The resulting 4,240 distinct material byte strings yield zero exact matches.
This is an expansion of verifier coverage, not a claim that the candidate
families themselves are novel.

| Finite test | Materials | Exact prize/door hits | Padding events |
| --- | ---: | ---: | ---: |
| Literal 479 follow-up | 29 | 0 | 2 |
| Recovered historical replay | 4,240 | 0 | 216 |
| Canonical Bifid binary/BIP32 readings | 32 | 0 | 3 |

Do not add these counts as a cross-family unique total; some materials can
overlap. The replay covers the five named reports with candidate-bearing records,
not every historical experiment or every possible plaintext interpretation.
An exact address match is required; padding, a valid scalar, or a prefix match
is not accepted as solving the puzzle.

## Reproduction and files

```sh
python3 experiments/069-prime-balance-2026-10-13/investigate.py
python3 -m scripts.verify_repository
python3 -m pytest -q tests/test_repository.py
```

The first command runs the independent verifier controls, Bifid audit, primary
decryptions, prime census, literal-field audit, and historical replay in order.
The run completed successfully; repository integrity passed and both repository
tests passed. JSON outputs preserve exact materials and parent/code hashes.
`sources/PROVENANCE.json` identifies the secondary snapshot and its commit.

Start the next pass with [CONTINUE.md](CONTINUE.md). The highest-priority live
question is the operation connecting the 479 pointer and literal SalPhaseIon
instructions to a verified key or recognisable next plaintext.
