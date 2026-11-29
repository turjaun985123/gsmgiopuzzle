"""D06 (Batch 004 / Experiment 076): LEAD91 <-> TAIL570 arithmetic relations.

Branch (b) of the 076 programme, limited per PROTOCOL to the arithmetic
relations below (D05 runs in parallel; this probe proceeds on the
PROTOCOL basis regardless of D05's citation verdict).

Streams are re-derived EXACTLY as in 073 A07 (a07_digitstreams.py):
first <textarea> of raw/web/live/salphaseion/response.bin, whitespace
removed -> compact stream of 1,075 chars; LEAD91 = compact[0:91],
TAIL570 = compact[195:765]; cross-checked byte-for-byte against
experiments/sal_final_search/sal_regions.json (raw string, length,
alphabet a-i, sha256, offsets). Known sha256 of the raw a-i strings:
LEAD91  71fe4625...c5ca, TAIL570  066191b4...f3c2.

Exactly 8 pre-registered relation families (no others):

  1. sha256(LEAD ascii)
  2. sha256(TAIL ascii)
  3. sha256(LEAD+TAIL concat ascii)
  4. sha256(TAIL+LEAD concat ascii)
  5. sha256(interleave(LEAD,TAIL) at position 0 -- LEAD char first,
     TAIL continues after LEAD exhausts)
  6. sha256(interleave(TAIL,LEAD) at position 0 -- TAIL char first,
     LEAD continues... i.e. LEAD chars stop when LEAD exhausts and the
     remaining TAIL chars are appended in order)
  7. difference stream D[i] = (TAIL_digit[i] - LEAD_digit[i mod 91])
     mod 10 for i in 0..569 (digits via the a1 map a=1..i=9), then
     sha256(D as ascii digits)
  8. A1Z26/digit sums recorded as numbers only: sum(LEAD digits),
     sum(TAIL digits), sum(D). No 32-byte material exists for sums,
     so readings = [].

"LEAD ascii" / "TAIL ascii" above are the raw a-i letter strings exactly
as sliced from the compact stream (the same bytes whose sha256 values
are pinned by sal_regions.json and by A07).

Every sha256 digest in families 1-7 is a 32-byte material: it is checked
ONLY via the verified oracle experiments/074-oracle-recheck-2026-11-29/
scripts/oracle_verified.py, imported by file path (sys.path built from
__file__), using oracle_verified.addresses_from_material(digest) ->
both serializations x both prize targets = 4 address checks per digest,
7 digests = 28 address checks. This probe contains NO local EC
implementation and NO fallback derivation. Every derived address is
recorded in the report as its sha256 hash only -- never the address
itself -- unless it is an exact prize hit (hits[]).

Controls: oracle_verified.self_check() must pass, and a known material
(the self-check vector scalar 1 as 32-byte big-endian) must derive via
addresses_from_material without error and match the known k=1 vector
addresses (compared as hashes only).

Writes experiments/076-order-signal-2026-11-29/results/
d06_stream_relations_report.json and prints a one-line summary.
Deterministic (no timestamps, no randomness). No network. Run only in
CI. Exit 0 always: failures are recorded in the report, not raised.
"""

from __future__ import annotations

import hashlib
import importlib.util
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]  # repo root
EXP_DIR = Path(__file__).resolve().parents[1]  # experiments/076-...
OUT = EXP_DIR / "results" / "d06_stream_relations_report.json"

PRIMARY = ROOT / "raw/web/live/salphaseion/response.bin"
REGIONS = ROOT / "experiments/sal_final_search/sal_regions.json"
ORACLE_PATH = (
    ROOT
    / "experiments/074-oracle-recheck-2026-11-29/scripts/oracle_verified.py"
)

TARGETS = (
    "1GSMG1JC9wtdSwfwApgj2xcmJPAwx7prBe",
    "17ucy1K9ZUAaoY6JVtM932W9jUp5LXfyHa",
)

# Compact-stream slices (corrected region map, discoveries.md #12;
# identical to 073 A07 STREAM_SLICES).
STREAM_SLICES = {"LEAD91": (0, 91), "TAIL570": (195, 765)}
STREAM_ALPHABET = set("abcdefghi")

