"""C09 controls for the C04/C05 method families (Batch 003 / Exp 075).

CI-only by programme rule (no local execution by design). C04/C05 are
written in parallel, so this harness deliberately does NOT import or
read their files. It implements reference versions of the two method
families named in PROTOCOL.md, on synthetic planted material only:

  C04 family -- digit streams as decryption material for OpenSSL-format
      AES-256-CBC blobs, passwords/keys via the sha256 / EVP forms
      already established in-repo (FINAL_SOLUTION.md Phase 2;
      scripts/reproduce_public_claims.py openssl_blob_decrypt;
      scripts/crypto_vectors.py EVP style).
  C05 family -- digit streams positional vs blobs: XOR at position 0
      only (no fitted offsets), judged by the repo's structured-
      plaintext scoring.

Controls (design + pass criteria in agents/C09.md):

  1. aes_planted: an OpenSSL Salted__ blob, encrypted in-script with a
     password derived from a synthetic digit-stream-style string via
     EVP-SHA256, must decrypt through the C04-style recovery path to
     the planted plaintext EXACTLY, with valid PKCS#7 padding, and the
     recovered plaintext must pass the plaintext gate.
  2. xor_planted: a blob XORed with a digit-stream-style keystream at
     position 0 must recover through the C05-style path to the planted
     plaintext EXACTLY, and pass the gate.
  3. Negative controls (the ONLY offset deviations in this probe, as
     assigned): the same recoveries shifted by one byte/position must
     FAIL the plaintext gate. If a shifted recovery passes the gate,
     that control records pass=False -- honestly, never re-tuned.

  Auxiliary: evp_known_vector reproduces the in-repo EVP-MD5 known
  answer from scripts/crypto_vectors.py, guarding the KDF itself.

Plaintext gate: copied verbatim from 073 A04
(experiments/073-positional-decoder-2026-11-29/scripts/
a04_selector_shift.py, score_output; re-evaluated unchanged by 074 B04):
30 fixed English digraphs, digraph_count >= 40 AND
0.35 <= vowel_ratio <= 0.50. A04's scorer presupposes 256-char A-Z
inputs, so the byte-level wrapper below enforces exactly that
presupposition (length 256, all bytes A-Z) and adds no new thresholds.

ALL planted material is synthetic and worthless by construction: fixed
test vectors stated in agents/C09.md, never real candidate material.

Hygiene: the JSON report carries hashes/counts/scores only. No EC
implementation and no address derivation (none is needed, so
oracle_verified is not imported). No network. Exit code is 1 if ANY
control fails, per the C09 assignment.
"""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes

HERE = Path(__file__).resolve().parent
EXPERIMENT = HERE.parent
RESULTS_DIR = EXPERIMENT / "results"
RESULTS_PATH = RESULTS_DIR / "c09_blob_controls_report.json"

# ---------------------------------------------------------------------------
# Fixed planted material (synthetic, worthless by construction).
# ---------------------------------------------------------------------------

# 256-char A-Z plaintext: "ANOTHER" repeated, truncated. Gate arithmetic
# by construction: 4 gate digraphs (AN, TH, HE, ER) per 7-char period,
# vowels A/O/E = 110/256 = 0.4297. See agents/C09.md.
PLAINTEXT = (b"ANOTHER" * 37)[:256]

DIGIT_STREAM_LEN = 570
DIGIT_STREAM_TAG = b"C09-DIGITSTREAM-v1"

SALT = b"C09SALT!"  # fixed 8-byte OpenSSL salt, stated in agents/C09.md

# C05 control vehicle: period-2 digit stream "09" repeated (256 bytes).
# Neighbouring digits always satisfy 0x30 XOR 0x39 = 0x09, which makes
# the shifted-by-one negative outcome provable. See agents/C09.md.
XOR_KEYSTREAM = b"09" * 128

# ---------------------------------------------------------------------------
# Plaintext gate -- A04 score_output, copied verbatim in substance.
# ---------------------------------------------------------------------------

ENGLISH_DIGRAPHS = {
    "TH", "HE", "IN", "ER", "AN", "RE", "ON", "AT", "EN", "ND",
    "TI", "ES", "OR", "TE", "OF", "ED", "IS", "IT", "AL", "AR",
    "ST", "TO", "NT", "NG", "SE", "HA", "AS", "OU", "IO", "LE",
}
VOWELS = set("AEIOU")
DIGRAPH_GATE_MIN = 40
VOWEL_RATIO_GATE_MIN = 0.35
VOWEL_RATIO_GATE_MAX = 0.50
GATE_LENGTH = 256  # A04's native input length; a presupposition, not a threshold


