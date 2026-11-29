"""D10 oracle guard + explicit-expectation census for Batch 004 / Exp 076.

Direct successor to C10 (Experiment 075). Two independent jobs, both
CI-only (no local execution by design):

(1) ORACLE GUARD -- a LEXICAL scan of every probe script in this
    experiment's scripts/ folder. From Batch 003 onward the ONLY
    permitted address-derivation path is the verified oracle of
    Experiment 074:

        experiments/074-oracle-recheck-2026-11-29/scripts/oracle_verified.py

    whose public API (recognised legitimate call sites) is:

        pubkey_bytes, pubkey_x_hex, address_from_scalar,
        address_from_material, addresses_from_material,
        address_from_pubkey, key_bytes_to_address, privkey_to_address,
        scalar_from_material, is_valid_scalar, cross_check_scalar,
        assert_agreement, self_check, hash160, b58check

    A probe imports it by path (a sys.path entry pointing at the 074
    scripts folder, built from __file__, then ``import oracle_verified``).
    Any LOCAL elliptic-curve implementation in a 076 probe -- scalar
    multiplication, point add/double, secp256k1 domain constants or
    curve arithmetic, or a third-party EC/Base58 library used for
    derivation -- is a guard FAIL, named by file and line.

    This is a lexical (text-pattern) scan, in the A10/B10/C10 tradition:
    it can prove a pattern is present, it cannot prove derivation
    semantics. A clean scan means "no banned pattern was found", not
    "the file is mathematically incapable of deriving an address";
    borderline hits are recorded for coordinator review, not silently
    resolved. Legitimate non-EC cryptography is NOT a violation:
    hashlib / hmac, AES via ``cryptography`` (Cipher, algorithms.AES,
    modes.CBC/GCM, padding), and Base64 / binascii encoding helpers.

    Legitimate in 076, additionally to C10: imports of Experiment 072's
    statistic code,

        experiments/072-prime-bit-selector-2026-10-14/order_audit.py

    Statistics are not EC: reproducing / reusing the 072 conditional
    row statistic (D02/D03/D04's assignment) derives no address and is
    explicitly permitted. The scanner records per-file
    order_audit_import_detected for reviewer visibility and has no
    violation pattern for it.

    SELF-EXCLUSION: this script necessarily contains the banned-pattern
    strings themselves (as inert scanner data). It therefore excludes
    its own file (matched by resolved path) from the guard scan, as
    A10/C10 did for their own files, and records that exclusion in the
    report. The pattern strings below are data for matching only --
    nothing in this file performs EC arithmetic.

(2) COMPLETENESS CENSUS with EXPLICIT per-agent field expectations.

    Batch 003 lesson (075 REPORT.md section 5 / CI verdict, fix round 4):
    generic declared-vs-executed name matching was too brittle across
    independently written reports, and was replaced in C10 by EXPLICIT
    per-agent field expectations (EXPLICIT_CHECKS). D10 carries that
    fix forward as its PRIMARY census mechanism -- there is no generic
    name-matching fallback for the pinned agents.

    The D-agents were briefed to write reports at
    results/dNN_*_report.json with top-level declared_counts /
    executed_counts objects. The pinned expectations (see
    EXPLICIT_CHECKS below) cover D02, D03, D06 and D08; D08's counts
    are design-dependent, so its check is declared-vs-executed equality
    for every key in its own declared_counts plus presence of four
    named keys. For D01/D04/D05/D07/D09 (no pinned counts) the census
    records presence/readability of each report (discovered by glob)
    and, where both declared_counts and executed_counts exist in a
    report, whether they are equal.

    A missing report is recorded as MISSING and an unreadable one as
    UNREADABLE -- the census never crashes on their absence.

    ORDERING REQUIREMENT (same lesson as B10/C10): this script reads
    reports that D01-D09 write, so it MUST run in CI PHASE 2, in a
    later phase than all other 076 probes, in the same CI run. Run in
    parallel with them it will (correctly but uselessly) report them
    MISSING. See agents/D10.md for the exact ci.yml recommendation.

Verdict rule: census is COMPLETE only if all pinned checks matched AND
all 9 other reports (D01-D09) are present and readable. Overall D10
verdict additionally requires guard PASS and both in-script self-tests
passing.

Design checks are RECORDED, never asserted (A09/B10/C10 discipline):
the script writes results/d10_oracle_guard_census_report.json and
exits 0 even if a check fails, so CI surfaces failures as data.
Stdlib only. No network. Candidate/secret hygiene: scanned files are
reported as names, pattern ids, line numbers and hashes only -- no
file contents, no candidate material.
"""

