"""
Generates the compact, copyright-clean binary asset delta bundle (`patch/re1_ptbr_assets.patch`)
from the clean English USA ISOs and the translated base/revised ISOs.

Every entry in `re1_ptbr_assets.patch` stores ONLY an LZMA-compressed XOR delta against the
original USA bytes, along with source and target SHA-256 checksums. Zero plaintext game assets
are stored in the patch file.
"""
from __future__ import annotations

import hashlib
import json
import lzma
import os
import struct
import time
from pathlib import Path
from typing import Dict, List, Tuple

from re1_codec import (
    SUBSCR_T1_END,
    SUBSCR_T1_START,
    SUBSCR_T2_END,
    SUBSCR_T2_START,
    DiscReader,
    parse_std_dat,
)

REPO_ROOT = Path(__file__).resolve().parent.parent
BASE_DIR = Path(os.environ.get("RE1_WORK_DIR", REPO_ROOT))
if not (BASE_DIR / "original").exists() and (REPO_ROOT.parent / "original").exists():
    BASE_DIR = REPO_ROOT.parent

ORIG_D1 = BASE_DIR / "original" / "Resident Evil (USA) (Disc 1).ciso"
ORIG_D2 = BASE_DIR / "original" / "Resident Evil (USA) (Disc 2).ciso"
CORR_D1 = BASE_DIR / "corrigido" / "game.iso"
CORR_D2 = BASE_DIR / "corrigido" / "disc2.iso"
OUT_PATCH = REPO_ROOT / "patch" / "re1_ptbr_assets.patch"

PATCH_MAGIC = b"RE1P\x00\x01\x00\x00"

GRAPHIC_DAT_FILES = [
    "etc/diedemo.dat",
    "etc/disc_chg.dat",
    "etc/ending.dat",
    "etc/title.dat",
    "subscr/subopt.dat",
    "subscr/subsel.dat",
]


def fast_xor(a: bytes, b: bytes) -> bytes:
    if len(a) != len(b):
        raise ValueError(f"XOR length mismatch: {len(a)} != {len(b)}")
    n = len(a)
    if n == 0:
        return b""
    return (int.from_bytes(a, "little") ^ int.from_bytes(b, "little")).to_bytes(n, "little")


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def mask_subscr_text_regions(blob: bytes) -> bytes:
    out = bytearray(blob)
    out[SUBSCR_T1_START:SUBSCR_T1_END] = b"\x00" * (SUBSCR_T1_END - SUBSCR_T1_START)
    out[SUBSCR_T2_START:SUBSCR_T2_END] = b"\x00" * (SUBSCR_T2_END - SUBSCR_T2_START)
    return bytes(out)


def main() -> None:
    t0 = time.time()
    o1 = DiscReader(ORIG_D1)
    o2 = DiscReader(ORIG_D2)
    c1 = DiscReader(CORR_D1)
    c2 = DiscReader(CORR_D2)

    oi1, oi2 = o1.parse_gc(), o2.parse_gc()
    ci1, ci2 = c1.parse_gc(), c2.parse_gc()

    items: List[Tuple[str, bytes, bytes]] = []

    # 1. main.dol (identical across Disc 1 & Disc 2)
    o_dol = o1.read_at(oi1["dol_off"], oi1["fst_off"] - oi1["dol_off"])
    c_dol = c1.read_at(ci1["dol_off"], ci1["fst_off"] - ci1["dol_off"])
    assert o_dol == o2.read_at(oi2["dol_off"], oi2["fst_off"] - oi2["dol_off"])
    assert c_dol == c2.read_at(ci2["dol_off"], ci2["fst_off"] - ci2["dol_off"])
    items.append(("main.dol", o_dol, c_dol))

    # 2. Pure graphic .dat files (identical across Disc 1 & Disc 2)
    for fpath in GRAPHIC_DAT_FILES:
        ob = o1.read_at(*oi1["files"][fpath])
        cb = c1.read_at(*ci1["files"][fpath])
        assert ob == o2.read_at(*oi2["files"][fpath]), f"{fpath} differs between USA Disc 1 and 2"
        assert cb == c2.read_at(*ci2["files"][fpath]), f"{fpath} differs between PT-BR Disc 1 and 2"
        items.append((fpath, ob, cb))

    # 3. subscr/subscr.dat non-text graphics (TPL textures outside T1/T2 text buffers)
    o_subscr = mask_subscr_text_regions(o1.read_at(*oi1["files"]["subscr/subscr.dat"]))
    c_subscr = mask_subscr_text_regions(c1.read_at(*ci1["files"]["subscr/subscr.dat"]))
    items.append(("subscr/subscr.dat#nontext", o_subscr, c_subscr))

    # 4. st5/r506.dat subfile 20 (ROPLS computer UI texture on Disc 2)
    _, _, o_r506_subs = parse_std_dat(o2.read_at(*oi2["files"]["st5/r506.dat"]))
    _, _, c_r506_subs = parse_std_dat(c2.read_at(*ci2["files"]["st5/r506.dat"]))
    items.append(("st5/r506.dat#sub20", o_r506_subs[20], c_r506_subs[20]))

    o1.close()
    o2.close()
    c1.close()
    c2.close()

    manifest_entries: List[Dict] = []
    payload = bytearray()

    for key, ob, cb in items:
        xor_blob = fast_xor(ob, cb)
        comp = lzma.compress(xor_blob, preset=6)
        delta_off = len(payload)
        payload.extend(comp)
        manifest_entries.append(
            {
                "key": key,
                "size": len(ob),
                "orig_sha256": sha256_hex(ob),
                "target_sha256": sha256_hex(cb),
                "delta_offset": delta_off,
                "delta_size": len(comp),
            }
        )
        print(f"  + {key:28s} raw={len(ob):>10,} B -> lzma_xor={len(comp):>10,} B")

    manifest = {
        "format": "re1-ptbr-asset-delta-v1",
        "game_id": "GBIE08",
        "entries": manifest_entries,
    }
    manifest_bytes = json.dumps(manifest, indent=2).encode("utf-8")

    OUT_PATCH.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT_PATCH, "wb") as f:
        f.write(PATCH_MAGIC)
        f.write(struct.pack(">I", len(manifest_bytes)))
        f.write(manifest_bytes)
        f.write(payload)

    dt = time.time() - t0
    print(f"\nWrote {OUT_PATCH} ({OUT_PATCH.stat().st_size:,} bytes = {OUT_PATCH.stat().st_size / 1024 / 1024:.2f} MB) in {dt:.1f}s")


if __name__ == "__main__":
    main()
