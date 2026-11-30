#!/usr/bin/env python3
"""D07 — Chain-4/Cosmic primary-bytes census (Batch 004 / Experiment 076).

Censuses every PRIMARY byte-level fact about four topics:
  (a) the "+" combination sign, (b) the operand(s),
  (c) 0x77 markers, (d) half / better.

Each fact records: topic, source file (repo-relative), byte offset or
line, the bytes/text verbatim (short), and a provenance class:
  PRIMARY         — bytes/text physically present in a primary in-repo file
  SOLVER          — community derivation recorded in repo text
  DOCUMENTED-ONLY — attested in documents only; NO bytes in-repo

Concrete targets below were designed by agent D07 by READING the repo
files (see agents/D07.md for the read-based evidence). This script
verifies those targets byte-for-byte and additionally scans the primary
file set for 0x77 / 0x2b bytes and the doc set for "+" combination
statements, recording counts.

The documented-only Chain-4 mystery blob (1168 B) has NO bytes in-repo
and is recorded ONLY as an excluded DOCUMENTED-ONLY entry. It is never
read, reconstructed, or used as an operand.

No decryption, no EC math, no candidate generation. Exit 0 always.
"""
import hashlib
import json
import re
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
EXP = "076-order-signal-2026-11-29"
OUT = ROOT / f"experiments/{EXP}/results/d07_chain4_census_report.json"
COSMIC = "experiments/004-cosmic/cosmic_decrypted.bin"
COSMIC_DUP = "raw/github/jackdevs66-GSMG5_CDuality/cosmic_decrypted.bin"
COSMIC_SHA256 = "4f7a1e4efe4bf6c5581e32505c019657cb7b030e90232d33f011aca6a5e9c081"

# Primary file set scanned for 0x77 / 0x2b byte counts.
PRIMARY_SCAN_FILES = [
    COSMIC,
    "derived/transcriptions/salphaseion/textarea_0.txt",
    "derived/transcriptions/salphaseion/textarea_1.txt",
    "raw/web/live/salphaseion/response.bin",
    "raw/web/live/phase2/response.bin",
]
# Doc set scanned for "+" combination statements.
DOC_SCAN_FILES = ["FINAL_SOLUTION.md", "evidence.md", "discoveries.md", "dead_ends.md"]


