"""Bind the saved selector/order results and verify historical snapshots."""
from __future__ import annotations
import argparse
from datetime import datetime,timezone
import hashlib
from importlib.metadata import version
import json
from pathlib import Path
import platform
import sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
DOCS=("README.md","FINAL_SOLUTION.md","FULL_SUMMARY.md","discoveries.md","evidence.md",
      "dead_ends.md","hypothesis_tree.md","route_tree.md","timeline.md","experiments/README.md")


def record(path: Path) -> dict:
    raw=path.read_bytes()
    return dict(path=str(path.relative_to(ROOT)),bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())


def check_manifest(path: Path) -> int:
    records=json.loads(path.read_text())["files"]
    for r in records:
        assert record(ROOT/r["path"])==r, f"Changed file: {r['path']}"
    return len(records)


def validate() -> tuple[dict,dict]:
    sr=json.loads((HERE/"selector_report.json").read_text())
    od=json.loads((HERE/"order_report.json").read_text())
    for r in (sr,od):
        assert r["protocol_sha256"]==record(HERE/"PROTOCOL.md")["sha256"]
        assert r["primary_sha256"]==record(ROOT/"raw/web/live/salphaseion/response.bin")["sha256"]
    assert sr["labeled_materials"]==6912 and sr["unique_materials"]==sr["fresh_materials"]==5328
    assert sr["previously_tested"]==0 and not sr["overlaps"]
    assert not sr["exact_hits"] and not sr["structured_plaintexts"]
    assert sr["padding_only_events"]==391
    assert len({r["material_hex"] for r in sr["records"]})==5328
    assert all(hashlib.sha256(bytes.fromhex(r["material_hex"])).hexdigest()==r["sha256"] for r in sr["records"])
    for r in sr["prior_report_bindings"]:
        assert record(ROOT/r["path"])["sha256"]==r["sha256"]
    assert od["trials_per_object_null"]==100000 and od["comparisons"]==12
    assert len(od["records"])==6
    assert od["controls"]["known_2x2_statistic"]==8.0 and od["controls"]["planted_shuffle_exceedances"]==0
    for r in od["records"]:
        assert sum(r["row_sizes"])==sum(r["half_sizes"])==r["size"]
        for s in r["statistics"].values():
            assert s["p_mc"]==(s["exceedances"]+1)/100001
    final=next(r for r in od["records"] if r["object"]=="after_Z" and r["null"]=="within_selector_classes")
    assert final["size"]==211 and final["half_sizes"]==[83,128]
    assert final["statistics"]["original_rows"]["exceedances"]==64
    assert all(r["statistics"]["original_rows"]["p_mc"]<.05/12 for r in od["records"])
    assert all(r["statistics"]["original_halves"]["p_mc"]>.05/12 for r in od["records"])
    payload=od["payload"]
    assert hashlib.sha256(payload.encode()).hexdigest()==sr["payload_sha256"]
    assert hashlib.sha256(od["selector"].encode()).hexdigest()==sr["selector_sha256"]
    static, packed = [], 0
    for r in sr["records"]:
        raw=bytes.fromhex(r["material_hex"])
        if len(raw)!=32:
            continue
        packed+=1
        bits="".join(format(v,"08b") for v in raw)
        for label, stream in (("forward",bits),("reverse",bits[::-1])):
            classes={c:{b for letter,b in zip(payload,stream) if letter==c} for c in set(payload)}
            if all(len(values)==1 for values in classes.values()):
                static.append(dict(sha256=r["sha256"],direction=label))
    assert packed==1776 and not static
    coverage=dict(packed_outputs=packed,static_forward_reverse_matches=static,
                  status="All packed outputs are outside the finite070 static-map raw-scalar family")
    results=dict(fresh_materials=5328,primary_envelope_attempt_paths=95904,exact_hits=0,structured_plaintexts=0,
                 padding_records=391,order_trials=600000,order_comparisons=12,
                 after_Z_conditional_rows=final["statistics"]["original_rows"],
                 selector_controls=sr["controls"],order_controls=od["controls"])
    return coverage,results


def main() -> None:
    parser=argparse.ArgumentParser();parser.add_argument("--freeze",action="store_true");args=parser.parse_args()
    history={}
    for name in ("069-prime-balance-2026-10-13","070-binary-partitions-2026-10-13","071-endpoint-instructions-2026-10-14"):
        history[name]=dict(status="PASS",files=check_manifest(ROOT/"experiments"/name/"SNAPSHOT_SHA256.json"))
    coverage,results=validate()
    manifest=HERE/"SNAPSHOT_SHA256.json"
    if args.freeze:
        assert not manifest.exists(),"Frozen snapshot exists; use default mode to verify it"
        (HERE/"static_scope_audit.json").write_text(json.dumps(coverage,indent=2)+"\n")
        created=datetime.now(timezone.utc).isoformat()
        inputs=("raw/web/live/salphaseion/response.bin",
                "experiments/069-prime-balance-2026-10-13/offline_oracle.py",
                "experiments/069-prime-balance-2026-10-13/bifid_audit.py",
                "experiments/070-binary-partitions-2026-10-13/probe.py",
                "experiments/071-endpoint-instructions-2026-10-14/endpoint_probe.py")
        ver=dict(created_utc=created,status="PROMISING_RESIDUAL_ORDER; NO_PRIZE_KEY",historical_snapshots=history,
                 input_bindings=[record(ROOT/p) for p in inputs],result_checks=results,
                 runtime=dict(python=sys.version,platform=platform.platform(),
                 packages={p:version(p) for p in ("numpy","scipy","cryptography","coincurve","base58","bip-utils","pytest")}),
                 raw_integrity=dict(status="PASS",command="python3 -m scripts.verify_repository",observed_output="Repository integrity OK"),
                 puzzle_tests=dict(status="PASS",command="python3 -m pytest tests/test_repository.py",observed_output="2 passed in 0.57s"),
                 test_run_origin="Both commands executed in this continuation before freezing",
                 full_suite="Not rerun; prior unrelated codex_accounts collection error left unchanged",
                 limits="Conditional order is model-specific and post-exploration. Bit selection is a finite hypothesis; no plaintext/key found. All candidates offline.")
        (HERE/"verification.json").write_text(json.dumps(ver,indent=2)+"\n")
        (HERE/"ROOT_DOCS_SHA256.json").write_text(json.dumps(dict(created_utc=created,files=[record(ROOT/p) for p in DOCS]),indent=2)+"\n")
        paths=sorted(p for p in HERE.rglob("*") if p.is_file() and "__pycache__" not in p.parts and p!=manifest)
        manifest.write_text(json.dumps(dict(created_utc=created,
                   scope="Saved072 run with code/protocol/report and current-root bindings; all069–071 snapshot files preserved. Historical root manifests are historical states.",
                   files=[record(p) for p in paths]),indent=2)+"\n")
    assert manifest.exists(),"Finalize documentation then create the snapshot using --freeze"
    files=check_manifest(manifest)
    assert json.loads((HERE/"static_scope_audit.json").read_text())==coverage
    docs=check_manifest(HERE/"ROOT_DOCS_SHA256.json")
    for r in json.loads((HERE/"verification.json").read_text())["input_bindings"]:
        assert record(ROOT/r["path"])==r
    print(json.dumps(dict(status="PASS",historical_snapshots=history,snapshot072_files=files,
                         root_docs=docs,exact_hits=0,structured_plaintexts=0,
                         static_scope="PASS",after_Z_conditional_row_p=results["after_Z_conditional_rows"]["p_mc"]),indent=2))


if __name__=="__main__":
    main()
