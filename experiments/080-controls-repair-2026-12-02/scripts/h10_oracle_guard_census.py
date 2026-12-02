"""H10 oracle guard + explicit-expectation census for Batch 008 / Exp 080.

MUST run in CI Phase 2, after all other 080 probes in the same run
(the parent has wired ci.yml so Phase 1 skips this script and Phase 2
runs it last, after all other 080 probes H01-H09).

Direct successor to G10 (Experiment 079), whose file this adapts:
guard patterns V1-V7, self-exclusion with self-tests,
recorded-never-asserted style, and explicit-expectation census design
are carried over unchanged in substance. Two G10/F10 fixes are
load-bearing and are preserved verbatim in behaviour:

  (1) V7 oracle-alias handling (_oracle_aliases): calls through a
      module alias such as ORACLE.addresses_from_material(...) ARE
      routed through the oracle, not bare; the SNIPPET_ORACLE_ALIAS
      must-pass self-test is included.
  (2) The D10-discipline census in _check_one_report:
      declared-vs-executed equality applies ONLY to keys carried by
      BOTH objects; design constants and descriptive declared values
      are recorded as design_only/descriptive, never failed.

The scipy ban in VIOLATION_PATTERNS (V3_import_scipy) also stays.

Two independent jobs, both CI-only (no local execution by design):

(1) ORACLE GUARD -- a LEXICAL scan of every probe script in this
    experiment's scripts/ folder EXCEPT this script itself. From
    Batch 003 onward the ONLY permitted address-derivation path is
    the verified oracle of Experiment 074:

        experiments/074-oracle-recheck-2026-11-29/scripts/oracle_verified.py

    whose public API (recognised legitimate call sites) is:

        pubkey_bytes, pubkey_x_hex, address_from_scalar,
        address_from_material, addresses_from_material,
        address_from_pubkey, key_bytes_to_address, privkey_to_address,
        scalar_from_material, is_valid_scalar, cross_check_scalar,
        assert_agreement, self_check, hash160, b58check

    A probe imports it by file path (a sys.path entry pointing at the
    074 scripts folder, built from __file__, then
    ``import oracle_verified``; an importlib file-path load of
    oracle_verified.py is recognised the same way) and calls its
    functions. That legitimate pattern is recognised and PASSED.

    Any LOCAL elliptic-curve implementation in a 080 probe -- secp256k1
    point arithmetic (scalar multiplication, point add/double, domain
    constants), private-key -> address derivation code, imports of
    base58 / coincurve / scipy (scipy is banned as an import in probe
    scripts, carried over from 078), or address derivation not routed
    through oracle_verified -- is a guard FAIL, named by file and line.

    This is a lexical (text-pattern) scan, in the A10/B10/C10/D10/E10
    tradition: it can prove a pattern is present, it cannot prove
    derivation semantics. A clean scan means "no banned pattern was
    found", not "the file is mathematically incapable of deriving an
    address"; borderline hits are recorded for coordinator review, not
    silently resolved. Legitimate non-EC cryptography is NOT a
    violation: hashlib / hmac, AES via ``cryptography`` (Cipher,
    algorithms.AES, modes.CBC/GCM, padding), and Base64 / binascii
    encoding helpers. This script implements NO EC math itself: the
    guard is purely lexical.

    SELF-EXCLUSION: this script necessarily contains the banned-pattern
    strings themselves (as inert scanner data). It therefore excludes
    its own file (matched by resolved path) from the guard scan, as
    A10/C10/D10/E10 did for their own files, and records that exclusion
    in the report.

    SELF-TESTS: synthetic strings that MUST trip each guard pattern
    (one per pattern id, fed through the same scan_text used for real
    files) and synthetic strings that MUST pass (oracle import by file
    path + API calls; a from-oracle import with bare call sites;
    oracle calls through a bound module alias; legitimate non-EC
    crypto / statistics plumbing). The effective guard verdict is PASS
    only if the scan is clean AND every self-test passes -- a scanner
    whose positive controls fail cannot be trusted to pass real files.

(2) COMPLETENESS CENSUS with EXPLICIT expectations only.

    Batch 003/004 lesson: generic declared-vs-executed NAME MATCHING
    across independently written reports was too brittle and is
    FORBIDDEN here. The census uses only the explicit rules below,
    applied per agent to that agent's own report(s):

      a. Presence + readability: for each of H01-H09, at least one
         report file results/hNN*.json (excluding H10's own report)
         must exist and parse as JSON.
      b. Declared-vs-executed equality (within one report only, and
         ONLY for keys carried by BOTH objects -- the D10 discipline
         carried over from E10): where a report carries BOTH
         declared_counts and executed_counts objects, every key of
         declared_counts that is also present in executed_counts must
         have an equal value there; a declared key absent from
         executed_counts is a design constant, and a non-numeric
         declared value is descriptive -- both are recorded, never
         failed.
      c. Controls: where a report carries a controls object with an
         all_pass field, all_pass must be exactly True.
      d. Pinned expectations from the 080 PROTOCOL / Batch 008
         assignment, each applied ONLY against the field the producing
         agent declared for it:
           - H01 claims_checked == 6   (candidate field names
                                        `claims_checked`, `claims`,
                                        `n_claims`); H01 must also
                                        carry a verdict field (see
                                        the verdict-presence check in
                                        _agent_census)
           - H02 planted_rows   == 2   (field name `planted_rows`)
           - H03 census_cells   == 64  (candidate field names
                                        `census_cells`, `cells`,
                                        `n_cells`)
           - H07 attempts       == 144 (candidate field names
                                        `attempts`, `attempt_count`,
                                        `attempts_tested`,
                                        `attempts_made`,
                                        `key_material_attempts`)
         A pinned check searches only that agent's report, only in
         declared_counts / executed_counts / counts / top-level fields
         whose key is one of the pinned agent's declared candidate
         field names (see PINNED_EXPECTATIONS). Every found instance
         must equal the pinned value. If NO candidate field is found,
         the pinned field is recorded ABSENT and the census is
         INCOMPLETE with that reason named (D10/E10 recorded style) --
         an absent pinned field is never silently passed and never
         guessed from another agent's report or from a differently
         named field.

    Census verdict is COMPLETE only if: all 9 reports H01-H09 are
    present and readable, every declared==executed check matches,
    every present controls.all_pass is True, every pinned field is
    found and matched, H01 carries a verdict field, AND the guard
    passes.

    ORDERING REQUIREMENT (same lesson as B10/C10/D10/E10/G10): this
    script reads reports that H01-H09 write, so it MUST run in CI
    PHASE 2, in a later phase than all other 080 probes, in the same
    CI run. Run in parallel with them it will (correctly but
    uselessly) report them MISSING. See agents/H10.md.

Design checks are RECORDED, never asserted (A09/B10/C10/D10/E10/G10
discipline): the script writes
results/h10_oracle_guard_census_report.json and exits 0 even if a
check fails, so CI surfaces failures as data. The one-line summary
nevertheless records guard=PASS/FAIL and the census verdict
prominently. Stdlib only. No network. Deterministic: sorted file
iteration, sorted keys in every recorded mapping, no wall-clock
timestamp in the report. Candidate/secret hygiene: scanned files are
reported as names, pattern ids, line numbers and hashes only -- no
file contents, no candidate material.
"""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
EXPERIMENT = HERE.parent
SCRIPTS_DIR = EXPERIMENT / "scripts"
RESULTS_DIR = EXPERIMENT / "results"
AGENTS_DIR = EXPERIMENT / "agents"
RESULTS_PATH = RESULTS_DIR / "h10_oracle_guard_census_report.json"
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