# Known sha256 prefixes/suffixes of the raw streams (task-pinned;
# cross-checked in full against sal_regions.json in-script).
EXPECTED_SHA256_AFFIXES = {
    "LEAD91": ("71fe4625", "c5ca"),
    "TAIL570": ("066191b4", "f3c2"),
}

# a1 digit map (legacy scripts/analyze_salphaseion.py map, as in A07):
# a=1 .. i=9. Used for the difference stream and the digit sums.
A1 = {ch: i + 1 for i, ch in enumerate("abcdefghi")}

DECLARED_COUNTS = {"relations": 8, "digests": 7, "address_checks": 28}


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


# ---------------------------------------------------------------------------
# Verified oracle -- the ONLY permitted derivation path (import by path).
# ---------------------------------------------------------------------------


def load_oracle():
    if not ORACLE_PATH.is_file():
        raise FileNotFoundError(f"missing verified oracle: {ORACLE_PATH}")
    # sys.path built from __file__ (per the task and the oracle docstring),
    # plus an explicit by-path spec load so there is no cwd dependence.
    oracle_dir = str(ORACLE_PATH.parent)
    if oracle_dir not in sys.path:
        sys.path.insert(0, oracle_dir)
    spec = importlib.util.spec_from_file_location("oracle_verified", ORACLE_PATH)
    if spec is None or spec.loader is None:
        raise ImportError(f"cannot build import spec for oracle: {ORACLE_PATH}")
    module = importlib.util.module_from_spec(spec)
    sys.modules["oracle_verified"] = module
    spec.loader.exec_module(module)
    for name in ("self_check", "addresses_from_material", "is_valid_scalar"):
        if not callable(getattr(module, name, None)):
            raise ImportError(f"oracle_verified lacks callable {name}")
    return module


# ---------------------------------------------------------------------------
# Digit streams -- re-derived exactly as in 073 A07.
# ---------------------------------------------------------------------------


def rederive_digit_streams() -> dict[str, str]:
    if not PRIMARY.is_file():
        raise FileNotFoundError(f"missing primary capture: {PRIMARY}")
    if not REGIONS.is_file():
        raise FileNotFoundError(f"missing authoritative region map: {REGIONS}")
    html = PRIMARY.read_bytes().decode("utf-8", "replace")
    match = re.search(r"<textarea[^>]*>(.*?)</textarea>", html, re.S)
    if not match:
        raise ValueError("no <textarea> found in primary SalPhaseIon capture")
    compact = "".join(match.group(1).split())
    if len(compact) != 1075:
        raise ValueError(f"compact SalPhaseIon stream length {len(compact)} != 1075")

    registry = json.loads(REGIONS.read_text(encoding="utf-8"))
    regions = {r["region_id"]: r for r in registry["meta"]["regions"]}

    streams: dict[str, str] = {}
    for name, (start, end) in STREAM_SLICES.items():
        stream = compact[start:end]
        entry = regions.get(name)
        if entry is None:
            raise ValueError(f"region {name} absent from sal_regions.json")
        if entry.get("kind") != "digit stream (unsolved)":
            raise ValueError(f"region {name} kind is {entry.get('kind')!r}")
        if len(stream) != end - start or entry.get("length") != len(stream):
            raise ValueError(f"{name}: length mismatch")
        if set(stream) - STREAM_ALPHABET:
            raise ValueError(f"{name}: characters outside a-i alphabet")
        if entry.get("raw") != stream:
            raise ValueError(f"{name}: primary slice != sal_regions.json raw string")
        if entry.get("sha256") != sha256_hex(stream.encode("ascii")):
            raise ValueError(f"{name}: primary slice sha256 != registry sha256")
        if (entry.get("token_start"), entry.get("token_end")) != (start, end):
            raise ValueError(f"{name}: registry offsets != declared slice {(start, end)}")
        digest = sha256_hex(stream.encode("ascii"))
        prefix, suffix = EXPECTED_SHA256_AFFIXES[name]
        if not (digest.startswith(prefix) and digest.endswith(suffix)):
            raise ValueError(f"{name}: sha256 affixes != known {prefix}...{suffix}")
        streams[name] = stream
    # Explicit task assertions.
    assert len(streams["LEAD91"]) == 91, "LEAD91 length != 91"
    assert len(streams["TAIL570"]) == 570, "TAIL570 length != 570"
    return streams