def score_output(output: str) -> dict:
    """A04's pre-registered scorer, unchanged."""
    digraph_count = sum(
        1 for i in range(len(output) - 1)
        if output[i:i + 2] in ENGLISH_DIGRAPHS
    )
    vowel_count = sum(1 for ch in output if ch in VOWELS)
    vowel_ratio = vowel_count / len(output)
    return {
        "digraph_count": digraph_count,
        "vowel_count": vowel_count,
        "vowel_ratio": vowel_ratio,
        "passes_plaintext_score_gate": bool(
            digraph_count >= DIGRAPH_GATE_MIN
            and VOWEL_RATIO_GATE_MIN <= vowel_ratio <= VOWEL_RATIO_GATE_MAX
        ),
    }


def gate_on_bytes(data: bytes) -> dict:
    """Byte-level gate: A04's presuppositions, then A04's scorer.

    Passes iff data is exactly GATE_LENGTH bytes, all in A-Z, and
    score_output passes. Every other outcome is a recorded failure
    with its reason -- never an exception escaping this function.
    """
    result = {
        "length": len(data),
        "non_a_z_count": sum(1 for b in data if not 65 <= b <= 90),
        "score": None,
        "passes_gate": False,
        "failure_reason": None,
    }
    if len(data) != GATE_LENGTH:
        result["failure_reason"] = "length != 256 (A04 presupposition)"
        return result
    if result["non_a_z_count"]:
        result["failure_reason"] = "bytes outside A-Z (A04 presupposition)"
        return result
    result["score"] = score_output(data.decode("ascii"))
    result["passes_gate"] = result["score"]["passes_plaintext_score_gate"]
    if not result["passes_gate"]:
        result["failure_reason"] = "digraph/vowel score below A04 gate"
    return result


# ---------------------------------------------------------------------------
# Crypto helpers -- in-repo control style (scripts/crypto_vectors.py and
# scripts/reproduce_public_claims.py), re-implemented here so this probe
# is standalone under the CI script glob.
# ---------------------------------------------------------------------------

def evp_bytes_to_key(password: bytes, salt: bytes, key_len: int = 32,
                     iv_len: int = 16, digest: str = "md5") -> tuple[bytes, bytes]:
    d = b""
    block = b""
    while len(d) < key_len + iv_len:
        h = hashlib.new(digest)
        h.update(block + password + salt)
        block = h.digest()
        d += block
    return d[:key_len], d[key_len:key_len + iv_len]


def aes_cbc_encrypt(key: bytes, iv: bytes, padded: bytes) -> bytes:
    encryptor = Cipher(algorithms.AES(key), modes.CBC(iv)).encryptor()
    return encryptor.update(padded) + encryptor.finalize()


def aes_cbc_decrypt(key: bytes, iv: bytes, ciphertext: bytes) -> bytes:
    decryptor = Cipher(algorithms.AES(key), modes.CBC(iv)).decryptor()
    return decryptor.update(ciphertext) + decryptor.finalize()


def pkcs7_pad(data: bytes, block: int = 16) -> bytes:
    n = block - (len(data) % block)
    return data + bytes([n]) * n


def pkcs7_unpad(padded: bytes, block: int = 16) -> bytes:
    """Validate and strip PKCS#7 padding; raise ValueError if invalid."""
    if not padded or len(padded) % block:
        raise ValueError("padded length not a positive multiple of block size")
    n = padded[-1]
    if n < 1 or n > block or padded[-n:] != bytes([n]) * n:
        raise ValueError("invalid PKCS#7 padding")
    return padded[:-n]


def openssl_blob_encrypt(plaintext: bytes, password: bytes,
                         salt: bytes) -> bytes:
    key, iv = evp_bytes_to_key(password, salt, digest="sha256")
    return b"Salted__" + salt + aes_cbc_encrypt(key, iv, pkcs7_pad(plaintext))


def openssl_blob_decrypt(blob: bytes, password: bytes,
                         digest: str = "sha256") -> bytes:
    """C04-style recovery path, mirroring reproduce_public_claims.py."""
    if blob[:8] != b"Salted__":
        raise ValueError("not an OpenSSL Salted__ blob")
    salt = blob[8:16]
    key, iv = evp_bytes_to_key(password, salt, digest=digest)
    return pkcs7_unpad(aes_cbc_decrypt(key, iv, blob[16:]))