# Derivation entry points for the V7 bare-call check: calling one of
# these WITHOUT the oracle_verified. prefix (and without having
# from-imported that exact name from oracle_verified) means the
# derivation is not routed through the oracle.
DERIVATION_CALL_NAMES = (
    "privkey_to_address",
    "key_bytes_to_address",
    "address_from_scalar",
    "address_from_material",
    "addresses_from_material",
    "address_from_pubkey",
    "pubkey_bytes",
    "derive_address",
    "derive_addresses",
)

# ---------------------------------------------------------------------------
# (1) Oracle guard -- pattern list (inert strings / regexes for matching).
# V1-V6 copied verbatim from D10/C10 via E10/G10. Carried over for 080:
#   V3_import_scipy  -- scipy imports are forbidden in probe scripts.
#   V7_bare_derivation_call -- a derivation entry point called without
#       the oracle_verified. prefix and without a from-oracle import of
#       that name (custom check in scan_text, not a plain regex).
#
# VIOLATION patterns: any hit in a scanned 080 probe = guard FAIL for
# that file. Categories:
#   V1 local EC function definitions (scalar mult / point add / double)
#   V2 secp256k1 domain-parameter constants (distinctive substrings of
#      the field prime, group order, and generator coordinates)
#   V3 third-party EC / Base58 / scipy imports
#   V4 EC use of the `cryptography` library outside the oracle
#      (AES use of the same library is legitimate and is NOT matched:
#      only EC-specific names are listed)
#   V5 local derivation entry-point definitions (re-implementing the
#      oracle's job under its customary names)
#   V6 imports of known superseded local derivation code (073 stdlib
#      copies / repo derive_address module / oracle stdlib cross-check
#      helpers, which are cross-check-only inside oracle_verified)
#   V7 address derivation not routed through oracle_verified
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
    # V3 -- third-party EC / Base58 / scipy imports
    ("V3_import_coincurve", r"\b(import\s+coincurve|from\s+coincurve\s+import)\b"),
    ("V3_import_secp256k1_lib", r"\b(import\s+secp256k1\b|from\s+secp256k1\s+import)\b"),
    ("V3_import_ecdsa", r"\b(import\s+ecdsa|from\s+ecdsa\s+import)\b"),
    ("V3_import_base58", r"\b(import\s+base58|from\s+base58\s+import)\b"),
    ("V3_import_scipy", r"\b(import\s+scipy\b|from\s+scipy\s+import|from\s+scipy\.[\w.]+\s+import)\b"),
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

# V7 is a custom (non-regex) check; listed here so the report's pattern
# list and the self-test table cover every guard pattern id.
CUSTOM_PATTERN_IDS = ("V7_bare_derivation_call",)

# Legitimate, explicitly NOT violations (documented for reviewers; the
# scanner simply has no pattern for them):
LEGITIMATE_NON_EC = [
    "hashlib / hmac (hashing, incl. sha256-based key forms)",
    "AES via cryptography: Cipher, algorithms.AES, modes.CBC/GCM, padding",
    "base64 / binascii encoding helpers",
    "json, re, pathlib, collections and other stdlib plumbing",
    "import of oracle_verified by file path + oracle_verified.<API> call sites",
    "from oracle_verified import <API name> + bare calls of that imported name",
]

