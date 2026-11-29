"""B05 (Batch 002 / Experiment 074): verified-oracle recheck of A05 + A06.

Regenerates EXACTLY the Batch 001 (Experiment 073) families below, with
generation logic copied byte-identically in substance from the 073 scripts
(no redesign, no new families, no new parameters):

  A05 bifid2  (from experiments/073-.../scripts/a05_bifid2.py):
    3 squares (LEAD/BTCSEED/SHAKMODEST) x periods {7, 9, 91, full}
    x {encrypt, decrypt} x {payload256, paired512}
    = 48 variants -> 96 materials (sha256(output), sha256(reversed-output),
    each used directly as a 32-byte scalar) -> 192 derived addresses.
    Controls kept: k=1 positive control (both serializations) and the
    Bifid round-trip control, asserted for every (input, square, period)
    = 24/24 in the 073 CI run.

  A06 numeric (from experiments/073-.../scripts/a06_numeric.py):
    14 base letter streams + 28 prime-indexed extraction streams
    = 42 letter streams -> 70 materials (14 x 1 letter-ascii material for
    base streams; 28 x 2 materials -- letter-ascii + raw A0 value bytes --
    for extractions) -> 210 candidate keys (3 key forms per material:
    sha256, double-sha256, sha256-of-reversed-material)
    -> 420 derived addresses (210 keys x 2 serializations)
    -> 840 target comparisons (420 addresses x 2 targets).
    NOTE on the two numbers in the 073 REPORT: its summary table writes
    "70 materials -> 210 keys -> 840 comparisons" (comparisons =
    addresses x targets) while its CI-verdict table writes "420 addresses
    (210 keys)" (addresses = keys x serializations). Both describe the
    same run; this script counts and reports all three quantities
    separately so the reconciliation is mechanical, not editorial.

CHECKING RULE (the whole point of Batch 002): every material/key is
checked ONLY with the verified oracle --
  experiments/074-oracle-recheck-2026-11-29/scripts/oracle_verified.py
imported via a __file__-relative sys.path entry. The stdlib secp256k1
derivation copied inside the 073 scripts is NOT used anywhere here (it
is the implementation under suspicion after A10's k=2 vector failure).

Defensive import / fallback: if oracle_verified.py is absent or exposes
no usable address function, this script falls back to a LOCAL derivation
built directly on the `cryptography` library's SECP256K1
(ec.derive_private_key) -- the same independent implementation the
verified oracle is specified to use (PROTOCOL.md, B02) -- and records
which source was used in the report ("oracle_source"). The fallback
derives public-key bytes from the library only; hash160 / Base58Check
encoding below is copied from the 073 scripts (hash/encoding was never
the disputed step; the dispute is EC scalar multiplication).

Targets (both, both serializations):
  1GSMG1JC9wtdSwfwApgj2xcmJPAwx7prBe
  17ucy1K9ZUAaoY6JVtM932W9jUp5LXfyHa

Hit discipline: a hit record contains ONLY form + address +
serialization. No candidate key material, in any form, is written.

Output: experiments/074-oracle-recheck-2026-11-29/results/
        b05_recheck_report.json
Run only in CI. Prints a one-line summary.
"""
from __future__ import annotations

import hashlib
import importlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve()
EXPERIMENT_074 = HERE.parents[1]
REPO = HERE.parents[3]
ORDER_REPORT = (
    REPO / "experiments/072-prime-bit-selector-2026-10-14/order_report.json"
)
OUT_REPORT = EXPERIMENT_074 / "results" / "b05_recheck_report.json"

TARGETS = [
    "1GSMG1JC9wtdSwfwApgj2xcmJPAwx7prBe",
    "17ucy1K9ZUAaoY6JVtM932W9jUp5LXfyHa",
]
CONTROL_KEY = (1).to_bytes(32, "big")
CONTROL_ADDRESSES = {
    "compressed": "1BgGZ9tcN4rm9KBzDn7KprQz87SZ26SAMH",
    "uncompressed": "1EHNa6Q4Jz2uvNExL497mE43ikXhwF6kZm",
}
# secp256k1 group order, copied from the 073 scripts (scalar validity only).
N = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141
B58_ALPHABET = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _hash160(data: bytes) -> bytes:
    return hashlib.new("ripemd160", hashlib.sha256(data).digest()).digest()


