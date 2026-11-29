"""C06 (Batch 003 / Experiment 075): small-blob / second-fragment branch.

Re-examines issue #108's contested two-typo correction and the adjacent
64-char Base64 fragment under the corrected SalPhaseIon region boundaries
(registry slice [195:765], fixed in 074/B09; blob regions live at tokens
895-1063 in experiments/sal_final_search/sal_regions.json, disjoint from
either TAIL window).

Arithmetic first: every combination of {A, z, B} considered is tabulated
with exact Base64-char counts, decoded byte counts and CT mod 16. Only
ONE combination is both block-aligned and justified -- A+z+B (128 chars
-> 96 bytes -> Salted__ + salt + 80 CT bytes) -- and only it is decrypted.
#108's literal concatenation A+B (127 chars -> 95 bytes -> 79 CT bytes,
79 % 16 = 15) is excluded-by-arithmetic; nothing is padded or invented
to force alignment.

Decrypt forms: only the established in-repo OpenSSL EVP forms
(scripts/reproduce_public_claims.py evp_bytes_to_key + AES-256-CBC;
password forms per experiments/sal_final_search/dual_oracle.py: per
candidate X, {sha256(X) hex, direct X} x EVP digest {sha256, md5}).
Candidates (3): "causality"; the five-token concatenation (#108's
five-token password, first five tokens in FINAL_SOLUTION.md order, no
separator -- a labelled interpretation); the seven-token concatenation
in documented order (sal_final_search.py concat_order).
3 x 2 x 2 = 12 attempts, all on A+z+B.

Gates: PKCS#7 padding validity, then the repo structured-plaintext
scoring (A09 scorer copied from
experiments/073-positional-decoder-2026-11-29/scripts/a09_controls.py),
then -- for any produced plaintext -- the prize gate on the dual-oracle
readings {sha256(pt), first-32, last-32, sha256(first-64)} via the 074
verified oracle ONLY (imported by path; no local EC implementation).

Positive controls (any failure exits non-zero):
  * captured A[18] == 'J' and A[51] == 's' (0-based indices), i.e. the
    FINAL_SOLUTION.md record; applying #108's substitutions is a no-op;
  * AES control: the Phase-2 blob (raw/web/live/phase2/response.bin)
    decrypts under the established form (password = sha256("causality")
    hex, EVP-SHA256) to a plaintext whose head contains "The ironic"
    (the reproduce_public_claims.py Claim-2 check);
  * oracle_verified.self_check() all_pass;
  * A == experiments/003-salphaseion/small_blob.b64 (stripped) and
    decode(A) == small_blob.bin == small_blob_fixed.bin, and
    A+z+B == the BLOB128 region raw.

Writes results/c06_smallblob_fragment_report.json and prints a one-line
summary. No network. Run only in CI.
"""

from __future__ import annotations

import base64
import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
EXP075 = ROOT / "experiments" / "075-digitstream-blobs-2026-11-29"
REGIONS_JSON = ROOT / "experiments" / "sal_final_search" / "sal_regions.json"
SMALL_B64 = ROOT / "experiments" / "003-salphaseion" / "small_blob.b64"
SMALL_BIN = ROOT / "experiments" / "003-salphaseion" / "small_blob.bin"
SMALL_FIXED = ROOT / "experiments" / "003-salphaseion" / "small_blob_fixed.bin"
PHASE2_HTML = ROOT / "raw" / "web" / "live" / "phase2" / "response.bin"
ORACLE_DIR = ROOT / "experiments" / "074-oracle-recheck-2026-11-29" / "scripts"
OUT = EXP075 / "results" / "c06_smallblob_fragment_report.json"

TARGETS = (
    "1GSMG1JC9wtdSwfwApgj2xcmJPAwx7prBe",
    "17ucy1K9ZUAaoY6JVtM932W9jUp5LXfyHa",
)

TOKENS_FINAL_ORDER = [
    "matrixsumlist", "enter", "lastwordsbeforearchichoice", "thispassword",
    "matrixsumlist", "yourlastcommand", "secondanswer",
]

sys.path.insert(0, str(ORACLE_DIR))
import oracle_verified  # noqa: E402  (only permitted derivation path)