# ---------------------------------------------------------------------------
# Relation families.
# ---------------------------------------------------------------------------


def interleave(first: str, second: str) -> str:
    """Position-0 interleave, first char first; after the shorter string
    exhausts, the remainder of the longer one is appended in order."""
    out: list[str] = []
    for i in range(max(len(first), len(second))):
        if i < len(first):
            out.append(first[i])
        if i < len(second):
            out.append(second[i])
    return "".join(out)


def build_family_inputs(lead: str, tail: str) -> list[dict]:
    """The 7 digest-producing inputs (families 1-7), in declared order."""
    lead_digits = [A1[ch] for ch in lead]
    tail_digits = [A1[ch] for ch in tail]
    diff_digits = [
        (tail_digits[i] - lead_digits[i % len(lead_digits)]) % 10
        for i in range(len(tail_digits))
    ]
    diff_ascii = "".join(str(d) for d in diff_digits)
    families = [
        {
            "family": 1,
            "name": "sha256_lead_ascii",
            "definition": "sha256(LEAD ascii)",
            "material": lead.encode("ascii"),
        },
        {
            "family": 2,
            "name": "sha256_tail_ascii",
            "definition": "sha256(TAIL ascii)",
            "material": tail.encode("ascii"),
        },
        {
            "family": 3,
            "name": "sha256_lead_concat_tail_ascii",
            "definition": "sha256(LEAD+TAIL concat ascii)",
            "material": (lead + tail).encode("ascii"),
        },
        {
            "family": 4,
            "name": "sha256_tail_concat_lead_ascii",
            "definition": "sha256(TAIL+LEAD concat ascii)",
            "material": (tail + lead).encode("ascii"),
        },
        {
            "family": 5,
            "name": "sha256_interleave_lead_first",
            "definition": "sha256(interleave(LEAD,TAIL) at position 0, "
                          "LEAD char first, TAIL continues after LEAD exhausts)",
            "material": interleave(lead, tail).encode("ascii"),
        },
        {
            "family": 6,
            "name": "sha256_interleave_tail_first",
            "definition": "sha256(interleave(TAIL,LEAD) at position 0, "
                          "TAIL char first)",
            "material": interleave(tail, lead).encode("ascii"),
        },
        {
            "family": 7,
            "name": "sha256_difference_stream_ascii",
            "definition": "D[i] = (TAIL_digit[i] - LEAD_digit[i mod 91]) "
                          "mod 10, i in 0..569 (a1 digits); sha256(D as "
                          "ascii digits)",
            "material": diff_ascii.encode("ascii"),
            "difference_stream_length": len(diff_ascii),
            "difference_stream_sha256": sha256_hex(diff_ascii.encode("ascii")),
        },
    ]
    sums = {
        "sum_lead_digits": sum(lead_digits),
        "sum_tail_digits": sum(tail_digits),
        "sum_difference_digits": sum(diff_digits),
    }
    for fam in families:
        fam["_sums"] = sums
    return families


# ---------------------------------------------------------------------------
# Prize gate -- oracle_verified ONLY. Derived addresses recorded as hashes.
# ---------------------------------------------------------------------------


def check_digest(oracle, digest: bytes, family_name: str, hits: list) -> dict:
    record = {
        "digest_sha256": sha256_hex(digest),
        "valid_scalar": bool(oracle.is_valid_scalar(digest)),
        "address_checks": [],
        "address_checks_executed": 0,
    }
    if not record["valid_scalar"]:
        return record
    addresses = oracle.addresses_from_material(digest)
    for serialization in ("compressed", "uncompressed"):
        derived = addresses[serialization]
        derived_hash = sha256_hex(derived.encode("ascii"))
        for target in TARGETS:
            is_hit = derived == target
            record["address_checks"].append(
                {
                    "serialization": serialization,
                    "target_sha256": sha256_hex(target.encode("ascii")),
                    "derived_address_sha256": derived_hash,
                    "hit": is_hit,
                }
            )
            record["address_checks_executed"] += 1
            if is_hit:
                hits.append(
                    {
                        "family": family_name,
                        "address": derived,
                        "serialization": serialization,
                        "digest_sha256": record["digest_sha256"],
                    }
                )
    return record