def _b58check(payload: bytes) -> str:
    raw = payload + hashlib.sha256(hashlib.sha256(payload).digest()).digest()[:4]
    n = int.from_bytes(raw, "big")
    s = ""
    while n:
        s = B58_ALPHABET[n % 58] + s
        n //= 58
    pad = len(payload) - len(payload.lstrip(b"\x00"))
    return "1" * pad + s


# ---------------------------------------------------------------------------
# Verified oracle: import oracle_verified.py (same directory, __file__-
# relative) defensively; fallback = local `cryptography` SECP256K1.
# ---------------------------------------------------------------------------
def _local_crypto_addresses(key: bytes) -> dict[str, str]:
    """Both serializations via the `cryptography` library SECP256K1."""
    k = int.from_bytes(key, "big")
    if not 0 < k < N:
        return {}
    from cryptography.hazmat.primitives.asymmetric import ec

    priv = ec.derive_private_key(k, ec.SECP256K1())
    numbers = priv.public_key().public_numbers()
    x, y = numbers.x, numbers.y
    prefix = b"\x02" if y % 2 == 0 else b"\x03"
    compressed = _b58check(b"\x00" + _hash160(prefix + x.to_bytes(32, "big")))
    pub = b"\x04" + x.to_bytes(32, "big") + y.to_bytes(32, "big")
    uncompressed = _b58check(b"\x00" + _hash160(pub))
    return {"compressed": compressed, "uncompressed": uncompressed}


def _load_oracle_module():
    scripts_dir = str(HERE.parent)
    if scripts_dir not in sys.path:
        sys.path.insert(0, scripts_dir)
    try:
        return importlib.import_module("oracle_verified")
    except Exception:
        return None


_ORACLE_MODULE = _load_oracle_module()
ORACLE_SOURCE = "local_cryptography_fallback"


def _oracle_addresses(key: bytes) -> dict[str, str]:
    """Both serializations from the verified oracle, if usable.

    Tries, in order, the plausible verified-oracle interfaces and accepts
    the first whose k=arbitrary result has the right shape. Any failure
    falls through to the local `cryptography` fallback. The 073 stdlib
    derivation is never consulted.
    """
    global ORACLE_SOURCE
    mod = _ORACLE_MODULE
    if mod is not None:
        # Interface 1: a both-serializations mapping function.
        for name in (
            "key_to_addresses",
            "addresses_for_key",
            "derive_addresses",
            "privkey_bytes_to_addresses",
            "key_to_both_addresses",
        ):
            fn = getattr(mod, name, None)
            if callable(fn):
                try:
                    out = fn(key)
                except Exception:
                    continue
                if isinstance(out, dict) and "compressed" in out and "uncompressed" in out:
                    ORACLE_SOURCE = f"oracle_verified.{name}"
                    return {
                        "compressed": out["compressed"],
                        "uncompressed": out["uncompressed"],
                    }
        # Interface 2: a per-serialization address function.
        for name in (
            "privkey_bytes_to_address",
            "privkey_to_address",
            "derive_address",
            "address_from_privkey",
            "key_to_address",
        ):
            fn = getattr(mod, name, None)
            if callable(fn):
                try:
                    compressed = fn(key, compressed=True)
                    uncompressed = fn(key, compressed=False)
                except Exception:
                    continue
                if isinstance(compressed, str) and isinstance(uncompressed, str):
                    ORACLE_SOURCE = f"oracle_verified.{name}"
                    return {"compressed": compressed, "uncompressed": uncompressed}
    ORACLE_SOURCE = "local_cryptography_fallback"
    return _local_crypto_addresses(key)


def oracle_key_to_addresses(key: bytes) -> dict[str, str]:
    """The ONLY checking entry point used by both families below."""
    k = int.from_bytes(key, "big")
    if not 0 < k < N:
        return {}
    return _oracle_addresses(key)


