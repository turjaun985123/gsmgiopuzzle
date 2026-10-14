"""Verify frozen report/code/input bindings; --freeze creates a new snapshot."""
from __future__ import annotations
import argparse
from datetime import datetime, timezone
import hashlib
from importlib.metadata import version
import json
from pathlib import Path
import platform
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
ROOT_DOCS = ("README.md", "FINAL_SOLUTION.md", "FULL_SUMMARY.md", "discoveries.md",
             "evidence.md", "dead_ends.md", "hypothesis_tree.md", "route_tree.md",
             "timeline.md", "experiments/README.md")


def record(path: Path) -> dict:
    raw = path.read_bytes()
    return dict(path=str(path.relative_to(ROOT)), bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())


def check_manifest(path: Path) -> int:
    records = json.loads(path.read_text())["files"]
    for r in records:
        assert record(ROOT / r["path"]) == r, f"Changed file: {r['path']}"
    return len(records)


def validate_reports() -> dict:
    data = {name:json.loads((HERE / (name+"_report.json")).read_text()) for name in ("endpoint","bridge","source")}
    for name, protocol in (("endpoint","PROTOCOL.md"),("bridge","BRIDGE_PROTOCOL.md"),("source","SOURCE_PROTOCOL.md")):
        assert data[name]["protocol_sha256"] == record(HERE / protocol)["sha256"]
        assert data[name]["primary_sha256"] == record(ROOT / "raw/web/live/salphaseion/response.bin")["sha256"]
        assert not data[name]["exact_hits"] and not data[name]["structured_plaintexts"]
    ep, br, so = (data[n] for n in ("endpoint","bridge","source"))
    assert ep["decryptions"] == len(ep["records"]) == 96
    assert len(ep["encodings"]) == 4 and len(ep["materials"]) == 6 and len(ep["aligned_blocks"]) == 20
    assert all(e["inverse_roundtrip"] == "PASS" for e in ep["encodings"])
    assert all(not r["direct_hits"] and not r["lock_hits"] for r in ep["materials"])
    assert all(not r["hits"] for r in ep["aligned_blocks"])
    assert len(ep["padding_only_events"]) == 3
    for encoding in ep["encodings"]:
        assert record(HERE / (encoding["label"]+".bin"))["sha256"] == encoding["sha256"]
    assert br["unique_materials"] == br["labeled_materials"] == 70
    assert not br["primary_marker_hits"] and br["padding_only_events"] == 6
    assert br["controls"]["header_assignments_proved"] == 1024
    assert br["controls"]["null_formula_exhaustive_toy_cases"] == 35
    assert br["canonical_prime_relation"]["sums"] == {"B":484,"Y":479}
    assert sum(r["Z_indices"] == [97] for r in br["header_key_Z_census"]) == 4
    assert so["unique_materials"] == 15 and so["padding_only_events"] == 1
    assert so["source_inverse"] == so["source_roundtrip"] == "PASS"
    assert so["joined479_reencoded_outside_source_count"] == 148
    assert so["source_sha256"] == hashlib.sha256((HERE / "source472.txt").read_text().strip().encode()).hexdigest()
    # Global material uniqueness is checked explicitly, rather than assumed
    # from the within-family counts reported by each runner.
    ep_materials = [bytes.fromhex(e["hex"]) for e in ep["encodings"]]
    body = (HERE / "body275.txt").read_text().strip().encode()
    ep_materials.extend((body,body[::-1]))
    combined = ep_materials + [bytes.fromhex(r["material_hex"]) for r in br["records"]+so["records"]]
    assert len(combined) == len(set(combined)) == 91
    assert ep["body_sha256"] == hashlib.sha256(body).hexdigest()
    return dict(direct_aes_decryptions=96, primary_materials=91, primary_envelope_decryptions=1638,
                aligned_raw_blocks=20, exact_hits=0, structured_plaintexts=0,
                padding_records={"direct_aes":3,"endpoint_envelopes":0,"bridge":6,"source":1},
                canonical_image_sha256=br["canonical_prime_relation"]["image_sha256"],
                boundaries=br["boundaries"], controls={"endpoint":ep["controls"],"bridge":br["controls"],
                "source":{k:so[k] for k in ("source_inverse","source_roundtrip","independent_integer_packing",
                "reversal_identity","complement_identity")}})


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--freeze",action="store_true")
    args = parser.parse_args()
    historical = {}
    for name in ("069-prime-balance-2026-10-13","070-binary-partitions-2026-10-13"):
        count = check_manifest(ROOT / "experiments" / name / "SNAPSHOT_SHA256.json")
        historical[name] = dict(status="PASS",files=count)
    results = validate_reports()
    snapshot = HERE / "SNAPSHOT_SHA256.json"
    if args.freeze:
        if snapshot.exists():
            raise RuntimeError("Frozen snapshot already exists; default mode verifies it without changing files")
        inputs = [ROOT / "raw/web/live/salphaseion/response.bin",
                  ROOT / "raw/github/puzzlehunt-gsmgio-5btc-puzzle/working/puzzle.png",
                  ROOT / "experiments/069-prime-balance-2026-10-13/architect.bin",
                  ROOT / "experiments/069-prime-balance-2026-10-13/phase32.bin",
                  ROOT / "experiments/069-prime-balance-2026-10-13/offline_oracle.py",
                  ROOT / "experiments/070-binary-partitions-2026-10-13/probe.py",
                  ROOT / "experiments/070-binary-partitions-2026-10-13/header_audit.py"]
        created = datetime.now(timezone.utc).isoformat()
        verification = dict(created_utc=created, status="PROMISING_BOUNDARY_LINK; NO_PRIZE_KEY",
                            input_bindings=[record(p) for p in inputs], historical_snapshots=historical,
                            result_checks=results, runtime={"python":sys.version,"platform":platform.platform(),
                            "packages":{p:version(p) for p in ("cryptography","pycryptodome","coincurve","base58","bip-utils","pytest")}},
                            raw_integrity={"status":"PASS","command":"python3 -m scripts.verify_repository",
                            "observed_output":"Repository integrity OK","run_origin":"Executed in this continuation before freezing"},
                            puzzle_tests={"status":"PASS","command":"python3 -m pytest tests/test_repository.py",
                            "observed_output":"2 passed in 1.46s","run_origin":"Executed in this continuation before freezing"},
                            full_suite="Not rerun; prior unrelated codex_accounts collection error is outside this task",
                            limits="Cross-stage removal/prime reinsertion are unconfirmed. Fixed finite tests, no prize key. Candidate material stayed offline.")
        (HERE / "verification.json").write_text(json.dumps(verification,indent=2)+"\n")
        root_manifest = dict(created_utc=created,files=[record(ROOT / name) for name in ROOT_DOCS])
        (HERE / "ROOT_DOCS_SHA256.json").write_text(json.dumps(root_manifest,indent=2)+"\n")
        files = sorted(p for p in HERE.rglob("*") if p.is_file() and "__pycache__" not in p.parts and p != snapshot)
        snapshot.write_text(json.dumps(dict(created_utc=created,
                            scope="Experiment071 programs, declared protocols, exact data, reports and root documentation manifest. Candidate bytes offline; historical069/070 unchanged.",
                            files=[record(p) for p in files]),indent=2)+"\n")
    assert snapshot.exists(), "Run --freeze only after documentation is finalized"
    current = check_manifest(snapshot)
    root_docs = check_manifest(HERE / "ROOT_DOCS_SHA256.json")
    ver = json.loads((HERE / "verification.json").read_text())
    for r in ver["input_bindings"]:
        assert record(ROOT / r["path"]) == r
    print(json.dumps(dict(status="PASS",historical_snapshots=historical,
                         snapshot071_files=current,root_docs=root_docs,exact_hits=0,
                         structured_plaintexts=0,source_and_protocol_bindings="PASS"),indent=2))


if __name__ == "__main__":
    main()