from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes  # noqa: E402


# ---------------------------------------------------------------------------
# Established OpenSSL EVP forms, copied from scripts/reproduce_public_claims.py
# ---------------------------------------------------------------------------

def evp_bytes_to_key(password: bytes, salt: bytes, digest: str = "sha256"):
    d = b""
    block = b""
    while len(d) < 48:
        h = hashlib.new(digest)
        h.update(block + password + salt)
        block = h.digest()
        d += block
    return d[:32], d[32:48]


def aes_cbc_decrypt(key: bytes, iv: bytes, ciphertext: bytes) -> bytes:
    decryptor = Cipher(algorithms.AES(key), modes.CBC(iv)).decryptor()
    return decryptor.update(ciphertext) + decryptor.finalize()


def openssl_decrypt_raw(raw: bytes, password: bytes, digest: str) -> bytes:
    if raw[:8] != b"Salted__":
        raise ValueError("not an OpenSSL Salted__ blob")
    salt = raw[8:16]
    key, iv = evp_bytes_to_key(password, salt, digest=digest)
    return aes_cbc_decrypt(key, iv, raw[16:])


def pkcs7_unpad(data: bytes):
    if not data or len(data) % 16 != 0:
        return None
    pad = data[-1]
    if pad < 1 or pad > 16 or data[-pad:] != bytes([pad]) * pad:
        return None
    return data[:-pad]


# ---------------------------------------------------------------------------
# Structured-plaintext scorer, copied from 073 a09_controls.py (scoring half)
# ---------------------------------------------------------------------------

COMMON_WORDS = sorted({
    "THE", "AND", "FOR", "ARE", "BUT", "NOT", "YOU", "ALL", "ANY", "CAN",
    "HAD", "HER", "WAS", "ONE", "OUR", "OUT", "HAS", "HIS", "HOW", "MAN",
    "NEW", "NOW", "OLD", "SEE", "TWO", "WAY", "WHO", "DID", "ITS", "LET",
    "PUT", "SAY", "SHE", "TOO", "USE", "THAT", "WITH", "HAVE", "THIS",
    "WILL", "YOUR", "FROM", "THEY", "KNOW", "WANT", "BEEN", "GOOD", "MUCH",
    "SOME", "TIME", "VERY", "WHEN", "COME", "HERE", "JUST", "LIKE", "LONG",
    "MAKE", "MANY", "MORE", "ONLY", "OVER", "SUCH", "TAKE", "THAN", "THEM",
    "WELL", "WERE", "WHAT", "YEAR", "WORK", "BACK", "CALL", "FIRST", "WORLD",
    "EVEN", "FIND", "GIVE", "HOUSE", "LARGE", "LEARN", "NEVER", "OTHER",
    "PLACE", "POINT", "RIGHT", "SMALL", "SOUND", "SPELL", "STILL", "STUDY",
    "THOSE", "THERE", "THESE", "THINK", "THREE", "WATER", "WHERE", "WHICH",
    "WRITE", "WOULD", "ABOUT", "AFTER", "AGAIN", "BELOW", "COULD", "EVERY",
    "FIRST", "FOUND", "GREAT", "MIGHT", "MUSIC", "NIGHT", "LIGHT", "UNDER",
    "STORY", "WHILE", "BEGIN", "EARTH", "EYES", "FATHER", "FEET", "FOOD",
    "GROUP", "HANDS", "KIND", "LETTER", "MOTHER", "ONCE", "PAPER", "RIVER",
    "SCHOOL", "SEA", "SECOND", "SENTENCE", "SOMETHING", "THOUGHT", "TOGETHER",
    "WHITE", "CHILDREN", "EXAMPLE", "IMPORTANT", "MOUNTAIN", "QUESTION",
    "ANSWER", "DIFFERENT", "FOLLOW", "PICTURE", "PRIVATE", "KEY", "SEED",
    "BITCOIN", "SECRET", "ADDRESS", "TAKE", "PLANTED", "BRAIN", "WALLET",
}, key=len, reverse=True)

STRUCTURED_COVERAGE_THRESHOLD = 0.65
STRUCTURED_MIN_LENGTH = 128


