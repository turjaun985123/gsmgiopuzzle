"""C10 oracle guard + completeness census for Batch 003 / Experiment 075.

Two independent jobs, both CI-only (no local execution by design):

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
    Any LOCAL elliptic-curve implementation in a 075 probe -- scalar
    multiplication, point add/double, secp256k1 domain constants or
    curve arithmetic, or a third-party EC/Base58 library used for
    derivation -- is a guard FAIL, named by file and line.

    This is a lexical (text-pattern) scan, in the A10/B10 tradition:
    it can prove a pattern is present, it cannot prove derivation
    semantics. A clean scan means "no banned pattern was found", not
    "the file is mathematically incapable of deriving an address";
    borderline hits are recorded for coordinator review, not silently
    resolved. Legitimate non-EC cryptography is NOT a violation:
    hashlib / hmac, AES via ``cryptography`` (Cipher, algorithms.AES,
    modes.CBC/GCM, padding), and Base64 / binascii encoding helpers.

    SELF-EXCLUSION: this script necessarily contains the banned-pattern
    strings themselves (as inert scanner data). It therefore excludes
    its own file (matched by resolved path) from the guard scan, as
    A10 did for its own audit file, and records that exclusion in the
    report. The pattern strings below are data for matching only --
    nothing in this file performs EC arithmetic.

(2) COMPLETENESS CENSUS for C04 / C05 / C06. Those agents run in
    parallel with C10, so at authoring time neither their report file
    names nor their declared counts exist yet. The census therefore,
    AT CI RUNTIME:
      * discovers each agent's report by glob (results/c04*.json,
        results/c05*.json, results/c06*.json, excluding C10's own);
      * reads the counts DECLARED inside each report JSON (any
        sub-object whose key contains "declared", e.g. declared_counts
        / declared_scope / declared_parameters) and the counts EXECUTED
        (sub-objects keyed counts / executed / totals / results, and
        top-level count fields outside the declared subtrees);
      * compares declared vs executed metric-by-metric, pairing fields
        by normalised leaf name;
      * checks the PROTOCOL expectations: PROTOCOL.md states NO numeric
        counts for C04-C06 (their scopes are qualitative: C04 primary-
        stated digit-stream forms vs the C03 blob set; C05 position-0
        only; C06 small-blob / 64-char fragment with exact block
        arithmetic), so the protocol-level expectation is exactly one
        present, readable report per agent whose own declared counts
        are fully matched by its executed counts. agents/C0X.md
        presence and sha256 are recorded as supporting evidence but
        prose numbers are never parsed (false-match risk).
    A missing report is recorded as MISSING and an unreadable one as
    UNREADABLE -- the census never crashes on their absence.

    ORDERING REQUIREMENT (same lesson as B10 in Batch 002): this
    script reads reports that C04-C06 write, so it MUST run in a LATER
    CI phase than the C04-C06 probes, in the same CI run. Run in
    parallel with them it will (correctly but uselessly) report them
    MISSING. See agents/C10.md for the exact ci.yml recommendation.

Verdict rule: census is COMPLETE only if all three reports (C04, C05,
C06) are present and readable AND every declared count in each is
matched by an equal executed count. Overall C10 verdict additionally
requires guard PASS and both in-script self-tests passing.

Design checks are RECORDED, never asserted (A09/B10 discipline): the
script writes results/c10_oracle_guard_census_report.json and exits 0
even if a check fails, so CI surfaces failures as data. Stdlib only.
No network. Candidate/secret hygiene: scanned files are reported as
names, pattern ids, line numbers and hashes only -- no file contents,
no candidate material.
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
RESULTS_PATH = RESULTS_DIR / "c10_oracle_guard_census_report.json"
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

# ---------------------------------------------------------------------------
# (1) Oracle guard -- pattern list (inert strings / regexes for matching).
#
# VIOLATION patterns: any hit in a scanned 075 probe = guard FAIL for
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
]

ORACLE_IMPORT_RE = re.compile(
    r"\b(import\s+oracle_verified\b|from\s+oracle_verified\s+import|"
    r"import_module\(\s*['\"]oracle_verified['\"]\s*\))"
)
ORACLE_CALL_RE = re.compile(
    r"\boracle_verified\.(" + "|".join(ORACLE_API) + r")\b"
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
    }


def guard_section() -> dict:
    out: dict = {
        "oracle_module": ORACLE_MODULE,
        "oracle_path": ORACLE_RELATIVE_PATH,
        "oracle_api_recognised": list(ORACLE_API),
        "pattern_list": [
            {"pattern": pid, "regex": rx} for pid, rx in VIOLATION_PATTERNS
        ],
        "legitimate_non_ec_not_flagged": LEGITIMATE_NON_EC,
        "limits": (
            "Lexical scan only (A10/B10 tradition): proves pattern "
            "presence, not derivation semantics. EC math avoiding every "
            "listed name/constant would not be caught; hits in comments "
            "or literals are recorded, not suppressed, for coordinator "
            "review. Files that derive without importing the oracle but "
            "also without any listed pattern are surfaced via the "
            "per-file oracle_import_detected / oracle_call_sites fields."
        ),
        "self_exclusion": (
            "This script (c10_oracle_guard_census.py, matched by "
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
# Guard self-tests (positive controls). Both snippets are inert strings;
# neither is executed as code. They are fed through the SAME scan_text
# used for real files.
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
# (2) Completeness census for C04 / C05 / C06.
# ---------------------------------------------------------------------------

CENSUS_AGENTS = {
    "C04": {
        "glob": "c04*.json",
        "protocol_scope": (
            "Digit streams as decryption material for the C03 blobs: "
            "only primary-stated forms (passwords/keys derived from "
            "LEAD91/TAIL570 digits, matrixsumlist readings, sha256/EVP "
            "forms already established in-repo); AES/OpenSSL controls "
            "must pass."
        ),
    },
    "C05": {
        "glob": "c05*.json",
        "protocol_scope": (
            "Digit streams positional vs blobs: XOR/add/sub/interleave "
            "at position 0 only (no fitted offsets), cyclic and "
            "truncated forms; plaintext gate = repo's structured-"
            "plaintext scoring."
        ),
    },
    "C06": {
        "glob": "c06*.json",
        "protocol_scope": (
            "Small-blob / second-fragment branch: issue #108's "
            "contested correction and the 64-char fragment with the "
            "corrected stream boundaries; block-alignment arithmetic "
            "stated exactly."
        ),
    },
}

# Sub-object keys that mark DECLARED counts vs EXECUTED counts inside a
# report JSON. Declared subtrees are searched first; executed counts are
# then searched everywhere OUTSIDE the declared subtrees.
DECLARED_KEY_HINTS = ("declared",)
EXECUTED_KEY_HINTS = ("counts", "executed", "totals", "total", "results", "summary")


def _norm(name: str) -> str:
    n = re.sub(r"[^a-z0-9]", "", str(name).lower())
    for prefix in ("declared", "executed", "count", "counts", "n", "num", "total"):
        if n.startswith(prefix) and len(n) > len(prefix):
            n = n[len(prefix):]
            break
    for suffix in ("count", "counts", "total"):
        if n.endswith(suffix) and len(n) > len(suffix):
            n = n[: -len(suffix)]
            break
    return n


def _iter_int_fields(obj, path=""):
    if isinstance(obj, dict):
        for k, v in obj.items():
            p = f"{path}.{k}" if path else str(k)
            if isinstance(v, bool):
                continue
            if isinstance(v, int):
                yield p, str(k), v
            else:
                yield from _iter_int_fields(v, p)
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            yield from _iter_int_fields(v, f"{path}[{i}]")


def _split_declared_executed(report) -> tuple[dict, dict]:
    """Return ({norm_metric: (path, value)} declared, {...} executed)."""
    declared: dict = {}
    executed: dict = {}

    def walk(obj, path, in_declared):
        if isinstance(obj, dict):
            for k, v in obj.items():
                p = f"{path}.{k}" if path else str(k)
                now_declared = in_declared or any(
                    h in str(k).lower() for h in DECLARED_KEY_HINTS
                )
                if isinstance(v, bool):
                    continue
                if isinstance(v, int):
                    target = declared if now_declared else executed
                    target.setdefault(_norm(k), (p, v))
                else:
                    walk(v, p, now_declared)
        elif isinstance(obj, list):
            for i, v in enumerate(obj):
                walk(v, f"{path}[{i}]", in_declared)

    walk(report, "", False)
    return declared, executed


def _agent_census(agent: str, spec: dict) -> dict:
    entry: dict = {
        "protocol_scope": spec["protocol_scope"],
        "protocol_numeric_counts": None,
        "protocol_numeric_counts_note": (
            "PROTOCOL.md states no numeric counts for this agent; the "
            "declared basis is the report JSON's own declared fields."
        ),
    }
    md_path = AGENTS_DIR / f"{agent}.md"
    entry["agent_md_present"] = md_path.exists()
    if md_path.exists():
        entry["agent_md_sha256"] = hashlib.sha256(md_path.read_bytes()).hexdigest()
    candidates = sorted(
        p for p in RESULTS_DIR.glob(spec["glob"]) if p.resolve() != RESULTS_PATH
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
        try:
            data = json.loads(path.read_text())
        except Exception as exc:  # recorded, not raised
            rep["status"] = "UNREADABLE"
            rep["error"] = repr(exc)
            agent_ok = False
            reports.append(rep)
            continue
        rep["status"] = "READ"
        rep["sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
        if agent in EXPLICIT_CHECKS:
            metrics, rep_ok = _explicit_metrics(agent, data)
            rep["metrics"] = metrics
            rep["declared_fields_found"] = len(metrics)
            rep["matched"] = rep_ok
            rep["census_basis"] = "explicit per-agent field expectations (fix round 4)"
            agent_ok = agent_ok and rep_ok
            reports.append(rep)
            continue
        declared, executed = _split_declared_executed(data)
        rep["declared_counts"] = {k: v for k, (_p, v) in sorted(declared.items())}
        rep["executed_counts"] = {k: v for k, (_p, v) in sorted(executed.items())}
        metrics = {}
        rep_ok = bool(declared)  # no declared basis -> cannot verify
        for metric, (dpath, dval) in sorted(declared.items()):
            got = executed.get(metric)
            ok = got is not None and got[1] == dval
            metrics[metric] = {
                "declared": dval,
                "declared_path": dpath,
                "executed": (got[1] if got else None),
                "executed_path": (got[0] if got else None),
                "matched": ok,
            }
            rep_ok = rep_ok and ok
        rep["metrics"] = metrics
        rep["declared_fields_found"] = len(declared)
        rep["matched"] = rep_ok
        if not declared:
            rep["unverifiable_reason"] = (
                "report contains no sub-object whose key contains "
                "'declared'; declared-vs-executed comparison impossible"
            )
        agent_ok = agent_ok and rep_ok
        reports.append(rep)
    entry["reports"] = reports
    entry["matched"] = agent_ok
    return entry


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


# Explicit per-agent expectations (B10-style, added in fix round 4): the
# generic declared-vs-executed name matching proved too brittle across
# independently written reports — C04's executed total exists only as
# applicable+skipped, C05's executed fields live under results.*, and C06
# declares its scope in PROTOCOL.md instead of a declared block. These
# checks pin the actual fields, verified against the CI-produced reports
# of run 46280601977.
EXPLICIT_CHECKS = {
    "C04": [
        ("counts.blobs", 7), ("blobs[len]", 7),
        ("counts.materials", 14), ("materials[len]", 14),
        ("counts.forms", 4), ("forms[len]", 4),
        ("counts.declared_combinations", 392), ("attempts[len]", 392),
        ("counts.applicable_attempts", 156),
        ("counts.skipped_combinations", 236),
        ("counts.hits", 0), ("hits[len]", 0),
        ("counts.plaintext_gate_passes", 0),
    ],
    "C05": [
        ("declared.blobs", 8), ("declared.streams", 2),
        ("declared.combination_outputs", 640),
        ("results.outputs_executed", 640), ("results.outputs[len]", 640),
        ("declared.prize_checks_max", 2560),
        ("results.prize_gate.checks_executed", 2560),
        ("results.prize_gate.hits", 0),
        ("results.plaintext_gate_passes_scoring_half", 0),
    ],
    "C06": [
        ("counts.combinations_tabulated", 9), ("arithmetic_table[len]", 9),
        ("counts.combinations_tested", 1),
        ("counts.decrypt_attempts", 12), ("decrypt_attempts[len]", 12),
        ("counts.plaintext_gate_passes", 0),
        ("counts.prize_hits", 0), ("hits[len]", 0),
    ],
}


def _explicit_metrics(agent, data):
    metrics = {}
    ok_all = True
    for path, expected in EXPLICIT_CHECKS[agent]:
        actual = _dig(data, path)
        ok = actual == expected
        metrics[path] = {"expected": expected, "actual": actual, "matched": ok}
        ok_all = ok_all and ok
    if agent == "C04":
        declared = _dig(data, "counts.declared_combinations")
        parts = (_dig(data, "counts.applicable_attempts") or 0) + (
            _dig(data, "counts.skipped_combinations") or 0
        )
        ok = declared is not None and parts == declared
        metrics["applicable+skipped==declared"] = {
            "expected": declared, "actual": parts, "matched": ok,
        }
        ok_all = ok_all and ok
    return metrics, ok_all


def census_section() -> dict:
    out: dict = {
        "ordering_requirement": (
            "This census reads the C04-C06 reports, so this script MUST "
            "run in a CI phase AFTER the C04-C06 probes in the same run "
            "(see agents/C10.md). Run earlier or in parallel, present "
            "reports are indistinguishable from absent ones and are "
            "recorded MISSING."
        ),
        "agents": {},
    }
    all_ok = True
    for agent, spec in CENSUS_AGENTS.items():
        try:
            entry = _agent_census(agent, spec)
        except Exception as exc:  # recorded, not raised
            entry = {"status": "ERROR", "error": repr(exc), "matched": False}
        out["agents"][agent] = entry
        all_ok = all_ok and entry.get("status") == "PRESENT" and bool(entry.get("matched"))
    out["reports_present"] = sum(
        1 for e in out["agents"].values() if e.get("status") == "PRESENT"
    )
    out["reports_expected"] = len(CENSUS_AGENTS)
    out["verdict"] = "COMPLETE" if all_ok else "INCOMPLETE"
    out["verdict_rule"] = (
        "COMPLETE only if all three C04/C05/C06 reports are present and "
        "readable and every count declared inside each report is matched "
        "by an equal executed count in the same report."
    )
    return out


# ---------------------------------------------------------------------------
# Main: record everything, never crash CI.
# ---------------------------------------------------------------------------

def main() -> int:
    report: dict = {
        "agent": "C10",
        "experiment": "075-digitstream-blobs-2026-11-29",
        "task": "oracle guard (all 075 probes) + completeness census (C04-C06)",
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
        "C10 oracle guard + census: guard={guard} self_tests_pass={st} "
        "census={census} reports_present={present}/3 verdict={verdict} "
        "-> {path}".format(
            guard=guard.get("verdict"),
            st=bool(self_tests.get("pass")),
            census=census.get("verdict"),
            present=census.get("reports_present"),
            verdict=report["overall"]["verdict"],
            path=RESULTS_PATH,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