from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
EXPERIMENT = HERE.parent
SCRIPTS_DIR = EXPERIMENT / "scripts"
RESULTS_DIR = EXPERIMENT / "results"
AGENTS_DIR = EXPERIMENT / "agents"
RESULTS_PATH = RESULTS_DIR / "d10_oracle_guard_census_report.json"
SELF_PATH = Path(__file__).resolve()

ORACLE_MODULE = "oracle_verified"
ORACLE_RELATIVE_PATH = (
    "experiments/074-oracle-recheck-2026-11-29/scripts/oracle_verified.py"
)
ORACLE_API = (
    "pubkey_bytes",
    "pubkey_x_hex",
    "address_from_scalar",
    "address_from_material",
    "addresses_from_material",
    "address_from_pubkey",
    "key_bytes_to_address",
    "privkey_to_address",
    "scalar_from_material",
    "is_valid_scalar",
    "cross_check_scalar",
    "assert_agreement",
    "self_check",
    "hash160",
    "b58check",
)

ORDER_AUDIT_MODULE = "order_audit"
ORDER_AUDIT_RELATIVE_PATH = (
    "experiments/072-prime-bit-selector-2026-10-14/order_audit.py"
)

# ---------------------------------------------------------------------------
# (1) Oracle guard -- pattern list (inert strings / regexes for matching).
# Copied verbatim from C10 (V1-V6); no pattern was added or removed.
#
# VIOLATION patterns: any hit in a scanned 076 probe = guard FAIL for
# that file. Categories:
#   V1 local EC function definitions (scalar mult / point add / double)
#   V2 secp256k1 domain-parameter constants (distinctive substrings of
#      the field prime, group order, and generator coordinates)
#   V3 third-party EC / Base58 derivation imports
#   V4 EC use of the `cryptography` library outside the oracle
#      (AES use of the same library is legitimate and is NOT matched:
#      only EC-specific names are listed)
#   V5 local derivation entry-point definitions (re-implementing the
#      oracle's job under its customary names)
#   V6 imports of known superseded local derivation code (073 stdlib
#      copies / repo derive_address module / oracle stdlib cross-check
#      helpers, which are cross-check-only inside oracle_verified)
# Limits: purely lexical. It does not evaluate code, follow imports
# beyond naming them, or detect EC math written with none of these
# names/constants (e.g. fully renamed arithmetic). Hits inside comments
# or string literals are still recorded (with line numbers) for human
# review rather than suppressed -- a false positive is visible, a
# suppressed true positive would not be.
# ---------------------------------------------------------------------------

