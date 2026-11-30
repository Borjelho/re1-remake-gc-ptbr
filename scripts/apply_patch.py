"""
Universal PT-BR Patcher for Resident Evil Remake (GameCube — USA / GBIE08, Discs 1 & 2).

Works directly on ANY legitimate English USA Disc 1 / Disc 2 dump (.iso, .gcm, or .ciso —
both Redump and scrubbed images), with zero external dependencies beyond Python 3.

Usage:
    python scripts/apply_patch.py --disc1 "Resident Evil (USA) (Disc 1).iso" --disc2 "Resident Evil (USA) (Disc 2).iso" --out-dir ./patched
    python scripts/apply_patch.py --disc1 "Resident Evil (USA) (Disc 1).ciso" --out-dir ./patched
"""
from __future__ import annotations

import argparse
import hashlib
import json
import lzma
import struct
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from re1_codec import (
    SUBSCR_T1_END,
    SUBSCR_T1_START,
    SUBSCR_T2_END,
    SUBSCR_T2_START,
    DiscReader,
    build_text_table,
    parse_std_dat,
    rebuild_gc_iso,
    repack_std_dat,
    repack_subscr_dat,
)

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_TEXTS_DIR = REPO_ROOT / "texts"
DEFAULT_PATCH_FILE = REPO_ROOT / "patch" / "re1_ptbr_assets.patch"
ASSETS_META_FILE = REPO_ROOT / "patch" / "assets_meta.json"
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


def load_patch_bundle(patch_path: Path) -> Tuple[Dict[str, Dict], bytes]:
    raw = patch_path.read_bytes()
    if not raw.startswith(PATCH_MAGIC):
        raise ValueError(f"Invalid patch file magic in {patch_path}")
    manifest_len = struct.unpack(">I", raw[8:12])[0]
    manifest = json.loads(raw[12 : 12 + manifest_len].decode("utf-8"))
    payload = raw[12 + manifest_len :]
    entries = {e["key"]: e for e in manifest["entries"]}
    return entries, payload


def apply_delta(orig: bytes, entry: Dict, payload: bytes) -> bytes:
    key = entry["key"]
    if len(orig) != entry["size"]:
        raise ValueError(f"[{key}] Size mismatch: got {len(orig)}, expected {entry['size']} (is this the USA GBIE08 ISO?)")
    got_sha = sha256_hex(orig)
    if got_sha != entry["orig_sha256"]:
        raise ValueError(
            f"[{key}] Source SHA-256 mismatch!\n"
            f"  Got:      {got_sha}\n"
            f"  Expected: {entry['orig_sha256']}\n"
            f"  Make sure you are using a clean, unmodified English USA (GBIE08) ISO/CISO."
        )
    off = entry["delta_offset"]
    sz = entry["delta_size"]
    xor_blob = lzma.decompress(payload[off : off + sz])
    patched = fast_xor(orig, xor_blob)
    target_sha = sha256_hex(patched)
    if target_sha != entry["target_sha256"]:
        raise ValueError(f"[{key}] Output verification failed! Patched SHA-256 mismatch.")
    return patched


def replace_dat_subfile_by_index(orig_dat: bytes, sub_idx: int, new_sub_blob: bytes) -> bytes:
    """Replaces a single subfile by index in a standard .dat archive (same size in-place)."""
    _, raw_offs, subfiles = parse_std_dat(orig_dat)
    nz_offs = [o for o in raw_offs if o != 0]
    if len(new_sub_blob) != len(subfiles[sub_idx]):
        raise ValueError("In-place subfile replacement requires identical length")
    off = nz_offs[sub_idx]
    out = bytearray(orig_dat)
    out[off : off + len(new_sub_blob)] = new_sub_blob
    return bytes(out)