ORACLE_IMPORT_RE = re.compile(
    r"\b(import\s+oracle_verified\b|from\s+oracle_verified\s+import|"
    r"import_module\(\s*['\"]oracle_verified['\"]\s*\)|"
    r"spec_from_file_location\(\s*['\"]oracle_verified['\"])"
)
ORACLE_CALL_RE = re.compile(
    r"\boracle_verified\.(" + "|".join(ORACLE_API) + r")\b"
)
ORACLE_FROM_IMPORT_RE = re.compile(
    r"from\s+oracle_verified\s+import\s+([^\n#]+)"
)


def _oracle_from_imported_names(text: str) -> set:
    """Names a file from-imports directly from oracle_verified."""
    names = set()
    for match in ORACLE_FROM_IMPORT_RE.finditer(text):
        chunk = match.group(1).strip().strip("()")
        for part in chunk.split(","):
            name = part.strip().split(" as ")[-1].strip()
            if name:
                names.add(name)
    return names


def _oracle_aliases(text: str) -> set:
    """Names bound to the oracle module in this file.

    The batch probes load the oracle by file path and bind it to a
    module alias (conventionally ``ORACLE``); calls through that alias
    (``ORACLE.addresses_from_material(...)``) ARE routed through the
    oracle. The first CI run of this guard flagged exactly those calls
    because V7 recognised only the literal ``oracle_verified.`` prefix
    -- a false positive, fixed here: any identifier assigned from an
    oracle load, or imported as an alias of oracle_verified, counts as
    a routed prefix.
    """
    aliases = {"oracle_verified"}
    for line in text.splitlines():
        # Covers ORACLE = load_oracle(), X = <oracle load expression>,
        # and any assignment whose RHS names the oracle.
        m = re.match(r"\s*([A-Za-z_]\w*)\s*=.*oracle", line, re.IGNORECASE)
        if m:
            aliases.add(m.group(1))
        m = re.search(r"\bimport\s+oracle_verified\s+as\s+([A-Za-z_]\w*)", line)
        if m:
            aliases.add(m.group(1))
        m = re.search(r"\bimport\s+oracle_verified\b(?!\s+as)", line)
        if m:
            aliases.add("oracle_verified")
    return aliases


def scan_text(text: str) -> dict:
    """Lexically scan one source text. Returns hits + oracle usage.

    Used identically for real probe files and for the synthetic
    self-test snippets, so the self-tests exercise the real scanner.
    """
    hits = []
    compiled = [(pid, re.compile(rx, re.IGNORECASE)) for pid, rx in VIOLATION_PATTERNS]
    from_imported = _oracle_from_imported_names(text)
    aliases = _oracle_aliases(text)
    routed_prefixes = tuple(a + "." for a in aliases)
    bare_call_res = {
        name: re.compile(r"\b" + name + r"\s*\(") for name in DERIVATION_CALL_NAMES
    }
    for lineno, line in enumerate(text.splitlines(), start=1):
        for pid, rx in compiled:
            if rx.search(line):
                hits.append({"pattern": pid, "line": lineno})
        # V7 -- bare derivation call: a derivation entry point invoked
        # without an oracle-module prefix (oracle_verified. or a bound
        # alias such as ORACLE.), on a line that is not its definition
        # (definitions are V5), for a name the file did not from-import
        # from oracle_verified.
        if not line.lstrip().startswith("def "):
            for name, rx in bare_call_res.items():
                if name in from_imported:
                    continue
                for match in rx.finditer(line):
                    prefix = line[: match.start()]
                    if prefix.endswith(routed_prefixes):
                        continue
                    hits.append({"pattern": "V7_bare_derivation_call", "line": lineno})
                    break
    hits.sort(key=lambda h: (h["line"], h["pattern"]))
    return {
        "violations": hits,
        "violation_count": len(hits),
        "oracle_import_detected": bool(ORACLE_IMPORT_RE.search(text)),
        "oracle_call_sites": sorted(set(ORACLE_CALL_RE.findall(text))),
        "oracle_from_imported_names": sorted(from_imported),
    }


