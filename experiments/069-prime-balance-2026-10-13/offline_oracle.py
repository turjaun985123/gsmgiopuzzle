"""Byte-preserving, exact-address oracle for this investigation. No network.

Both prize targets and both public-key serializations are checked. A padding
event is reported separately and never counted as a solution. Known planted
addresses are controls; only the unmessaged third door is an open waypoint.
"""
from __future__ import annotations

import base64
import hashlib
import re
from pathlib import Path

import base58
from coincurve import PrivateKey
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes

ROOT = Path(__file__).resolve().parents[2]
N = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141
PRIZES = {
    "1GSMG1JC9wtdSwfwApgj2xcmJPAwx7prBe": "prize-main",
    "17ucy1K9ZUAaoY6JVtM932W9jUp5LXfyHa": "prize-halving",
}
DOOR = "1NULY7DhzuNvSDtPkFzNo6oRTZQWBqXNE9"
CONTROLS = {
    "1AD2wfwXukZ1kUAy848hTQQ72aSBZPB75r": "flower",
    "1Jqq37KkZEt4F3Dt6qXdtyiMEFBBdawbkJ": "causality",
    "1K23RS1y2fnuZRkhw5nUpFr5Jk5WN11Zeq": "phase32-password",
    "1GyT5WrLYpwFkuiVoPDJZa1Q6jtjbjuBff": "target-text",
    "148XH2YBmLr4oAJXQcG84FpNYoBmqnVPHQ": "raw-url",
    "13HGhjkmKUkP8sk9k63BLmhkxRjy7uK4Rp": "whole-bit-reversed-url",
}
BITREV = bytes(int(f"{v:08b}"[::-1], 2) for v in range(256))


def sha(data: bytes) -> bytes:
    return hashlib.sha256(data).digest()


def addresses(key: bytes) -> dict[str, str]:
    if len(key) != 32 or not 0 < int.from_bytes(key, "big") < N:
        return {}
    pub = PrivateKey(key).public_key
    result = {}
    for compressed in (False, True):
        p = pub.format(compressed=compressed)
        h = hashlib.new("ripemd160", sha(p)).digest()
        result["compressed" if compressed else "uncompressed"] = (
            base58.b58encode_check(b"\0" + h).decode("ascii")
        )
    return result


def gate(key: bytes, targets: dict[str, str] | None = None) -> list[dict]:
    wanted = {**PRIZES, DOOR: "third-door", **{
        address: "control:" + label for address, label in CONTROLS.items()
    }} if targets is None else targets
    return [{"kind": wanted[address], "address": address,
             "serialization": style, "key_hex": key.hex()}
            for style, address in addresses(key).items() if address in wanted]


def key_forms(material: bytes) -> dict[str, bytes]:
    result = {"sha256": sha(material), "double-sha256": sha(sha(material))}
    if len(material) <= 32:
        result.update({
            "raw-left-pad": material.rjust(32, b"\0"),
            "raw-right-pad": material.ljust(32, b"\0"),
            "reverse-bytes-left-pad": material[::-1].rjust(32, b"\0"),
            "reverse-each-byte-left-pad": material.translate(BITREV).rjust(32, b"\0"),
            "reverse-whole-bitstream-left-pad": material[::-1].translate(BITREV).rjust(32, b"\0"),
        })
    result["sha256-reversed-bytes"] = sha(material[::-1])
    if re.fullmatch(rb"[0-9a-fA-F]{64}", material):
        result["parsed-hex32"] = bytes.fromhex(material.decode("ascii"))
    try:
        payload = base58.b58decode_check(material)
        if payload[:1] == b"\x80" and (len(payload) == 33 or
                len(payload) == 34 and payload[-1:] == b"\x01"):
            result["parsed-wif"] = payload[1:33]
    except (ValueError, TypeError):
        pass
    return result


def evp(password: bytes, salt: bytes, digest: str) -> tuple[bytes, bytes]:
    generated, block = b"", b""
    while len(generated) < 48:
        block = hashlib.new(digest, block + password + salt).digest()
        generated += block
    return generated[:32], generated[32:48]


def decrypt(blob: bytes, password: bytes, digest: str) -> bytes | None:
    if blob[:8] != b"Salted__" or len(blob) <= 16 or (len(blob) - 16) % 16:
        raise ValueError("malformed OpenSSL envelope")
    key, iv = evp(password, blob[8:16], digest)
    dec = Cipher(algorithms.AES(key), modes.CBC(iv)).decryptor()
    plain = dec.update(blob[16:]) + dec.finalize()
    pad = plain[-1]
    if 1 <= pad <= 16 and plain[-pad:] == bytes([pad]) * pad:
        return plain[:-pad]
    return None


def plaintext_readings(plain: bytes) -> dict[str, bytes]:
    out = {"sha256-plaintext": sha(plain)}
    if len(plain) >= 32:
        out.update({"first32": plain[:32], "last32": plain[-32:]})
    if len(plain) >= 64:
        out["sha256-first64"] = sha(plain[:64])
    # Hex and WIF are formats, not evidence of a correct decryption.
    for label, key in key_forms(plain.strip()).items():
        if label.startswith("parsed-"):
            out[label] = key
    return out


def evaluate(material: bytes, blobs: dict[str, bytes],
             targets: dict[str, str] | None = None) -> dict:
    direct, lock_hits, padding = [], [], []
    for name, key in key_forms(material).items():
        direct.extend({"derivation": name, **hit} for hit in gate(key, targets))
    passwords = {"direct": material, "sha256-hex": sha(material).hex().encode(),
                 "sha256-raw": sha(material)}
    for blob_name, blob in blobs.items():
        for form, password in passwords.items():
            for digest in ("sha256", "md5"):
                plain = decrypt(blob, password, digest)
                if plain is None:
                    continue
                record = {"blob": blob_name, "password_form": form, "kdf": digest,
                          "plaintext_length": len(plain), "plaintext_sha256": sha(plain).hex()}
                padding.append(record)
                for reading, key in plaintext_readings(plain).items():
                    lock_hits.extend({**record, "reading": reading, **hit}
                                     for hit in gate(key, targets))
    return {"direct_hits": direct, "lock_hits": lock_hits, "padding_only_events": padding}


def primary_blobs() -> dict[str, bytes]:
    html = (ROOT / "raw/web/live/salphaseion/response.bin").read_text()
    textarea = re.findall(r"<textarea[^>]*>(.*?)</textarea>", html, re.S)[0]
    compact = "".join(textarea.split())
    # Token boundaries reproduced from the literal page, with the z at 958
    # restored inside the first Base64 line, not discarded as a separator.
    small = base64.b64decode(compact[895:959] + compact[999:1063], validate=True)
    p32 = base64.b64decode(
        "U2FsdGVkX1+0Wl49gnWTyiimluu7V3+vl7st0gUt9sWDzNLxDmlPMsDSiuW2a46z"
        "gKlIi8aaqY5gpJPPEzW1n9n3/26qs4zstWtPKF8Zs/BTNN4IiEh4qu18mdC0NAv4",
        validate=True)
    assert len(small) == len(p32) == 96
    assert small[8:16].hex() == "3ab585348552415d"
    assert p32[8:16].hex() == "b45a5e3d827593ca"
    return {"small": small, "p32": p32}