def patch_disc(
    src_path: Path,
    out_path: Path,
    expected_disc_num: int,
    texts_dir: Path,
    patch_entries: Dict[str, Dict],
    patch_payload: bytes,
) -> None:
    t0 = time.time()
    disc_label = f"Disc {expected_disc_num + 1}"
    print(f"\n=== Patching {disc_label}: {src_path.name} -> {out_path.name} ===")

    reader = DiscReader(src_path)
    info = reader.parse_gc()
    if info["game_id"] != "GBIE08":
        reader.close()
        raise ValueError(f"Unsupported Game ID {info['game_id']!r}. Expected 'GBIE08' (Resident Evil USA).")
    if info["disc_num"] != expected_disc_num:
        reader.close()
        raise ValueError(
            f"Wrong disc number: file is Disc {info['disc_num'] + 1}, expected Disc {expected_disc_num + 1}."
        )

    files = info["files"]
    replacements: Dict[str, bytes] = {}

    # 1. Patch main.dol
    orig_dol = reader.read_at(info["dol_off"], info["fst_off"] - info["dol_off"])
    patched_dol = apply_delta(orig_dol, patch_entries["main.dol"], patch_payload)
    print(f"  [1/5] Patched main.dol ({len(patched_dol):,} bytes)")

    # 2. Patch 6 pure graphic .dat files
    for fpath in GRAPHIC_DAT_FILES:
        orig_blob = reader.read_at(*files[fpath])
        replacements[fpath] = apply_delta(orig_blob, patch_entries[fpath], patch_payload)
    print(f"  [2/5] Patched {len(GRAPHIC_DAT_FILES)} graphic archives (title, menus, endings, disc change)")

    # 3. Patch etc/core.dat (Slot 11 from texts/core.json)
    core_data = json.loads((texts_dir / "core.json").read_text(encoding="utf-8"))
    core_tbl = build_text_table(int(core_data["magic"], 16), core_data["entries"], text_field="text_pt", align=32)
    orig_core = reader.read_at(*files["etc/core.dat"])
    replacements["etc/core.dat"] = repack_std_dat(orig_core, {11: core_tbl})
    print(f"  [3/5] Repacked etc/core.dat ({len(replacements['etc/core.dat']):,} bytes)")

    # 4. Patch subscr/subscr.dat (non-text TPL delta + Table 1 & Table 2 from texts/)
    orig_subscr = reader.read_at(*files["subscr/subscr.dat"])
    patched_subscr_base = apply_delta(
        mask_subscr_text_regions(orig_subscr),
        patch_entries["subscr/subscr.dat#nontext"],
        patch_payload,
    )
    sub1_data = json.loads((texts_dir / "subscr_items.json").read_text(encoding="utf-8"))
    sub2_data = json.loads((texts_dir / "subscr_docs.json").read_text(encoding="utf-8"))
    sub1_tbl = build_text_table(int(sub1_data["magic"], 16), sub1_data["entries"], text_field="text_pt", align=32)
    sub2_tbl = build_text_table(int(sub2_data["magic"], 16), sub2_data["entries"], text_field="text_pt", align=32)
    replacements["subscr/subscr.dat"] = repack_subscr_dat(patched_subscr_base, sub1_tbl, sub2_tbl)
    print(
        f"  [4/5] Repacked subscr/subscr.dat (T1={len(sub1_tbl)}/25344, T2={len(sub2_tbl)}/55360)"
    )

    # 5. Patch all room .dat archives present on this disc
    room_count = 0
    disc_flag = "in_disc1" if expected_disc_num == 0 else "in_disc2"
    for stage in range(1, 6):
        rooms_data = json.loads((texts_dir / f"rooms_st{stage}.json").read_text(encoding="utf-8"))
        for rpath, robj in sorted(rooms_data.items()):
            if not robj[disc_flag]:
                continue
            base_room = reader.read_at(*files[rpath])
            if rpath == "st5/r506.dat":
                _, _, r506_subs = parse_std_dat(base_room)
                patched_sub20 = apply_delta(r506_subs[20], patch_entries["st5/r506.dat#sub20"], patch_payload)
                base_room = replace_dat_subfile_by_index(base_room, 20, patched_sub20)
            slot_repls: Dict[int, bytes] = {}
            for sid_str, sobj in robj["slots"].items():
                slot_repls[int(sid_str)] = build_text_table(
                    int(sobj["magic"], 16), sobj["entries"], text_field="text_pt", align=32
                )
            replacements[rpath] = repack_std_dat(base_room, slot_repls)
            room_count += 1

    reader.close()
    print(f"  [5/5] Repacked {room_count} room archives. Rebuilding GameCube ISO...")
    rebuild_gc_iso(src_path, out_path, replacements, dol_replacement=patched_dol)
    dt = time.time() - t0
    print(f"  DONE ({dt:.1f}s): {out_path} ({out_path.stat().st_size:,} bytes)")


def load_assets_meta() -> Optional[Dict]:
    if not ASSETS_META_FILE.exists():
        return None
    return json.loads(ASSETS_META_FILE.read_text(encoding="utf-8"))