VIOLATION_PATTERNS = [
    # V1 -- local EC function definitions
    ("V1_def_scalar_mult", r"\bdef\s+(scalar_mult|scalar_multiplication|ec_mult|ec_mul|point_mult|double_and_add)\b"),
    ("V1_def_point_add", r"\bdef\s+(pt_add|point_add|ec_add|point_double|pt_double|ec_double|double_point)\b"),
    ("V1_def_modinv", r"\bdef\s+(modinv|mod_inv|inv_mod|modular_inverse)\b"),
    # V2 -- secp256k1 domain constants (distinctive substrings, inert)
    ("V2_field_prime_tail", r"FFFFFC2F"),
    ("V2_group_order_mid", r"BAAEDCE6AF48A03B"),
    ("V2_group_order_tail", r"D0364141"),
    ("V2_generator_x_head", r"79BE667EF9DCBBAC"),
    ("V2_generator_x_tail", r"5B16F81798"),
    ("V2_generator_y_head", r"483ADA7726A3C465"),
    ("V2_generator_y_tail", r"08FFB10D4B8"),
    ("V2_curve_equation_const", r"\bSECP256K1\b\s*=\s*ec\.SECP256K1"),
    # V3 -- third-party EC / Base58 derivation imports
    ("V3_import_coincurve", r"\b(import\s+coincurve|from\s+coincurve\s+import)\b"),
    ("V3_import_secp256k1_lib", r"\b(import\s+secp256k1\b|from\s+secp256k1\s+import)\b"),
    ("V3_import_ecdsa", r"\b(import\s+ecdsa|from\s+ecdsa\s+import)\b"),
    ("V3_import_base58", r"\b(import\s+base58|from\s+base58\s+import)\b"),
    ("V3_import_bitcoin_lib", r"\b(import\s+bitcoin\b|from\s+bitcoin\s+import|import\s+bit\b|from\s+bit\s+import)\b"),
    # V4 -- EC use of `cryptography` outside the oracle (AES unaffected)
    ("V4_cryptography_secp256k1", r"\bec\.SECP256K1\s*\("),
    ("V4_cryptography_derive_private_key", r"\bec\.derive_private_key\s*\("),
    ("V4_cryptography_ec_import", r"from\s+cryptography\.hazmat\.primitives\.asymmetric\s+import\s+.*\bec\b"),
    # V5 -- local derivation entry points under the customary names
    ("V5_def_privkey_to_address", r"\bdef\s+privkey_to_address\b"),
    ("V5_def_key_bytes_to_address", r"\bdef\s+key_bytes_to_address\b"),
    ("V5_def_address_from", r"\bdef\s+(address_from_scalar|address_from_material|address_from_pubkey|addresses_from_material)\b"),
    ("V5_def_pubkey_bytes", r"\bdef\s+pubkey_bytes\b"),
    ("V5_def_derive_address", r"\bdef\s+(derive_address|derive_addresses)\b"),
    # V6 -- superseded local derivation code
    ("V6_import_derive_address_module", r"\b(import\s+derive_address\b|from\s+derive_address\s+import)\b"),
    ("V6_stdlib_oracle_helpers", r"\b(_stdlib_scalar_mult|_stdlib_pt_add|pubkey_bytes_stdlib|address_from_scalar_stdlib)\b"),
]

# Legitimate, explicitly NOT violations (documented for reviewers; the
# scanner simply has no pattern for them):
LEGITIMATE_NON_EC = [
    "hashlib / hmac (hashing, incl. sha256-based key forms)",
    "AES via cryptography: Cipher, algorithms.AES, modes.CBC/GCM, padding",
    "base64 / binascii encoding helpers",
    "json, re, pathlib, collections and other stdlib plumbing",
    "import of oracle_verified by path + oracle_verified.<API> call sites",
    "import of 072 order_audit statistic code by path (statistics are not EC)",
]

ORACLE_IMPORT_RE = re.compile(
    r"\b(import\s+oracle_verified\b|from\s+oracle_verified\s+import|"
    r"import_module\(\s*['\"]oracle_verified['\"]\s*\))"
)
ORACLE_CALL_RE = re.compile(
    r"\boracle_verified\.(" + "|".join(ORACLE_API) + r")\b"
)
ORDER_AUDIT_IMPORT_RE = re.compile(
    r"\b(import\s+order_audit\b|from\s+order_audit\s+import|"
    r"import_module\(\s*['\"]order_audit['\"]\s*\))"
)


def scan_text(text: str) -> dict:
    """Lexically scan one source text. Returns hits + oracle usage.

    Used identically for real probe files and for the synthetic
    self-test snippets, so the self-tests exercise the real scanner.
    """
    hits = []
    compiled = [(pid, re.compile(rx, re.IGNORECASE)) for pid, rx in VIOLATION_PATTERNS]
    for lineno, line in enumerate(text.splitlines(), start=1):
        for pid, rx in compiled:
            if rx.search(line):
                hits.append({"pattern": pid, "line": lineno})
    return {
        "violations": hits,
        "violation_count": len(hits),
        "oracle_import_detected": bool(ORACLE_IMPORT_RE.search(text)),
        "oracle_call_sites": sorted(set(ORACLE_CALL_RE.findall(text))),
        "order_audit_import_detected": bool(ORDER_AUDIT_IMPORT_RE.search(text)),
    }


