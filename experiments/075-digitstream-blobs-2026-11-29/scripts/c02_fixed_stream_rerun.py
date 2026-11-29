"""C02 (Batch 003 / Experiment 075): rerun the analyses that consumed the
WRONG SalPhaseIon digit stream ``compact[194:764]``, now with the fixed
registry stream ``compact[195:765]`` -- CI only, deterministic.

Independent census (by reading the repo, not C01's output)
----------------------------------------------------------
``grep`` over ``scripts/``, ``experiments/`` and ``derived/`` for
``194:764`` / ``[194`` / ``analyze_salphaseion`` / ``digit_stream`` /
``region_analysis`` / ``a1zhex`` / the old sample prefix ``afaedg`` finds
exactly ONE producer of the wrong stream and ONE derived artifact:

* Producer: ``scripts/analyze_salphaseion.py`` (pre-B09-fix literal
  ``digit_stream = full[194:764]``; B09 already corrected the source to
  ``[195:765]`` -- this probe does not rely on that literal, it applies
  both slices itself).
* Derived artifact: ``derived/transcriptions/salphaseion/region_analysis.json``
  (sha256 ``178b60fe722499ca705ea6242d09b60871da7bf972da5d564a5a091820981c20``
  at census time), whose ONLY slice-dependent fields are
  ``digit_stream_sample`` (= stream[:60]) and ``digit_stream_a1zhex``
  (= ``decode_a1z26_hex(stream)``). Every other field of that file
  (``compact_length``, ``first91_abba``, ``next103_abba``, ``abba_spans``,
  ``digit_spans``, ``region3_head``) is computed from the full compact
  stream or from other slices and cannot depend on the digit slice.

No other script, experiment or derived file reads ``region_analysis.json``,
``digit_stream_a1zhex`` or the old stream (census-negative). Analyses that
use TAIL570 from the registry directly (experiments 069/070/071,
``experiments/sal_final_search/*``, 073 A07, 074 B06) used ``[195:765]``
all along and are NOT affected -- they are not rerun here.

What this probe regenerates (per stream version, old and fixed)
----------------------------------------------------------------
A1 ``digit_stream_sample``            stream[:60]
A2 ``digit_stream_a1zhex``            decode_a1z26_hex(stream), replicated
                                      byte-for-byte from
                                      ``scripts/analyze_salphaseion.py``
                                      (plus the pre-decode byte value, so
                                      the diff is on bytes, not on a
                                      lossy utf-8/replace string)
A3 structural fields of region_analysis.json (stream-independent set
   above), regenerated once from the primary capture and compared
   against the committed file.

Fidelity control: the OLD-stream regeneration of A1/A2/A3 must reproduce
the committed ``region_analysis.json`` values exactly (the committed file
is the pre-fix artifact). If it does not, this probe's replication is
wrong and the run FAILS -- no conclusion is drawn from a bad replica.

Determinism note: ``analyze_salphaseion.py`` also stamps
``acquired_at_utc`` (wall clock). That field is therefore excluded from
every hash/diff here and recorded as the reason the full-file regeneration
is not byte-comparable; all compared fields are pure functions of the
primary capture.

Candidate gate (supplementary, NOT an earlier analysis): for each stream
version, materials ``sha256(stream_ascii)`` and ``sha256(a1zhex_bytes)``
are checked ONLY via the 074 verified oracle imported by path
(``address_from_material``, both serializations, both prize targets).
4 materials x 2 serializations x 2 targets = 16 comparisons. Hit records
carry form + address + serialization only; everything else is
hashes/counts only.

Positive controls (asserted before any conclusion):
* LEAD91  = compact[0:91]    sha256 == CI-confirmed
  ``71fe46259e270c113529dfaded4b59c59a9dffd826a7202ab07fc498b6a2c5ca``
* TAIL570 = compact[195:765] sha256 == CI-confirmed
  ``066191b4aafc114fbca7f0d168382f40129c4ff18490375b689741081d5ef3c2``
* old stream compact[194:764] sha256 == B09 CI value
  ``b1a6cd2090df56f94fcc0a82789647ee3418d740f9e0b409906b1a41313c64b5``
  and != fixed hash; old[1:] == fixed[:-1] (shift identity);
  oracle self-check ``all_pass``.

Writes ``experiments/075-digitstream-blobs-2026-11-29/results/
c02_fixed_stream_rerun_report.json``, prints a one-line summary, exits
non-zero on any control/fidelity failure. No network. Run only in CI.
"""

