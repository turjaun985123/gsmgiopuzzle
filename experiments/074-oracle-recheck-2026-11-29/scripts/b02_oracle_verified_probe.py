"""B02 probe — exercise the verified shared oracle in CI. No network.

Runs ``oracle_verified.self_check()`` (k=1 address vectors in both
serializations; 2G/3G pubkey x-coordinate vectors — the k=2 check is at
pubkey level, NOT the disputed A10 k=2 address; primary-vs-stdlib pubkey
agreement for k = 1, 2, 3), plus an extended primary-vs-stdlib agreement
sweep for the public test scalars k = 1..10 so a k>1 divergence in either
implementation is visible per-scalar. Writes
``results/b02_oracle_verified_report.json`` and prints a one-line
summary. Only public test scalars are used; no candidate material is
derived, printed, or written.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

# Sibling-module import: resolve this script's own directory from
# __file__ (never the cwd — CI runs this from the repo root).
sys.path.insert(0, str(Path(__file__).resolve().parent))

import oracle_verified  # noqa: E402


def main() -> int:
    experiment_dir = Path(__file__).resolve().parents[1]
    results_dir = experiment_dir / "results"

    self_check = oracle_verified.self_check()

    # Extended agreement sweep over public test scalars only. Pubkey
    # bytes themselves are not recorded here — booleans only; B01's
    # cross-check probe is the one that reports byte-level detail.
    sweep = []
    for scalar in range(1, 11):
        check = oracle_verified.cross_check_scalar(scalar)
        sweep.append(
            {
                "scalar": scalar,
                "agree_compressed": check["agree_compressed"],
                "agree_uncompressed": check["agree_uncompressed"],
                "agree": check["agree"],
            }
        )
    sweep_all_agree = all(row["agree"] for row in sweep)

    all_pass = bool(self_check["all_pass"] and sweep_all_agree)

    report = {
        "agent": "B02",
        "probe": "oracle_verified self-check + primary-vs-stdlib agreement sweep",
        "primary_implementation": "cryptography SECP256K1 (ec.derive_private_key)",
        "cross_check_implementation": "stdlib EC copied from A10 / derive_address.py",
        "self_check": self_check,
        "agreement_sweep_k1_to_k10": sweep,
        "agreement_sweep_all_agree": sweep_all_agree,
        "all_pass": all_pass,
    }

    results_dir.mkdir(parents=True, exist_ok=True)
    out_path = results_dir / "b02_oracle_verified_report.json"
    out_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")

    print(
        "B02 oracle_verified probe: "
        f"self_check all_pass={self_check['all_pass']}; "
        f"k=1..10 primary-vs-stdlib agreement all_agree={sweep_all_agree}; "
        f"all_pass={all_pass}; "
        f"report {out_path.name}"
    )
    return 0 if all_pass else 1


if __name__ == "__main__":
    raise SystemExit(main())