def guard_section() -> dict:
    out: dict = {
        "oracle_module": ORACLE_MODULE,
        "oracle_path": ORACLE_RELATIVE_PATH,
        "oracle_api_recognised": list(ORACLE_API),
        "pattern_list": [
            {"pattern": pid, "regex": rx} for pid, rx in VIOLATION_PATTERNS
        ]
        + [
            {
                "pattern": "V7_bare_derivation_call",
                "regex": None,
                "description": (
                    "Custom check: a call to any of "
                    + ", ".join(DERIVATION_CALL_NAMES)
                    + " without the oracle_verified. prefix, on a "
                    "non-definition line, where that name was not "
                    "from-imported from oracle_verified."
                ),
            }
        ],
        "legitimate_non_ec_not_flagged": LEGITIMATE_NON_EC,
        "limits": (
            "Lexical scan only (A10/B10/C10/D10/E10 tradition): proves "
            "pattern presence, not derivation semantics. EC math "
            "avoiding every listed name/constant would not be caught; "
            "hits in comments or literals are recorded, not "
            "suppressed, for coordinator review. Files that derive "
            "without importing the oracle but also without any listed "
            "pattern are surfaced via the per-file "
            "oracle_import_detected / oracle_call_sites fields."
        ),
        "self_exclusion": (
            "This script (h10_oracle_guard_census.py, matched by "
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
            "oracle_from_imported_names": res["oracle_from_imported_names"],
            "violations": res["violations"],
        }
        out["files"][path.name] = entry
        all_clean = all_clean and not res["violations"]
    out["files_scanned"] = scanned
    out["files_failed"] = sorted(
        name for name, e in out["files"].items() if e.get("status") == "FAIL"
    )
    out["scan_verdict"] = "PASS" if (all_clean and scanned > 0) else (
        "FAIL" if not all_clean else "NO_FILES_SCANNED"
    )
    return out


# ---------------------------------------------------------------------------
# Guard self-tests (positive + negative controls). Every snippet is an
# inert string; none is executed as code. All are fed through the SAME
# scan_text used for real files.
#   (a) MUST-TRIP: one synthetic snippet per guard pattern id; the
#       named pattern must appear in that snippet's violations.
#   (b) MUST-PASS: synthetic snippets using only legitimate patterns
#       (the D10/E10 pattern: oracle import by file path + API calls);
#       each must produce zero violations.
# ---------------------------------------------------------------------------

MUST_TRIP_SNIPPETS = {
    "V1_def_scalar_mult": "def scalar_mult(k, point):\n    return point\n",
    "V1_def_point_add": "def point_add(p, q):\n    return p\n",
    "V1_def_modinv": "def modinv(a, m):\n    return 0\n",
    "V2_field_prime_tail": "PRIME_TAIL = 'FFFFFC2F'\n",
    "V2_group_order_mid": "ORDER_MID = 'BAAEDCE6AF48A03B'\n",
    "V2_group_order_tail": "ORDER_TAIL = 'D0364141'\n",
    "V2_generator_x_head": "GX_HEAD = '79BE667EF9DCBBAC'\n",
    "V2_generator_x_tail": "GX_TAIL = '5B16F81798'\n",
    "V2_generator_y_head": "GY_HEAD = '483ADA7726A3C465'\n",
    "V2_generator_y_tail": "GY_TAIL = '08FFB10D4B8'\n",
    "V2_curve_equation_const": "SECP256K1 = ec.SECP256K1()\n",
    "V3_import_coincurve": "import coincurve\n",
    "V3_import_secp256k1_lib": "import secp256k1\n",
    "V3_import_ecdsa": "import ecdsa\n",
    "V3_import_base58": "import base58\n",
    "V3_import_scipy": "import scipy\n",
    "V3_import_bitcoin_lib": "import bitcoin\n",
    "V4_cryptography_secp256k1": "curve = ec.SECP256K1()\n",
    "V4_cryptography_derive_private_key": "key = ec.derive_private_key(n, curve)\n",
    "V4_cryptography_ec_import": (
        "from cryptography.hazmat.primitives.asymmetric import ec\n"
    ),
    "V5_def_privkey_to_address": "def privkey_to_address(k):\n    return ''\n",
    "V5_def_key_bytes_to_address": "def key_bytes_to_address(b):\n    return ''\n",
    "V5_def_address_from": "def address_from_scalar(k):\n    return ''\n",
    "V5_def_pubkey_bytes": "def pubkey_bytes(k):\n    return b''\n",
    "V5_def_derive_address": "def derive_address(k):\n    return ''\n",
    "V6_import_derive_address_module": "import derive_address\n",
    "V6_stdlib_oracle_helpers": "pub = _stdlib_scalar_mult(k, G)\n",
    "V7_bare_derivation_call": "addr = privkey_to_address(raw_key)\n",
}

SNIPPET_ORACLE = (
    "import sys\n"
    "from pathlib import Path\n"
    "sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "
    "'074-oracle-recheck-2026-11-29' / 'scripts'))\n"
    "import oracle_verified\n"
    "addr = oracle_verified.address_from_material(material)\n"
    "both = oracle_verified.addresses_from_material(material)\n"
)

SNIPPET_ORACLE_FROM_IMPORT = (
    "from oracle_verified import address_from_material\n"
    "addr = address_from_material(material)\n"
)

SNIPPET_ORACLE_ALIAS = (
    "def load_oracle():\n"
    "    spec = importlib.util.spec_from_file_location('oracle_verified', path)\n"
    "    module = importlib.util.module_from_spec(spec)\n"
    "    spec.loader.exec_module(module)\n"
    "    return module\n"
    "ORACLE = load_oracle()\n"
    "addr = ORACLE.addresses_from_material(material)\n"
    "ok = ORACLE.is_valid_scalar(material)\n"
)

SNIPPET_LEGITIMATE_NON_EC = (
    "import hashlib\n"
    "import json\n"
    "from collections import Counter\n"
    "from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes\n"
    "digest = hashlib.sha256(payload).hexdigest()\n"
    "counts = Counter(payload)\n"
)

MUST_PASS_SNIPPETS = {
    "oracle_import_by_path_and_api_calls": SNIPPET_ORACLE,
    "oracle_from_import_bare_call_of_imported_name": SNIPPET_ORACLE_FROM_IMPORT,
    "oracle_module_alias_calls": SNIPPET_ORACLE_ALIAS,
    "legitimate_non_ec_crypto_and_statistics": SNIPPET_LEGITIMATE_NON_EC,
}


def self_tests_section() -> dict:
    tests: dict = {"must_trip": {}, "must_pass": {}}
    all_ok = True
    for pid in sorted(MUST_TRIP_SNIPPETS):
        res = scan_text(MUST_TRIP_SNIPPETS[pid])
        found = sorted({h["pattern"] for h in res["violations"]})
        ok = pid in found
        tests["must_trip"][pid] = {
            "expected": f"pattern {pid} flagged",
            "patterns_found": found,
            "violations_found": res["violations"],
            "pass": ok,
        }
        all_ok = all_ok and ok
    for name in sorted(MUST_PASS_SNIPPETS):
        res = scan_text(MUST_PASS_SNIPPETS[name])
        ok = res["violation_count"] == 0
        entry = {
            "expected": "zero violations",
            "violations_found": res["violations"],
            "pass": ok,
        }
        if name == "oracle_import_by_path_and_api_calls":
            entry["oracle_import_detected"] = res["oracle_import_detected"]
            entry["oracle_call_sites"] = res["oracle_call_sites"]
            entry["pass"] = ok and res["oracle_import_detected"]
        tests["must_pass"][name] = entry
        all_ok = all_ok and entry["pass"]
    tests["patterns_covered"] = sorted(MUST_TRIP_SNIPPETS)
    tests["pattern_ids_expected"] = sorted(
        [pid for pid, _ in VIOLATION_PATTERNS] + list(CUSTOM_PATTERN_IDS)
    )
    tests["all_patterns_have_must_trip_snippet"] = (
        tests["patterns_covered"] == tests["pattern_ids_expected"]
    )
    tests["pass"] = all_ok and tests["all_patterns_have_must_trip_snippet"]
    return tests


# ---------------------------------------------------------------------------
# (2) Completeness census with EXPLICIT expectations only.
#
# Per-agent rules (see module docstring): presence/readability via
# results/hNN*.json glob; within-report declared_counts vs
# executed_counts equality for keys carried by BOTH objects (D10
# discipline); controls.all_pass must be True where that field is
# present; plus the pinned expectations below for H01/H02/H03/H07 and
# the H01 verdict-presence check.
# ---------------------------------------------------------------------------

CENSUS_AGENTS = ("H01", "H02", "H03", "H04", "H05", "H06", "H07", "H08", "H09")

# Pinned expectations for Batch 008 / Experiment 080. Each pinned check
# applies ONLY to the listed agent's own report and ONLY to fields whose
# key is in candidate_field_names, searched (in this order) inside
# declared_counts, inside executed_counts, inside counts, and at the
# report top level. Every found instance must equal expected_value. No
# found instance = pinned field ABSENT = census INCOMPLETE, reason
# recorded.
PINNED_EXPECTATIONS = {
    "H01": {
        "quantity": "claims_checked",
        "expected_value": 6,
        "basis": "diagnosis audit asserts 6 claim groups re-derived by H01 (080 README diagnosis / PROTOCOL, H01)",
        "candidate_field_names": [
            "claims_checked",
            "claims",
            "n_claims",
        ],
    },
    "H02": {
        "quantity": "planted_rows",
        "expected_value": 2,
        "basis": "concentrated plant: exactly 2 odd rows (rows 5 and 9, fixed in advance) planted by H02 (080 PROTOCOL, H02)",
        "candidate_field_names": [
            "planted_rows",
        ],
    },
    "H03": {
        "quantity": "census_cells",
        "expected_value": 64,
        "basis": "F02-pattern cell census over 64 cells declared by H03 (080 PROTOCOL, H03)",
        "candidate_field_names": [
            "census_cells",
            "cells",
            "n_cells",
        ],
    },
    "H07": {
        "quantity": "attempts",
        "expected_value": 144,
        "basis": "cell key-material attempts declared by H07 (080 PROTOCOL, H07)",
        "candidate_field_names": [
            "attempts",
            "attempt_count",
            "attempts_tested",
            "attempts_made",
            "key_material_attempts",
        ],
    },
}


def _values_equal(actual, expected) -> bool:
    """Exact equality; bool never equals int (True != 1 here)."""
    if isinstance(expected, bool) or isinstance(actual, bool):
        return isinstance(actual, bool) and isinstance(expected, bool) and actual == expected
    return actual == expected


def _read_report(path):
    """Return (data, None) or (None, error_repr). Never raises."""
    try:
        return json.loads(path.read_text()), None
    except Exception as exc:  # recorded, not raised
        return None, repr(exc)


def _check_one_report(data: dict) -> dict:
    """Within-report explicit checks (rules b and c). Never raises."""
    rep: dict = {}
    ok = True
    declared = data.get("declared_counts") if isinstance(data, dict) else None
    executed = data.get("executed_counts") if isinstance(data, dict) else None
    if isinstance(declared, dict) and isinstance(executed, dict):
        # D10 discipline (carried over unchanged from E10, where it was
        # the fix round after run 46357801565): the probes'
        # declared_counts mix EXECUTION counters with DESIGN constants
        # (objects=2, directions=2, periods=4) and descriptive strings
        # ("counted in-script from real data"). Only a key carried by
        # BOTH objects with differing values is a mismatch; a declared
        # key absent from executed_counts is a design constant, and a
        # non-numeric declared value is descriptive -- neither can fail
        # the census. The hard numeric expectations are the pinned
        # checks (H01 claims_checked=6, H02 planted_rows=2, H03
        # census_cells=64, H07 attempts=144), which are enforced
        # separately.
        key_checks = {}
        design_only = []
        for key in sorted(declared):
            dval = declared[key]
            present = key in executed
            eval_ = executed.get(key) if present else None
            if not present:
                design_only.append(key)
                key_checks[key] = {
                    "declared": dval,
                    "executed": None,
                    "executed_key_present": False,
                    "kind": "design_constant_not_an_execution_counter",
                    "matched": True,
                }
                continue
            if not isinstance(dval, (int, float)) or isinstance(dval, bool):
                key_checks[key] = {
                    "declared": dval,
                    "executed": eval_,
                    "executed_key_present": True,
                    "kind": "descriptive_declared_value_not_compared",
                    "matched": True,
                }
                continue
            match = _values_equal(eval_, dval)
            key_checks[key] = {
                "declared": dval,
                "executed": eval_,
                "executed_key_present": present,
                "kind": "execution_counter",
                "matched": match,
            }
            ok = ok and match
        rep["declared_vs_executed"] = {
            "applicable": True,
            "declared_keys_checked": sorted(declared),
            "design_only_keys": design_only,
            "key_checks": key_checks,
            "matched": all(kc["matched"] for kc in key_checks.values()),
        }
    else:
        rep["declared_vs_executed"] = {
            "applicable": False,
            "note": (
                "declared_counts and/or executed_counts absent or not "
                "objects in this report; equality check not applicable"
            ),
            "matched": True,
        }
    controls = data.get("controls") if isinstance(data, dict) else None
    if isinstance(controls, dict) and "all_pass" in controls:
        actual = controls["all_pass"]
        match = isinstance(actual, bool) and actual is True
        rep["controls_all_pass"] = {
            "applicable": True,
            "actual": actual,
            "matched": match,
        }
        ok = ok and match
    else:
        rep["controls_all_pass"] = {
            "applicable": False,
            "note": "no controls object with an all_pass field in this report",
            "matched": True,
        }
    rep["matched"] = ok
    return rep


def _pinned_check(agent: str, reports_data: list) -> dict:
    """Run the pinned expectation for one agent against its report(s).

    reports_data is a list of (file_name, parsed_json) for READ reports
    of that agent only. Searches declared_counts, then
    executed_counts, then counts, then top level, for the candidate
    field names. (H07 may declare its attempts inside a ``counts``
    object; the counts container is therefore searched, as in
    F10/G10.)
    """
    spec = PINNED_EXPECTATIONS[agent]
    found = []
    seen_non_count = []
    for file_name, data in reports_data:
        if not isinstance(data, dict):
            continue
        containers = [
            ("declared_counts", data.get("declared_counts")),
            ("executed_counts", data.get("executed_counts")),
            ("counts", data.get("counts")),
            ("top_level", data),
        ]
        for container_name, container in containers:
            if not isinstance(container, dict):
                continue
            for field in spec["candidate_field_names"]:
                if field in container:
                    actual = container[field]
                    # A declared count is an integer. A same-named
                    # list/dict field (e.g. a top-level records list
                    # such as an "attempts" records list) is a records
                    # collection, NOT the field the agent declared for
                    # this quantity: record it as seen but do not
                    # treat it as the pinned field.
                    if not isinstance(actual, int) or isinstance(actual, bool):
                        seen_non_count.append(
                            {
                                "file": file_name,
                                "field_path": f"{container_name}.{field}",
                                "value_type": type(actual).__name__,
                            }
                        )
                        continue
                    found.append(
                        {
                            "file": file_name,
                            "field_path": f"{container_name}.{field}",
                            "expected": spec["expected_value"],
                            "actual": actual,
                            "matched": _values_equal(actual, spec["expected_value"]),
                        }
                    )
    if not found:
        return {
            "quantity": spec["quantity"],
            "expected_value": spec["expected_value"],
            "basis": spec["basis"],
            "candidate_field_names": spec["candidate_field_names"],
            "status": "ABSENT",
            "fields_found": [],
            "fields_seen_non_count": seen_non_count,
            "matched": False,
            "incomplete_reason": (
                f"pinned field absent for {agent}: no integer-valued "
                "field named any of "
                + ", ".join(spec["candidate_field_names"])
                + " in declared_counts, executed_counts, counts or top "
                f"level of {agent}'s report; expected {spec['quantity']} == "
                f"{spec['expected_value']} could not be verified"
            ),
        }
    return {
        "quantity": spec["quantity"],
        "expected_value": spec["expected_value"],
        "basis": spec["basis"],
        "candidate_field_names": spec["candidate_field_names"],
        "status": "FOUND",
        "fields_found": found,
        "fields_seen_non_count": seen_non_count,
        "matched": all(f["matched"] for f in found),
        "incomplete_reason": None,
    }


def _h01_verdict_presence(reports_data: list) -> dict:
    """H01-only check: a verdict field must be present.

    H01's assignment is a diagnosis audit whose deliverable is a
    verdict (plant defect vs machinery defect). Any field whose key
    contains ``verdict`` (top level, or one level down inside a
    nested object such as a diagnosis/summary object), carrying a
    non-empty value, satisfies the check. No such field = census
    INCOMPLETE with that reason named -- never silently passed.
    """
    found = []
    for file_name, data in reports_data:
        if not isinstance(data, dict):
            continue
        containers = [("top_level", data)]
        for key in sorted(data):
            if isinstance(data[key], dict):
                containers.append((key, data[key]))
        for container_name, container in containers:
            for key in sorted(container):
                if "verdict" not in key.lower():
                    continue
                value = container[key]
                if value is None or value == "" or value == [] or value == {}:
                    continue
                found.append(
                    {
                        "file": file_name,
                        "field_path": f"{container_name}.{key}",
                    }
                )
    if not found:
        return {
            "status": "ABSENT",
            "fields_found": [],
            "matched": False,
            "incomplete_reason": (
                "H01 verdict field absent: no non-empty field with "
                "'verdict' in its key at the top level or one level "
                "down in H01's report; the diagnosis verdict could "
                "not be verified"
            ),
        }
    return {
        "status": "FOUND",
        "fields_found": found,
        "matched": True,
        "incomplete_reason": None,
    }


def _agent_census(agent: str) -> dict:
    entry: dict = {
        "census_basis": (
            "explicit expectations only: presence/readability; "
            "within-report declared_counts vs executed_counts equality "
            "for keys carried by both; controls.all_pass == True where "
            "present"
            + (
                "; pinned expectation (see pinned_check)"
                if agent in PINNED_EXPECTATIONS
                else ""
            )
            + (
                "; verdict field present (see verdict_presence_check)"
                if agent == "H01"
                else ""
            )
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
        entry["incomplete_reasons"] = [f"{agent} report MISSING in results/"]
        if agent in PINNED_EXPECTATIONS:
            entry["pinned_check"] = _pinned_check(agent, [])
            entry["incomplete_reasons"].append(entry["pinned_check"]["incomplete_reason"])
        if agent == "H01":
            entry["verdict_presence_check"] = _h01_verdict_presence([])
            entry["incomplete_reasons"].append(
                entry["verdict_presence_check"]["incomplete_reason"]
            )
        return entry
    entry["status"] = "PRESENT"
    reports = []
    read_data = []
    agent_ok = True
    reasons = []
    for path in candidates:
        rep: dict = {"file": path.name}
        data, err = _read_report(path)
        if data is None:
            rep["status"] = "UNREADABLE"
            rep["error"] = err
            rep["matched"] = False
            agent_ok = False
            reasons.append(f"{agent} report {path.name} UNREADABLE: {err}")
            reports.append(rep)
            continue
        rep["status"] = "READ"
        rep["sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
        checks = _check_one_report(data)
        rep.update(checks)
        agent_ok = agent_ok and checks["matched"]
        if not checks["declared_vs_executed"]["matched"]:
            reasons.append(
                f"{agent} report {path.name}: declared_counts != executed_counts "
                "for at least one declared key"
            )
        if not checks["controls_all_pass"]["matched"]:
            reasons.append(
                f"{agent} report {path.name}: controls.all_pass is not True"
            )
        read_data.append((path.name, data))
        reports.append(rep)
    entry["reports"] = reports
    if agent in PINNED_EXPECTATIONS:
        pinned = _pinned_check(agent, read_data)
        entry["pinned_check"] = pinned
        agent_ok = agent_ok and pinned["matched"]
        if pinned["status"] == "ABSENT":
            reasons.append(pinned["incomplete_reason"])
        elif not pinned["matched"]:
            reasons.append(
                f"{agent} pinned check failed: {pinned['quantity']} != "
                f"{pinned['expected_value']} in at least one found field"
            )
    if agent == "H01":
        verdict_check = _h01_verdict_presence(read_data)
        entry["verdict_presence_check"] = verdict_check
        agent_ok = agent_ok and verdict_check["matched"]
        if verdict_check["status"] == "ABSENT":
            reasons.append(verdict_check["incomplete_reason"])
    entry["matched"] = agent_ok
    entry["incomplete_reasons"] = reasons
    return entry


def census_section(guard_verdict) -> dict:
    out: dict = {
        "ordering_requirement": (
            "This census reads the H01-H09 reports, so this script MUST "
            "run in CI Phase 2, AFTER all other 080 probes in the same "
            "run (Phase 1 skips this script; Phase 2 runs it last). "
            "Run earlier or in parallel, present reports are "
            "indistinguishable from absent ones and are recorded "
            "MISSING."
        ),
        "explicit_expectations": {
            "all_agents": [
                "report present in results/ (glob hNN*.json, H10's own report excluded) and readable as JSON",
                "where declared_counts and executed_counts objects both exist: every key carried by both declared_counts and executed_counts has an equal value (design constants and descriptive declared values are recorded, not compared)",
                "where controls carries an all_pass field: all_pass is exactly True",
            ],
            "h01_verdict_presence": (
                "H01 only: a non-empty field with 'verdict' in its key "
                "must be present at the top level or one level down in "
                "H01's report; absent = census INCOMPLETE, reason named"
            ),
            "pinned": {
                agent: {
                    "quantity": spec["quantity"],
                    "expected_value": spec["expected_value"],
                    "basis": spec["basis"],
                    "candidate_field_names": spec["candidate_field_names"],
                    "searched_in": ["declared_counts", "executed_counts", "counts", "top_level"],
                    "value_rule": "integer-valued fields only; same-named list/dict records fields are recorded as seen-non-count, not treated as the declared field",
                    "absent_field_rule": "absent pinned field = census INCOMPLETE, reason named",
                }
                for agent, spec in sorted(PINNED_EXPECTATIONS.items())
            },
        },
        "guard_verdict_seen_by_census": guard_verdict,
        "agents": {},
    }
    all_ok = True
    reasons = []
    for agent in CENSUS_AGENTS:
        try:
            entry = _agent_census(agent)
        except Exception as exc:  # recorded, not raised
            entry = {
                "status": "ERROR",
                "error": repr(exc),
                "matched": False,
                "incomplete_reasons": [f"{agent} census error: {exc!r}"],
            }
        out["agents"][agent] = entry
        agent_complete = entry.get("status") == "PRESENT" and bool(entry.get("matched"))
        all_ok = all_ok and agent_complete
        reasons.extend(entry.get("incomplete_reasons", []))
    out["pinned_summary"] = {}
    for agent in sorted(PINNED_EXPECTATIONS):
        pinned = out["agents"].get(agent, {}).get("pinned_check")
        if isinstance(pinned, dict):
            out["pinned_summary"][agent] = {
                "status": pinned.get("status"),
                "matched": pinned.get("matched"),
                "fields_found": [
                    f["field_path"] for f in pinned.get("fields_found", [])
                ],
            }
        else:
            out["pinned_summary"][agent] = {
                "status": "ERROR",
                "matched": False,
                "fields_found": [],
            }
    if guard_verdict != "PASS":
        all_ok = False
        reasons.append(f"oracle guard verdict is {guard_verdict}, not PASS")
    out["reports_present"] = sum(
        1 for e in out["agents"].values() if e.get("status") == "PRESENT"
    )
    out["reports_expected"] = 9
    out["incomplete_reasons"] = reasons
    out["verdict"] = "COMPLETE" if all_ok else "INCOMPLETE"
    out["verdict_rule"] = (
        "COMPLETE only if all 9 reports H01-H09 are present and "
        "readable, every within-report declared==executed check "
        "matches, every present controls.all_pass is True, every "
        "pinned field (H01 claims_checked == 6, H02 planted_rows "
        "== 2, H03 census_cells == 64, H07 attempts == 144) is found "
        "in its own agent's declared field and matched, H01 carries "
        "a verdict field, and the oracle guard passes."
    )
    return out


# ---------------------------------------------------------------------------
# Main: record everything, never crash CI.
# ---------------------------------------------------------------------------

def main() -> int:
    report: dict = {
        "agent": "H10",
        "experiment": "080-controls-repair-2026-12-02",
        "task": "oracle guard (all 080 probes) + explicit-expectation census (H01-H09)",
        "errors": [],
    }
    try:
        report["guard_self_tests"] = self_tests_section()
    except Exception as exc:  # recorded, not raised
        report["guard_self_tests"] = {"pass": False, "error": repr(exc)}
        report["errors"].append(f"guard_self_tests failed: {exc!r}")
    try:
        report["oracle_guard"] = guard_section()
    except Exception as exc:  # recorded, not raised
        report["oracle_guard"] = {"scan_verdict": "ERROR", "error": repr(exc)}
        report["errors"].append(f"oracle_guard failed: {exc!r}")
    guard = report.get("oracle_guard", {})
    self_tests = report.get("guard_self_tests", {})
    # Effective guard verdict: PASS only if the lexical scan is clean
    # AND every guard self-test passed.
    guard_verdict = (
        "PASS"
        if guard.get("scan_verdict") == "PASS" and bool(self_tests.get("pass"))
        else "FAIL"
    )
    guard["verdict"] = guard_verdict
    guard["verdict_rule"] = (
        "PASS only if the lexical scan of all 080 probe scripts (self "
        "excluded) finds no violation pattern AND all guard self-tests "
        "(one must-trip snippet per pattern id, plus must-pass oracle / "
        "legitimate snippets) pass."
    )
    try:
        report["census"] = census_section(guard_verdict)
    except Exception as exc:  # recorded, not raised
        report["census"] = {"verdict": "ERROR", "error": repr(exc)}
        report["errors"].append(f"census failed: {exc!r}")
    census = report.get("census", {})
    overall_complete = (
        guard_verdict == "PASS" and census.get("verdict") == "COMPLETE"
    )
    report["overall"] = {
        "guard_verdict": guard_verdict,
        "guard_scan_verdict": guard.get("scan_verdict"),
        "guard_files_failed": guard.get("files_failed"),
        "self_tests_pass": bool(self_tests.get("pass")),
        "census_verdict": census.get("verdict"),
        "census_incomplete_reasons": census.get("incomplete_reasons"),
        "verdict": "COMPLETE" if overall_complete else "INCOMPLETE",
        "verdict_rule": (
            "COMPLETE only if guard=PASS (scan clean and self-tests "
            "pass) and the census is COMPLETE."
        ),
    }
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    RESULTS_PATH.write_text(json.dumps(report, indent=2) + "\n")
    print(
        "H10 oracle guard + census: guard={guard} census={census} "
        "reports_present={present}/9 self_tests_pass={st} "
        "verdict={verdict} -> {path}".format(
            guard=guard_verdict,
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
