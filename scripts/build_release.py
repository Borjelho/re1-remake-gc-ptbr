"""
Unified Build & Release Tool for Resident Evil Remake (GameCube — USA / GBIE08) PT-BR.

Modes:
  1. Download internal graphical asset delta (`re1_ptbr_assets.patch` from `assets-v1` release):
       python scripts/build_release.py --download-patch

  2. Build patched PT-BR ISOs for local Dolphin/console testing:
       python scripts/build_release.py --disc1 "original/Resident Evil (USA) (Disc 1).iso" \
                                       --disc2 "original/Resident Evil (USA) (Disc 2).iso" \
                                       --out-dir ./patched

  3. Build & verify official Redump `.xdelta` Release package (for Delta Patcher / UniPatcher):
       python scripts/build_release.py --xdelta --version v1.1.0
"""
from __future__ import annotations

import argparse
import hashlib
import json
import lzma
import os
import shutil
import struct
import subprocess
import sys
import time
import urllib.error
import urllib.request
import zipfile
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from re1_codec import (
    GC_MINI_DVD_SIZE,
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
from validate import DEFAULT_TEXTS_DIR, validate_texts_dir

REPO_ROOT = Path(__file__).resolve().parent.parent
BASE_DIR = Path(os.environ.get("RE1_WORK_DIR", REPO_ROOT))
if not (BASE_DIR / "original").exists() and (REPO_ROOT.parent / "original").exists():
    BASE_DIR = REPO_ROOT.parent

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

REDUMP_SPECS: Dict[int, Dict[str, object]] = {
    1: {
        "iso_name": "Resident Evil (USA) (Disc 1).iso",
        "rvz_name": "Resident Evil (USA) (Disc 1).rvz",
        "size": GC_MINI_DVD_SIZE,
        "sha1": "a176666f7d48dde2f464788ea8f2cef28c182537",
        "md5": "bdd0fe3848c4ab1441dc6c9ee209426b",
        "crc32": "24519740",
    },
    2: {
        "iso_name": "Resident Evil (USA) (Disc 2).iso",
        "rvz_name": "Resident Evil (USA) (Disc 2).rvz",
        "size": GC_MINI_DVD_SIZE,
        "sha1": "a44bcc7dc3ab10f68727d0ecf722c80a2be41156",
        "md5": "7defd099e98944bc93684d4733bfe68b",
        "crc32": "8e5597c1",
    },
}


def fast_xor(a: bytes, b: bytes) -> bytes:
    if len(a) != len(b):
        raise ValueError(f"XOR length mismatch: {len(a)} != {len(b)}")
    n = len(a)
    if n == 0:
        return b""
    return (int.from_bytes(a, "little") ^ int.from_bytes(b, "little")).to_bytes(n, "little")


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def hash_file(path: Path, algo: str = "sha256") -> str:
    h = hashlib.new(algo)
    with open(path, "rb") as f:
        while True:
            chunk = f.read(8 * 1024 * 1024)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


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
            f"  Make sure you are using a clean, unmodified English USA (GBIE08) ISO."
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


def load_assets_meta() -> Optional[Dict]:
    if not ASSETS_META_FILE.exists():
        return None
    return json.loads(ASSETS_META_FILE.read_text(encoding="utf-8"))


def download_patch_from_release(dest_path: Path) -> None:
    meta = load_assets_meta()
    if not meta:
        raise FileNotFoundError(
            f"Metadados do patch não encontrados em {ASSETS_META_FILE}. "
            f"Baixe 're1_ptbr_assets.patch' manualmente na release assets-v1."
        )
    url = meta["download_url"]
    expected_sha = meta["sha256"].lower()
    expected_size = int(meta["size"])

    dest_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = dest_path.with_suffix(dest_path.suffix + ".tmp")

    print(f"Baixando {meta['filename']} ({expected_size:,} bytes) de:\n  {url}")
    req = urllib.request.Request(url, headers={"User-Agent": "re1-remake-gc-ptbr-builder"})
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
            f"Baixe manualmente na release assets-v1 do repositório e salve em {dest_path}."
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
    print(f"\n=== Building {disc_label}: {src_path.name} -> {out_path.name} ===")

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
    print(f"  [4/5] Repacked subscr/subscr.dat (T1={len(sub1_tbl)}/25344, T2={len(sub2_tbl)}/55360)")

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


def find_executable(explicit: Optional[Path], names: List[str], extra_globs: List[str]) -> Optional[Path]:
    if explicit:
        if explicit.exists():
            return explicit
        raise FileNotFoundError(f"Executável informado não encontrado: {explicit}")

    for name in names:
        found = shutil.which(name)
        if found:
            return Path(found)

    tools_dir = BASE_DIR / "tools"
    if tools_dir.exists():
        for pattern in extra_globs:
            matches = sorted(tools_dir.glob(pattern))
            if matches:
                return matches[0]
    return None


def ensure_redump_iso(disc_num: int, explicit_path: Optional[Path], dolphin_tool: Optional[Path]) -> Path:
    spec = REDUMP_SPECS[disc_num]
    orig_dir = BASE_DIR / "original"
    iso_path = explicit_path or (orig_dir / str(spec["iso_name"]))

    if not iso_path.exists():
        rvz_path = orig_dir / str(spec["rvz_name"])
        if rvz_path.exists():
            if not dolphin_tool:
                raise FileNotFoundError(
                    f"ISO Redump do Disco {disc_num} não encontrada em {iso_path}, "
                    f"mas foi encontrado {rvz_path.name}.\n"
                    f"Converta o .rvz para .iso no Dolphin (botão direito -> Converter arquivo... -> ISO) "
                    f"ou informe --dolphin-tool."
                )
            print(f"  Convertendo {rvz_path.name} -> {iso_path.name} via {dolphin_tool.name}...")
            subprocess.run(
                [str(dolphin_tool), "convert", "-f", "iso", "-i", str(rvz_path), "-o", str(iso_path)],
                check=True,
            )
        else:
            raise FileNotFoundError(f"ISO Redump USA do Disco {disc_num} não encontrada: {iso_path}")

    sz = iso_path.stat().st_size
    if sz != spec["size"]:
        raise ValueError(
            f"[Disco {disc_num}] Tamanho inválido ({sz:,} bytes != {spec['size']:,}). "
            f"Use a ISO Redump USA (GBIE08) descomprimida."
        )

    print(f"  Verificando SHA-1 Redump do Disco {disc_num} ({iso_path.name})...")
    got_sha1 = hash_file(iso_path, "sha1")
    if got_sha1 != spec["sha1"]:
        raise ValueError(
            f"[Disco {disc_num}] SHA-1 não corresponde ao dump Redump USA oficial!\n"
            f"  Obtido:   {got_sha1}\n"
            f"  Esperado: {spec['sha1']} (CRC32 {spec['crc32']} / MD5 {spec['md5']})\n"
            f"  Patches .xdelta precisam ser gerados sobre a ISO Redump limpa para funcionar no Delta Patcher / UniPatcher."
        )
    print(f"  [OK] Disco {disc_num} Redump verificado (SHA-1={got_sha1})")
    return iso_path


def build_readme_txt(version: str, d1_xdelta_name: str, d2_xdelta_name: str) -> str:
    return (
        f"Resident Evil Remake (GameCube - USA / GBIE08) — Tradução PT-BR ({version})\n"
        f"=========================================================================\n\n"
        f"COMO APLICAR O PATCH (PC ou Android)\n"
        f"------------------------------------\n"
        f"1. Tenha suas cópias originais em inglês (USA / GBIE08, formato .iso Redump):\n"
        f"   - Disco 1: SHA-1 a176666f7d48dde2f464788ea8f2cef28c182537 (CRC32: 24519740)\n"
        f"   - Disco 2: SHA-1 a44bcc7dc3ab10f68727d0ecf722c80a2be41156 (CRC32: 8e5597c1)\n"
        f"   * Se seus arquivos estiverem em .rvz (Dolphin), converta antes para .iso:\n"
        f"     no Dolphin, botão direito no jogo -> Converter arquivo... -> formato ISO.\n\n"
        f"2. Baixe um aplicador de patch .xdelta:\n"
        f"   - PC (Windows/Linux/macOS): Delta Patcher\n"
        f"     https://github.com/marco-calautti/DeltaPatcher/releases\n"
        f"   - Android: UniPatcher (Google Play)\n\n"
        f"3. Aplique cada patch no disco correspondente:\n"
        f"   - Disco 1 (.iso USA) + {d1_xdelta_name}\n"
        f"   - Disco 2 (.iso USA) + {d2_xdelta_name}\n\n"
        f"4. Como jogar:\n"
        f"   - Dolphin (PC/Android): abra diretamente as .iso geradas.\n"
        f"   - Wii (Nintendont): renomeie para game.iso (Disco 1) e disc2.iso (Disco 2)\n"
        f"     dentro de games/Resident Evil [GBIE08]/ no SD/USB.\n"
        f"   - GameCube (Swiss / PicoBoot / SD2SP2): copie as .iso para o SD.\n\n"
        f"Créditos:\n"
        f"- Tradução fã original (GC): Lobo Nintendista e Valclark Junior\n"
        f"- Revisão integral PT-BR e ferramentas: https://github.com/Borjelho/re1-remake-gc-ptbr\n"
    )


def run_xdelta_release(args: argparse.Namespace) -> int:
    import validate

    t0 = time.time()
    xdelta_bin = find_executable(args.xdelta3, ["xdelta3", "xdelta3.exe"], ["xdelta3*.exe"])
    if not xdelta_bin:
        raise FileNotFoundError(
            "Executável 'xdelta3' não encontrado no PATH nem em tools/.\n"
            "Instale o xdelta3 ou coloque xdelta3.exe na pasta tools/ e tente novamente (ou passe --xdelta3)."
        )
    dolphin_bin = find_executable(args.dolphin_tool, ["DolphinTool", "DolphinTool.exe"], ["DolphinTool*.exe"])
    out_dir = args.out_dir if args.out_dir is not None else (BASE_DIR / "release_xdelta")

    print(f"=== Gerador Oficial de Patches .xdelta ({args.version}) ===")
    print(f"  xdelta3: {xdelta_bin}")

    # 1. Verify Redump USA ISOs
    print("\n[1/6] Verificando ISOs Redump USA (GBIE08)...")
    orig_d1 = ensure_redump_iso(1, args.disc1, dolphin_bin)
    orig_d2 = ensure_redump_iso(2, args.disc2, dolphin_bin)

    # 2. Validate texts offline
    print("\n[2/6] Validando textos offline (validate.py)...")
    text_errors, _ = validate_texts_dir(args.texts_dir)
    if text_errors:
        print(f"FALHA: {len(text_errors)} erros em texts/!")
        for err in text_errors[:20]:
            print(" ", err)
        return 1
    print("  [OK] Todos os 8 JSONs de texts/ passaram com 0 erros.")

    # 3. Build patched PT-BR ISOs
    work_dir = out_dir / "_work"
    work_dir.mkdir(parents=True, exist_ok=True)
    patched_d1 = work_dir / "Resident Evil (PT-BR) (Disc 1).iso"
    patched_d2 = work_dir / "Resident Evil (PT-BR) (Disc 2).iso"

    print("\n[3/6] Construindo ISOs PT-BR a partir das ISOs Redump...")
    patch_entries, patch_payload = load_patch_bundle(args.patch_file)
    patch_disc(orig_d1, patched_d1, 0, args.texts_dir, patch_entries, patch_payload)
    patch_disc(orig_d2, patched_d2, 1, args.texts_dir, patch_entries, patch_payload)

    # 4. End-to-end validation on built ISOs
    print("\n[4/6] Validando ISOs PT-BR ponta a ponta (validate.py --isos)...")
    val_rc = validate.main(
        [
            "--isos",
            "--orig-disc1", str(orig_d1),
            "--orig-disc2", str(orig_d2),
            "--patched-disc1", str(patched_d1),
            "--patched-disc2", str(patched_d2),
            "--patch-file", str(args.patch_file),
            "--texts-dir", str(args.texts_dir),
        ]
    )
    if val_rc != 0:
        print("FALHA na validação ponta a ponta das ISOs!")
        return val_rc

    # 5. Generate & round-trip verify .xdelta patches
    print("\n[5/6] Gerando patches .xdelta e validando round-trip (xdelta3 -d)...")
    d1_xd_name = f"Resident Evil (USA) (Disc 1) - PT-BR {args.version}.xdelta"
    d2_xd_name = f"Resident Evil (USA) (Disc 2) - PT-BR {args.version}.xdelta"
    d1_xd = out_dir / d1_xd_name
    d2_xd = out_dir / d2_xd_name

    for label, orig_iso, patched_iso, xd_path in [
        ("Disco 1", orig_d1, patched_d1, d1_xd),
        ("Disco 2", orig_d2, patched_d2, d2_xd),
    ]:
        print(f"  Gerando {xd_path.name}...")
        subprocess.run(
            [str(xdelta_bin), "-9", "-e", "-f", "-s", str(orig_iso), str(patched_iso), str(xd_path)],
            check=True,
        )
        verify_iso = work_dir / f"verify_{label.replace(' ', '_').lower()}.iso"
        print(f"  Verificando round-trip {xd_path.name} ({xd_path.stat().st_size:,} bytes)...")
        subprocess.run(
            [str(xdelta_bin), "-d", "-f", "-s", str(orig_iso), str(xd_path), str(verify_iso)],
            check=True,
        )
        expected_sha = hash_file(patched_iso, "sha256")
        got_sha = hash_file(verify_iso, "sha256")
        verify_iso.unlink()
        if got_sha != expected_sha:
            raise RuntimeError(f"[{label}] Round-trip xdelta3 falhou! SHA-256 divergente.")
        print(f"  [OK] {label} xdelta3 round-trip 100% bit-exato (ISO SHA-256={got_sha[:16]}...)")

    # 6. Package final end-user .zip + SHA256SUMS.txt
    print("\n[6/6] Empacotando .zip final para Release...")
    readme_txt = out_dir / "LEIA-ME.txt"
    readme_txt.write_text(build_readme_txt(args.version, d1_xd_name, d2_xd_name), encoding="utf-8")

    zip_name = f"RE1-Remake-GC-PTBR-{args.version}-xdelta.zip"
    zip_path = out_dir / zip_name
    folder_prefix = f"RE1-Remake-GC-PTBR-{args.version}"
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        zf.write(d1_xd, f"{folder_prefix}/{d1_xd_name}")
        zf.write(d2_xd, f"{folder_prefix}/{d2_xd_name}")
        zf.write(readme_txt, f"{folder_prefix}/LEIA-ME.txt")
        changelog = REPO_ROOT / "CHANGELOG.md"
        if changelog.exists():
            zf.write(changelog, f"{folder_prefix}/CHANGELOG.md")
        license_f = REPO_ROOT / "LICENSE"
        if license_f.exists():
            zf.write(license_f, f"{folder_prefix}/LICENSE")

    sums_lines = [
        f"{hash_file(zip_path, 'sha256')}  {zip_name}",
        f"{hash_file(d1_xd, 'sha256')}  {d1_xd_name}",
        f"{hash_file(d2_xd, 'sha256')}  {d2_xd_name}",
    ]
    sums_path = out_dir / "SHA256SUMS.txt"
    sums_path.write_text("\n".join(sums_lines) + "\n", encoding="utf-8")

    if not args.keep_isos:
        shutil.rmtree(work_dir, ignore_errors=True)

    dt = time.time() - t0
    print(f"\nCONCLUÍDO em {dt:.1f}s!")
    print(f"  Pacote Release: {zip_path} ({zip_path.stat().st_size:,} bytes)")
    print(f"  Checksums:      {sums_path}")
    return 0


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="Compila ISOs PT-BR para teste local ou gera o pacote oficial de patches .xdelta (Redump USA)."
    )
    parser.add_argument("--disc1", type=Path, help="ISO original USA do Disco 1 (GBIE08)")
    parser.add_argument("--disc2", type=Path, help="ISO original USA do Disco 2 (GBIE08)")
    parser.add_argument("--out-dir", type=Path, default=None, help="Pasta de saída (padrão: ./patched ou ./release_xdelta com --xdelta)")
    parser.add_argument("--patch-file", type=Path, default=DEFAULT_PATCH_FILE, help="Caminho do re1_ptbr_assets.patch")
    parser.add_argument("--texts-dir", type=Path, default=DEFAULT_TEXTS_DIR, help="Pasta com os 8 JSONs de texto")
    parser.add_argument(
        "--download-patch",
        action="store_true",
        help="Baixa automaticamente o re1_ptbr_assets.patch da release assets-v1 (com verificação SHA-256) se não existir",
    )
    parser.add_argument(
        "--xdelta",
        action="store_true",
        help="Modo Release: valida Redump USA, compila/valida ISOs, gera os .xdelta com round-trip e monta o .zip",
    )
    parser.add_argument("--version", default=None, help="Tag da versão para --xdelta (ex.: v1.1.0)")
    parser.add_argument("--xdelta3", type=Path, default=None, help="Caminho do executável xdelta3 (para --xdelta)")
    parser.add_argument("--dolphin-tool", type=Path, default=None, help="Caminho do DolphinTool (opcional p/ .rvz)")
    parser.add_argument("--keep-isos", action="store_true", help="Mantém as ISOs PT-BR temporárias no modo --xdelta")
    args = parser.parse_args(argv)

    if args.xdelta and not args.version:
        parser.error("--xdelta exige --version (ex.: --version v1.1.0).")

    if not args.xdelta and not args.disc1 and not args.disc2 and not args.download_patch:
        parser.error("Informe --xdelta --version <tag>, --disc1/--disc2 ou --download-patch.")

    if not args.patch_file.exists():
        if args.download_patch:
            download_patch_from_release(args.patch_file)
        else:
            meta = load_assets_meta()
            url_hint = f"\n  URL: {meta['download_url']}" if meta and meta.get("download_url") else ""
            raise FileNotFoundError(
                f"Arquivo interno de patch não encontrado: {args.patch_file}\n"
                f"Execute com --download-patch ou baixe 're1_ptbr_assets.patch' da release assets-v1.{url_hint}"
            )

    if args.xdelta:
        return run_xdelta_release(args)

    if not args.disc1 and not args.disc2:
        print("Patch binário pronto para uso.")
        return 0

    out_dir = args.out_dir if args.out_dir is not None else Path("patched")
    patch_entries, patch_payload = load_patch_bundle(args.patch_file)
    out_dir.mkdir(parents=True, exist_ok=True)

    if args.disc1:
        patch_disc(
            args.disc1,
            out_dir / "Resident Evil (PT-BR) (Disc 1).iso",
            0,
            args.texts_dir,
            patch_entries,
            patch_payload,
        )
    if args.disc2:
        patch_disc(
            args.disc2,
            out_dir / "Resident Evil (PT-BR) (Disc 2).iso",
            1,
            args.texts_dir,
            patch_entries,
            patch_payload,
        )

    print("\nISOs PT-BR geradas com sucesso!")
    return 0


if __name__ == "__main__":
    sys.exit(main())
