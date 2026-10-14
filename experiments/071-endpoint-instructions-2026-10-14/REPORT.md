# Continuation 071 — the 91/472/479 boundary link

Date: 2026-10-14. **NOT SOLVED: no prize private key recovered.**

The promising new observation is a cross-stage boundary relation. The verified
Bifid output splits as `BTCSEED` (7 letters), a 91-letter block ending at its only
`Z`, and a 472-letter suffix. Keeping the header and suffix gives 479 letters.
The independently recovered Architect paragraph has `TAKETHEPRIVATEKEY` at
zero-based472 and `PRIVATEKEY` at479. Canonical pixels independently reproduce
the yellow-prime sum479. These identities agree, but do not prove that the
creator intends this cut or give a successful onward cipher.

Three finite continuations were completed, with zero exact matches and no
structured decrypted plaintext:96 base25/AES readings,70 aligned cross-stage
materials, and15 source/prime-mask materials. Exact inputs, protocols, programs,
outputs, controls and hashes are saved here. Candidate material stayed offline.
`raw/` and historical snapshots069/070 are preserved.

## Confirmed computations and interpretation limits

The primary square is still derived from LEAD first occurrences:

```text
DBIFH
CEGAK
LMNOP
QRSTU
VWXYZ
```

Whole-period Bifid decoding of TAIL570 is invertible. Its only `Z` is at
zero-based97. With all letters preserved:

```text
decoded[0:7]   = BTCSEED                                      7 letters
decoded[7:98]  = DEOEMCKEADHBSCHDKBDCSDKDVBXCPCOCHCRDICIBQEEB
                 DDBCNDSBDCPDGCPDNCNCSESCGDDCLENBMCUDUCQCACDELDZ
                                                              91 letters
decoded[98:]   = remaining suffix                             472 letters
BTCSEED + decoded[98:]                                        479 letters
Architect[472:] = TAKETHEPRIVATEKEYYOUVEEARNEDITBUTPLEASE...
Architect[479:] = PRIVATEKEYYOUVEEARNEDITBUTPLEASE...
canonical spiral first24-prime sums: B484 / Y479
```

The 91-letter count **includes the Z delimiter candidate**; excluding Z gives 90.
Interpreting Z as a delimiter, deleting the block, or pairing it with VIC91 is
unconfirmed. LEAD91 and the authenticated VIC funds message are independently
91 letters, but length equality alone does not establish a relationship.

The onlyZ position was known in earlier work. The new claim here is the joint
91/472/479 correspondence and the source-aware consequence, not discovery of
Z itself. Four of the eight BTCSEED-producing square keys have the same soleZ
position. This criterion does not independently single out the LEAD key; the
SHAKMODEST criterion from 070 does.

In this square only source H has column4 among A..I. Output Z therefore occurs
exactly when both source letters of a paired slot are H. The unique H/H pair
is at pair 48, original source offsets48 and333. This is **the same evidence**
as Z, not additional corroboration.

For a uniform shuffle of the fixed570-letter source bag containing 58 H's,
the probability of a sole H/H pair at a specified pair is
`C(284,56) * 2^56 / C(570,58) ≈ 0.00050206`. Conditional on the first ten
BTCSEED/SHAKMODEST source pairs, it is
`C(274,54) * 2^54 / C(550,56) ≈ 0.00056154`. All 1,024 allowed header assignments
use exactly two separated H's, so the conditional count is well-defined.
The probability of one H/H pair *somewhere* is about 14.31% unconditionally.
The chosen location and its word/length interpretation are post-hoc; these
numbers are descriptive diagnostics, not global significance or solution odds.
Thirty-five exhaustively enumerated small cases independently verify the
counting formula.

## Source-aware cut

Inverse Bifid encoding of the472-letter suffix produces exactly:

```python
source472 = TAIL570[49:285] + TAIL570[334:570]
```

Each span is 236 letters. All recovered symbols remain A..I. Encoding and
decoding both reproduce the original suffix. This is a concrete representation
for studying the primary instruction about returning to source codes.
It is also an inverse identity implied by the Bifid transform, not separate
evidence of intended design.

By contrast, inverse-encoding the joined479-letter text introduces148 symbols
outside A..I (L, M, Q, R, V, W). An operation that must preserve the original
nine-symbol source alphabet cannot simply treat that joined text as a normal
source-code continuation. The479 length relation itself remains valid.

## Base25/AES hypothesis — completed negative

The entire reversed even285 rail ends SHAKMODEST. Removing exactly that
ten-letter suffix leaves275 letters covering the complete25-letter square
alphabet. With two alphabets and two directions, all four positional base25
readings yield160 minimal big-endian bytes, ten AES blocks, and invert exactly.