def structured_score(text: str) -> dict:
    from collections import Counter
    t = "".join(ch for ch in text.upper() if "A" <= ch <= "Z")
    covered = 0
    i = 0
    while i < len(t):
        hit = 0
        for w in COMMON_WORDS:
            if t.startswith(w, i):
                hit = len(w)
                break
        if hit:
            covered += hit
            i += hit
        else:
            i += 1
    coverage = covered / len(t) if t else 0.0
    top = Counter(t).most_common(1)[0][1] / len(t) if t else 1.0
    return {
        "scored_length": len(t),
        "covered_chars": covered,
        "coverage": coverage,
        "max_char_fraction": top,
        "threshold_coverage": STRUCTURED_COVERAGE_THRESHOLD,
        "threshold_min_length": STRUCTURED_MIN_LENGTH,
        "passes_scoring_half_only": bool(
            len(t) >= STRUCTURED_MIN_LENGTH
            and coverage >= STRUCTURED_COVERAGE_THRESHOLD
            and top <= 0.25),
    }


# ---------------------------------------------------------------------------
# Base64 arithmetic helpers (no invented padding for testing: decoding for
# the arithmetic table uses only the standard trailing-'=' completion that
# defines the byte count of a mod-4 != 1 fragment; excluded combinations
# are never decrypted)
# ---------------------------------------------------------------------------

def b64_decoded_len_and_bytes(s: str):
    if len(s) % 4 == 1:
        return None, None
    padded = s + "=" * (-len(s) % 4)
    raw = base64.b64decode(padded)
    return len(raw), raw


def arithmetic_row(label: str, s: str, verdict: str, why: str) -> dict:
    n, raw = b64_decoded_len_and_bytes(s)
    header = bool(raw) and raw[:8] == b"Salted__"
    ct = (n - 16) if (n is not None and header) else None
    return {
        "combination": label,
        "b64_chars": len(s),
        "b64_chars_mod4": len(s) % 4,
        "b64_sha256": hashlib.sha256(s.encode()).hexdigest(),
        "decoded_bytes": n,
        "salted_header": header,
        "salt_hex": raw[8:16].hex() if header else None,
        "ciphertext_bytes": ct,
        "ciphertext_mod16": (ct % 16) if ct is not None else None,
        "raw_bytes_if_no_header": n if (n is not None and not header) else None,
        "raw_mod16_if_no_header": (n % 16) if (n is not None and not header) else None,
        "verdict": verdict,
        "why": why,
    }