# ---------------------------------------------------------------------------
# A05 generation — copied from 073 scripts/a05_bifid2.py (logic unchanged;
# only the address derivation is replaced, by the oracle above).
# ---------------------------------------------------------------------------
ALPHABET25 = "ABCDEFGHIKLMNOPQRSTUVWXYZ"  # 25 letters, J omitted (repo convention)


def a05_first_occurrence_key(s: str) -> str:
    seen: list[str] = []
    for c in s.upper():
        if c not in seen:
            seen.append(c)
    return "".join(seen)


def a05_build_square(key: str) -> str:
    """key + remaining ALPHABET25 letters not in key (069 square())."""
    key = a05_first_occurrence_key(key)
    return key + "".join(c for c in ALPHABET25 if c not in key)


def a05_bifid_decode(text: str, sq: str, period: int) -> str:
    """Period-blocked decode: per block, split the coordinate vector."""
    pos = {ch: divmod(i, 5) for i, ch in enumerate(sq)}
    out: list[str] = []
    for b in range(0, len(text), period):
        blk = text[b : b + period]
        coords = [v for c in blk for v in pos[c]]
        n = len(blk)
        rows, cols = coords[:n], coords[n:]
        out.append("".join(sq[5 * r + c] for r, c in zip(rows, cols)))
    return "".join(out)


def a05_bifid_encode(text: str, sq: str, period: int) -> str:
    """Exact inverse of bifid_decode, same blocking (069 encode())."""
    pos = {ch: divmod(i, 5) for i, ch in enumerate(sq)}
    out: list[str] = []
    for b in range(0, len(text), period):
        blk = text[b : b + period]
        rows = [pos[c][0] for c in blk]
        cols = [pos[c][1] for c in blk]
        coords = rows + cols
        out.append(
            "".join(
                sq[5 * coords[i] + coords[i + 1]]
                for i in range(0, len(coords), 2)
            )
        )
    return "".join(out)


def recheck_a05(payload: str, selector: str) -> dict:
    assert len(payload) == len(selector) == 256, "072 objects must be 256+256"
    bad = (set(payload) | set(selector)) - set(ALPHABET25)
    assert not bad, f"characters outside 25-letter Bifid alphabet: {sorted(bad)}"

    paired = "".join(s + p for s, p in zip(selector, payload))
    assert len(paired) == 512
    inputs = {"payload256": payload, "paired512": paired}

    squares = {
        "LEAD": a05_build_square("DBIFHCEGA"),       # LEAD91 first-occurrence key
        "BTCSEED": a05_build_square("BTCSEED"),
        "SHAKMODEST": a05_build_square("SHAKMODEST"),
    }
    for name, sq in squares.items():
        assert len(sq) == 25 and sorted(sq) == sorted(ALPHABET25), name

    base_periods = [7, 9, 91]  # len(BTCSEED), len(SHAKMODEST), LEAD/block91

    records = []
    hits = []
    roundtrip_pass = 0
    roundtrip_total = 0
    material_count = 0
    address_count = 0

    for input_name, text in inputs.items():
        periods = base_periods + [len(text)]  # + full-length period
        for square_name, sq in squares.items():
            for period in periods:
                # Bifid round-trip control, asserted (kept from A05).
                roundtrip_total += 1
                assert a05_bifid_decode(a05_bifid_encode(text, sq, period), sq, period) == text
                assert a05_bifid_encode(a05_bifid_decode(text, sq, period), sq, period) == text
                roundtrip_pass += 1

                for direction, fn in (
                    ("encrypt", a05_bifid_encode),
                    ("decrypt", a05_bifid_decode),
                ):
                    output = fn(text, sq, period)
                    assert len(output) == len(text)
                    materials = {
                        "sha256(output)": hashlib.sha256(
                            output.encode("ascii")
                        ).digest(),
                        "sha256(reversed-output)": hashlib.sha256(
                            output[::-1].encode("ascii")
                        ).digest(),
                    }
                    mat_records = []
                    for form, material in materials.items():
                        material_count += 1
                        valid = 0 < int.from_bytes(material, "big") < N
                        hit = False
                        if valid:
                            for style, addr in oracle_key_to_addresses(material).items():
                                address_count += 1
                                if addr in TARGETS:
                                    hit = True
                                    hits.append(
                                        {
                                            "form": (
                                                f"{input_name}/{square_name}/"
                                                f"period={period}/{direction}/{form}"
                                            ),
                                            "address": addr,
                                            "serialization": style,
                                        }
                                    )
                        mat_records.append(
                            {
                                "form": form,
                                "material_sha256": sha256_hex(material),
                                "valid_scalar": valid,
                                "hit": hit,
                            }
                        )
                    records.append(
                        {
                            "input": input_name,
                            "input_len": len(text),
                            "square": square_name,
                            "period": period,
                            "direction": direction,
                            "output_len": len(output),
                            "output_sha256": sha256_hex(output.encode("ascii")),
                            "materials": mat_records,
                        }
                    )

    return {
        "family": "A05 bifid2 (073 a05_bifid2.py, regenerated exactly)",
        "counts": {
            "variants": len(records),
            "materials": material_count,
            "addresses_derived": address_count,
            "target_comparisons": address_count * len(TARGETS),
            "targets": TARGETS,
            "serializations": ["compressed", "uncompressed"],
        },
        "declared_counts_match": (
            len(records) == 48 and material_count == 96 and address_count == 192
        ),
        "controls": {
            "bifid_roundtrip": {"passed": roundtrip_pass, "total": roundtrip_total},
        },
        "hits": hits,
        "records": records,
    }