def guard_section() -> dict:
    out: dict = {
        "oracle_module": ORACLE_MODULE,
        "oracle_path": ORACLE_RELATIVE_PATH,
        "oracle_api_recognised": list(ORACLE_API),
        "order_audit_module": ORDER_AUDIT_MODULE,
        "order_audit_path": ORDER_AUDIT_RELATIVE_PATH,
        "order_audit_note": (
            "Imports of 072's order_audit.py statistic code are "
            "legitimate in 076 (statistics are not EC) and are recorded "
            "per file as order_audit_import_detected, never as violations."
        ),
        "pattern_list": [
            {"pattern": pid, "regex": rx} for pid, rx in VIOLATION_PATTERNS
        ],
        "legitimate_non_ec_not_flagged": LEGITIMATE_NON_EC,
        "limits": (
            "Lexical scan only (A10/B10/C10 tradition): proves pattern "
            "presence, not derivation semantics. EC math avoiding every "
            "listed name/constant would not be caught; hits in comments "
            "or literals are recorded, not suppressed, for coordinator "
            "review. Files that derive without importing the oracle but "
            "also without any listed pattern are surfaced via the "
            "per-file oracle_import_detected / oracle_call_sites fields."
        ),
        "self_exclusion": (
            "This script (d10_oracle_guard_census.py, matched by "
            "resolved path) is excluded from the scan because it "
            "contains the banned-pattern strings as inert scanner data."
        ),
        "files": {},
    }
    all_clean = True
    scanned = 0
    for path in sorted(SCRIPTS_DIR.glob("*.py")):
        if path.resolve() == SELF_PATH:
            out["files"][path.name] = {"status": "EXCLUDED_SELF"}
            continue
        scanned += 1
        try:
            text = path.read_text(errors="replace")
        except Exception as exc:  # recorded, not raised
            out["files"][path.name] = {"status": "UNREADABLE", "error": repr(exc)}
            all_clean = False
            continue
        res = scan_text(text)
        entry = {
            "status": "FAIL" if res["violations"] else "CLEAN",
            "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
            "oracle_import_detected": res["oracle_import_detected"],
            "oracle_call_sites": res["oracle_call_sites"],
            "order_audit_import_detected": res["order_audit_import_detected"],
            "violations": res["violations"],
        }
        out["files"][path.name] = entry
        all_clean = all_clean and not res["violations"]
    out["files_scanned"] = scanned
    out["files_failed"] = sorted(
        name for name, e in out["files"].items() if e.get("status") == "FAIL"
    )
    out["verdict"] = "PASS" if (all_clean and scanned > 0) else (
        "FAIL" if not all_clean else "NO_FILES_SCANNED"
    )
    return out


# ---------------------------------------------------------------------------
# Guard self-tests (positive controls) -- the same two as C10. Both
# snippets are inert strings; neither is executed as code. They are fed
# through the SAME scan_text used for real files.
#   (a) a snippet defining a local scalar multiplication MUST be flagged;
#   (b) a snippet importing oracle_verified by path and calling its API
#       MUST pass (no violations, oracle import detected).
# ---------------------------------------------------------------------------

SNIPPET_LOCAL_EC = (
    "def scalar_mult(k, point):\n"
    "    result = None\n"
    "    addend = point\n"
    "    while k:\n"
    "        if k & 1:\n"
    "            result = pt_add(result, addend)\n"
    "        addend = pt_add(addend, addend)\n"
    "        k >>= 1\n"
    "    return result\n"
)

SNIPPET_ORACLE = (
    "import sys\n"
    "from pathlib import Path\n"
    "sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "
    "'074-oracle-recheck-2026-11-29' / 'scripts'))\n"
    "import oracle_verified\n"
    "addr = oracle_verified.address_from_material(material)\n"
    "both = oracle_verified.addresses_from_material(material)\n"
)


def self_tests_section() -> dict:
    a = scan_text(SNIPPET_LOCAL_EC)
    b = scan_text(SNIPPET_ORACLE)
    tests = {
        "a_local_scalar_mult_flagged": {
            "expected": "at least one violation",
            "violations_found": a["violations"],
            "pass": a["violation_count"] >= 1,
        },
        "b_oracle_import_passes": {
            "expected": "zero violations and oracle import detected",
            "violations_found": b["violations"],
            "oracle_import_detected": b["oracle_import_detected"],
            "oracle_call_sites": b["oracle_call_sites"],
            "pass": b["violation_count"] == 0 and b["oracle_import_detected"],
        },
    }
    tests["pass"] = all(t["pass"] for t in tests.values())
    return tests



