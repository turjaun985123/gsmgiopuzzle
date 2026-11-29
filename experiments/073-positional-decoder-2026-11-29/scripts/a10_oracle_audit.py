"""A10 prize-gate oracle audit — CI only. No network.

Re-derives P2PKH addresses with the verified shared oracle from Batch 002
(``experiments/074-oracle-recheck-2026-11-29/scripts/oracle_verified.py``;
primary derivation = ``cryptography`` library SECP256K1) and checks them
against public, independently published secp256k1 test vectors (known
keys 1 and 2 — not puzzle candidates). The k=1 vectors are address-level;
the k=2 check is at public-key level against the published 2G
x-coordinate, because the k=2 *address* this audit originally asserted
(``1CUNEBjYrCn2y1SdiUMohaKUi4wpP326Lb``) is disputed — Batch 001 CI
derived a different address for k=2 — so the derived k=2 address is now
reported as data only, never asserted. See agents/B02.md in experiment
074 for the change log. Then scans every other batch script in this
directory for banned leak tokens and for the two prize target strings,
character for character. Writes ``results/a10_oracle_audit_report.json``
and prints a one-line summary. No candidate key is ever printed or
written: the report carries labels, addresses (public vectors / targets),
booleans and counts only.

Note: the 069 ``offline_oracle.py`` CONTROLS entry labelled "causality"
(address 1Jqq37KkZEt4F3Dt6qXdtyiMEFBBdawbkJ) is intentionally NOT checked
here — that source never states the exact key material deriving it, so it
cannot serve as a pinned positive control until documented. See agents/A10.md.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

# --- derivation via the verified shared oracle (Batch 002 / exp. 074) ---
#
# This script lives at experiments/073-.../scripts/, so the repo root is
# parents[3] of this file (the convention the other 073 scripts use).
# The oracle module is imported by path relative to that root — never
# relative to the current working directory. The pure-Python EC copy that
# used to live here now survives only inside oracle_verified as the
# stdlib cross-check; all derivation below goes through the oracle's
# primary `cryptography`-library implementation.
ROOT = Path(__file__).resolve().parents[3]
_ORACLE_SCRIPTS = (
    ROOT / "experiments" / "074-oracle-recheck-2026-11-29" / "scripts"
)
sys.path.insert(0, str(_ORACLE_SCRIPTS))

import oracle_verified  # noqa: E402


def privkey_to_address(hexkey: str, compressed: bool = True) -> str:
    return oracle_verified.privkey_to_address(hexkey, compressed=compressed)


# --- audit configuration ---

TARGETS = (
    "1GSMG1JC9wtdSwfwApgj2xcmJPAwx7prBe",
    "17ucy1K9ZUAaoY6JVtM932W9jUp5LXfyHa",
)

# Public test vectors: (key label, key hex, serialization, expected address).
# Keys 1 and 2 are published constants, not puzzle candidates.
# k=1 vectors are unchanged. The k=2 entry is no longer an address vector:
# the address originally asserted here is disputed (see docstring), so k=2
# is checked separately, at public-key level, against the published 2G
# x-coordinate in K2_PUBKEY_VECTOR below.
VECTORS = (
    ("k=1", "0000000000000000000000000000000000000000000000000000000000000001",
     True, "1BgGZ9tcN4rm9KBzDn7KprQz87SZ26SAMH"),
    ("k=1", "0000000000000000000000000000000000000000000000000000000000000001",
     False, "1EHNa6Q4Jz2uvNExL497mE43ikXhwF6kZm"),
)

# (key label, scalar, expected pubkey x-coordinate hex) — 2G is a published
# generator multiple; comparing x isolates the EC math from hash/Base58.
K2_PUBKEY_VECTOR = ("k=2", 2, oracle_verified.X_2G)

BANNED_TOKENS = ("socket", "requests", "urllib", "subprocess", "os.system")


def main() -> int:
    experiment_dir = Path(__file__).resolve().parents[1]
    scripts_dir = Path(__file__).resolve().parent
    results_dir = experiment_dir / "results"

    vector_results = []
    for label, hexkey, compressed, expected in VECTORS:
        derived = privkey_to_address(hexkey, compressed=compressed)
        vector_results.append({
            "key_label": label,
            "serialization": "compressed" if compressed else "uncompressed",
            "expected_address": expected,
            "derived_address": derived,
            "pass": derived == expected,
        })

    # Corrected k=2 check: compare the DERIVED pubkey x-coordinate against
    # the published 2G x constant. The derived k=2 address is recorded as
    # data only ("derived_address_data_only"); no k=2 address is asserted.
    k2_label, k2_scalar, k2_expected_x = K2_PUBKEY_VECTOR
    k2_derived_x = oracle_verified.pubkey_x_hex(k2_scalar)
    vector_results.append({
        "key_label": k2_label,
        "serialization": "compressed",
        "check_type": "pubkey_x",
        "expected_address": None,
        "derived_address_data_only": oracle_verified.address_from_scalar(
            k2_scalar, compressed=True
        ),
        "expected_pubkey_x": k2_expected_x,
        "derived_pubkey_x": k2_derived_x,
        "pass": k2_derived_x == k2_expected_x,
    })
    vectors_passed = sum(1 for v in vector_results if v["pass"])

    # Scan sibling batch scripts. This file is excluded: its BANNED_TOKENS
    # literals would otherwise self-trigger the substring scan.
    script_results = []
    for path in sorted(scripts_dir.glob("*.py")):
        if path.resolve() == Path(__file__).resolve():
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        script_results.append({
            "file": path.name,
            "banned_tokens_found": [t for t in BANNED_TOKENS if t in text],
            "targets_present": {t: (t in text) for t in TARGETS},
            "both_targets_present": all(t in text for t in TARGETS),
        })
    banned_files = sum(1 for s in script_results if s["banned_tokens_found"])
    target_complete = sum(1 for s in script_results if s["both_targets_present"])

    report = {
        "agent": "A10",
        "audit": "prize-gate oracle audit",
        "targets": list(TARGETS),
        "known_vectors": vector_results,
        "known_vectors_passed": vectors_passed,
        "known_vectors_total": len(vector_results),
        "causality_control": (
            "omitted: 069 offline_oracle CONTROLS labels address "
            "1Jqq37KkZEt4F3Dt6qXdtyiMEFBBdawbkJ as 'causality' but never "
            "states its exact key material; see agents/A10.md section 3"
        ),
        "dependency_risk": (
            "069 offline_oracle.py imports base58 and coincurve; neither is "
            "declared in pyproject.toml dependencies (cryptography is). "
            "This audit script now derives via the Batch 002 verified "
            "oracle (experiments/074-oracle-recheck-2026-11-29/scripts/"
            "oracle_verified.py), whose primary implementation is the "
            "declared cryptography library; the stdlib EC code survives "
            "inside that module as a cross-check only."
        ),
        "script_scan": script_results,
        "scripts_scanned": len(script_results),
        "scripts_with_banned_tokens": banned_files,
        "scripts_with_both_targets": target_complete,
    }

    results_dir.mkdir(parents=True, exist_ok=True)
    out_path = results_dir / "a10_oracle_audit_report.json"
    out_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")

    print(
        "A10 oracle audit: "
        f"vectors {vectors_passed}/{len(vector_results)} passed; "
        f"scripts scanned {len(script_results)}; "
        f"banned-token files {banned_files}; "
        f"both-targets scripts {target_complete}/{len(script_results)}; "
        f"report {out_path.name}"
    )
    return 0 if vectors_passed == len(vector_results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
