# Protocol — Batch 002 / Experiment 074

## Priority 0 — oracle truth (must close before any negative is trusted)

Cross-check at public-key byte level, for scalars k = 1..10, k = 2^128+1,
and sha256("causality") as a scalar:
- Implementation X: the stdlib EC code as used in Batch 001 probes (copy from A10).
- Implementation Y: `cryptography` library SECP256K1 (`ec.derive_private_key`).
- Implementation Z: repo `scripts/derive_address.py` (address level).
Report per scalar: pubkey compressed bytes from X and Y (must be identical),
address from X/Y/Z, and agreement with embedded known vectors:
k=1 → `1BgGZ9tcN4rm9KBzDn7KprQz87SZ26SAMH` (compressed),
k=1 → `1EHNa6Q4Jz2uvNExL497mE43ikXhwF6kZm` (uncompressed),
2G pubkey x = `c6047f9441ed7d6d3045406e95c07cd85c778e4b8cef3ca7abac09b95c709ee5`,
3G pubkey x = `f9308a019258c31049344f85f89d5229b531c845836f99b08601f113bce036f9`.
Whichever implementation disagrees with the independent library AND the
known pubkey constants is the defective one. The verdict must name it.

## Assignments

| Agent | Assignment |
|---|---|
| B01 | Oracle cross-check probe (above) — the Priority-0 verdict script |
| B02 | Verified shared oracle module `scripts/oracle_verified.py` (uses the implementation B01's design identifies as independent: `cryptography` lib, with stdlib fallback cross-checked in-script) + fix A10's audit script in 073 to use it and the corrected vector set, so CI can go green |
| B03 | Recheck with verified oracle: A02 columnar (120) + A03 routes (44) material families — regenerate exactly as in 073, check ONLY with verified oracle |
| B04 | Recheck: A04 selector-shift (132 materials / all derivation forms) with verified oracle |
| B05 | Recheck: A05 bifid2 (96) + A06 numeric (70) with verified oracle |
| B06 | Recheck: A07 digitstreams (12) + A08 half-split (54) with verified oracle |
| B07 | Prime-basics reinsertion I: placement of {2,3,5,7} basics into TAIL[49:285]+TAIL[334:570] at original offsets — rules must cite primary text (069/071 reports + hint corpus); pre-register every rule |
| B08 | Prime-basics reinsertion II: "zeroed out" operations the primary hints actually describe + yin-yang observable defined BEFORE testing (per 073 CONTINUE [C]) |
| B09 | Fix `scripts/analyze_salphaseion.py` slice [194:764] → registry [195:765] with a byte-level regression probe proving LEAD91/TAIL570 hashes match A07's CI-confirmed values |
| B10 | Controls + census: planted/inverse controls for B07/B08 rules; a completeness census proving B03–B06 rechecked counts equal Batch 001's declared counts, itemised |

## Acceptance gates

Same as program: exact prize-address match (either target, either
serialization) with the **verified** oracle, or sustained structured
plaintext + planted/inverse control pass. Batch 001 negatives become
**verified** only for families B03–B06 actually recheck with matching counts.

## CI changes required

The parent must extend `.github/workflows/ci.yml` to also run
`experiments/074-*/scripts/*.py` (and keep 073 probes running until A10 is
fixed green, then 073 may be dropped from the per-push run and kept
workflow_dispatch-only — coordinator to recommend, parent decides).
