"""Control and run the finite static-symbol binary search; no network."""
from __future__ import annotations
import argparse
import json
from pathlib import Path
import subprocess
import sys

import base58
from probe import B, HERE, O, inputs


def material(payload: str, mask: int, reverse: bool = False) -> bytes:
    alpha = "".join(sorted(set(payload)))
    bits = [(mask >> alpha.index(c)) & 1 for c in payload]
    return B.packed(bits[::-1] if reverse else bits)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--order", choices=["forward", "reverse"], default="forward")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--controls-only", action="store_true")
    args = ap.parse_args()
    data = inputs()
    (HERE / "even256.txt").write_text(data["payload"] + "\n")
    executable = HERE / "partition_scan"
    command = ["gcc", "-O3", "-Wno-deprecated-declarations", str(HERE / "partition_scan.c"),
               "-lsecp256k1", "-lcrypto", "-o", str(executable)]
    subprocess.run(command, check=True)
    # Two planted masks at known Gray-code steps, both orders and serializations.
    # The addresses are independently calculated by Python's bundled coincurve.
    expected = []
    control_lines = []
    for reverse in (False, True):
        for step in (371, 73139):
            mask = step ^ (step >> 1)
            key = material(data["payload"], mask, reverse)
            for style, address in O.addresses(key).items():
                label = f"control-{int(reverse)}-{step}-{style}"
                control_lines.append(base58.b58decode_check(address)[1:].hex() + " " + label)
                expected.append(dict(label=label, order="reverse" if reverse else "forward",
                                     step=step, mask=mask, compressed=style == "compressed", key_hex=key.hex()))
    control_file = HERE / "control_targets.txt"
    control_file.write_text("\n".join(control_lines) + "\n")
    control_runs = []
    for order in ("forward", "reverse"):
        run = subprocess.run([str(executable), str(HERE / "even256.txt"), str(control_file), order, "100000"],
                             capture_output=True, text=True, check=True)
        rows = [json.loads(line) for line in run.stdout.splitlines()]
        actual = [r for r in rows if r["type"] == "hit"]
        wanted = [r for r in expected if r["order"] == order]
        assert len(actual) == len(wanted) == 4
        for hit in actual:
            assert {k: hit[k] for k in wanted[0]} in wanted
            assert O.gate(bytes.fromhex(hit["key_hex"]), {
                address: label for label in (hit["label"],)
                for address in O.addresses(bytes.fromhex(hit["key_hex"])).values()})
        control_runs.append(dict(order=order, records=rows, stderr=run.stderr))
    controls = dict(status="PASS", expected=expected, runs=control_runs,
                    independent_libraries="system libsecp256k1 C scan versus Python coincurve bundled secp256k1")
    (HERE / "partition_controls.json").write_text(json.dumps(controls, indent=2) + "\n")
    print("8 planted witnesses passed, including both orders and public-key serializations.", flush=True)
    if args.controls_only:
        return
    targets = {**O.PRIZES, O.DOOR: "third-door"}
    target_file = HERE / "targets.txt"
    target_file.write_text("".join(base58.b58decode_check(address)[1:].hex() + " " + label + "\n"
                                   for address, label in targets.items()))
    outpath = HERE / f"partitions_{args.order}.jsonl"
    errpath = HERE / f"partitions_{args.order}.log"
    with outpath.open("w") as out, errpath.open("w") as err:
        subprocess.run([str(executable), str(HERE / "even256.txt"), str(target_file), args.order, str(args.limit)],
                       stdout=out, stderr=err, check=True)
    rows = [json.loads(line) for line in outpath.read_text().splitlines()]
    print(json.dumps(rows, indent=2))


if __name__ == "__main__":
    main()
