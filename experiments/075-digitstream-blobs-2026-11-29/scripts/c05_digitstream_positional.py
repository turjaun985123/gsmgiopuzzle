"""C05 (Batch 003 / Experiment 075): digit streams positional vs blobs.

Combines LEAD91 / TAIL570 (SalPhaseIon compact[0:91] / compact[195:765],
re-derived from the primary capture and cross-checked against
experiments/sal_final_search/sal_regions.json) with the final encrypted
blobs at POSITION 0 ONLY -- no fitted offsets, ever -- under the declared
encodings / operations / forms in agents/C05.md:

  blobs 8 x streams 2 x encodings 5 x ops 4 (xor/add/sub/interleave)
  x forms 2 (cyclic/truncated) = 640 combination outputs.

Gates per output:
  * plaintext gate = the repo's structured-plaintext scoring, copied
    verbatim from experiments/073-.../scripts/a09_controls.py
    (structured_score; coverage >= 0.65 over >= 128 scored chars,
    no char > 25%). C05 records the scoring half; the full program gate
    additionally requires A09's shuffle-max conditions (C09 domain).
  * prize gate = any output interpretable as a 32-byte scalar (the
    output itself when exactly 32 bytes, and sha256(output) always) is
    checked ONLY via oracle_verified.py (074), imported by file path.
    This probe contains NO local EC implementation and NO fallback
    derivation; if the oracle cannot be imported it fails loudly.

Controls (asserted in-script, recorded in the JSON):
  * oracle k=1 control (both serializations);
  * planted XOR control: a known structured plaintext XORed with the
    TAIL570 numeric_a1 keystream (cyclic, position 0) must be recovered
    EXACTLY by this probe's own xor/cyclic code path and pass the
    scoring half;
  * negative control: the same planted blob with the keystream shifted
    by one position (control only, never a candidate) must NOT recover
    the plaintext and must NOT pass the scoring half.

Writes results/c05_digitstream_positional_report.json and prints a
one-line summary. Deterministic (no timestamps, no randomness).
Candidate secrets: hashes/counts only; hit records carry form +
address + serialization only. No network. Run only in CI.
"""

from __future__ import annotations

import base64
import hashlib
import importlib.util
import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]  # repo root
EXP_DIR = Path(__file__).resolve().parents[1]  # experiments/075-...
OUT = EXP_DIR / "results" / "c05_digitstream_positional_report.json"

PRIMARY = ROOT / "raw/web/live/salphaseion/response.bin"
REGIONS = ROOT / "experiments/sal_final_search/sal_regions.json"
ORACLE_PATH = (
    ROOT
    / "experiments/074-oracle-recheck-2026-11-29/scripts/oracle_verified.py"
)
PHASE3_BLOB_TXT = (
    ROOT
    / "raw/github/Naddiseo-gsmgio-5btc-puzzle/working"
    / "phase3-assets/phase3.2-aes.txt"
)
TEXTAREA1_TXT = ROOT / "derived/transcriptions/salphaseion/textarea_1.txt"

TARGETS = (
    "1GSMG1JC9wtdSwfwApgj2xcmJPAwx7prBe",
    "17ucy1K9ZUAaoY6JVtM932W9jUp5LXfyHa",
)
CONTROL_ADDRESSES = {
    True: "1BgGZ9tcN4rm9KBzDn7KprQz87SZ26SAMH",  # compressed
    False: "1EHNa6Q4Jz2uvNExL497mE43ikXhwF6kZm",  # uncompressed
}


def fail(msg: str) -> None:
    raise SystemExit(f"C05 FAIL: {msg}")


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


# ---------------------------------------------------------------------------
# Verified oracle -- the ONLY permitted derivation path (import by path).
# ---------------------------------------------------------------------------


def load_oracle():
    if not ORACLE_PATH.is_file():
        fail(f"missing verified oracle: {ORACLE_PATH}")
    spec = importlib.util.spec_from_file_location("oracle_verified", ORACLE_PATH)
    if spec is None or spec.loader is None:
        fail(f"cannot build import spec for oracle: {ORACLE_PATH}")
    module = importlib.util.module_from_spec(spec)
    sys.modules["oracle_verified"] = module
    spec.loader.exec_module(module)
    for name in ("is_valid_scalar", "addresses_from_material", "address_from_scalar"):
        if not callable(getattr(module, name, None)):
            fail(f"oracle_verified lacks callable {name}")
    return module