# ---------------------------------------------------------------------------
# A06 generation — copied from 073 scripts/a06_numeric.py (logic unchanged;
# only the address derivation is replaced, by the oracle above, and the
# 073 hit record's key field is dropped per Batch 002 hit discipline).
# ---------------------------------------------------------------------------
A06_SQUARE = "DBIFHCEGAKLMNOPQRSTUVWXYZ"  # LEAD Bifid square rows concatenated


def a06_map_a0(ch: str) -> int:
    return ord(ch) - ord("A")


def a06_map_a1(ch: str) -> int:
    return ord(ch) - ord("A") + 1


def a06_map_bifid(ch: str) -> int:
    return A06_SQUARE.index(ch)


A06_MAPS = {
    "a0": (a06_map_a0, 26),
    "a1": (a06_map_a1, 26),
    "bifid": (a06_map_bifid, 25),
}


def a06_encode(value: int, modulus: int) -> str:
    if modulus == 25:
        return A06_SQUARE[value]
    return chr(ord("A") + value)


def a06_is_prime(n: int) -> bool:
    if n < 2:
        return False
    d = 2
    while d * d <= n:
        if n % d == 0:
            return False
        d += 1 if d == 2 else 2
    return True


def a06_build_streams(payload: str, selector: str) -> list[dict]:
    """Return letter streams: name, text, original_offsets (per position)."""
    streams = [
        {"name": "payload", "text": payload,
         "offsets": list(range(len(payload)))},
        {"name": "selector", "text": selector,
         "offsets": list(range(len(selector)))},
    ]
    pvals = {name: [fn(c) for c in payload] for name, (fn, _) in A06_MAPS.items()}
    svals = {name: [fn(c) for c in selector] for name, (fn, _) in A06_MAPS.items()}
    for name, (_, mod) in A06_MAPS.items():
        pv, sv = pvals[name], svals[name]
        diff = [(pv[i + 1] - pv[i]) % mod for i in range(len(pv) - 1)]
        streams.append({
            "name": f"diff_{name}",
            "text": "".join(a06_encode(v, mod) for v in diff),
            "offsets": list(range(len(diff))),
        })
        total, cumsum = 0, []
        for v in pv:
            total = (total + v) % mod
            cumsum.append(total)
        streams.append({
            "name": f"cumsum_{name}",
            "text": "".join(a06_encode(v, mod) for v in cumsum),
            "offsets": list(range(len(cumsum))),
        })
        minus = [(a - b) % mod for a, b in zip(pv, sv)]
        streams.append({
            "name": f"payload_minus_selector_{name}",
            "text": "".join(a06_encode(v, mod) for v in minus),
            "offsets": list(range(len(minus))),
        })
        plus = [(a + b) % mod for a, b in zip(pv, sv)]
        streams.append({
            "name": f"payload_plus_selector_{name}",
            "text": "".join(a06_encode(v, mod) for v in plus),
            "offsets": list(range(len(plus))),
        })
    return streams