def main() -> int:
    regions_doc = json.loads(REGIONS_JSON.read_text())
    regions = {r["region_id"]: r for r in regions_doc["meta"]["regions"]}
    A = regions["R3B64A_63"]["raw"]
    Z = regions["ZBLOB958"]["raw"]
    B = regions["R4B64B_64"]["raw"]
    BLOB128 = regions["BLOB128"]["raw"]

    controls: dict = {}

    # --- Control: fragment identity vs experiments/003 artefacts ---
    small_b64_text = SMALL_B64.read_text().strip()
    _, a_raw = b64_decoded_len_and_bytes(A)
    controls["fragment_identity"] = {
        "A_equals_small_blob_b64": A == small_b64_text,
        "decode_A_equals_small_blob_bin": a_raw == SMALL_BIN.read_bytes(),
        "decode_A_equals_small_blob_fixed_bin": a_raw == SMALL_FIXED.read_bytes(),
        "A_plus_z_plus_B_equals_BLOB128_region": (A + Z + B) == BLOB128,
    }
    controls["fragment_identity"]["pass"] = all(
        v for v in controls["fragment_identity"].values() if isinstance(v, bool))

    # --- Positive control: #108 positions (FINAL_SOLUTION.md record) ---
    assert len(A) == 63 and len(B) == 64 and Z == "z"
    pos = {
        "index_18_char": A[18], "index_51_char": A[51],
        "expected_index_18": "J", "expected_index_51": "s",
        "note": "0-based indices, per dead_ends.md Dead End #1 wording",
    }
    pos["pass"] = A[18] == "J" and A[51] == "s"
    substituted = A[:18] + "J" + A[19:51] + "s" + A[52:]
    pos["substitution_is_noop"] = substituted == A
    pos["substituted_sha256_equals_original"] = (
        hashlib.sha256(substituted.encode()).hexdigest()
        == hashlib.sha256(A.encode()).hexdigest())
    controls["issue108_positions"] = pos

    # --- Control: oracle self-check ---
    oc = oracle_verified.self_check()
    controls["oracle_self_check"] = {"all_pass": oc["all_pass"]}

    # --- AES control: Phase-2 blob under the established form ---
    html = PHASE2_HTML.read_bytes().decode("utf-8", "replace")
    m = re.search(r"<textarea[^>]*>(.*?)</textarea>", html, re.S)
    phase2_blob = m.group(1).strip()
    phase2_raw = base64.b64decode(phase2_blob)
    pw_phase2 = hashlib.sha256(b"causality").hexdigest().encode("ascii")
    phase2_pt_padded = openssl_decrypt_raw(phase2_raw, pw_phase2, "sha256")
    phase2_pt = pkcs7_unpad(phase2_pt_padded)
    aes_control = {
        "form": "password=sha256('causality') hex, EVP-SHA256, AES-256-CBC",
        "padding_valid": phase2_pt is not None,
        "readable_prefix_match": bool(
            phase2_pt and "The ironic" in phase2_pt[:240].decode("utf-8", "replace")),
    }
    aes_control["pass"] = aes_control["padding_valid"] and aes_control["readable_prefix_match"]
    controls["aes_phase2_established_form"] = aes_control

    controls_pass = bool(
        controls["fragment_identity"]["pass"]
        and pos["pass"] and pos["substitution_is_noop"]
        and oc["all_pass"] and aes_control["pass"])

    # --- Exact arithmetic table ---
    rows = [
        arithmetic_row("A alone", A, "excluded-by-arithmetic",
                       "CT 31 bytes, 31 % 16 = 15: not block-aligned."),
        arithmetic_row("B alone", B, "excluded-by-form",
                       "48 raw bytes (48 % 16 = 0) but no Salted__ header/salt; "
                       "no established OpenSSL EVP Salted form applies; region "
                       "record classes B as a mid-blob chunk, not a standalone blob."),
        arithmetic_row("A+B (#108 literal concatenation)", A + B,
                       "excluded-by-arithmetic",
                       "CT 79 bytes, 79 % 16 = 15: not block-aligned. This is the "
                       "FINAL_SOLUTION.md / dead_ends.md #1 record."),
        arithmetic_row("A(#108-substituted)+B", substituted + B,
                       "excluded-by-arithmetic",
                       "Byte-identical to A+B (substitution is a no-op); CT 79, mod 15."),
        arithmetic_row("A+z (first 64-char line only)", A + Z,
                       "excluded-by-justification",
                       "CT 32 bytes, 32 % 16 = 0 (aligned), but no primary source "
                       "names the first wrapped line alone as a blob; the region "
                       "map defines the blob as A+z+B only."),
        arithmetic_row("z+B", Z + B, "excluded-by-arithmetic",
                       "65 Base64 chars, 65 % 4 = 1: invalid Base64 length, undecodable."),
        arithmetic_row("B+A (reversed)", B + A, "excluded-by-arithmetic",
                       "95 decoded bytes with no leading Salted__ header; nominal "
                       "CT 79, mod 15; also unjustified ordering."),
        arithmetic_row("A+z+B", A + Z + B, "INCLUDED-tested",
                       "128 chars -> 96 bytes -> Salted__ + salt + 80 CT bytes, "
                       "80 % 16 = 0. Justified by the corrected region boundaries: "
                       "ZBLOB958 is blob data, R4A40 'enter' is the encoded "
                       "64-column line break between the two 64-char lines."),
        arithmetic_row("A(#108-substituted)+z+B", substituted + Z + B,
                       "INCLUDED-same-object-as-A+z+B",
                       "Substitution no-op: byte-identical to A+z+B; counted once."),
    ]

    # --- Decrypt attempts on the single included combination ---
    _, blob_raw = b64_decoded_len_and_bytes(A + Z + B)
    candidates = {
        "causality": b"causality",
        "five_token_concat_first5_final_order": "".join(TOKENS_FINAL_ORDER[:5]).encode(),
        "seven_token_concat_order": "".join(TOKENS_FINAL_ORDER).encode(),
    }
    attempts = []
    padding_valid_count = 0
    plaintext_gate_passes = 0
    hits: list = []
    for cand_label, cand_bytes in candidates.items():
        forms = {
            "hexdigest": hashlib.sha256(cand_bytes).hexdigest().encode("ascii"),
            "direct": cand_bytes,
        }
        for form_label, password in forms.items():
            for digest in ("sha256", "md5"):
                padded = openssl_decrypt_raw(blob_raw, password, digest)
                pt = pkcs7_unpad(padded)
                rec = {
                    "candidate": cand_label,
                    "password_form": form_label,
                    "evp_digest": digest,
                    "padding_valid": pt is not None,
                }
                if pt is not None:
                    padding_valid_count += 1
                    rec["plaintext_length"] = len(pt)
                    rec["plaintext_sha256"] = hashlib.sha256(pt).hexdigest()
                    score = structured_score(pt.decode("utf-8", "replace"))
                    rec["structured_score"] = score
                    if score["passes_scoring_half_only"]:
                        plaintext_gate_passes += 1
                    # Prize gate: dual-oracle readings via oracle_verified only.
                    readings = {"sha256(pt)": hashlib.sha256(pt).digest()}
                    if len(pt) >= 32:
                        readings["first32"] = pt[:32]
                        readings["last32"] = pt[-32:]
                    if len(pt) >= 64:
                        readings["sha256(first64)"] = hashlib.sha256(pt[:64]).digest()
                    gate = []
                    for rlabel, material in readings.items():
                        entry = {"reading": rlabel, "valid_scalar": oracle_verified.is_valid_scalar(material)}
                        if entry["valid_scalar"]:
                            addrs = oracle_verified.addresses_from_material(material)
                            entry["addresses"] = addrs
                            for ser, addr in addrs.items():
                                if addr in TARGETS:
                                    hits.append({
                                        "form": f"A+z+B/{cand_label}/{form_label}/{digest}/{rlabel}",
                                        "address": addr, "serialization": ser})
                        gate.append(entry)
                    rec["prize_gate"] = gate
                attempts.append(rec)

    report = {
        "agent": "C06",
        "experiment": "075-digitstream-blobs-2026-11-29",
        "assignment": "small-blob / second-fragment branch; issue #108 re-examination "
                      "under corrected [195:765]-era region boundaries",
        "targets": list(TARGETS),
        "controls": controls,
        "controls_pass": controls_pass,
        "arithmetic_table": rows,
        "corrected_boundaries_note": (
            "The [194:764]->[195:765] slice fix moves the TAIL570 window +1 at both "
            "ends (length 570 either way); blob regions at tokens 895-1063 are "
            "disjoint from either window, so fragment boundaries/lengths/hashes are "
            "unchanged. FINAL_SOLUTION.md's 79-CT-byte statement holds only for the "
            "wrong assembly A+B; the region-map assembly A+z+B is block-aligned."),
        "issue108_verdict": (
            "Unchanged: substitutions already present (no-op); literal A+B assembly "
            "excluded-by-arithmetic (79 CT bytes, mod 16 = 15); claimed 79-byte "
            "plaintext / K_C1 / K_C2 / E_C not reproduced."),
        "decrypt_attempts": attempts,
        "counts": {
            "combinations_tabulated": len(rows),
            "combinations_tested": 1,
            "decrypt_attempts": len(attempts),
            "padding_valid": padding_valid_count,
            "plaintext_gate_passes": plaintext_gate_passes,
            "prize_hits": len(hits),
        },
        "hits": hits,
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")

    print(
        "C06 small-blob: controls_pass={cp} combos={c} tested=1 attempts={a} "
        "padding_valid={p} gate_passes={g} hits={h}".format(
            cp=controls_pass, c=len(rows), a=len(attempts),
            p=padding_valid_count, g=plaintext_gate_passes, h=len(hits)))
    return 0 if controls_pass else 1


if __name__ == "__main__":
    raise SystemExit(main())
