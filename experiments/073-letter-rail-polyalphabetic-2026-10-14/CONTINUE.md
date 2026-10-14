# Continuation tree — snapshot 073 (consolidated; supersedes status wording of 072 where they differ)

```text
LEGEND  [C]onfirmed on primary bytes · [R]eproduced this session · [F]itted/post-hoc · [O]pen · [X]dead

Phase 1  puzzle.png 14x14 spiral -> theseedisplanted        [C][R]
Phase 2  flower pw -> causality/AES -> readable text         [C]
Phase 3  7 parts -> EBCDIC/Beaufort -> monologue, VIC91      [C]
Decentraland -> HASHTHETEXT -> SalPhaseIon page              [C]
SalPhaseIon direct tokens (4 decodes)                        [C]
  matrixsumlist, enter, lastwordsbeforearchichoice, thispassword
Chains 1,3,4 byte-exact reproduction (1151 B, e4269ed5…)     [C] computation only, design unverified
Bifid(TAIL570, LEAD square) -> BTCSEED / ..SHAKMODEST         [C][R] unique header key
  BTCSEED7 | block91(Z) | suffix472 ; 7+472 = 479 = Y-prime sum = Architect PRIVATEKEY offset  [C] lengths, [F] meaning
  selector rail (B/C/D/E) x letter rail dependence             [X] algebraic (073 Probe B, p≈0.96)
  letter rail vs Vigenère/Beaufort/autokey, 40 vocab keys      [X] (073 Probe A)
  selector rail as 2-bit stream (24 maps, 3 scopes, 29k keys)  [X] (073 Probe C)
  TAIL570/LEAD91 via page's a-i->1-9 rule (34k keys)           [X] (073 Probe D)
  even256 static bit maps, base25/AES, prime-bit selectors     [X] (070–072)
Half/Better-Half keys, 1327-byte Cosmic output               [X] as prize keys (addresses differ)
PRIZE: 1GSMG1JC… / 17ucy1K9…                                 NO KEY, no address match
```

## Next routes (ranked, none attempted yet)
1. **[O] Positional decoder tied to source order** (from 072 §A): needs a rule stated by a primary page (key, period, index base), not fitted. Controls: planted example must round-trip; accept only sustained plaintext or exact address equality.
2. **[O] What is Z/the 91-block for?** Test as separator *in source space* (TAIL[49:285]+TAIL[334:570] spans), with the 285-element letter rail NOT re-joined; require an explanation for why the cut is at index 97/H-H pair 48.
3. **[O] Obtain missing secondary witnesses** (issue #106 sweep scripts/outputs) with network intake, then verify rather than trust.
4. **[O] Re-derive the 35-block selector to X=f4d1bbd9…** (Chain-4) from primary hints only.
5. Hygiene: remove the stray test, fix hardcoded `/home/kali` paths (use `scripts/paths.py`), pin `coincurve`/`ecdsa` fallback.

## Honest assessment
Three sessions of evidence say the Bifid header is real arithmetic but a closed end: nothing readable follows it. The most valuable remaining move is NOT another bounded sweep, but obtaining new primary evidence (route 3) or an author-stated operation (route 1).

## Do not repeat
Everything in 072's list, plus: polyalphabetic keys from puzzle vocabulary on the letter rail; any statistic that couples selector and letter rails without a source-bag null.