def a06_extractions(streams: list[dict]) -> list[dict]:
    """Prime-indexed extraction, both index bases, offsets preserved."""
    out = []
    for s in streams:
        text, offsets = s["text"], s["offsets"]
        for base in (0, 1):
            idx = [i for i in range(len(text)) if a06_is_prime(i + base)]
            out.append({
                "name": f"prime{base}based_extract_of_{s['name']}",
                "text": "".join(text[i] for i in idx),
                "original_indices": [offsets[i] for i in idx],
                "source_stream": s["name"],
                "index_base": base,
            })
    return out


def a06_candidate_keys(material: bytes) -> dict[str, bytes]:
    return {
        "sha256": hashlib.sha256(material).digest(),
        "double_sha256": hashlib.sha256(hashlib.sha256(material).digest()).digest(),
        "sha256_reversed_bytes": hashlib.sha256(material[::-1]).digest(),
    }


def recheck_a06(payload: str, selector: str) -> dict:
    assert len(payload) == len(selector) == 256

    base_streams = a06_build_streams(payload, selector)
    extract_streams = a06_extractions(base_streams)

    records, hits = [], []
    keys_checked = 0
    addresses_derived = 0

    def check(stream_name: str, material_label: str, material: bytes) -> None:
        nonlocal keys_checked, addresses_derived
        for deriv, key in a06_candidate_keys(material).items():
            keys_checked += 1
            for style, address in oracle_key_to_addresses(key).items():
                addresses_derived += 1
                if address in TARGETS:
                    hits.append({
                        "form": f"{stream_name}/{material_label}/{deriv}",
                        "address": address,
                        "serialization": style,
                    })

    for s in base_streams:
        material = s["text"].encode("ascii")
        records.append({
            "stream": s["name"], "kind": "letter_stream",
            "length": len(s["text"]),
            "material_sha256": hashlib.sha256(material).hexdigest(),
        })
        check(s["name"], "letter_ascii", material)

    for s in extract_streams:
        material = s["text"].encode("ascii")
        raw = bytes(a06_map_a0(c) for c in s["text"])
        records.append({
            "stream": s["name"], "kind": "prime_extraction",
            "source_stream": s["source_stream"],
            "index_base": s["index_base"],
            "length": len(s["text"]),
            "original_indices": s["original_indices"],
            "material_sha256": hashlib.sha256(material).hexdigest(),
            "raw_index_value_bytes_sha256": hashlib.sha256(raw).hexdigest(),
        })
        check(s["name"], "letter_ascii", material)
        check(s["name"], "raw_a0_value_bytes", raw)

    total_materials = len(base_streams) + 2 * len(extract_streams)
    counts = {
        "base_letter_streams": len(base_streams),
        "extraction_letter_streams": len(extract_streams),
        "total_letter_streams": len(base_streams) + len(extract_streams),
        "total_materials": total_materials,
        "candidate_keys_checked": keys_checked,
        "addresses_derived": addresses_derived,
        "target_comparisons": addresses_derived * len(TARGETS),
        "targets": TARGETS,
        "serializations": ["compressed", "uncompressed"],
    }
    return {
        "family": "A06 numeric (073 a06_numeric.py, regenerated exactly)",
        "counts": counts,
        "count_reconciliation": (
            "073 REPORT summary table: 70 materials -> 210 keys -> 840 "
            "comparisons, where comparisons = addresses_derived (420) x "
            "targets (2). 073 CI-verdict table: 420 addresses (210 keys), "
            "where addresses = keys (210) x serializations (2). Same run, "
            "two units; this recheck reports materials, keys, addresses "
            "and target_comparisons as separate fields."
        ),
        "declared_counts_match": (
            len(base_streams) == 14
            and len(extract_streams) == 28
            and total_materials == 70
            and keys_checked == 210
            and addresses_derived == 420
            and addresses_derived * len(TARGETS) == 840
        ),
        "hits": hits,
        "records": records,
    }