# ---------------------------------------------------------------------------
# Synthetic digit-stream-style string (deterministic, formula-generated).
# ---------------------------------------------------------------------------

def digit_stream() -> str:
    digits = []
    for i in range(DIGIT_STREAM_LEN):
        h = hashlib.sha256(DIGIT_STREAM_TAG + i.to_bytes(2, "big")).digest()
        digits.append(str(h[0] % 10))
    return "".join(digits)


def password_from_digits(digits: str) -> bytes:
    """Phase-2 password shape: sha256(<material>) hex, as ASCII bytes."""
    return hashlib.sha256(digits.encode("ascii")).hexdigest().encode("ascii")


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


# ---------------------------------------------------------------------------
# Controls. Each returns a dict whose "pass" boolean is the verdict;
# failures are recorded as data (with the exception type where a
# recovery raised), never hidden and never re-parameterised.
# ---------------------------------------------------------------------------

def attempt_gate(recover_fn) -> dict:
    """Run a recovery callable; return its gate outcome as data.

    A recovery that raises (bad header, bad padding, bad length) has
    produced no structured plaintext, so it fails the gate; the
    exception is recorded as the failure mode.
    """
    try:
        recovered = recover_fn()
    except Exception as exc:  # recorded, not raised
        return {
            "recovered": None,
            "gate": None,
            "passes_gate": False,
            "failure_mode": f"{type(exc).__name__}: {exc}",
        }
    gate = gate_on_bytes(recovered)
    return {
        "recovered": recovered,
        "gate": gate,
        "passes_gate": gate["passes_gate"],
        "failure_mode": gate["failure_reason"],
    }


def control_evp_known_vector() -> dict:
    """Auxiliary KDF guard: in-repo vector from scripts/crypto_vectors.py."""
    key, iv = evp_bytes_to_key(b"password", b"salt" * 2, digest="md5")
    expected = (
        "fdbdf3419fff98bdb0241390f62a9db35f4aba29d77566377997314ebfc709f20"
        "b5ca7b1081f94b1ac12e3c8ba87d05a"
    )
    return {
        "pass": (key + iv).hex() == expected,
        "source": "scripts/crypto_vectors.py evp_md5_key known-answer control",
    }


