# Protocol — Batch 001 / Experiment 073

## Primary objects (fixed, from 072 `order_report.json`)

- Payload (even256): see 072 report; SHA-256 of source page `a83d3de7810f26b19b4965339b76d403e44f6b6877e5d7de2555480ca1779d77`
- Selector: aligned odd rail over B/C/D/E, same source
- Source spans: suffix inverse = `TAIL[49:285] + TAIL[334:570]` (offsets preserved, never reset)
- Targets: `1GSMG1JC9wtdSwfwApgj2xcmJPAwx7prBe`, `17ucy1K9ZUAaoY6JVtM932W9jUp5LXfyHa` — both compressed + uncompressed derivations checked for every candidate scalar

## Agent assignments

| Agent | Assignment |
|---|---|
| A01 | Census: list every positional/transposition rule actually supported by primary instructions (SalPhaseIon text, hints, Architect text) — no invented rules |
| A02 | Columnar transposition on even256: widths/periods derived from primary numbers only (7, 14, 16, 91, 103, 479/…) with key orders from LEAD/BTCSEED/SHAKMODEST |
| A03 | Route / path readings: serpentine, spiral, diagonal, knight/other grid paths on 16-column and other primary-sized grids of even256 |
| A04 | Position-dependent substitution: selector (B/C/D/E) as position-varying shift/key-stream over even letters (Vigenère/Beaufort/autokey variants keyed by primary words) |
| A05 | Bifid/Polybius re-application: second Bifid pass with periods/keys from primary data; fractionation variants on paired source |
| A06 | Numeric stream interpretation: letter→number (A0/A1/Bifid-rank) positional arithmetic mod 26/25, differences, cumulative sums, prime-indexed extraction keeping original offsets |
| A07 | SalPhaseIon digit streams: byte-for-byte re-derivation of the two digit streams; positional combination (+/XOR/interleave) against even256 positions |
| A08 | Yin-yang / half-split positional rules: first128/last128, odd/even positions, B/C vs D/E partition operations — only forms not exhausted in 070–072 |
| A09 | Controls & statistics: for any candidate rule from A02–A08, planted-example + inverse verification design; shuffle nulls preserving selector classes |
| A10 | Prize-gate oracle audit: verify the offline address oracle, both targets × both serializations, positive controls (known keys), and that no batch script can leak candidates externally |

## Acceptance gates

1. **Prize gate:** exact address equality (either target, either serialization).
2. **Plaintext gate:** sustained structured plaintext (pre-registered scoring in script) **and** a passing planted/inverse control for the same rule.
3. Padding-only, single-word, or length-only matches are recorded as negatives.

## Exclusions (do not repeat)

Static bit maps (070), prime bit-selector family (072), literal/bridge/source
families (071), fitted offsets/masks/HD paths without new primary evidence.
