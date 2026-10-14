# Continuation tree — snapshot 074 (consolidated)

```text
LEGEND  C confirmed (primary bytes, reproduced) · R reproduced this session · F fitted · O open · X dead · * new this session

Phase 1  puzzle.png 14x14 CCW spiral -> /theseedisplanted        C R
Phase 2  flower pw -> sha256("causality") AES -> text            C
Phase 3  7 parts -> EBCDIC/Beaufort(thematrixhasyou) -> VIC91    C
Decentraland -> HASHTHETEXT -> SalPhaseIon                       C
SalPhaseIon direct decodes: matrixsumlist, enter,
   lastwordsbeforearchichoice, thispassword                      C
Chains 1-3 and Chain-4 (1151 B, +-, 31+35x32, e4269ed5…)         C R*  (computation; author design unverified, mask secondary-only)
Targets unchanged on-chain: 1.2565 BTC main, 3.7506 BTC halving  C R*  (blockstream, 2026-10-14)
Bifid(TAIL570, LEAD square) header BTCSEED / SHAKMODEST           C arithmetic; ->F meaning (forced B/C/D/E rail; Z needs H/H; one shared coincidence)  [demoted]
   selector rail 2-bit data, letter-rail ciphers, 34k+29k keys    X (073)
LEAD91 / TAIL570 as 3x3-keyed streams (ceil(v/3) lengths)         *
   169 = 13^2 and 1225 = 35^2                                     C R*  family-wise p~0.02; only the 2 undecoded blocks
   13x13 / 35x35 expanded matrices read as text/bytes/bits        X (issue #14, 074)
   35 row/col/diag sums as Chain-4 weights/selectors (742)        X* (074c)
   Σ rows = square, Σ cols = 188 / 1114 (not square)              C*  note only
PRIZE                                                             NO KEY, no address match
```

## Next routes (ranked)
1. **[O] Test the 3×3 coordinate reading as a cipher stage.** Each letter = (row r∈1..3, col c∈1..3). Trifid-style: 2 trits/letter → LEAD 182 trits, TAIL 1140 trits (= 380 triples → 27-symbol alphabet). Derive the *unstated* period/key from 13 and 35 (e.g. periods 13/35 over the *expanded* stream, or Bifid/Trifid with period 13 and 35) and demand readable output or a planted round-trip. Do not accept without an exact prize-address match.
2. **[O] Ingest `nikolya1985/GSMG` Telegram export** (read-only intake into `raw/github/`, hash, provenance) and search it for the author's statements about LEAD/TAIL, "13", "35", "matrix sum", Trifid.
3. **[O] Is 13² / 35² authored?** Check a *third* quantity: do 13 and 35 recur (e.g. 13+35=48, 13·35=455, T(13)=91 = |LEAD|, 570=|TAIL|) in author hints/hint OCR (`derived/hints`) — a hit in author text would upgrade this from numeric curiosity to design evidence.
4. **[O] Derive the 35-block selector for Chain-4 from primary hints only** (074c rules out the 35×35 row/col/diag sums).
5. Hygiene: stray `tests/test_codex_accounts.py`, hardcoded `/home/kali` paths, manifest `.pyc` entry, `coincurve` fallback.

## Interpretation note (hints re-read this session)
2026-01-01 admin post decodes (ASCII binary) to `Happy new year! Make the best of everything. Oh, and here's a  "tiny hint" <3+`, preceded by 1,2,3,4,5 dots; 2026-07-12: "The '5' btc was never the actual prize. That was only a tiny fraction." and "my close friends have the best chance of solving it". Reading: the final stage may yield a *message/secret* rather than only a key, so acceptance gates should also record sustained readable plaintext, not only address equality (already in the 071+ oracle's `structured` flag).

## Do not repeat
All of 073's list; matrix row/col/diag sums of the expanded matrices as weights over Chain-4 blocks; reading the expanded 13×13/35×35 as raster/bytes/bits/trits; more per-letter weight functions without a primary-text reason (forking-path inflation).
