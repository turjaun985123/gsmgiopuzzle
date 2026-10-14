# Continuation 070 — SHA KMODEST and exhaustive binary partitions

Date: 2026-10-13. **NOT SOLVED: no prize private key found.**

The promising result is an exact extension of the Bifid header: the fully
reversed even-position channel ends in **`SHAKMODEST`**. Together with the
`BTCSEED` prefix this singles out the independently LEAD-derived square among
all 362,880 previously enumerated key orders. This gives a concrete instruction
candidate and strengthens the Bifid route. Its meaning remains unproved.

All candidate testing was offline. `raw/` and snapshot 069 were preserved.
No forms, broadcasts, messages to others, or secret submissions were made.

## Confirmed bytes and transformations

`header_audit.py` extracts the digit record from the already authenticated
primary Phase 3.2 plaintext, independently builds the 1/4 straddling checkerboard,
and decodes and re-encodes the exact 149 digits. Its 91-letter plaintext is:

```text
INCASEYOUMANAGETOCRACKTHISTHEPRIVATEKEYSBELONGTOHALFANDBETTERHALFANDTHEYALSONEEDFUNDSTOLIVE
```

Subtracting it from the primary SalPhaseIon LEAD91, letterwise modulo 26,
reproduces the previously reported community observation:

```text
VOZIJBDTIQBRGVEOMZNBCYOUWONXCPKWGBNAXDGJGDUNNVMPABTAFPAAXMJYLZBUWERDNXYDESKUOBXCAMVDJLQTSGA
                     ^ YOUWON at zero-based offset 21
```

All five published checkpoints reproduce. This is independent verification of
an older community finding, not a claim of original discovery. The result after
`YOUWON` is exactly 64 letters; the 21/49/21 partition is arithmetic, not a
specified onward cipher. Earlier secondary audits already tested direct
reductions of these objects, so those were not repeated as a new discovery.

The primary LEAD first-occurrence order remains `DBIFHCEGA`. Completing the
I/J-merged Bifid square gives:

```text
DBIFH
CEGAK
LMNOP
QRSTU
VWXYZ
```

Whole-period decoding of TAIL570 is invertible and begins:

```text
BTCSEEDDEOEMCKEADHBS...
```

Its even-position letters, numbered from 1, begin `TSEDOMKAHS`.
The **entire 285-letter rail reversed** therefore ends `SHAKMODEST`.
No I/O deletion is used for this reading. Reversing only its first seven
letters gives the older community `KMODEST` fragment. Checking ten letters
exposes the additional literal `SHA`.

| Key with BTCSEED | Reversed first ten even letters | Even285 minus I/O = 256 |
| --- | --- | --- |
| DBIFGCEHA | UIAHWYDEST | No |
| **DBIFHCEGA** | **SHAKMODEST** | **Yes** |
| DCGAHBEIF | SHFKMODEST | No |
| DCHAGBEIF | UHFIWYDEST | No |
| EBIFGCDHA | UHFIVYDEST | No |
| EBIFHCDGA | SKFHLODEST | No |
| ECGAHBDIF | SKAHLODEST | Yes |
| ECHAGBDIF | UIAHVYDEST | No |

Snapshot 069 already exhausted all 9! key orders under fixed alphabet completion,
direction and period. Its complete eight-key header list was reused, rather
than repeating that census. Exactly one has both `BTCSEED` and `SHAKMODEST`,
and it is the key obtained directly from LEAD. This resolves the previous
two-key ambiguity under the additional suffix criterion, within this method.

## Interpretation boundaries

- `YOUWON`, `BTCSEED`, and `SHAKMODEST` are **CONFIRMED computed strings**.
- Reading `SHAKMODEST` as “SHA256 of KMODEST” is **PROMISING, UNCONFIRMED**.
  Parsing it as “SHA, key MODEST” is also possible and was explicitly tested.
- `K` has one-based square coordinates `(2,5)`, hence `BE` under 1=A.
  Expanding that one character gives `BE MODEST`. The coordinates are
  **CONFIRMED**; selective expansion of only K is an **INTERPRETATION**.
- A borrow run `1111111` starts at 21 and the VIC two-digit rail's longest run
  starts there too. The borrow run is largely forced by the subtraction and
  cannot be counted as independent evidence.
- Odd-channel B/C/D/E restriction remains algebraically forced by Bifid's
  input coordinates; it does not independently prove primes or yin-yang.

For a fixed square, fixed TAIL letter bag and the two named readings,
`BTCSEED` plus reversed-even `KMODEST` constrain 14 source positions in 32
allowed ways. Counting the shared T/S/E positions only once gives the exact
conditional shuffle probability `1152311447790/1019927845629935198133463`,
approximately `1.1298e-12`. This is a diagnostic for a fixed construction,
**not a global significance claim**: the words and transformations were found
after exploration. It excludes the newly observed extra SHA prefix.

A separate 100,000-shuffle diagnostic produced zero `YOUWON` occurrences at
any position after permuting the VIC letters. This is finite resolution, not
probability zero, and does not correct for historical word/transform searches.

## Completed onward tests

Both prize addresses, both public-key serializations, and the open third door
were included. Padding alone never passes. AES uses the validated byte-preserving
snapshot-069 oracle; new standard wallet derivation has independent controls.