| Direction / alphabet | Bits | Bytes | First16 bytes |
| --- | ---: | ---: | --- |
| forward / alphabetical |1276|160|09d4f2ffa866e55c4e45047122389908|
| forward / square |1275|160|05d233c69c42ed3f264c7d444a67df69|
| reverse / alphabetical |1276|160|0dce8214039b1f16d80e112cece66267|
| reverse / square |1276|160|0d7c80165fe87b5faaa378f21adc3521|

The size match is weak:97.003% of uniformly random 275-digit base25 words also
occupy160 bytes. The four readings are correlated; none has a Salted__ header.

Keys are SHA256 of KMODEST, MODEST and BEMODEST, each upper/lower case. BEMODEST
is flagged as a fitted secondary interpretation. Framing choices: ECB, CBC zero
IV, first16 as CBC IV, last16 as CBC IV. All 96 decryptions agree byte-for-byte
between cryptography and PyCryptodome. They have zero exact target/open-door
hits and zero structured plaintexts. Maximum raw printable fraction is 46.875%.

Three padding records occur: forward-square/modest CBC zero and first-IV;
reverse-square/modest ECB. The two CBC records share the final plaintext block
and are not independent events. Their unpadded plaintext is noise.

Four byte encodings plus two body text orientations were also tested through
the fixed oracle on small, p32 and Cosmic: no exact hit or padding event.
Twenty aligned32-byte blocks as raw scalars also miss. This does not exhaust
arbitrary keys, modes, bit permutations or invented salt/IV schemes.

## Cross-stage and source continuations — completed negatives

The bridge protocol fixes five pairings: block91 versus LEAD91/VIC91/their
mod26 difference; suffix472 versus Architect prefix472; joined479 versus
Architect prefix479. Each uses forward/reversed C, fixed forward K, mod26
subtraction/reverse subtraction/addition or exact byte XOR; alphabetic results
use upper/lower forms. All 70 unique materials miss the exact gates and the ten
declared primary markers. Six padding events have no structured plaintext.
Arithmetic inverse checks, the primary YOUWON reproduction and a planted
YOUWON decoder/marker control pass.

The source protocol tests seven raw/digit/BTCSEED-prefixed source forms. The
literal a..i=1..9 mapping identifies prime digits 2/3/5/7 as source B/C/E/G.
The resulting472-bit mask is 59 bytes. Forward/reverse, both polarities, packed
and ASCII-bit forms add eight materials. All 15 unique materials miss; one
padding event is noise. Integer packing, complement, whole-stream reversal and
source roundtrip controls pass. This does not identify the intended prime
reinsertion positions or mean that all prime operations have been exhausted.

Across these families there are91 material evaluation paths, each using three
primary envelopes, three password renderings and MD5/SHA256 EVP derivation:
1638 primary-envelope decryptions, in addition to96 direct AES decryptions.
Counts describe executed paths, not globally distinct keys. Padding is never
the acceptance gate.

## Validation and provenance

Both prizes (`1GSMG1JC9wtdSwfwApgj2xcmJPAwx7prBe`,
`17ucy1K9ZUAaoY6JVtM932W9jUp5LXfyHa`), both public-key serializations, and the
open third door were checked. Independently computed bip_utils control addresses
pass the same oracle. Four planted AES framing examples pass. AES256 fixtures
come from the primary [NIST ECB examples](https://csrc.nist.gov/CSRC/media/Projects/Cryptographic-Standards-and-Guidelines/documents/examples/AES_ECB.pdf)
and [NIST CBC examples](https://csrc.nist.gov/CSRC/media/Projects/Cryptographic-Standards-and-Guidelines/documents/examples/AES_CBC.pdf).
Only public documentation was browsed; candidate tests were local.

The first attempted run failed before reading candidate inputs because the
manually transcribed NIST key was missing a hexadecimal digit. The official
fixture was checked, the transcription fixed, and all controls passed before
any production result was generated. This initial failure is not counted as
a candidate attempt or negative result.

Raw integrity and both repository tests pass. Verification records all 15
snapshot069 and all 33 snapshot070 file bindings as unchanged, and binds the
new reports to their code/protocol/input hashes. The previously reported full
suite collection error in the unrelated codex_accounts test remains outside
this work; only the two puzzle repository tests were run this continuation.

Reproduce offline:

```sh
python3 experiments/071-endpoint-instructions-2026-10-14/endpoint_probe.py
python3 experiments/071-endpoint-instructions-2026-10-14/bridge_probe.py
python3 experiments/071-endpoint-instructions-2026-10-14/source_probe.py
python3 experiments/071-endpoint-instructions-2026-10-14/verify_snapshot.py
```

## Route to continue

The most useful unresolved question is now the **operation joining the primary
91-letter code/funds message, the sole-Z boundary, and the prime 479 pointer**.
The exact recovered472-symbol source is saved; direct hashing, simple aligned
arithmetic and the literal prime mask already fail. A new test should first
derive a placement/order rule for prime reinsertion from primary instructions
or the removed49 source pairs. Length matches do not supply that rule.
See [CONTINUE.md](CONTINUE.md) for the complete current decision tree.