# ---------------------------------------------------------------------------
# Controls
# ---------------------------------------------------------------------------


def run_controls(oracle) -> dict:
    controls: dict = {"oracle_self_check_pass": False, "all_pass": False}
    try:
        self_check = oracle.self_check()
        controls["oracle_self_check_pass"] = bool(self_check.get("all_pass"))
        controls["oracle_self_check_detail"] = {
            "address_vectors_pass": [
                bool(r.get("pass")) for r in self_check.get("address_vectors", [])
            ],
            "pubkey_x_vectors_pass": [
                bool(r.get("pass")) for r in self_check.get("pubkey_x_vectors", [])
            ],
            "cross_checks_agree": [
                bool(r.get("agree")) for r in self_check.get("cross_checks", [])
            ],
        }
    except Exception as exc:  # recorded, never raised (exit 0 always)
        controls["oracle_self_check_error"] = f"{type(exc).__name__}: {exc}"

    # Known material: the self-check vector scalar 1 as a 32-byte
    # big-endian material must derive without error, and the derived
    # addresses (hashes only) must match the known k=1 vectors' hashes.
    try:
        known_material = (1).to_bytes(32, "big")
        derived = oracle.addresses_from_material(known_material)
        expected_hashes = {
            "compressed": sha256_hex(
                oracle.K1_ADDRESS_COMPRESSED.encode("ascii")
            ),
            "uncompressed": sha256_hex(
                oracle.K1_ADDRESS_UNCOMPRESSED.encode("ascii")
            ),
        }
        derived_hashes = {
            style: sha256_hex(addr.encode("ascii"))
            for style, addr in derived.items()
        }
        controls["known_material_scalar1"] = {
            "material_sha256": sha256_hex(known_material),
            "derived_without_error": True,
            "derived_address_sha256": derived_hashes,
            "expected_address_sha256": expected_hashes,
            "matches_known_vectors": derived_hashes == expected_hashes,
        }
    except Exception as exc:
        controls["known_material_scalar1"] = {
            "derived_without_error": False,
            "error": f"{type(exc).__name__}: {exc}",
            "matches_known_vectors": False,
        }

    controls["all_pass"] = bool(
        controls["oracle_self_check_pass"]
        and controls.get("known_material_scalar1", {}).get("derived_without_error")
        and controls.get("known_material_scalar1", {}).get("matches_known_vectors")
    )
    return controls


# ---------------------------------------------------------------------------
# Main -- exit 0 always; every failure is recorded in the report.
# ---------------------------------------------------------------------------