ORACLE = load_oracle()

# ---------------------------------------------------------------------------
# Structured-plaintext scorer -- copied verbatim from
# experiments/073-positional-decoder-2026-11-29/scripts/a09_controls.py
# (COMMON_WORDS / STRUCTURED_* / structured_score; A09.md section (d)).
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
    """Greedy longest-match word coverage of the upper-cased text."""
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
        "note": ("Scoring half only. Full plaintext gate also requires the "
                 "shuffle-max condition and planted/inverse pass (A09.md d)."),
    }


# ---------------------------------------------------------------------------
# Digit streams -- re-derived from primary, cross-checked vs registry
# (same discipline as 073 A07 / 074 B06).
# ---------------------------------------------------------------------------

STREAM_SLICES = {"LEAD91": (0, 91), "TAIL570": (195, 765)}
STREAM_ALPHABET = set("abcdefghi")

MAPPINGS = {
    "a1": {ch: i + 1 for i, ch in enumerate("abcdefghi")},
    "square106": {ch: i for i, ch in enumerate("dbifhcega")},
}


def rederive_digit_streams() -> dict[str, str]:
    if not PRIMARY.is_file():
        fail(f"missing primary capture: {PRIMARY}")
    if not REGIONS.is_file():
        fail(f"missing authoritative region map: {REGIONS}")
    html = PRIMARY.read_bytes().decode("utf-8", "replace")
    match = re.search(r"<textarea[^>]*>(.*?)</textarea>", html, re.S)
    if not match:
        fail("no <textarea> found in primary SalPhaseIon capture")
    compact = "".join(match.group(1).split())
    if len(compact) != 1075:
        fail(f"compact SalPhaseIon stream length {len(compact)} != 1075")

    registry = json.loads(REGIONS.read_text(encoding="utf-8"))
    regions = {r["region_id"]: r for r in registry["meta"]["regions"]}

    streams: dict[str, str] = {}
    for name, (start, end) in STREAM_SLICES.items():
        stream = compact[start:end]
        entry = regions.get(name)
        if entry is None:
            fail(f"region {name} absent from sal_regions.json")
        if entry.get("kind") != "digit stream (unsolved)":
            fail(f"region {name} kind is {entry.get('kind')!r}")
        if len(stream) != end - start or entry.get("length") != len(stream):
            fail(f"{name}: length mismatch")
        if set(stream) - STREAM_ALPHABET:
            fail(f"{name}: characters outside a-i alphabet")
        if entry.get("raw") != stream:
            fail(f"{name}: primary slice != sal_regions.json raw string")
        if entry.get("sha256") != sha256_hex(stream.encode("ascii")):
            fail(f"{name}: primary slice sha256 != registry sha256")
        if (entry.get("token_start"), entry.get("token_end")) != (start, end):
            fail(f"{name}: registry offsets != declared slice {(start, end)}")
        streams[name] = stream
    return streams


def encode_stream(raw: str) -> dict[str, bytes]:
    """The 5 declared byte encodings (agents/C05.md)."""
    out: dict[str, bytes] = {}
    for enc_name, mapping_name in (
        ("ascii_digits_a1", "a1"),
        ("ascii_digits_square106", "square106"),
    ):
        mapping = MAPPINGS[mapping_name]
        out[enc_name] = "".join(str(mapping[ch]) for ch in raw).encode("ascii")
    for enc_name, mapping_name in (
        ("numeric_a1", "a1"),
        ("numeric_square106", "square106"),
    ):
        mapping = MAPPINGS[mapping_name]
        out[enc_name] = bytes(mapping[ch] for ch in raw)
    out["raw_compact"] = raw.encode("ascii")
    return out


ENCODING_NAMES = (
    "ascii_digits_a1",
    "ascii_digits_square106",
    "numeric_a1",
    "numeric_square106",
    "raw_compact",
)

# ---------------------------------------------------------------------------
# Blob set -- fixed up front (agents/C05.md); C03 inventories in parallel.
# ---------------------------------------------------------------------------


def _b64_decode(text: str, label: str) -> bytes:
    cleaned = "".join(text.split())
    # Standard padding completion only: the BLOB128 assembly string is
    # 127 chars (63 + 64 fragments; discoveries.md #108 note), i.e. one
    # '=' short of a multiple of 4. No characters are added or removed.
    cleaned += "=" * (-len(cleaned) % 4)
    try:
        return base64.b64decode(cleaned, validate=True)
    except Exception as exc:
        fail(f"{label}: base64 decode failed: {exc!r}")