# ---------------------------------------------------------------------------
# (2) Completeness census with EXPLICIT per-agent expectations.
#
# Pinned agents (D02/D03/D06): exact report file name + exact dotted
# paths with exact expected values, plus controls.all_pass == True.
# D08: exact report file name + dynamic declared-vs-executed equality
# over every key of its own declared_counts + presence of four named
# declared keys, plus controls.all_pass == True.
# Unpinned agents (D01/D04/D05/D07/D09): report discovered by glob
# results/dNN*.json (excluding D10's own report); present + readable
# required; where both declared_counts and executed_counts exist (as
# objects), they must be equal.
# ---------------------------------------------------------------------------

# Exact pinned report file names, per the prescribed 076 report contract.
PINNED_REPORT_FILES = {
    "D02": "d02_order_statistics_report.json",
    "D03": "d03_span_localisation_report.json",
    "D06": "d06_stream_relations_report.json",
    "D08": "d08_cosmic_combinations_report.json",
}

UNPINNED_AGENTS = ("D01", "D04", "D05", "D07", "D09")

# Explicit per-agent expectations (the C10 fix-round-4 pattern, carried
# forward as the primary mechanism). Each entry is (dotted_path,
# expected_value) resolved inside that agent's report JSON. A trailing
# [len] in a path would yield a list length (helper kept from C10);
# no 076 check currently uses it.
EXPLICIT_CHECKS = {
    "D02": [
        ("declared_counts.objects", 3),
        ("declared_counts.permutations_per_null", 10000),
        ("executed_counts.objects", 3),
        ("executed_counts.permutations_per_null", 10000),
        ("executed_counts.statistics_reproduced_exact", 3),
        ("controls.all_pass", True),
    ],
    "D03": [
        ("declared_counts.spans", 8),
        ("declared_counts.permutations_per_span", 10000),
        ("executed_counts.spans", 8),
        ("executed_counts.permutations_per_span", 10000),
        ("controls.all_pass", True),
    ],
    "D06": [
        ("declared_counts.relations", 8),
        ("declared_counts.digests", 7),
        ("declared_counts.address_checks", 28),
        ("executed_counts.relations", 8),
        ("executed_counts.digests", 7),
        ("executed_counts.address_checks", 28),
        ("executed_counts.stream_lead_length", 91),
        ("executed_counts.stream_tail_length", 570),
        ("controls.all_pass", True),
    ],
    # D08 is design-dependent: no fixed numeric values are pinned. Its
    # checks are generated at runtime (see _d08_metrics): for every key
    # k in its declared_counts, executed_counts[k] must equal
    # declared_counts[k]; and the keys operands_declared,
    # combinations_tested, outputs_scored, address_checks must all
    # exist in declared_counts. Plus:
    "D08": [
        ("controls.all_pass", True),
    ],
}

# Keys that must exist in D08's declared_counts (presence also implies
# the declared-vs-executed equality check runs for each of them).
D08_REQUIRED_DECLARED_KEYS = (
    "operands_declared",
    "combinations_tested",
    "outputs_scored",
    "address_checks",
)


def _dig(data, dotted):
    """Resolve a dotted path; a trailing [len] yields the list length."""
    want_len = dotted.endswith("[len]")
    if want_len:
        dotted = dotted[: -len("[len]")]
    obj = data
    for part in dotted.split("."):
        if not isinstance(obj, dict) or part not in obj:
            return None
        obj = obj[part]
    return len(obj) if want_len else obj


def _explicit_metrics(agent, data):
    """Run EXPLICIT_CHECKS[agent] against one parsed report."""
    metrics = {}
    ok_all = True
    for path, expected in EXPLICIT_CHECKS[agent]:
        actual = _dig(data, path)
        # bool is a subclass of int: require exact type match when the
        # expectation is a bool (controls.all_pass), so 1 does not pass
        # for True and True does not pass for 1.
        if isinstance(expected, bool):
            ok = isinstance(actual, bool) and actual == expected
        else:
            ok = actual == expected and not isinstance(actual, bool)
        metrics[path] = {"expected": expected, "actual": actual, "matched": ok}
        ok_all = ok_all and ok
    return metrics, ok_all


