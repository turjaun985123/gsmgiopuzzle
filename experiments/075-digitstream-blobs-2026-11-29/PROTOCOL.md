# Protocol — Batch 003 / Experiment 075

## Assignments

| Agent | Assignment |
|---|---|
| C01 | Census: find every script/derived output/experiment that consumed `analyze_salphaseion.py` output or the wrong [194:764] stream; itemise affected conclusions |
| C02 | Rerun the C01-affected analyses with the fixed [195:765] stream; byte-level diff of outputs vs pre-fix versions; state which conclusions change and which stand |
| C03 | Final-blob inventory: every final encrypted blob in the repo (phase2/phase3 bins, Cosmic payload, small blob, textarea fragments) with hash, size, block alignment, provenance — the fixed target set for C04–C06 |
| C04 | Digit streams as decryption material for the C03 blobs: only primary-stated forms (passwords/keys derived from LEAD91/TAIL570 digits, matrixsumlist readings, sha256/EVP forms already established in-repo); AES/OpenSSL controls must pass |
| C05 | Digit streams positional vs blobs: XOR/add/sub/interleave at position 0 only (no fitted offsets), cyclic and truncated forms; plaintext gate = repo's structured-plaintext scoring |
| C06 | Small-blob / second-fragment branch: re-examine issue #108's contested correction and the 64-char fragment with the corrected stream boundaries; block-alignment arithmetic stated exactly |
| C07 | Prime-basics closure audit: from the 074 CI JSONs, prove B07/B08 had no near-structure (report the actual score distributions); draft the dead_ends.md closure entry |
| C08 | Root-docs record: append CI-verified entries to `discoveries.md` (corrected k=2 vector provenance; oracle settled) and `evidence.md` — drafts reviewed by coordinator, appended at batch close in the same push |
| C09 | Controls for C04/C05: planted AES-256-CBC blob with a digit-stream-derived password (must decrypt), planted XOR stream (must recover), negative controls (shifted-by-one must fail the plaintext gate) |
| C10 | Oracle guard + census: scan all 075 probes — every address derivation must go through 074 `oracle_verified`; any local EC implementation = FAIL. Completeness census of C04–C06 declared vs executed counts |

## Acceptance gates

Program gates unchanged. A "conclusion changes" result from C02 counts as a
promising discovery only if the changed conclusion opens a new testable
decoding step; a pure correction is recorded as a correction.

## Exclusions

B07's 8 rules, B08's 42 ops (closed), all Batch 001 families (verified
negative), 070/071/072 exhausted families, fitted offsets/masks.