def load_blobs() -> dict[str, bytes]:
    blobs: dict[str, bytes] = {}

    def from_file(label: str, rel: str) -> None:
        path = ROOT / rel
        if not path.is_file():
            fail(f"missing blob file for {label}: {rel}")
        blobs[label] = path.read_bytes()

    from_file("phase2_bin", "experiments/005-crypto-controls/phase2.bin")
    from_file("phase2_ct", "experiments/005-crypto-controls/phase2_ct.bin")
    from_file("cosmic_payload", "experiments/004-cosmic/cosmic_decrypted.bin")
    from_file("small_blob", "experiments/003-salphaseion/small_blob.bin")
    from_file(
        "small_blob_fixed", "experiments/003-salphaseion/small_blob_fixed.bin"
    )

    if not TEXTAREA1_TXT.is_file():
        fail(f"missing textarea_1 transcription: {TEXTAREA1_TXT}")
    blobs["cosmic_textarea1"] = _b64_decode(
        TEXTAREA1_TXT.read_text(encoding="utf-8", errors="replace"), "cosmic_textarea1"
    )

    registry = json.loads(REGIONS.read_text(encoding="utf-8"))
    blob128_text = registry.get("raws", {}).get("BLOB128")
    if not isinstance(blob128_text, str) or not blob128_text:
        fail("sal_regions.json raws.BLOB128 missing or empty")
    blobs["blob128_assembly"] = _b64_decode(blob128_text, "blob128_assembly")

    if not PHASE3_BLOB_TXT.is_file():
        fail(f"missing phase3 blob text: {PHASE3_BLOB_TXT}")
    blobs["phase3_blob"] = _b64_decode(
        PHASE3_BLOB_TXT.read_text(encoding="utf-8", errors="replace"), "phase3_blob"
    )

    if len(blobs) != 8:
        fail(f"blob set has {len(blobs)} entries, expected 8")
    for label, data in blobs.items():
        if not data:
            fail(f"blob {label} is empty")
    return blobs


BLOB_NAMES = (
    "phase2_bin",
    "phase2_ct",
    "cosmic_payload",
    "cosmic_textarea1",
    "small_blob",
    "small_blob_fixed",
    "blob128_assembly",
    "phase3_blob",
)

# ---------------------------------------------------------------------------
# Combination operations -- position 0 only, cyclic / truncated forms.
# ---------------------------------------------------------------------------

OP_NAMES = ("xor", "add", "sub", "interleave")
FORM_NAMES = ("cyclic", "truncated")


def align(stream: bytes, length: int, form: str) -> bytes:
    """Position-0 alignment. cyclic: repeat from 0 / truncate to length.
    truncated: prefix only, never repeated (length handled by caller)."""
    if form == "cyclic":
        if len(stream) >= length:
            return stream[:length]
        repeats = (length + len(stream) - 1) // len(stream)
        return (stream * repeats)[:length]
    if form == "truncated":
        return stream[:length]
    fail(f"unknown form {form!r}")


def combine(blob: bytes, stream: bytes, op: str, form: str) -> bytes:
    if op == "interleave":
        if form == "cyclic":
            s = align(stream, len(blob), "cyclic")
            out = bytearray(2 * len(blob))
            out[0::2] = s
            out[1::2] = blob
            return bytes(out)
        # truncated: interleave first min(|S|,|B|) pairs, append the
        # remainder of the longer side in order.
        n = min(len(stream), len(blob))
        out = bytearray()
        for i in range(n):
            out.append(stream[i])
            out.append(blob[i])
        if len(stream) > n:
            out.extend(stream[n:])
        elif len(blob) > n:
            out.extend(blob[n:])
        return bytes(out)
    if form == "cyclic":
        length = len(blob)
    else:  # truncated: overlapping prefix only
        length = min(len(stream), len(blob))
    s = align(stream, length, form)
    b = blob[:length]
    if op == "xor":
        return bytes(x ^ y for x, y in zip(b, s))
    if op == "add":
        return bytes((x + y) % 256 for x, y in zip(b, s))
    if op == "sub":
        return bytes((x - y) % 256 for x, y in zip(b, s))
    fail(f"unknown op {op!r}")