def _d08_metrics(data):
    """D08 dynamic checks: declared-vs-executed equality per key."""
    metrics, ok_all = _explicit_metrics("D08", data)
    declared = _dig(data, "declared_counts")
    executed = _dig(data, "executed_counts")
    if not isinstance(declared, dict):
        metrics["declared_counts"] = {
            "expected": "object with keys "
            + ", ".join(D08_REQUIRED_DECLARED_KEYS),
            "actual": declared,
            "matched": False,
        }
        return metrics, False
    if not isinstance(executed, dict):
        metrics["executed_counts"] = {
            "expected": "object mirroring declared_counts",
            "actual": executed,
            "matched": False,
        }
        ok_all = False
    for key in D08_REQUIRED_DECLARED_KEYS:
        present = key in declared
        metrics[f"declared_counts.{key}[exists]"] = {
            "expected": True,
            "actual": present,
            "matched": present,
        }
        ok_all = ok_all and present
    for key in sorted(declared):
        dval = declared[key]
        eval_ = executed.get(key) if isinstance(executed, dict) else None
        ok = isinstance(executed, dict) and key in executed and eval_ == dval
        metrics[f"declared_vs_executed.{key}"] = {
            "expected": dval,
            "actual": eval_,
            "matched": ok,
        }
        ok_all = ok_all and ok
    return metrics, ok_all


def _read_report(path):
    """Return (data, None) or (None, error_repr). Never raises."""
    try:
        return json.loads(path.read_text()), None
    except Exception as exc:  # recorded, not raised
        return None, repr(exc)