def sha256(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def find_offsets(data: bytes, value: int):
    return [i for i, x in enumerate(data) if x == value]


def line_of(text: str, needle: str):
    """1-indexed line number of first occurrence of needle, or None."""
    idx = text.find(needle)
    if idx < 0:
        return None
    return text.count("\n", 0, idx) + 1


def main() -> int:
    facts = []
    operands = []
    executed = 0
    failures = []

    def fact(topic, file, offset_or_line, excerpt, provenance, ok=True, kind="target"):
        facts.append({
            "topic": topic,
            "file": file,
            "offset_or_line": offset_or_line,
            "excerpt_or_bytes_hex": excerpt,
            "provenance": provenance,
        })
        return ok

    def check(cond, label):
        nonlocal executed
        executed += 1
        if not cond:
            failures.append(label)
        return bool(cond)

    cosmic_path = ROOT / COSMIC
    cosmic = cosmic_path.read_bytes()
    cosmic_dup = (ROOT / COSMIC_DUP).read_bytes()

    def read_text(rel):
        return (ROOT / rel).read_text(encoding="utf-8", errors="replace")

    final_txt = read_text("FINAL_SOLUTION.md")
    evidence_txt = read_text("evidence.md")
    discoveries_txt = read_text("discoveries.md")
    deadends_txt = read_text("dead_ends.md")
    fullsummary_txt = read_text("FULL_SUMMARY.md")
    greatresearch_txt = read_text("GreatReasearch.md")
    timeline_txt = read_text("experiments/post_history_recovery/CHAIN4_TIMELINE.md")

    # ---------- Binary targets on the Cosmic payload (PRIMARY bytes) ----------
    # B1 size
    ok = check(len(cosmic) == 1327, "B1 cosmic size")
    fact("operand", COSMIC, "len", f"size={len(cosmic)}", "PRIMARY", ok)
    # B2 sha256 (C03 / CLM-004 control value)
    ok = check(sha256(cosmic) == COSMIC_SHA256, "B2 cosmic sha256")
    fact("operand", COSMIC, 0, f"sha256={sha256(cosmic)}", "PRIMARY", ok)
    # B3 0x77 at offset 589 with verified context (read via od: 585..596)
    ctx = cosmic[585:597].hex()
    ok = check(cosmic[589] == 0x77 and ctx == "1718afc2775a8f48594aa9ff", "B3 0x77@589")
    fact("0x77", COSMIC, 589, ctx, "PRIMARY", ok)
    # B4 all 0x77 offsets in the payload
    off77 = find_offsets(cosmic, 0x77)
    ok = check(off77 == [589, 858, 1263], "B4 0x77 offsets")
    fact("0x77", COSMIC, off77, f"count={len(off77)} offsets={off77}", "PRIMARY", ok)
    # B5 all 0x2b ('+') byte offsets in the payload (chance-level bytes, not a header)
    off2b = find_offsets(cosmic, 0x2B)
    ok = check(off2b == [212, 292, 397, 930], "B5 0x2b offsets")
    fact("plus", COSMIC, off2b, f"count={len(off2b)} offsets={off2b}", "PRIMARY", ok)
    # B6 first 16 bytes
    ok = check(cosmic[:16].hex() == "44d19415009a2929a83b2f4e0da7b180", "B6 first16")
    fact("operand", COSMIC, 0, cosmic[:16].hex(), "PRIMARY", ok)
    # B7 boundary bytes
    ok = check(cosmic[0] == 0x44 and cosmic[1326] == 0x3A, "B7 boundary bytes")
    fact("operand", COSMIC, "0,1326", "byte0=44 byte1326=3a", "PRIMARY", ok)
    # B8 duplicate copy byte-identical
    ok = check(cosmic_dup == cosmic, "B8 duplicate identical")
    fact("operand", COSMIC_DUP, 0, f"size={len(cosmic_dup)} identical_to={COSMIC}", "PRIMARY", ok)
    # B9 half-split of the payload (operand material for D08 half-split probes)
    h1, h2 = cosmic[:663], cosmic[663:]
    ok = check(len(h1) == 663 and len(h2) == 664 and h1 + h2 == cosmic, "B9 half split")
    fact("half_better", COSMIC, "0:663,663:1327",
         f"first_half_len=663 second_half_len=664", "PRIMARY", ok)
    operands.append({"name": "cosmic_payload_full", "file": COSMIC, "offset": 0,
                     "length": len(cosmic), "sha256": sha256(cosmic), "provenance": "PRIMARY"})
    operands.append({"name": "cosmic_first_half", "file": COSMIC, "offset": 0,
                     "length": len(h1), "sha256": sha256(h1), "provenance": "PRIMARY"})
    operands.append({"name": "cosmic_second_half", "file": COSMIC, "offset": 663,
                     "length": len(h2), "sha256": sha256(h2), "provenance": "PRIMARY"})
    operands.append({"name": "cosmic_mystery_segment_1169_precursor", "file": COSMIC, "offset": 158,
                     "length": 1169, "sha256": sha256(cosmic[158:1327]), "provenance": "PRIMARY",
                     "note": "in-file segment per CHAIN4_TIMELINE parse 1327=158+1169; "
                             "NOT the excluded 1168-byte mystery blob"})

    # ---------- Text targets (verbatim substrings, line recorded) ----------
    text_targets = [
        # (id, topic, file, text, needle, provenance)
        ("X1", "plus", "FINAL_SOLUTION.md", final_txt,
         "(`+`, operand, `0x77` markers, half/better)", "SOLVER"),
        ("X2", "half_better", "FINAL_SOLUTION.md", final_txt,
         "- half `0423d911...`", "SOLVER"),
        ("X3", "operand", "FINAL_SOLUTION.md", final_txt,
         "XOR of seven SHA-256 digests -> 32-byte value `a795de11...`", "SOLVER"),
        ("X4", "plus", "evidence.md", evidence_txt,
         "marker `+-`, `31+35x32`", "DOCUMENTED-ONLY"),
        ("X5", "operand", "evidence.md", evidence_txt,
         "XOR `b657264f2f6e6921` -> `Salted__` salt `5bbd88ac32481bca`", "DOCUMENTED-ONLY"),
        ("X6", "0x77", "evidence.md", evidence_txt,
         "7 blocks with `0x77` at `[0,2,3,8,9,12,26]`", "DOCUMENTED-ONLY"),
        ("X7", "plus", "discoveries.md", discoveries_txt,
         "1151B = `+-` + 30B operand", "DOCUMENTED-ONLY"),
        ("X8", "0x77", "discoveries.md", discoveries_txt,
         "block0:{0,2}, block2:{13}, block3:{9,28}, block8:{4}, block9:{10,31}, "
         "block12:{14}, block26:{9}", "DOCUMENTED-ONLY"),
        ("X9", "0x77", "discoveries.md", discoveries_txt,
         "11 total in 1151B (header abs 6 + 10 body bytes in 7 blocks)", "DOCUMENTED-ONLY"),
        ("X10", "0x77", "dead_ends.md", deadends_txt,
         "0x77 at sub-offset 5 = global 6", "DOCUMENTED-ONLY"),
        ("X14", "operand", "experiments/post_history_recovery/CHAIN4_TIMELINE.md", timeline_txt,
         "1327 = 158 header + 1169 mystery", "DOCUMENTED-ONLY"),
        ("X15", "half_better", "discoveries.md", discoveries_txt,
         "OP_RETURN `GSMG.io neighbors, half and double`", "SOLVER"),
        ("X13", "half_better", "FULL_SUMMARY.md", fullsummary_txt,
         "PRIVATE KEYS BELONG TO HALF AND BETTER HALF", "SOLVER"),
    ]
    for tid, topic, rel, text, needle, prov in text_targets:
        ln = line_of(text, needle)
        ok = check(ln is not None, f"{tid} substring in {rel}")
        fact(topic, rel, ln, needle[:110], prov, ok)

    # X11 Chain-4 operand (30 B) — extracted from hex text in GreatReasearch.md,
    # never hardcoded here; validated structurally (len, first/last byte, 0x77@5).
    m = re.search(r"Bytes 1-30:\*\* 30-byte Operand \(`([0-9a-f]+)`\)", greatresearch_txt)
    if m:
        op_hex = m.group(1)
        op = bytes.fromhex(op_hex)
        ln = greatresearch_txt.count("\n", 0, m.start()) + 1
        char_off = m.start(1)
        ok = check(len(op) == 30 and op[0] == 0x2D and op[5] == 0x77 and op[-1] == 0x37,
                   "X11 operand structure")
        fact("operand", "GreatReasearch.md", ln,
             f"operand_30B char_offset={char_off} len=30 first=2d last=37 0x77_at_suboffset=5",
             "SOLVER", ok)
        operands.append({"name": "chain4_operand_30B", "file": "GreatReasearch.md",
                         "offset": char_off, "length": 30, "sha256": sha256(op),
                         "provenance": "SOLVER",
                         "note": "hex text of the Chain-4 plaintext operand; the 1151-byte "
                                 "plaintext itself has no file in-repo (DOCUMENTED-ONLY)"})
    else:
        check(False, "X11 operand extraction")

    # X12 Half / Better Half scalars (32 B each) — extracted from FULL_SUMMARY.md.
    mh = re.search(r"^Half:\s+([0-9a-f]{64})$", fullsummary_txt, re.M)
    mb = re.search(r"^Better Half:\s+([0-9a-f]{64})$", fullsummary_txt, re.M)
    if mh and mb:
        half_b = bytes.fromhex(mh.group(1))
        better_b = bytes.fromhex(mb.group(1))
        ok = check(len(half_b) == 32 and len(better_b) == 32 and half_b != better_b,
                   "X12 half/better extraction")
        fact("half_better", "FULL_SUMMARY.md",
             fullsummary_txt.count("\n", 0, mh.start()) + 1,
             "half_32B + better_half_32B hex text (matrix/base-38 SOLVER derivation, "
             "FALSIFIED as prize keys)", "SOLVER", ok)
        operands.append({"name": "half_scalar_32B", "file": "FULL_SUMMARY.md",
                         "offset": mh.start(1), "length": 32, "sha256": sha256(half_b),
                         "provenance": "SOLVER"})
        operands.append({"name": "better_half_scalar_32B", "file": "FULL_SUMMARY.md",
                         "offset": mb.start(1), "length": 32, "sha256": sha256(better_b),
                         "provenance": "SOLVER"})
    else:
        check(False, "X12 half/better extraction")

    # X16 Chain key halves E_C / E_S — extracted from evidence.md CLM-009.
    # Fix round (run 46281879181): the documented values are 30 hex chars
    # = 15 bytes each (truncated solver records), NOT the 32 hex chars /
    # 16 bytes the original extraction expected. Record them at their
    # documented length; do not present them as full 16-byte halves.
    mec = re.search(r"`E_C=([0-9a-f]+)`", evidence_txt)
    mes = re.search(r"`E_S=([0-9a-f]+)`", evidence_txt)
    if mec and mes:
        ec, es = bytes.fromhex(mec.group(1)), bytes.fromhex(mes.group(1))
        ok = check(len(ec) == 15 and len(es) == 15, "X16 E_C/E_S extraction")
        fact("operand", "evidence.md", evidence_txt.count("\n", 0, mec.start()) + 1,
             "E_C + E_S hex text as documented (30 hex chars = 15 B each, "
             "truncated; CHAIN 1/2 SOLVER derivations, CLM-009)",
             "SOLVER", ok)
        operands.append({"name": "chain_key_E_C_15B_truncated", "file": "evidence.md",
                         "offset": mec.start(1), "length": len(ec), "sha256": sha256(ec),
                         "provenance": "SOLVER"})
        operands.append({"name": "chain_key_E_S_15B_truncated", "file": "evidence.md",
                         "offset": mes.start(1), "length": len(es), "sha256": sha256(es),
                         "provenance": "SOLVER"})
    else:
        check(False, "X16 E_C/E_S extraction")

    # ---------- Scans (counts recorded; no pre-registered values except cosmic) ----------
    scan_counts = {}
    for rel in PRIMARY_SCAN_FILES:
        data = (ROOT / rel).read_bytes()
        c77, c2b = data.count(0x77), data.count(0x2B)
        scan_counts[rel] = {"size": len(data), "count_0x77": c77, "count_0x2b": c2b,
                            "offsets_0x77_first_20": find_offsets(data, 0x77)[:20]}
        fact("0x77", rel, "scan", f"size={len(data)} count_0x77={c77} count_0x2b={c2b}",
             "PRIMARY", True, kind="scan")
    executed += 1  # S1 primary scan executed
    doc_stmt_counts = {}
    for rel in DOC_SCAN_FILES:
        text = read_text(rel)
        n_plusminus = text.count("`+-`")
        n_77 = text.count("0x77")
        doc_stmt_counts[rel] = {"count_plusminus_statements": n_plusminus, "count_0x77_mentions": n_77}
        fact("plus", rel, "scan",
             f"count_+-_statements={n_plusminus} count_0x77_mentions={n_77}",
             "SOLVER", True, kind="scan")
    executed += 1  # S2 doc scan executed

    # ---------- Controls ----------
    with tempfile.TemporaryDirectory() as td:
        # Negative control: synthetic file with NO 0x77 byte must count zero.
        neg = Path(td) / "neg.bin"
        neg.write_bytes(bytes([0x00, 0x01, 0x02, 0x2B]) * 100)  # no 0x77 present
        neg_count = neg.read_bytes().count(0x77)
        # Planted positive control: 0x77 planted at offset 42 only.
        planted = bytearray(256)
        planted[42] = 0x77
        pos = Path(td) / "pos.bin"
        pos.write_bytes(bytes(planted))
        planted_offsets = find_offsets(pos.read_bytes(), 0x77)
    controls = {
        "positive_0x77_primary": {
            "target": f"{COSMIC} offset 589 == 0x77 (verified by reading: context "
                      "bytes 585..596 = 1718afc2775a8f48594aa9ff)",
            "observed_offsets": off77,
            "pass": cosmic[589] == 0x77 and off77 == [589, 858, 1263],
        },
        "negative_synthetic_no_0x77": {
            "target": "synthetic temp file (400 bytes, values 00/01/02/2b) contains no 0x77",
            "observed_count_0x77": neg_count,
            "pass": neg_count == 0,
        },
        "positive_synthetic_planted_0x77": {
            "target": "synthetic temp file with 0x77 planted at offset 42 only",
            "observed_offsets": planted_offsets,
            "pass": planted_offsets == [42],
        },
        "cosmic_size_sha256": {
            "target": "1327 bytes, sha256 4f7a1e4e...c081 (CLM-004 / C03)",
            "observed_size": len(cosmic), "observed_sha256": sha256(cosmic),
            "pass": len(cosmic) == 1327 and sha256(cosmic) == COSMIC_SHA256,
        },
    }
    controls["all_pass"] = all(c["pass"] for c in controls.values()) and not failures

    declared_targets = 27  # B1-B9 (9) + X1-X16 text/extraction (16) + scans S1,S2 (2)
    report = {
        "agent": "D07",
        "experiment": EXP,
        "script": f"experiments/{EXP}/scripts/d07_chain4_census.py",
        "summary": (
            f"Chain-4/Cosmic census: {executed}/{declared_targets} targets executed, "
            f"{len(facts)} facts, {len(operands)} primary-anchored operands, "
            f"failures={failures}; cosmic 0x77 offsets {off77} (count 3, PRIMARY bytes); "
            "all Chain-4 plaintext facts (marker +-, 30B operand parse, 7 marked blocks, "
            "11 total 0x77) are DOCUMENTED-ONLY/SOLVER text — the 1151B plaintext and the "
            "1168B mystery blob have no file in-repo and the mystery blob is EXCLUDED."
        ),
        "declared_counts": {"topics": 4, "targets": declared_targets},
        "executed_counts": {"topics": 4, "targets": executed},
        "controls": controls,
        "hits": [],
        "facts": facts,
        "operands_for_D08": operands,
        "scan_counts": scan_counts,
        "doc_statement_counts": doc_stmt_counts,
        "target_failures": failures,
        "excluded": [
            {"name": "chain4_mystery_blob_1168B",
             "reason": "DOCUMENTED-ONLY: 1168 B (16 + 1152 ct), salt attested in CLM-009 / "
                       "CHAIN4_TIMELINE only; derived via a secondary-only XOR mask; "
                       "NO bytes exist in-repo — excluded from census targets and operands"},
            {"name": "chain4_plaintext_1151B_file",
             "reason": "DOCUMENTED-ONLY: the 1151-byte Chain-4 plaintext lives only in "
                       "out-of-repo session files (/tmp/opencode/chain4_pt.bin per "
                       "discoveries.md); its facts are censused as DOCUMENTED-ONLY text "
                       "facts, never as primary bytes"},
            {"name": "cosmic_A.bin / K_I1 / row1-4",
             "reason": "secondary solver folklore (issues #87/#88/#92/#104); no author "
                       "source and no bytes anywhere in-repo (FINAL_SOLUTION.md, CLM-009)"},
            {"name": "xor7_value_a795de11_truncated",
             "reason": "only a 4-byte truncated prefix is recorded in repo text "
                       "(FINAL_SOLUTION.md); not a full 32-byte operand — fact only, "
                       "not primary-anchored for D08"},
        ],
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"D07 census: targets {executed}/{declared_targets} facts={len(facts)} "
          f"operands={len(operands)} controls_all_pass={controls['all_pass']} "
          f"failures={failures} hits=0")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as exc:  # exit 0 always; record the failure in the summary line
        print(f"D07 census: ERROR {type(exc).__name__}: {exc} hits=0")
        sys.exit(0)