# ---------------------------------------------------------------------------
# Prize gate -- oracle_verified ONLY.
# ---------------------------------------------------------------------------


def prize_check(material: bytes, form_label: str, hits: list) -> dict:
    """Check one 32-byte material via the verified oracle, both
    serializations x both targets. Returns counts only (+ hit records)."""
    record = {"form": form_label, "valid_scalar": False, "checks": 0}
    if not ORACLE.is_valid_scalar(material):
        return record
    record["valid_scalar"] = True
    addresses = ORACLE.addresses_from_material(material)
    for serialization in ("compressed", "uncompressed"):
        record["checks"] += len(TARGETS)
        if addresses[serialization] in TARGETS:
            hits.append(
                {
                    "form": form_label,
                    "address": addresses[serialization],
                    "serialization": serialization,
                }
            )
    return record


# ---------------------------------------------------------------------------
# Controls
# ---------------------------------------------------------------------------

PLANTED_SENTENCE = (
    b"THE PRIVATE KEY IS THE SECRET AND THE WALLET ADDRESS IS THE "
    b"ANSWER THAT WE HAVE TO FIND AND THIS IS THE PLANTED CONTROL "
    b"FOR THE BITCOIN PUZZLE AND THE FIRST KEY IS HERE "
)


def run_controls(streams: dict[str, str]) -> dict:
    controls: dict = {}

    # 1. Oracle k=1 control, both serializations.
    derived = {
        compressed: ORACLE.address_from_scalar(1, compressed=compressed)
        for compressed in (True, False)
    }
    controls["oracle_k1"] = {
        "derived": {
            "compressed": derived[True],
            "uncompressed": derived[False],
        },
        "expected": {
            "compressed": CONTROL_ADDRESSES[True],
            "uncompressed": CONTROL_ADDRESSES[False],
        },
        "pass": derived == CONTROL_ADDRESSES,
    }

    # 2. Planted XOR control through this probe's own combine() path.
    keystream = encode_stream(streams["TAIL570"])["numeric_a1"]
    plaintext = (PLANTED_SENTENCE * 3)[:240]
    planted_blob = combine(plaintext, keystream, "xor", "cyclic")
    # combine() is an XOR of blob with the aligned keystream, so applying
    # it again to the planted blob with the same keystream recovers the
    # plaintext exactly iff the code path is correct.
    recovered = combine(planted_blob, keystream, "xor", "cyclic")
    planted_score = structured_score(plaintext.decode("ascii"))
    recovered_score = structured_score(recovered.decode("latin-1"))
    controls["planted_xor"] = {
        "plaintext_length": len(plaintext),
        "plaintext_sha256": sha256_hex(plaintext),
        "planted_blob_sha256": sha256_hex(planted_blob),
        "recovered_sha256": sha256_hex(recovered),
        "recovered_exactly": recovered == plaintext,
        "planted_plaintext_score": planted_score,
        "recovered_score": recovered_score,
        "pass": bool(
            recovered == plaintext
            and planted_score["passes_scoring_half_only"]
            and recovered_score["passes_scoring_half_only"]
        ),
    }

    # 3. Negative control: keystream shifted by one (control only).
    shifted = keystream[1:] + keystream[:1]
    shifted_out = combine(planted_blob, shifted, "xor", "cyclic")
    shifted_score = structured_score(shifted_out.decode("latin-1"))
    controls["negative_shifted_by_one"] = {
        "output_sha256": sha256_hex(shifted_out),
        "recovers_plaintext": shifted_out == plaintext,
        "score": shifted_score,
        "pass": bool(
            shifted_out != plaintext
            and not shifted_score["passes_scoring_half_only"]
        ),
    }

    controls["pass"] = bool(
        controls["oracle_k1"]["pass"]
        and controls["planted_xor"]["pass"]
        and controls["negative_shifted_by_one"]["pass"]
    )
    return controls


# ---------------------------------------------------------------------------
# Main scan
# ---------------------------------------------------------------------------


