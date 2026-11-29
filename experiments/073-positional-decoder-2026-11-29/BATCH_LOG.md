# Batch Log — Batch 001 / Experiment 073

| Time (+06) | Event |
|---|---|
| 2026-11-29 20:17 | Owner order received: clone repo, solve puzzle, 10 agents per batch, no "wave" label until promising discovery, no local tests — CI only |
| 2026-11-29 20:20 | Owner confirmed proceeding after security flag on clone output; added: all data very organized, professional |
| 2026-11-29 20:20 | Repo cloned (EXIT 0); README / FINAL_SOLUTION / 072 REPORT+CONTINUE read. Status confirmed: NOT SOLVED, latest snapshot 072 |
| 2026-11-29 20:2x | Program scaffold created: `INVESTIGATION_PROGRAM.md`, this experiment folder, PROTOCOL with A01–A10 assignments |
| 2026-11-29 20:21 (+06) | Coordinator launched Batch 001; read program, 073 README/PROTOCOL, 072 REPORT/CONTINUE, FINAL_SOLUTION, AGENTS.md, derive_address.py, 069 offline_oracle.py, pyproject.toml |
| 2026-11-29 20:21–20:24 (+06) | **10 agents actually ran (A01–A10, parallel)** — all 10 returned. A01 census (no probe, by design); A02–A10 each wrote agent file + one probe script |
| 2026-11-29 20:24 (+06) | Coordinator integration fixes: A05/A07 probes moved from repo-root `scripts/` into this experiment's `scripts/`; repo-root resolution fixed `parents[1]` → `parents[3]` in both; A07 derivation path fixed to `ROOT/scripts/derive_address.py`. Verified by inspection: all 9 probes contain both target strings; no banned tokens except A10's own scan list (self-excluded) |
| 2026-11-29 20:24 (+06) | Synthesis written: `REPORT.md`, `CONTINUE.md`, `.github/workflows/ci.yml` (repo root). No local execution of any probe or test at any point |
| — | Consolidated push by parent; CI verdict **pending** |

## Files produced (Batch 001)

- `agents/A01.md` … `agents/A10.md` — 10 agent files
- `scripts/` — 9 probes: `a02_columnar.py`, `a03_routes.py`, `a04_selector_shift.py`, `a05_bifid2.py`, `a06_numeric.py`, `a07_digitstreams.py`, `a08_halfsplit.py`, `a09_controls.py`, `a10_oracle_audit.py`
- `REPORT.md`, `CONTINUE.md`, this log
- `.github/workflows/ci.yml` at repo root
- `results/` — empty until CI runs

| 2026-11-29 20:26 | CI run 46272777030 FAILED at Install step only: `pip install -e .` — pre-existing flat-layout setuptools error (multiple top-level packages raw/derived/experiments); no test/probe ran. Fix round 1: CI installs pyproject dependencies directly |
| 2026-11-29 20:27 | CI run 46272841574: Install PASS, Repository tests FAIL (pre-existing): all 280 raw_manifest.jsonl paths are absolute /home/kali/... from the capture machine, test used them literally. Fix round 2: test resolves raw/... suffix at repo root (same files, same hash checks). Probes were skipped, not failed |
| 2026-11-29 20:28 | CI run 46272910253: portable-path fix worked for first entries; test then failed on the single manifest entry for a gitignored __pycache__/*.pyc capture-machine artifact (1 of 280, never tracked). Fix round 3: skip ephemeral pycache/pyc manifest entries in test (279 evidence entries still hash-checked); probes step now if:always() so probe results are produced even if a repo test fails |
| 2026-11-29 20:29 | CI run 46272963883 COMPLETED (75s total): repo tests PASS, all 9 probes ran, total hits=0. A10 oracle audit exited 1: k=2 compressed vector 2/3 — CRITICAL integrity item, Batch 001 negatives provisional until Batch 002 cross-check. A07 registry slices confirmed. Result JSONs committed to results/ |
| 2026-11-29 21:29 | Owner asked how far caching can speed CI. Measured: install+tests ~11s (pip-cacheable), probes ~62s sequential (parallelised, results NOT cached — every push re-verifies). Workflow updated: setup-python pip cache + parallel probe execution |