from __future__ import annotations

import hashlib
import importlib.util
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
PRIMARY = ROOT / "raw/web/live/salphaseion/response.bin"
COMMITTED = ROOT / "derived/transcriptions/salphaseion/region_analysis.json"
ORACLE_PATH = (
    ROOT
    / "experiments/074-oracle-recheck-2026-11-29/scripts/oracle_verified.py"
)
OUT = (
    ROOT
    / "experiments/075-digitstream-blobs-2026-11-29/results"
    / "c02_fixed_stream_rerun_report.json"
)

OLD_SLICE = (194, 764)
FIXED_SLICE = (195, 765)
LEAD_SLICE = (0, 91)
LEAD91_SHA256 = "71fe46259e270c113529dfaded4b59c59a9dffd826a7202ab07fc498b6a2c5ca"
TAIL570_SHA256 = "066191b4aafc114fbca7f0d168382f40129c4ff18490375b689741081d5ef3c2"
OLD_STREAM_SHA256 = "b1a6cd2090df56f94fcc0a82789647ee3418d740f9e0b409906b1a41313c64b5"
TARGETS = ("1GSMG1JC9wtdSwfwApgj2xcmJPAwx7prBe", "17ucy1K9ZUAaoY6JVtM932W9jUp5LXfyHa")
STRUCTURAL_FIELDS = (
    "compact_length",
    "first91_abba",
    "next103_abba",
    "abba_spans",
    "digit_spans",
    "region3_head",
)


def fail(message: str) -> None:
    raise SystemExit(f"C02 FATAL: {message}")


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def canonical_hash(value) -> str:
    return sha256_hex(
        json.dumps(value, sort_keys=True, ensure_ascii=True).encode("utf-8")
    )


def diff_summary(old: bytes, new: bytes) -> dict:
    differing = sum(1 for a, b in zip(old, new) if a != b)
    first = next((i for i, (a, b) in enumerate(zip(old, new)) if a != b), None)
    return {
        "old_length": len(old),
        "new_length": len(new),
        "byte_identical": old == new,
        "differing_positions_over_overlap": differing,
        "length_delta": len(new) - len(old),
        "total_differing_positions_incl_length": differing + abs(len(new) - len(old)),
        "first_differing_position": first,
    }


# --- analyze_salphaseion.py functions, replicated verbatim (hashing /
# decoding only; no EC math anywhere in this probe) ---


def compact(text: str) -> str:
    return "".join(ch for ch in text if not ch.isspace())


def split_regions(text: str) -> list[str]:
    return [compact(chunk) for chunk in text.split("z")]


def abba_to_ascii(stream: str) -> str | None:
    if not re.fullmatch(r"[ab]+", stream):
        return None
    if len(stream) % 8 != 0:
        return None
    bits = stream.replace("a", "0").replace("b", "1")
    chars = [chr(int(bits[i:i + 8], 2)) for i in range(0, len(bits), 8)]
    return "".join(chars)


def a1z26_hex_bytes(stream: str) -> bytes | None:
    """Byte value inside analyze_salphaseion.decode_a1z26_hex, before its
    utf-8/replace decode to str."""
    mapping = {ch: str(i + 1) for i, ch in enumerate("abcdefghi")}
    mapping["o"] = "0"
    if not re.fullmatch(r"[abcdefghio]+", stream):
        return None
    digits = "".join(mapping[ch] for ch in stream)
    out = bytearray()
    i = 0
    while i < len(digits):
        if i + 2 > len(digits):
            break
        value = int(digits[i:i + 2])
        if value > 255:
            return None
        out.append(value)
        i += 2
    return bytes(out)


def decode_a1z26_hex(stream: str) -> str | None:
    raw = a1z26_hex_bytes(stream)
    if raw is None:
        return None
    return raw.decode("utf-8", "replace")


