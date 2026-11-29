# Experiment 074 — Oracle Cross-Check + Verified Recheck (Batch 002)

Date opened: 2026-11-29 · Status: **RUNNING** · Puzzle: **NOT SOLVED**

## Purpose

Batch 001 closed all-negative but **provisional**: A10's oracle audit failed
the k=2 compressed known vector (2/3), so the shared stdlib secp256k1
derivation used across Batch 001 probes is not yet trusted for k>1.

Batch 002 therefore:
1. **Priority 0** — settles, in CI, whether the expected k=2 vector or the
   stdlib derivation is wrong, by cross-checking independent implementations
   at the **public-key byte level** (isolating EC math from hash/Base58).
2. Builds one **verified shared oracle** and re-checks every Batch 001
   material family with it — converting provisional negatives into verified
   negatives, or surfacing a hit Batch 001 missed.
3. Opens the Batch 001 CONTINUE [C] programme: "reinserting the prime
   basics" into the exact TAIL spans, with primary-stated rules only.
4. Fixes the CI-confirmed `analyze_salphaseion.py` slice inconsistency.

## Rules

10 agents (B01–B10) · no local tests · CI-only verification · pre-registered
parameters in `PROTOCOL.md` · not a "wave" unless a CI-verified promising
discovery occurs.

## Index

| File | Contents |
|---|---|
| `PROTOCOL.md` | Assignments, parameters, gates |
| `BATCH_LOG.md` | Chronological log |
| `agents/B01.md` … `B10.md` | Per-agent assignment + findings |
| `scripts/` | Batch probes incl. the verified shared oracle (CI only) |
| `results/` | CI-produced result JSONs |
| `REPORT.md` | Batch report (at close) |
| `CONTINUE.md` | Next route tree (at close) |