def main() -> int:
    errors: list[str] = []
    hits: list[dict] = []
    relations: list[dict] = []
    controls: dict = {"oracle_self_check_pass": False, "all_pass": False}
    stream_info: dict = {}
    executed = {"relations": 0, "digests": 0, "address_checks": 0,
                "stream_lead_length": 0, "stream_tail_length": 0}

    oracle = None
    try:
        oracle = load_oracle()
    except Exception as exc:
        errors.append(f"oracle load failed: {type(exc).__name__}: {exc}")

    if oracle is not None:
        try:
            controls = run_controls(oracle)
        except Exception as exc:
            errors.append(f"controls failed: {type(exc).__name__}: {exc}")

    streams = None
    try:
        streams = rederive_digit_streams()
    except Exception as exc:
        errors.append(f"stream re-derivation failed: {type(exc).__name__}: {exc}")

    if streams is not None:
        lead, tail = streams["LEAD91"], streams["TAIL570"]
        executed["stream_lead_length"] = len(lead)
        executed["stream_tail_length"] = len(tail)
        stream_info = {
            "LEAD91": {
                "compact_slice": list(STREAM_SLICES["LEAD91"]),
                "length": len(lead),
                "sha256": sha256_hex(lead.encode("ascii")),
            },
            "TAIL570": {
                "compact_slice": list(STREAM_SLICES["TAIL570"]),
                "length": len(tail),
                "sha256": sha256_hex(tail.encode("ascii")),
            },
        }
        try:
            families = build_family_inputs(lead, tail)
            sums = families[0]["_sums"]
            for fam in families:
                material = fam["material"]
                digest = hashlib.sha256(material).digest()
                record = {
                    "family": fam["family"],
                    "name": fam["name"],
                    "definition": fam["definition"],
                    "input_length": len(material),
                    "input_sha256": sha256_hex(material),
                }
                if "difference_stream_length" in fam:
                    record["difference_stream_length"] = fam[
                        "difference_stream_length"
                    ]
                    record["difference_stream_sha256"] = fam[
                        "difference_stream_sha256"
                    ]
                if oracle is not None:
                    gate = check_digest(oracle, digest, fam["name"], hits)
                    record.update(gate)
                    executed["digests"] += 1
                    executed["address_checks"] += gate[
                        "address_checks_executed"
                    ]
                else:
                    record["digest_sha256"] = sha256_hex(digest)
                    record["valid_scalar"] = None
                    record["address_checks"] = []
                    record["address_checks_executed"] = 0
                    record["error"] = "oracle unavailable; digest not checked"
                relations.append(record)
                executed["relations"] += 1
            # Family 8: sums, numbers only, no material, no readings.
            relations.append(
                {
                    "family": 8,
                    "name": "digit_sums",
                    "definition": "A1Z26/digit sums recorded as numbers: "
                                  "sum(LEAD digits), sum(TAIL digits), "
                                  "sum(D) (a1 digits for LEAD/TAIL)",
                    "sums": sums,
                    "digest_sha256": None,
                    "readings": [],
                }
            )
            executed["relations"] += 1
        except Exception as exc:
            errors.append(f"relation scan failed: {type(exc).__name__}: {exc}")

    counts_match = (
        executed["relations"] == DECLARED_COUNTS["relations"]
        and executed["digests"] == DECLARED_COUNTS["digests"]
        and executed["address_checks"] == DECLARED_COUNTS["address_checks"]
        and executed["stream_lead_length"] == 91
        and executed["stream_tail_length"] == 570
    )
    summary = (
        f"D06 stream relations: relations={executed['relations']}/"
        f"{DECLARED_COUNTS['relations']} digests={executed['digests']}/"
        f"{DECLARED_COUNTS['digests']} address_checks="
        f"{executed['address_checks']}/{DECLARED_COUNTS['address_checks']} "
        f"hits={len(hits)} controls_pass={controls.get('all_pass')} "
        f"errors={len(errors)}"
    )

    report = {
        "agent": "D06",
        "experiment": "076-order-signal-2026-11-29",
        "script": "experiments/076-order-signal-2026-11-29/scripts/"
                  "d06_stream_relations.py",
        "summary": summary,
        "assignment": "LEAD91<->TAIL570 arithmetic relations: 8 "
                      "pre-registered families (7 sha256 digests via "
                      "oracle_verified only + digit sums)",
        "derivation_source": {
            "streams": "073 A07 derivation reused exactly: first "
                       "<textarea> of raw/web/live/salphaseion/"
                       "response.bin, whitespace removed (compact, 1075 "
                       "chars); LEAD91 = compact[0:91], TAIL570 = "
                       "compact[195:765]; cross-checked vs experiments/"
                       "sal_final_search/sal_regions.json (raw, length, "
                       "alphabet a-i, sha256, offsets)",
            "oracle": "experiments/074-oracle-recheck-2026-11-29/scripts/"
                      "oracle_verified.py imported by file path "
                      "(sys.path built from __file__); "
                      "addresses_from_material only; no local EC",
            "digit_map": "a1 (a=1..i=9) for difference stream and sums",
        },
        "streams": stream_info,
        "targets_sha256": [sha256_hex(t.encode("ascii")) for t in TARGETS],
        "declared_counts": DECLARED_COUNTS,
        "executed_counts": executed,
        "counts_match_declared": counts_match,
        "controls": controls,
        "hits": hits,
        "relations": relations,
        "errors": errors,
    }

    try:
        OUT.parent.mkdir(parents=True, exist_ok=True)
        OUT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        print(f"{summary}; report -> {OUT.relative_to(ROOT)}")
    except Exception as exc:
        print(f"{summary}; REPORT WRITE FAILED: {type(exc).__name__}: {exc}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