# --- loading ---


def load_primary() -> tuple[str, str]:
    if not PRIMARY.is_file():
        fail(f"missing primary capture: {PRIMARY}")
    text = PRIMARY.read_bytes().decode("utf-8", "replace")
    match = re.search(r"<textarea[^>]*>(.*?)</textarea>", text, re.S)
    if not match:
        fail("no <textarea> found in primary SalPhaseIon capture")
    body = match.group(1)
    return body, compact(body)


def load_oracle():
    if not ORACLE_PATH.is_file():
        fail(f"missing verified oracle: {ORACLE_PATH}")
    spec = importlib.util.spec_from_file_location("oracle_verified", ORACLE_PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def regenerate(body: str, full: str, stream: str) -> dict:
    return {
        "compact_length": len(full),
        "first91_abba": (
            abba_to_ascii(full[:91]) if re.fullmatch(r"[ab]+", full[:91]) else None
        ),
        "next103_abba": (
            abba_to_ascii(full[91:194])
            if re.fullmatch(r"[ab]+", full[91:194])
            else None
        ),
        "digit_stream_sample": stream[:60],
        "digit_stream_a1zhex": decode_a1z26_hex(stream),
        "abba_spans": [[m.start(), m.end()] for m in re.finditer(r"[ab]{8,}", full)],
        "digit_spans": [
            [m.start(), m.end()] for m in re.finditer(r"[abcdefghio]{4,}", full)
        ],
        "region3_head": (
            split_regions(body)[3][:80] if len(split_regions(body)) >= 4 else None
        ),
    }


def main() -> int:
    body, full = load_primary()
    lead = full[LEAD_SLICE[0]:LEAD_SLICE[1]]
    old_stream = full[OLD_SLICE[0]:OLD_SLICE[1]]
    fixed_stream = full[FIXED_SLICE[0]:FIXED_SLICE[1]]

    oracle = load_oracle()
    oracle_check = oracle.self_check()

    controls = {
        "compact_length_is_1075": len(full) == 1075,
        "lead91_sha256_matches_ci_confirmed": (
            sha256_hex(lead.encode("ascii")) == LEAD91_SHA256
        ),
        "fixed_tail570_sha256_matches_ci_confirmed": (
            sha256_hex(fixed_stream.encode("ascii")) == TAIL570_SHA256
        ),
        "old_stream_sha256_matches_b09_ci_value": (
            sha256_hex(old_stream.encode("ascii")) == OLD_STREAM_SHA256
        ),
        "old_stream_hash_differs_from_fixed": (
            sha256_hex(old_stream.encode("ascii")) != TAIL570_SHA256
        ),
        "old_stream_is_fixed_shifted_by_one": old_stream[1:] == fixed_stream[:-1],
        "oracle_self_check_all_pass": bool(oracle_check.get("all_pass")),
    }

    old_regen = regenerate(body, full, old_stream)
    fixed_regen = regenerate(body, full, fixed_stream)

    committed = None
    if COMMITTED.is_file():
        committed = json.loads(COMMITTED.read_text(encoding="utf-8"))
    fidelity = {
        "committed_region_analysis_present": committed is not None,
        "old_regen_reproduces_committed_digit_stream_sample": bool(
            committed and old_regen["digit_stream_sample"] == committed.get("digit_stream_sample")
        ),
        "old_regen_reproduces_committed_digit_stream_a1zhex": bool(
            committed and old_regen["digit_stream_a1zhex"] == committed.get("digit_stream_a1zhex")
        ),
        "old_regen_reproduces_committed_structural_fields": bool(
            committed
            and all(old_regen[f] == committed.get(f) for f in STRUCTURAL_FIELDS)
        ),
    }

    old_a1z_bytes = a1z26_hex_bytes(old_stream) or b""
    fixed_a1z_bytes = a1z26_hex_bytes(fixed_stream) or b""

    analyses = [
        {
            "id": "A1",
            "analysis": "region_analysis.json: digit_stream_sample (analyze_salphaseion.py)",
            "rerun": True,
            "old_output_sha256": sha256_hex(old_regen["digit_stream_sample"].encode("utf-8")),
            "fixed_output_sha256": sha256_hex(fixed_regen["digit_stream_sample"].encode("utf-8")),
            "byte_diff": diff_summary(
                old_regen["digit_stream_sample"].encode("utf-8"),
                fixed_regen["digit_stream_sample"].encode("utf-8"),
            ),
            "conclusion_changed": old_regen["digit_stream_sample"] != fixed_regen["digit_stream_sample"],
            "conclusion_note": (
                "The committed sample is the shifted stream's first 60 chars "
                "(prepended MID104-final 'a'); the fixed sample is TAIL570's "
                "first 60 chars. Value-level correction only."
            ),
        },
        {
            "id": "A2",
            "analysis": "region_analysis.json: digit_stream_a1zhex = decode_a1z26_hex(stream)",
            "rerun": True,
            "old_output_sha256_bytes": sha256_hex(old_a1z_bytes),
            "fixed_output_sha256_bytes": sha256_hex(fixed_a1z_bytes),
            "old_output_sha256_str_utf8": sha256_hex(old_regen["digit_stream_a1zhex"].encode("utf-8")),
            "fixed_output_sha256_str_utf8": sha256_hex(fixed_regen["digit_stream_a1zhex"].encode("utf-8")),
            "byte_diff_on_predecode_bytes": diff_summary(old_a1z_bytes, fixed_a1z_bytes),
            "conclusion_changed": old_a1z_bytes != fixed_a1z_bytes,
            "conclusion_note": (
                "The committed a1zhex string is a decode of the shifted "
                "stream, not of TAIL570: the prepended digit shifts every "
                "two-digit pairing. It was never TAIL570's decode; no "
                "downstream repo conclusion consumed this string (census)."
            ),
        },
        {
            "id": "A3",
            "analysis": "region_analysis.json: structural fields (compact_length, first91_abba, next103_abba, abba_spans, digit_spans, region3_head)",
            "rerun": True,
            "old_output_sha256": canonical_hash({f: old_regen[f] for f in STRUCTURAL_FIELDS}),
            "fixed_output_sha256": canonical_hash({f: fixed_regen[f] for f in STRUCTURAL_FIELDS}),
            "byte_diff": diff_summary(
                json.dumps({f: old_regen[f] for f in STRUCTURAL_FIELDS}, sort_keys=True).encode("utf-8"),
                json.dumps({f: fixed_regen[f] for f in STRUCTURAL_FIELDS}, sort_keys=True).encode("utf-8"),
            ),
            "conclusion_changed": any(old_regen[f] != fixed_regen[f] for f in STRUCTURAL_FIELDS),
            "conclusion_note": (
                "Stream-independent by construction; regenerated values are "
                "identical for both streams and match the committed file, so "
                "every conclusion resting on them (incl. discoveries.md #2 "
                "span/divergence claims) STANDS."
            ),
        },
        {
            "id": "A4",
            "analysis": "discoveries.md Discovery #2 prose (spans/divergence; reproducible script analyze_salphaseion.py)",
            "rerun": False,
            "not_rerun_reason": (
                "Prose conclusion with no deterministic output artifact of "
                "its own; its underlying numeric claims are exactly A3's "
                "structural fields, rerun in A3 and unchanged, so the "
                "conclusion is assessed as STANDS via A3 rather than rerun."
            ),
            "conclusion_changed": False,
        },
        {
            "id": "A5",
            "analysis": "FINAL_SOLUTION.md / FULL_SUMMARY.md reproduction-procedure listings of analyze_salphaseion.py",
            "rerun": False,
            "not_rerun_reason": (
                "The listings invoke the script but quote no digit-stream-"
                "derived value; there is no output to regenerate or diff. "
                "The procedure itself is unchanged (script already fixed "
                "by B09)."
            ),
            "conclusion_changed": False,
        },
    ]

    # Supplementary candidate gate via the verified oracle only.
    materials = []
    hits = []
    for label, stream, a1z_bytes in (
        ("old_stream_sha256", old_stream, old_a1z_bytes),
        ("fixed_stream_sha256", fixed_stream, fixed_a1z_bytes),
    ):
        for form, material in (
            (f"{label}:sha256(stream_ascii)", hashlib.sha256(stream.encode("ascii")).digest()),
            (f"{label}:sha256(a1zhex_bytes)", hashlib.sha256(a1z_bytes).digest()),
        ):
            materials.append(
                {"form": form, "material_sha256": sha256_hex(material), "length": len(material)}
            )
            for serialization, compressed in (("compressed", True), ("uncompressed", False)):
                address = oracle.address_from_material(material, compressed=compressed)
                if address in TARGETS:
                    hits.append(
                        {"form": form, "address": address, "serialization": serialization}
                    )
    gate = {
        "scope": "supplementary only -- not an earlier analysis",
        "materials": materials,
        "comparisons": len(materials) * 2 * len(TARGETS),
        "hits": hits,
        "hit_count": len(hits),
    }

    failures = [name for name, ok in controls.items() if not ok]
    failures += [name for name, ok in fidelity.items() if not ok]

    changed = [a["id"] for a in analyses if a.get("conclusion_changed")]
    report = {
        "experiment": "075-digitstream-blobs-2026-11-29",
        "agent": "C02",
        "assignment": "Rerun analyses that consumed the wrong [194:764] stream with the fixed [195:765] stream; byte-level diff; changed vs standing conclusions",
        "sources": {
            "primary_capture": "raw/web/live/salphaseion/response.bin",
            "producer_script": "scripts/analyze_salphaseion.py",
            "committed_artifact": "derived/transcriptions/salphaseion/region_analysis.json",
            "oracle": "experiments/074-oracle-recheck-2026-11-29/scripts/oracle_verified.py (imported by path; only derivation path used)",
        },
        "slices": {"old": list(OLD_SLICE), "fixed": list(FIXED_SLICE), "lead91": list(LEAD_SLICE)},
        "streams": {
            "LEAD91": {"length": len(lead), "sha256": sha256_hex(lead.encode("ascii"))},
            "old_194_764": {"length": len(old_stream), "sha256": sha256_hex(old_stream.encode("ascii"))},
            "fixed_195_765_TAIL570": {"length": len(fixed_stream), "sha256": sha256_hex(fixed_stream.encode("ascii"))},
            "stream_byte_diff": diff_summary(old_stream.encode("ascii"), fixed_stream.encode("ascii")),
        },
        "controls": controls,
        "fidelity_vs_committed_region_analysis": fidelity,
        "analyses_identified": len(analyses),
        "analyses_rerun": sum(1 for a in analyses if a["rerun"]),
        "analyses_not_rerun": sum(1 for a in analyses if not a["rerun"]),
        "analyses": analyses,
        "candidate_gate_supplementary": gate,
        "changed_conclusions": [
            "A1 digit_stream_sample value changes (committed sample was the shifted stream, not TAIL570).",
            "A2 digit_stream_a1zhex value changes (committed decode was of the shifted stream, not TAIL570; every two-digit pairing shifts).",
        ] if changed == ["A1", "A2"] else [f"changed analysis ids: {changed}"],
        "standing_conclusions": [
            "A3 structural fields identical -- discoveries.md #2 span/divergence conclusions stand.",
            "No downstream analysis consumed region_analysis.json / digit_stream_a1zhex (census-negative), so no puzzle decoding conclusion changes.",
            "Registry-based TAIL570 analyses (069/070/071, sal_final_search, 073 A07, 074 B06) used [195:765] all along -- unaffected, not rerun.",
        ],
        "changed_conclusion_opens_new_testable_decoding_step": False,
        "failures": failures,
        "status": "PASS" if not failures else "FAIL",
    }

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(
        f"C02 fixed-stream rerun: identified {report['analyses_identified']}, "
        f"rerun {report['analyses_rerun']}, not rerun {report['analyses_not_rerun']}, "
        f"conclusions changed {len(changed)} (A1/A2 values only, no new decoding step), "
        f"supplementary gate hits {gate['hit_count']}/{gate['comparisons']}, "
        f"status {report['status']}; report -> {OUT.relative_to(ROOT)}"
    )
    return 0 if not failures else 1


if __name__ == "__main__":
    sys.exit(main())
