"""Independent positive and negative controls for the new offline verifier.

Uses OpenSSL as the independent AES/EVP implementation and python-ecdsa as
the independent elliptic-curve implementation. All inputs and actions stay
local. Synthetic addresses are labelled explicitly and are never prize hits.
"""
from __future__ import annotations

import base64
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess

import base58
from ecdsa import SECP256k1, SigningKey

import offline_oracle as O

HERE = Path(__file__).resolve().parent


def independent_addresses(key: bytes) -> dict[str, str]:
    vk = SigningKey.from_string(key, curve=SECP256k1).verifying_key
    raw = vk.to_string()
    pubkeys = {"uncompressed": b"\x04" + raw,
               "compressed": bytes([2 + (raw[-1] & 1)]) + raw[:32]}
    return {name: base58.b58encode_check(
        b"\0" + hashlib.new("ripemd160", hashlib.sha256(pub).digest()).digest()
    ).decode() for name, pub in pubkeys.items()}


def main() -> None:
    records = []
    for label, key in {
        "scalar-one": (1).to_bytes(32, "big"),
        "scalar-n-minus-one": (O.N - 1).to_bytes(32, "big"),
        "causality": O.sha(b"causality"),
        "synthetic": O.sha(b"GSMG independent verifier control"),
    }.items():
        assert O.addresses(key) == independent_addresses(key)
        records.append({"test": "independent-EC/" + label, "passed": True})
    assert O.addresses((1).to_bytes(32, "big"))["compressed"] == (
        "1BgGZ9tcN4rm9KBzDn7KprQz87SZ26SAMH")
    for key in (bytes(32), O.N.to_bytes(32, "big"), b"bad length"):
        assert O.addresses(key) == {}
    records.append({"test": "known-generator-and-invalid-scalars", "passed": True})

    controls = {
        "flower": (b"theflowerblossomsthroughwhatseemstobeaconcretesurface", "sha256"),
        "causality": (b"causality", "sha256"),
        "phase32-password": (b"jacquefrescogiveitjustonesecondheisenbergsuncertaintyprinciple", "sha256"),
        "target-text": (b"1GSMG1JC9wtdSwfwApgj2xcmJPAwx7prBe", "sha256"),
        "raw-url": (b"gsmg.io/theseedisplanted", "raw-left-pad"),
        "whole-bit-reversed-url": (b"gsmg.io/theseedisplanted", "reverse-whole-bitstream-left-pad"),
    }
    for label, (material, form) in controls.items():
        key = O.key_forms(material)[form]
        hits = O.gate(key)
        assert any(h["kind"] == "control:" + label for h in hits), label
        assert not any(h["kind"].startswith("prize") for h in hits)
        records.append({"test": "planted-control/" + label, "passed": True})
    url_forms = O.key_forms(b"gsmg.io/theseedisplanted")
    assert O.gate(url_forms["reverse-each-byte-left-pad"]) == []
    records.append({"test": "per-byte-reversal-is-not-whole-stream-reversal", "passed": True})

    html = (O.ROOT / "raw/web/live/phase2/response.bin").read_text()
    blob = base64.b64decode(re.findall(r"<textarea[^>]*>(.*?)</textarea>", html, re.S)[0])
    password = O.sha(b"causality").hex()
    env = dict(os.environ, GSMG_AUDIT_PASSWORD=password)
    proc = subprocess.run(["openssl", "enc", "-d", "-aes-256-cbc", "-md", "sha256",
                           "-pass", "env:GSMG_AUDIT_PASSWORD"],
                          input=blob, capture_output=True, env=env, check=True)
    assert proc.stdout == O.decrypt(blob, password.encode(), "sha256")
    assert b"keymakers" in proc.stdout
    assert O.decrypt(blob, b"definitely-wrong-control", "sha256") is None
    records.append({"test": "OpenSSL-primary-AES-and-wrong-password", "passed": True})

    # Positive control for the entire password -> AES -> key -> exact address
    # path, including both target serializations. OpenSSL produces the blob.
    control_key = O.sha(b"GSMG independent verifier control")
    salt = bytes.fromhex("0123456789abcdef")
    env["GSMG_AUDIT_PASSWORD"] = "audit-pass"
    enc = subprocess.run(["openssl", "enc", "-aes-256-cbc", "-md", "sha256",
                          "-S", salt.hex(), "-pass", "env:GSMG_AUDIT_PASSWORD"],
                         input=control_key, capture_output=True, env=env, check=True).stdout
    if not enc.startswith(b"Salted__"):
        enc = b"Salted__" + salt + enc
    synthetic_targets = {address: "synthetic-" + style
                         for style, address in independent_addresses(control_key).items()}
    result = O.evaluate(b"audit-pass", {"synthetic": enc}, synthetic_targets)
    assert {h["kind"] for h in result["lock_hits"]} == set(synthetic_targets.values())
    assert result["direct_hits"] == []
    assert O.evaluate(b"wrong-audit-pass", {"synthetic": enc}, synthetic_targets)["lock_hits"] == []
    records.append({"test": "OpenSSL-synthetic-AES-to-both-address-serializations", "passed": True})

    result = O.evaluate(b"causality", O.primary_blobs())
    assert any(h["kind"] == "control:causality" for h in result["direct_hits"])
    assert not any(h["kind"].startswith("prize") or h["kind"] == "third-door"
                   for h in result["direct_hits"] + result["lock_hits"])
    records.append({"test": "controls-are-distinct-from-prizes-and-open-door", "passed": True})
    report = {"passed": True, "tests": len(records), "records": records,
              "openssl": subprocess.check_output(["openssl", "version"]).decode().strip(),
              "scope": "Synthetic controls validate the verifier; they are not puzzle discoveries."}
    (HERE / "verifier_controls.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