def main() -> int:
    streams = rederive_digit_streams()
    encoded = {name: encode_stream(raw) for name, raw in streams.items()}
    blobs = load_blobs()
    controls = run_controls(streams)

    outputs: list[dict] = []
    hits: list[dict] = []
    gate_passes = 0
    prize_checks = 0
    prize_scalars_valid = 0

    for blob_name in BLOB_NAMES:
        blob = blobs[blob_name]
        for stream_name in ("LEAD91", "TAIL570"):
            for enc_name in ENCODING_NAMES:
                stream_bytes = encoded[stream_name][enc_name]
                for op in OP_NAMES:
                    for form in FORM_NAMES:
                        out = combine(blob, stream_bytes, op, form)
                        label = (
                            f"{blob_name}|{stream_name}|{enc_name}|{op}|{form}"
                        )
                        score = structured_score(out.decode("latin-1"))
                        if score["passes_scoring_half_only"]:
                            gate_passes += 1

                        prize: dict = {}
                        # Direct scalar: only if exactly 32 bytes.
                        if len(out) == 32:
                            rec = prize_check(
                                out, f"{label}|direct", hits
                            )
                            prize["direct"] = rec
                            prize_checks += rec["checks"]
                            prize_scalars_valid += int(rec["valid_scalar"])
                        # sha256(output): always a 32-byte candidate.
                        digest = hashlib.sha256(out).digest()
                        rec = prize_check(digest, f"{label}|sha256", hits)
                        prize["sha256"] = rec
                        prize_checks += rec["checks"]
                        prize_scalars_valid += int(rec["valid_scalar"])

                        outputs.append(
                            {
                                "label": label,
                                "blob": blob_name,
                                "stream": stream_name,
                                "encoding": enc_name,
                                "op": op,
                                "form": form,
                                "output_length": len(out),
                                "output_sha256": sha256_hex(out),
                                "structured_score": score,
                                "gate_pass_scoring_half": bool(
                                    score["passes_scoring_half_only"]
                                ),
                                "prize_gate": prize,
                            }
                        )

    declared_outputs = (
        len(BLOB_NAMES) * 2 * len(ENCODING_NAMES) * len(OP_NAMES) * len(FORM_NAMES)
    )
    report = {
        "agent": "C05",
        "experiment": "075-digitstream-blobs-2026-11-29",
        "assignment": "digit streams positional vs final encrypted blobs, "
                      "position 0 only, cyclic/truncated",
        "targets": list(TARGETS),
        "streams": {
            name: {
                "length": len(raw),
                "sha256": sha256_hex(raw.encode("ascii")),
                "slice": list(STREAM_SLICES[name]),
            }
            for name, raw in streams.items()
        },
        "blobs": {
            name: {"length": len(data), "sha256": sha256_hex(data)}
            for name, data in blobs.items()
        },
        "declared": {
            "blobs": len(BLOB_NAMES),
            "streams": 2,
            "encodings": list(ENCODING_NAMES),
            "ops": list(OP_NAMES),
            "forms": list(FORM_NAMES),
            "combination_outputs": declared_outputs,
            "prize_checks_max": declared_outputs * 2 * len(TARGETS),
        },
        "controls": controls,
        "results": {
            "outputs_executed": len(outputs),
            "counts_match_declared": len(outputs) == declared_outputs,
            "plaintext_gate_passes_scoring_half": gate_passes,
            "prize_gate": {
                "checks_executed": prize_checks,
                "valid_scalars_checked": prize_scalars_valid,
                "hits": len(hits),
                "hit_records": hits,
            },
            "outputs": outputs,
        },
        "oracle": {
            "module": "experiments/074-oracle-recheck-2026-11-29/scripts/"
                      "oracle_verified.py",
            "import": "by file path (importlib); no fallback, no local EC",
            "functions_used": [
                "is_valid_scalar",
                "addresses_from_material",
                "address_from_scalar",
            ],
        },
        "plaintext_gate_source": "structured_score copied verbatim from "
                                 "experiments/073-positional-decoder-2026-11-29/"
                                 "scripts/a09_controls.py (A09.md d)",
    }

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(report, indent=2) + "\n")

    print(
        "C05 digitstream-blobs: outputs={outs}/{decl} gate_passes={gate} "
        "prize_checks={checks} hits={hits} controls_pass={ctrl} -> {path}".format(
            outs=len(outputs),
            decl=declared_outputs,
            gate=gate_passes,
            checks=prize_checks,
            hits=len(hits),
            ctrl=controls["pass"],
            path=OUT.relative_to(ROOT),
        )
    )
    if not controls["pass"] or len(outputs) != declared_outputs:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
