# Experiment 074 — new public evidence (issue #14) verified and stress-tested (2026-10-14)

**NOT SOLVED. One new *verified numeric regularity* (weak-to-moderate evidence); no key.**

## Fresh read-only intake (this session)
* Prize addresses (blockstream API): `1GSMG1JC…` funded 876,003,172 sat / spent 750,353,498 sat → 1.2565 BTC left, 129 tx, none pending; `17ucy1K9…` 375,055,856 sat, 0 spent, 45 tx. No movement relative to the repo's recorded observation.
* `Naddiseo/gsmgio-5btc-puzzle` (pushed 2026-09-29) has new issues #13/#14/#17 not yet in `raw/`. `nikolya1985/GSMG` is a Telegram chat export (`messages*.html`, 39 files) — the "raw chat history" requested in Naddiseo issue #11. **Not yet ingested.**
* Issue #13 comments (etheral-dev) independently explain the Bifid header: FAED uses only A..I = rows 1–2 of the square, so every odd-position output is *forced* into {B,C,D,E}, and the lone `Z` needs H/H (expected ≈3 in the bag). Only T,S,E at even positions are genuine coincidences (≈1e-4 by the commenter's marginal model). This matches 072/073 and further demotes `BTCSEED` as an authored signal.

## The new regularity (issue #14, saama143) — reproduced
Map a..i → 1..9, split every value >3 into parts from {2,3} (equivalently each letter contributes ceil(v/3) symbols: a,b,c→1; d,e,f→2; g,h,i→3):

| block | letters | expanded length | |
|---|---|---|---|
| LEAD91 (`dbbi…`) | 91 | **169 = 13²** | row-sum of a 3×3 (abc/def/ghi) reading |
| TAIL570 (`faed…`) | 570 | **1225 = 35²** | |

`expansion_probe.py` (reproduction + iid null): P(square) = 0.053 and 0.020 → joint ≈ 1.1e-3.
`forking_paths.py`: of **23 natural per-letter weight functions** (value, parity, popcount, Roman length, divisor count, min-parts over several coin sets, …) exactly one (ceil(v/3) ≡ min-parts{1,2,3}) makes both totals squares; of all 262,144 weight functions w:{a..i}→{0..3}, 223 (8.5e-4) do. Family-wise p ≈ 0.02–0.03 after ~25 tried definitions.
**Specificity check:** the same measure on the *decoded* digit regions R1_63 (`lastwordsbeforearchichoice`, 110) and R2_29 (`thispassword`, 47) gives non-squares — only the two undecoded blocks have it. The 169/1225 values are also independent of the `bc`-vs-`cb` choice (length only).
Matrix facts (not evidence): 13×13 matrix has both main diagonals = 34 and all row/column sums in 30–35; the 35×35 shows no image/QR structure; neither reading as text/bytes (issue #14 comment and this repo's earlier 13×13 triangle tests agree).

## Does the regularity unlock Chain-4? (`chain4_weights_probe.py`) — negative
Chain-4 independently re-reproduced from `cosmic_decrypted.bin` (mask `b657264f2f6e6921`, key `E_C‖E_S‖E_B[:2]`, EVP-MD5): 1151 B, `+-`, 35×32 blocks, sha `e4269ed5…` ✔.
Tested the 35 row/col/diagonal sums of the 35×35 matrix (and mod 2/3, min-shifted, row−col) as weights/selectors over the 35 blocks (sum and XOR combos, forward/reverse, prime-index zeroing, sha256 post-process, selector picks, each block alone): 742 combos vs. both prizes, open door, controls and the pubkey-X oracle `f4d1bbd9…` — **0 hits.**

## Assessment
13² and 35² are the first *new, independently checkable, block-specific* numeric regularity since 070. At family-wise p≈0.02 it is suggestive that LEAD/TAIL are authored as a related pair of 3×3-keyed digit streams, not proof. It does not yet give a decoder. Note the 3×3 reading (row=ceil(v/3), col=(v-1)%3+1) is a Polybius-3×3 / Trifid-style coordinate: the squares are exactly Σrow. Column sums are not squares (188, 1114).