# ---------------------------------------------------------------------------
def main() -> int:
    order = json.loads(ORDER_REPORT.read_text())
    payload, selector = order["payload"], order["selector"]
    assert len(payload) == len(selector) == 256

    # k=1 positive control, through the verified oracle ONLY (kept from
    # both 073 probes; asserted before any candidate is checked).
    control = oracle_key_to_addresses(CONTROL_KEY)
    control_pass = control == CONTROL_ADDRESSES
    assert control_pass, f"k=1 control failed via {ORACLE_SOURCE}: {control}"

    a05 = recheck_a05(payload, selector)
    a06 = recheck_a06(payload, selector)
    assert a05["declared_counts_match"], a05["counts"]
    assert a06["declared_counts_match"], a06["counts"]
    assert a05["controls"]["bifid_roundtrip"] == {"passed": 24, "total": 24}

    total_hits = len(a05["hits"]) + len(a06["hits"])
    result = {
        "agent": "B05",
        "experiment": "074-oracle-recheck-2026-11-29",
        "assignment": "Verified-oracle recheck of A05 bifid2 + A06 numeric "
        "families, regenerated exactly as in Experiment 073",
        "oracle": {
            "source_used": ORACLE_SOURCE,
            "module_present": _ORACLE_MODULE is not None,
            "module_path": "experiments/074-oracle-recheck-2026-11-29/scripts/oracle_verified.py",
            "note": "All candidate checks went through the verified oracle "
            "interface above; if the module was absent/unusable at CI run "
            "time, the fallback is a local derivation on the `cryptography` "
            "library SECP256K1 (the oracle's own specified implementation). "
            "The 073 stdlib derivation was not used for any check.",
            "stdlib_073_derivation_used": False,
        },
        "source": {
            "order_report": "experiments/072-prime-bit-selector-2026-10-14/order_report.json",
            "order_report_primary_sha256": order.get("primary_sha256"),
            "payload_len": len(payload),
            "payload_sha256": sha256_hex(payload.encode("ascii")),
            "selector_len": len(selector),
            "selector_sha256": sha256_hex(selector.encode("ascii")),
        },
        "controls": {
            "key1_derived": control,
            "key1_expected": CONTROL_ADDRESSES,
            "key1_pass": control_pass,
            "a05_bifid_roundtrip": a05["controls"]["bifid_roundtrip"],
        },
        "families": {"a05_bifid2": a05, "a06_numeric": a06},
        "hits": a05["hits"] + a06["hits"],
        "total_hits": total_hits,
        "status": "HIT" if total_hits else "NEGATIVE — no exact prize-address match (verified oracle)",
    }
    OUT_REPORT.parent.mkdir(parents=True, exist_ok=True)
    OUT_REPORT.write_text(json.dumps(result, indent=2) + "\n")
    print(
        f"B05 recheck A05+A06: a05_variants={a05['counts']['variants']} "
        f"a05_materials={a05['counts']['materials']} "
        f"a05_addresses={a05['counts']['addresses_derived']} "
        f"roundtrip={a05['controls']['bifid_roundtrip']['passed']}/"
        f"{a05['controls']['bifid_roundtrip']['total']} "
        f"a06_materials={a06['counts']['total_materials']} "
        f"a06_keys={a06['counts']['candidate_keys_checked']} "
        f"a06_addresses={a06['counts']['addresses_derived']} "
        f"a06_comparisons={a06['counts']['target_comparisons']} "
        f"oracle={ORACLE_SOURCE} key1_control=PASS hits={total_hits} "
        f"status={result['status']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
