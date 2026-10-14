"""Test the newly literal SHA KMODEST -> BTCSEED interpretation offline.

Frozen standard wallet paths, first 20 receive/change keys, no passphrase hunt.
Controls use all six official BIP32 vector-1 nodes, a BIP39 vector and an
independent library on every derived candidate.
"""
from __future__ import annotations

import hashlib
import hmac
import json
import re

import base58
from coincurve import PrivateKey
from mnemonic import Mnemonic
from bip_utils import Bip32Secp256k1

from probe import HERE, O


def master(seed: bytes) -> tuple[bytes, bytes]:
    assert 16 <= len(seed) <= 64
    out = hmac.new(b"Bitcoin seed", seed, hashlib.sha512).digest()
    assert 0 < int.from_bytes(out[:32], "big") < O.N
    return out[:32], out[32:]


def child(parent: tuple[bytes, bytes], i: int) -> tuple[bytes, bytes]:
    k, chain = parent
    data = b"\0" + k if i >= 2 ** 31 else PrivateKey(k).public_key.format()
    digest = hmac.new(chain, data + i.to_bytes(4, "big"), hashlib.sha512).digest()
    il = int.from_bytes(digest[:32], "big")
    derived = (il + int.from_bytes(k, "big")) % O.N
    if il >= O.N or derived == 0:
        raise ValueError("Invalid specified child; do not silently alter its path")
    return derived.to_bytes(32, "big"), digest[32:]


def derive(root: tuple[bytes, bytes], path: str) -> tuple[bytes, bytes]:
    assert path == "m" or path.startswith("m/")
    state = root
    for piece in path.split("/")[1:]:
        i = int(piece.rstrip("'Hh"))
        if piece.endswith(("'", "H", "h")):
            i += 2 ** 31
        state = child(state, i)
    return state


def main() -> None:
    vector = json.loads((HERE / "sources/bip32_vector1.json").read_text())
    pairs = vector["nodes"]
    root = master(bytes.fromhex(vector["seed_hex"]))
    controls = []
    for path, xprv in pairs:
        raw = base58.b58decode_check(xprv)
        k, chain = derive(root, path)
        assert raw[-32:] == k and raw[13:45] == chain
        controls.append(dict(path=path, key_hex=k.hex(), chain_code=chain.hex(), status="PASS"))
    assert len(controls) == 6
    mnemonic = Mnemonic("english")
    zero_words = mnemonic.to_mnemonic(bytes(16))
    assert zero_words == "abandon " * 11 + "about"
    assert mnemonic.to_seed(zero_words, "TREZOR").hex() == (
        "c55257c360c07c72029aebc1b53c05ed0362ada38ead3e3e9efa3708e53495531f"
        "09a6987599d18264c1e1c92f2cf141630c7a3c4ab7c81b2f001698e7463b04")

    paths = ["m", "m/0", "m/0'", "m/0/0", "m/0'/0", "m/0'/0'/0'"]
    for branch in ("m/0", "m/1", "m/0'/0", "m/0'/1", "m/44'/0'/0'/0", "m/44'/0'/0'/1"):
        paths.extend(f"{branch}/{i}" for i in range(20))
    paths = list(dict.fromkeys(paths))
    assert len(paths) == 125
    seeds = {}
    for text in ("KMODEST", "MODEST", "BEMODEST", "YOUWONBEMODEST"):
        for case, value in (("upper", text), ("lower", text.lower())):
            entropy = O.sha(value.encode())
            phrase = mnemonic.to_mnemonic(entropy)
            assert mnemonic.check(phrase)
            assert mnemonic.to_entropy(phrase) == entropy
            seeds[f"{text}/{case}/sha256-raw-as-BIP32-seed"] = (entropy, None)
            seeds[f"{text}/{case}/sha256-hex-as-BIP32-seed"] = (entropy.hex().encode(), None)
            seeds[f"{text}/{case}/sha256-entropy-as-BIP39"] = (mnemonic.to_seed(phrase, ""), phrase)
    records = []
    for name, (seed, words) in seeds.items():
        root = master(seed)
        independent_root = Bip32Secp256k1.FromSeed(seed)
        for path in paths:
            key, chain = derive(root, path)
            check = independent_root.DerivePath(path)
            assert check.PrivateKey().Raw().ToBytes() == key
            assert check.ChainCode().ToBytes() == chain
            records.append(dict(seed_label=name, seed_hex=seed.hex(), mnemonic=words, path=path,
                                key_hex=key.hex(), chain_code=chain.hex(), matches=O.gate(key)))
    # Apply SHA KMODEST literally as a repeating classical key on the stream
    # would require a new cipher rule; this probe does not assert one.
    report = dict(status="MATCH" if any(r["matches"] for r in records) else "COMPLETE_NO_MATCH",
                  scope="Eight case-sensitive words; SHA256 raw/hex BIP32 seeds or SHA256 as BIP39 entropy with empty passphrase. Includes parsing K as key-label in SHA K MODEST. Master, five fixed early nodes, and first20 receive/change under six frozen standard/legacy branches. No arbitrary path or passphrase search.",
                  bip32_controls=controls, bip39_control="128-bit zero entropy / TREZOR official vector PASS",
                  independent_candidate_comparisons=len(records), seeds=len(seeds), paths=paths,
                  candidate_keys=len(records), unique_keys=len({r["key_hex"] for r in records}),
                  exact_hits=[r for r in records if r["matches"]], records=records)
    (HERE / "seed_report.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps({k: report[k] for k in ("status", "seeds", "candidate_keys", "unique_keys", "exact_hits")}, indent=2))


if __name__ == "__main__":
    main()