| Family | Completed scope | Result |
| --- | --- | --- |
| Simple 256-bit predicates | Ten numeric maps, prime/2357/parity, ten fixed orders, both polarities; packed bytes, hex, bit text: 1,140 distinct materials | 0 exact hits; 48 padding events |
| All static symbol-to-bit maps | All 2^23 maps on even256, forward and whole-stream reverse | 16,777,216 mapping/order combinations, 0 exact hits |
| Coupled prime predicates | 24 assignments of 2/3/5/7 to aligned B/C/D/E; six even numeric maps; eight predicates; coordinate XOR masks: 11,652 distinct materials | 0 exact hits; 552 padding events |
| Named header literals | YOUWON, KMODEST, MODEST, BEMODEST, joined/spaced terminal strings, seed prefix and rail readings, both cases: 18 materials | 0 exact hits; 1 padding event |
| BTCSEED wallet interpretation | SHA256 raw/hex seeds, or SHA256 as BIP39 entropy, four phrases in two cases: 24 seeds × 125 fixed nodes | 3,000 distinct keys; 0 exact hits |
| New answers in password assemblies | 26 header answer forms × 11 named resolutions × concatenation / SHA256-XOR raw/hex: 858 distinct materials | 0 exact hits; 55 padding events; 0 structured plaintexts |

Counts are unique **within** each material family, not claimed globally
disjoint. The exhaustive partition test covers **raw 256-bit scalars only**;
it does not exhaust hashing or AES of all 2^23 assignments. The smaller predicate
and coupled families include hashing and AES. Literal and assembly tests include
all three primary envelopes: small, p32, and Cosmic. Predicate/coupled tests use
small and p32. Wallet tests check derived keys directly, with empty BIP39
passphrase and a fixed set of common BIP32/BIP44 nodes; arbitrary paths and
passphrases remain outside scope.

The literal candidate implied by the lower-case reading is:

```text
SHA256("kmodest") =
7782502c6a6ad8b6b33f3d517b0ee217a15fef516e4e4d0f2f921ffa66c33974
```

This hash is a candidate operand, **not a recovered prize key**.

## Exhaustive-search validation

`partition_scan.c` traverses letter assignments in Gray-code order. Flipping
one letter class changes a known sum of powers of two in the scalar. Exact
elliptic-curve addition updates its public point; both serialized public keys
are SHA256/RIPEMD160 hashed and compared to the three exact target payloads.

- Eight planted witnesses pass: two selected masks, both stream directions,
  and both public-key serializations. Python coincurve computes the witnesses;
  the C search uses the separately installed system libsecp256k1.
- 159 independent scalar-multiplication checkpoints pass per complete run.
- Out-of-range scalar counts are independently checked from the forced first
  127 bits: forward 2 invalid (including zero), reverse 5 invalid. The valid
  counts are 8,388,606 and 8,388,603. Together they produce 33,554,418 serialized
  public-key checks, with zero matches.
- Each completed run takes about 139 seconds in this captured environment.
- The full-run JSONL summaries, input bytes, compiler source, target payloads,
  control records and progress logs are saved.

The wallet runner passes all six official BIP32 test-vector-1 nodes and the
zero-entropy BIP39/TREZOR vector. Every one of the 3,000 candidate keys and chain
codes agrees with the independent `bip_utils` implementation. Specifications:
[BIP32](https://github.com/bitcoin/bips/blob/master/bip-0032.mediawiki),
[BIP39](https://github.com/bitcoin/bips/blob/master/bip-0039.mediawiki).

## Instruction grammar and run notes

Primary bytes contain `shabef` in both instruction fields. Under the already
used a=1..i=9 digit mapping, `bef` = `256`. Thus the visible strings read
`sha256 ourfirsthintisyourlastcommand` and `sha256 ans too`. The identifier is
mechanically established; reference targets and whether “ans too” denotes a
second answer or “hash the answer as well” remain open. The arbitrary public
token `secondanswer` is not a literal decode.

Secondary code was captured to avoid duplicate work and never executed.
Public YOUWON/KMODEST precedent is saved under `sources/`, with URLs and hashes.
The ten-letter SHA extension was absent from the inspected local research logs;
no global priority claim is made.

Two direct filesystem captures of BIP32's specification timed out. The web
tool supplied the six vector nodes, saved as explicitly transcribed JSON with
Base58 checksums verified. An accidentally started full **control-target-only**
scan was terminated; its `control_full_forward.*` partial logs are excluded
from all production counts. A new assembly positive control caught a local
hex-versus-binary XOR-password mistake before any negative report was produced;
it was corrected to the preserved public runner's binary bytes.

Integrity verification passes, and all 15 files bound by snapshot 069 retain
their hashes. Both puzzle repository tests pass. The full pytest command has
an unrelated collection failure: pre-existing `tests/test_codex_accounts.py`
imports absent `scripts.codex_accounts`; that account-management task was not
modified. Exact verification and runtime metadata are in `verification.json`.

## Reproduce and continue

Dependencies include coincurve, base58, cryptography, mnemonic, bip_utils,
GCC, system libsecp256k1 development headers and OpenSSL development libraries.
The commands do not use the network:

```sh
python3 experiments/070-binary-partitions-2026-10-13/probe.py
python3 experiments/070-binary-partitions-2026-10-13/run_partitions.py --order forward
python3 experiments/070-binary-partitions-2026-10-13/run_partitions.py --order reverse
python3 experiments/070-binary-partitions-2026-10-13/coupled_probe.py
python3 experiments/070-binary-partitions-2026-10-13/header_audit.py
python3 experiments/070-binary-partitions-2026-10-13/seed_probe.py
python3 experiments/070-binary-partitions-2026-10-13/header_password_probe.py
```

Read [CONTINUE.md](CONTINUE.md) for the tree. The next uncertainty is the
**operand and meaning of the SHA instruction**, not the existence of its
letters. Do not repeat literal hashes, the fixed wallet nodes, or static binary
partitions without a new reason.
