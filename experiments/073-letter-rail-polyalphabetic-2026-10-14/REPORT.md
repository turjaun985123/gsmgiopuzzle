# Experiment 073 — independent re-audit + two fresh probes (2026-10-14)

**NOT SOLVED. No promising new discovery.** Everything below is offline; no candidate secret left the machine.

## Re-verification of the existing chain (this session)
| Item | Result |
| --- | --- |
| `scripts.extract_grid` (Phase 1) | PASS — K86/W86/B15/Y9, URL `gsmg.io/theseedisplanted`, yellow mask 0x41d464 |
| `scripts.crypto_vectors`, `scripts.reproduce_public_claims` | run, all vectors ok |
| `scripts.verify_repository` | only failure: a stray `__pycache__/oracle.cpython-313.pyc` listed in the manifest but not committed (harmless) |
| `tests/test_repository.py` | same single manifest failure; `tests/test_codex_accounts.py` imports a non-existent `scripts.codex_accounts` (stray file, unrelated) |
| Portability | scripts hardcode `/home/kali/gsmgiopuzzle`; this VM needed a symlink. 069 oracle needs `coincurve` (no wheel for py3.14; an `ecdsa` shim was used, outside the repo) |

## Probe A — polyalphabetic ciphers on the letter rail (`poly_probe.py`)
The letter rail is the 285 letters at odd decoded positions (the even positions are the B/C/D/E selector rail). 
Tested Vigenère / Beaufort / variant / autokey, forward and reversed, with 40 puzzle-vocabulary keys
(MODEST, SHAKMODEST, BTCSEED, MATRIXSUMLIST, ARCHITECT, …) = 352 readings, scored by English-trigram count against 20,000 random-key nulls.
Best 4 vs null 99.9th percentile 4, null max 6. **Negative.**

## Probe B — selector/letter dependence (`mi_probe.py`, `mi_null.py`)
Aligned (lag 0) selector×letter χ²=110.7 beats a naive letter-shuffle null (p≈0.001), no other lag does. That looked like a signal.
Correct null (shuffle the 570-letter *source* and Bifid-decode again): null mean 128.6, p≈0.96.
**The dependence is algebraic, produced by the square and source alphabet, not evidence of a message.** This agrees with 072's warning not to reuse forced support as independent evidence.

## Probe C — selector rail as a 2-bit data stream (`sel_probe.py`)
B/C/D/E read as 2 bits under all 24 symbol maps, MSB/LSB packing, both directions, complement; scopes: all 285, the 256 aligned to retained letters (=64 bytes, i.e. two 32-byte "halves"), the 29 aligned to dropped I/O.
144 distinct materials, every 32-byte window and every `key_forms` variant = 29,472 gated keys against both prizes (both serializations), open door and controls: **0 hits, 0 readable (>80% printable) outputs.**

## Probe D — the page's own a-i→1-9 digit rule on TAIL570/LEAD91 (`tail_hex_probe.py`)
Hex-pair bytes, base-9/base-10 integers, ASCII digit strings, reversed/even/odd splits, all windows: 34,355 gated keys, **0 hits.** ~65% "printable" for hex pairs is exactly what digits 1-9 give by chance.

## Why the header evidence is weaker than it looks
`BTCSEED` (d[0:7]) and `SHAKMODEST` (reversed letter rail = d[1],d[3],…,d[19] read backwards) are decoded from the *same* first ~20 source symbols, and the square was chosen because it yields BTCSEED. They are one shared coincidence, not two. The remaining 550 decoded characters carry no English (073 Probe A), so Bifid-with-this-square is either only a header device or an artifact of fitting 362,880 key orders.

## Status
Confirmed / open nodes are in `CONTINUE.md`. The puzzle remains unsolved; the prize addresses were not checked on-chain this session (no network collection).