def download_patch_from_release(dest_path: Path) -> None:
    meta = load_assets_meta()
    if not meta:
        raise FileNotFoundError(
            f"Metadados do patch não encontrados em {ASSETS_META_FILE}. "
            f"Baixe 're1_ptbr_assets.patch' manualmente na aba Releases."
        )
    url = meta["download_url"]
    expected_sha = meta["sha256"].lower()
    expected_size = int(meta["size"])

    dest_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = dest_path.with_suffix(dest_path.suffix + ".tmp")

    print(f"Baixando {meta['filename']} ({expected_size:,} bytes) de:\n  {url}")
    req = urllib.request.Request(url, headers={"User-Agent": "re1-remake-gc-ptbr-patcher"})
    hasher = hashlib.sha256()
    downloaded = 0
    try:
        with urllib.request.urlopen(req, timeout=60) as resp, open(tmp_path, "wb") as out:
            while True:
                chunk = resp.read(256 * 1024)
                if not chunk:
                    break
                out.write(chunk)
                hasher.update(chunk)
                downloaded += len(chunk)
    except urllib.error.URLError as exc:
        if tmp_path.exists():
            tmp_path.unlink()
        raise RuntimeError(
            f"Falha ao baixar o patch de {url}: {exc}\n"
            f"Baixe manualmente na aba Releases do repositório e salve em {dest_path}."
        ) from exc

    got_sha = hasher.hexdigest().lower()
    if downloaded != expected_size or got_sha != expected_sha:
        if tmp_path.exists():
            tmp_path.unlink()
        raise ValueError(
            f"Falha na verificação de integridade do download!\n"
            f"  Tamanho: obtido {downloaded:,}, esperado {expected_size:,}\n"
            f"  SHA-256: obtido {got_sha}, esperado {expected_sha}"
        )

    tmp_path.replace(dest_path)
    print(f"Download concluído e verificado (SHA-256 OK): {dest_path}")


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="Aplica o patch PT-BR revisado sobre as ISOs originais USA (GBIE08) de Resident Evil Remake (GameCube)."
    )
    parser.add_argument("--disc1", type=Path, help="Caminho da ISO/CISO original USA do Disco 1 (GBIE08)")
    parser.add_argument("--disc2", type=Path, help="Caminho da ISO/CISO original USA do Disco 2 (GBIE08)")
    parser.add_argument("--out-dir", type=Path, default=Path("patched"), help="Pasta de saída das ISOs corrigidas")
    parser.add_argument("--patch-file", type=Path, default=DEFAULT_PATCH_FILE, help="Caminho do arquivo re1_ptbr_assets.patch")
    parser.add_argument("--texts-dir", type=Path, default=DEFAULT_TEXTS_DIR, help="Pasta com os 8 JSONs de texto revisados")
    parser.add_argument(
        "--download-patch",
        action="store_true",
        help="Baixa automaticamente o re1_ptbr_assets.patch da aba Releases (com verificação SHA-256) se ainda não existir",
    )
    args = parser.parse_args(argv)

    if not args.disc1 and not args.disc2 and not args.download_patch:
        parser.error("Informe ao menos --disc1, --disc2 ou --download-patch.")

    if not args.patch_file.exists():
        if args.download_patch:
            download_patch_from_release(args.patch_file)
        else:
            meta = load_assets_meta()
            url_hint = f"\n  URL: {meta['download_url']}" if meta and meta.get("download_url") else ""
            raise FileNotFoundError(
                f"Arquivo de patch não encontrado: {args.patch_file}\n"
                f"Execute novamente com --download-patch ou baixe 're1_ptbr_assets.patch' na aba Releases do repositório.{url_hint}"
            )

    if not args.disc1 and not args.disc2:
        print("Patch binário pronto para uso.")
        return 0

    patch_entries, patch_payload = load_patch_bundle(args.patch_file)
    args.out_dir.mkdir(parents=True, exist_ok=True)

    if args.disc1:
        patch_disc(
            args.disc1,
            args.out_dir / "Resident Evil (PT-BR) (Disc 1).iso",
            0,
            args.texts_dir,
            patch_entries,
            patch_payload,
        )
    if args.disc2:
        patch_disc(
            args.disc2,
            args.out_dir / "Resident Evil (PT-BR) (Disc 2).iso",
            1,
            args.texts_dir,
            patch_entries,
            patch_payload,
        )

    print("\nPatch aplicado com sucesso!")
    return 0


if __name__ == "__main__":
    sys.exit(main())