def _pinned_agent_census(agent: str) -> dict:
    entry: dict = {
        "report_file_expected": PINNED_REPORT_FILES[agent],
        "census_basis": "explicit per-agent field expectations (C10 fix round 4 pattern)",
    }
    md_path = AGENTS_DIR / f"{agent}.md"
    entry["agent_md_present"] = md_path.exists()
    if md_path.exists():
        entry["agent_md_sha256"] = hashlib.sha256(md_path.read_bytes()).hexdigest()
    path = RESULTS_DIR / PINNED_REPORT_FILES[agent]
    if not path.exists():
        entry["status"] = "MISSING"
        entry["reports"] = []
        entry["matched"] = False
        return entry
    entry["status"] = "PRESENT"
    rep: dict = {"file": path.name}
    data, err = _read_report(path)
    if data is None:
        rep["status"] = "UNREADABLE"
        rep["error"] = err
        entry["reports"] = [rep]
        entry["matched"] = False
        return entry
    rep["status"] = "READ"
    rep["sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
    if agent == "D08":
        metrics, rep_ok = _d08_metrics(data)
    else:
        metrics, rep_ok = _explicit_metrics(agent, data)
    rep["metrics"] = metrics
    rep["declared_fields_found"] = len(metrics)
    rep["matched"] = rep_ok
    entry["reports"] = [rep]
    entry["matched"] = rep_ok
    return entry


def _unpinned_agent_census(agent: str) -> dict:
    entry: dict = {
        "census_basis": (
            "presence/readability only (no pinned counts); "
            "declared_counts == executed_counts checked where both exist"
        ),
    }
    md_path = AGENTS_DIR / f"{agent}.md"
    entry["agent_md_present"] = md_path.exists()
    if md_path.exists():
        entry["agent_md_sha256"] = hashlib.sha256(md_path.read_bytes()).hexdigest()
    candidates = sorted(
        p
        for p in RESULTS_DIR.glob(f"{agent.lower()}*.json")
        if p.resolve() != RESULTS_PATH
    )
    if not candidates:
        entry["status"] = "MISSING"
        entry["reports"] = []
        entry["matched"] = False
        return entry
    entry["status"] = "PRESENT"
    reports = []
    agent_ok = True
    for path in candidates:
        rep: dict = {"file": path.name}
        data, err = _read_report(path)
        if data is None:
            rep["status"] = "UNREADABLE"
            rep["error"] = err
            agent_ok = False
            reports.append(rep)
            continue
        rep["status"] = "READ"
        rep["sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
        declared = data.get("declared_counts") if isinstance(data, dict) else None
        executed = data.get("executed_counts") if isinstance(data, dict) else None
        if isinstance(declared, dict) and isinstance(executed, dict):
            equal = declared == executed
            rep["declared_counts"] = declared
            rep["executed_counts"] = executed
            rep["declared_equals_executed"] = equal
            rep["matched"] = equal
            agent_ok = agent_ok and equal
        else:
            rep["declared_equals_executed"] = None
            rep["declared_equals_executed_note"] = (
                "declared_counts and/or executed_counts absent or not "
                "objects; equality check not applicable"
            )
            rep["matched"] = True
        reports.append(rep)
    entry["reports"] = reports
    entry["matched"] = agent_ok
    return entry


def census_section() -> dict:
    out: dict = {
        "ordering_requirement": (
            "This census reads the D01-D09 reports, so this script MUST "
            "run in CI Phase 2, AFTER all other 076 probes in the same "
            "run (and after the 074 B10 and 075 C10 censuses; see "
            "agents/D10.md). Run earlier or in parallel, present "
            "reports are indistinguishable from absent ones and are "
            "recorded MISSING."
        ),
        "explicit_checks": {
            agent: [
                {"path": path, "expected": expected}
                for path, expected in checks
            ]
            for agent, checks in EXPLICIT_CHECKS.items()
        },
        "d08_dynamic_checks": (
            "For every key k in D08's declared_counts: "
            "executed_counts[k] == declared_counts[k]; plus presence "
            "of declared keys: " + ", ".join(D08_REQUIRED_DECLARED_KEYS)
        ),
        "agents": {},
    }
    all_ok = True
    for agent in ("D01", "D02", "D03", "D04", "D05", "D06", "D07", "D08", "D09"):
        try:
            if agent in PINNED_REPORT_FILES:
                entry = _pinned_agent_census(agent)
            else:
                entry = _unpinned_agent_census(agent)
        except Exception as exc:  # recorded, not raised
            entry = {"status": "ERROR", "error": repr(exc), "matched": False}
        out["agents"][agent] = entry
        all_ok = (
            all_ok
            and entry.get("status") == "PRESENT"
            and bool(entry.get("matched"))
        )
    out["reports_present"] = sum(
        1 for e in out["agents"].values() if e.get("status") == "PRESENT"
    )
    out["reports_expected"] = 9
    out["verdict"] = "COMPLETE" if all_ok else "INCOMPLETE"
    out["verdict_rule"] = (
        "COMPLETE only if all 9 reports D01-D09 are present and "
        "readable, every pinned explicit check (D02/D03/D06 exact "
        "values, D08 declared-vs-executed equality + required keys, "
        "controls.all_pass true for D02/D03/D06/D08) matched, and every "
        "unpinned report's declared_counts == executed_counts where "
        "both exist."
    )
    return out


# ---------------------------------------------------------------------------
# Main: record everything, never crash CI.
# ---------------------------------------------------------------------------

def main() -> int:
    report: dict = {
        "agent": "D10",
        "experiment": "076-order-signal-2026-11-29",
        "task": "oracle guard (all 076 probes) + explicit-expectation census (D01-D09)",
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "errors": [],
    }
    for name, fn in (
        ("guard_self_tests", self_tests_section),
        ("oracle_guard", guard_section),
        ("census", census_section),
    ):
        try:
            report[name] = fn()
        except Exception as exc:  # recorded, not raised
            report[name] = {"pass": False, "verdict": "ERROR", "error": repr(exc)}
            report["errors"].append(f"{name} failed: {exc!r}")
    guard = report.get("oracle_guard", {})
    census = report.get("census", {})
    self_tests = report.get("guard_self_tests", {})
    overall_complete = (
        guard.get("verdict") == "PASS"
        and census.get("verdict") == "COMPLETE"
        and bool(self_tests.get("pass"))
    )
    report["overall"] = {
        "guard_verdict": guard.get("verdict"),
        "guard_files_failed": guard.get("files_failed"),
        "self_tests_pass": bool(self_tests.get("pass")),
        "census_verdict": census.get("verdict"),
        "verdict": "COMPLETE" if overall_complete else "INCOMPLETE",
        "verdict_rule": (
            "COMPLETE only if the guard passes, both self-tests pass, "
            "and the census is COMPLETE."
        ),
    }
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    RESULTS_PATH.write_text(json.dumps(report, indent=2) + "\n")
    print(
        "D10 oracle guard + census: guard={guard} census={census} "
        "reports_present={present}/9 self_tests_pass={st} "
        "verdict={verdict} -> {path}".format(
            guard=guard.get("verdict"),
            census=census.get("verdict"),
            present=census.get("reports_present"),
            st=bool(self_tests.get("pass")),
            verdict=report["overall"]["verdict"],
            path=RESULTS_PATH,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