def controls_section() -> dict:
    digits = digit_stream()
    password = password_from_digits(digits)
    blob = openssl_blob_encrypt(PLAINTEXT, password, SALT)
    xor_blob = bytes(p ^ k for p, k in zip(PLAINTEXT, XOR_KEYSTREAM))

    controls: dict = {}

    # -- Auxiliary KDF known-answer control -------------------------------
    controls["evp_known_vector"] = control_evp_known_vector()

    # -- Control 1: planted AES-256-CBC blob (C04 family) -----------------
    aes_attempt = attempt_gate(lambda: openssl_blob_decrypt(blob, password))
    aes_recovered = aes_attempt["recovered"]
    controls["aes_planted"] = {
        "pass": bool(
            aes_recovered is not None
            and aes_recovered == PLAINTEXT
            and aes_attempt["passes_gate"]
        ),
        "recovered_exactly": aes_recovered == PLAINTEXT,
        "recovered_sha256": sha256_hex(aes_recovered)
        if aes_recovered is not None else None,
        "planted_sha256": sha256_hex(PLAINTEXT),
        "gate": aes_attempt["gate"],
        "failure_mode": aes_attempt["failure_mode"],
        "blob_length": len(blob),
        "blob_sha256": sha256_hex(blob),
    }

    # -- Control 2: planted XOR stream (C05 family) -----------------------
    xor_recovered = bytes(c ^ k for c, k in zip(xor_blob, XOR_KEYSTREAM))
    xor_gate = gate_on_bytes(xor_recovered)
    controls["xor_planted"] = {
        "pass": bool(xor_recovered == PLAINTEXT and xor_gate["passes_gate"]),
        "recovered_exactly": xor_recovered == PLAINTEXT,
        "recovered_sha256": sha256_hex(xor_recovered),
        "planted_sha256": sha256_hex(PLAINTEXT),
        "gate": xor_gate,
        "blob_length": len(xor_blob),
        "blob_sha256": sha256_hex(xor_blob),
    }

    # -- Control 3a: AES negative, password shifted by one digit ----------
    shifted_password = password_from_digits(digits[1:])
    neg_a = attempt_gate(
        lambda: openssl_blob_decrypt(blob, shifted_password))
    controls["neg_aes_password_shifted_by_one_digit"] = {
        # Passes iff the shifted recovery FAILS the gate.
        "pass": not neg_a["passes_gate"],
        "shifted_recovery_passes_gate": neg_a["passes_gate"],
        "shifted_recovery_exact": neg_a["recovered"] == PLAINTEXT,
        "gate": neg_a["gate"],
        "failure_mode": neg_a["failure_mode"],
    }

    # -- Control 3b: AES negative, blob shifted by one byte ---------------
    neg_b = attempt_gate(lambda: openssl_blob_decrypt(blob[1:], password))
    controls["neg_aes_blob_shifted_by_one_byte"] = {
        "pass": not neg_b["passes_gate"],
        "shifted_recovery_passes_gate": neg_b["passes_gate"],
        "shifted_recovery_exact": neg_b["recovered"] == PLAINTEXT,
        "gate": neg_b["gate"],
        "failure_mode": neg_b["failure_mode"],
    }

    # -- Control 3c: XOR negative, keystream shifted by one position ------
    shifted_keystream = XOR_KEYSTREAM[1:] + XOR_KEYSTREAM[:1]
    neg_c_recovered = bytes(
        c ^ k for c, k in zip(xor_blob, shifted_keystream))
    neg_c_gate = gate_on_bytes(neg_c_recovered)
    controls["neg_xor_keystream_shifted_by_one_position"] = {
        "pass": not neg_c_gate["passes_gate"],
        "shifted_recovery_passes_gate": neg_c_gate["passes_gate"],
        "shifted_recovery_exact": neg_c_recovered == PLAINTEXT,
        "gate": neg_c_gate,
        "failure_mode": neg_c_gate["failure_reason"],
        "expected_uniform_delta": "0x09 (0x30 XOR 0x39, incl. wrap position)",
    }

    return {
        "construction": {
            "synthetic_and_worthless_by_construction": True,
            "plaintext_length": len(PLAINTEXT),
            "plaintext_sha256": sha256_hex(PLAINTEXT),
            "digit_stream_length": len(digits),
            "digit_stream_sha256": sha256_hex(digits.encode("ascii")),
            "password_form": "sha256(digit_stream) hex, ASCII bytes",
            "salt_hex": SALT.hex(),
            "evp_form": "EVP_BytesToKey, digest sha256, key 32 + IV 16",
            "blob_form": "OpenSSL Salted__ || salt || AES-256-CBC/PKCS#7",
            "xor_keystream_form": "period-2 digit stream '09' repeated, "
                                  "position 0 aligned",
            "gate_source": "073 A04 score_output (30 digraphs, min 40, "
                           "vowel ratio 0.35-0.50), byte wrapper enforcing "
                           "its 256-char A-Z presupposition",
        },
        "controls": controls,
    }


# ---------------------------------------------------------------------------
# Main.
# ---------------------------------------------------------------------------

def main() -> int:
    section = controls_section()
    controls = section["controls"]
    all_pass = all(c["pass"] for c in controls.values())
    report = {
        "agent": "C09",
        "experiment": "075-digitstream-blobs-2026-11-29",
        "task": "controls for C04 (AES/EVP digit-derived password) and "
                "C05 (position-0 XOR digit stream) method families, "
                "incl. shift-by-one negative controls",
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "construction": section["construction"],
        "controls": controls,
        "overall": {"all_pass": bool(all_pass)},
    }
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    RESULTS_PATH.write_text(json.dumps(report, indent=2) + "\n")
    print(
        "C09 blob controls: aes_planted={aes} xor_planted={xor} "
        "neg_aes_password_shift={na} neg_aes_blob_shift={nb} "
        "neg_xor_shift={nc} evp_vector={evp} all_pass={allp} -> {path}".format(
            aes=controls["aes_planted"]["pass"],
            xor=controls["xor_planted"]["pass"],
            na=controls["neg_aes_password_shifted_by_one_digit"]["pass"],
            nb=controls["neg_aes_blob_shifted_by_one_byte"]["pass"],
            nc=controls["neg_xor_keystream_shifted_by_one_position"]["pass"],
            evp=controls["evp_known_vector"]["pass"],
            allp=all_pass,
            path=RESULTS_PATH,
        )
    )
    return 0 if all_pass else 1


if __name__ == "__main__":
    raise SystemExit(main())
