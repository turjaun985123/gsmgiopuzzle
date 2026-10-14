# GSMG 5 BTC Puzzle — Autonomous Forensic Cryptanalysis

This repository is an evidence-first investigation of the GSMG.IO Bitcoin puzzle. It preserves source artifacts, records exact transformations, reproduces public claims, and maintains falsifiable hypotheses.

## Status

**The puzzle is NOT SOLVED.** No private key or prize mechanism has been independently established.

Experiment 074 (2026-10-14): verified a new regularity from Naddiseo issue #14 — LEAD91/TAIL570 expand (ceil(v/3) per letter) to exactly 13² = 169 and 35² = 1225 (family-wise p≈0.02; only the two undecoded blocks; no decoder, Chain-4 weights negative). Route tree: [`experiments/074-abc-expansion-squares-2026-10-14/CONTINUE.md`](experiments/074-abc-expansion-squares-2026-10-14/CONTINUE.md).

Experiment 073 (2026-10-14): independent re-audit and two fresh negative probes; consolidated confirmed/open route tree in [`experiments/073-letter-rail-polyalphabetic-2026-10-14/CONTINUE.md`](experiments/073-letter-rail-polyalphabetic-2026-10-14/CONTINUE.md). No promising new discovery.

Latest continuation, experiment 072 (2026-10-14): the order signal persists
after removing the SHA header or the entire prefix through Z, including under
shuffles that preserve the aligned B/C/D/E classes and legal Bifid support.
The final conditional row diagnostic is p≈0.00065; this is local structural
evidence, not a decoding or prize claim. A new prime-indexed bit-selector family
adds 5,328 distinct materials, all negative. See the
[current report](experiments/072-prime-bit-selector-2026-10-14/REPORT.md) and
[continuation tree](experiments/072-prime-bit-selector-2026-10-14/CONTINUE.md).

Previous continuation, experiment 071 (2026-10-14): the Bifid text splits as `BTCSEED` (7), a
91-letter block ending in its sole `Z`, and a 472-letter suffix. Header plus
suffix has 479 letters, matching the canonical yellow-prime sum and Architect
`PRIVATEKEY` offset; Architect offset 472 begins `TAKETHEPRIVATEKEY`.
These computations are confirmed; the proposed removal/prime operation is open.
The suffix also maps exactly back to two source spans. Ninety-six base25/AES
readings, 70 aligned bridge materials and 15 source/prime readings give no prize
match. See the [previous report](experiments/071-endpoint-instructions-2026-10-14/REPORT.md)
and [previous continuation](experiments/071-endpoint-instructions-2026-10-14/CONTINUE.md).

Previous continuation, 2026-10-13: the reversed Bifid even channel ends in
`SHAKMODEST`. Together with `BTCSEED`, this uniquely identifies the LEAD-derived
square among all 362,880 fixed-method key orders. The older `YOUWON` cross-stage
link is independently reproduced. The prime-weighted 479 Architect pointer
remains promising. All static even256 letter-to-bit maps in two directions
(16,777,216 mapping/order combinations), 3,000 fixed wallet-derived keys, and
bounded header-password readings miss the exact prize gates. Read the
[previous report](experiments/070-binary-partitions-2026-10-13/REPORT.md) and
[previous continuation](experiments/070-binary-partitions-2026-10-13/CONTINUE.md).
Snapshot 072 supersedes these earlier priority lists. No prize key was found.

The strongest unresolved branch is the byte-for-byte interpretation of the two SalPhaseIon digit streams and their relationship to the final encrypted blobs. The official 2023 hint, when bit-reversed per byte and read in reverse token order, names `yellow blue primes matrixsumlist lastwordsbeforearchichoice yinyang` and says the password is in front of the solver's eyes. Public “Half and Better Half” and 1327-byte Cosmic Duality claims are not accepted as final proof: the derived addresses do not match either funded target, and issue #106's full sweep witnesses are not locally available.

## Evidence policy

- `raw/` contains untouched source artifacts and is immutable.
- `derived/` contains transformations and analysis outputs; every significant output must identify its parent artifact hashes.
- `scripts/` contains deterministic computational experiments.
- `experiments/` contains experiment-specific manifests and reports.
- `evidence.md` separates directly observed facts from inference and hypotheses.
- `discoveries.md` and `dead_ends.md` are append-only research logs.
- No script submits forms, signs messages, broadcasts transactions, or sends candidate secrets to external services.

A readable plaintext, valid hash, valid WIF, valid address, successful padding check, or matching length is not proof of the intended path by itself.

## Layout

- `raw/web/` — live and archived HTTP captures.
- `raw/github/` — preserved public repositories and issue material.
- `derived/transcriptions/` — byte/code-point-preserving page analysis.
- `derived/crypto/` — cryptographic transformations and controls.
- `derived/bitcoin/` — offline verification and cached read-only chain queries.
- `scripts/` — intake, hashing, analysis, and validation tools.
- `experiments/` — reproducible run records.

## Initial sources

Primary candidates:

- `https://gsmg.io/puzzle`
- `https://gsmg.io/theseedisplanted`
- `https://gsmg.io/choiceisanillusioncreatedbetweenthosewithpowerandthosewithoutaveryspecialdessertiwroteitmyself`
- `https://gsmg.io/89727c598b9cd1cf8873f27cb7057f050645ddb6a7a157a110239ac0152f6a32`

Secondary sources:

- `https://github.com/puzzlehunt/gsmgio-5btc-puzzle`
- `https://github.com/Naddiseo/gsmgio-5btc-puzzle`
- `https://github.com/jackdevs66/GSMG5_CDuality`
- Public issue and comment records, labeled by source and date.

## Reproduction

The intended workflow is:

```text
python3 scripts/intake_web.py --help
python3 scripts/intake_github.py --help
python3 scripts/hash_artifacts.py
python3 scripts/build_inventory.py
python3 scripts/transcribe_salphaseion.py
python3 scripts/reproduce_public_claims.py
python3 scripts/crypto_vectors.py
python3 scripts/bitcoin_verify.py --help
python3 scripts/verify_repository.py
python3 -m pytest
```

Network collection is read-only. Captures are timestamped, hashed, and never overwritten. The runtime fingerprint and exact commands belong in experiment reports.

## Current position

The repository began empty on 2026-09-03. Initial public-source review found a live puzzle image, live phase pages, a live SalPhaseIon/Cosmic Duality page, historical GitHub artifacts, and contradictory recent solution claims. Artifact intake and independent reproduction are required before any solution status can change.
