"""
Builds official Redump-compatible `.xdelta` patches for Resident Evil Remake (GameCube — USA / GBIE08)
and packages the end-user release `.zip` ready for Delta Patcher (PC) and UniPatcher (Android).

Pipeline:
  1. Verifies clean USA Redump ISOs (optional automatic `.rvz -> .iso` conversion via DolphinTool).
  2. Runs offline text validation (`validate_texts.py`).
  3. Builds patched PT-BR Disc 1 & Disc 2 ISOs via `apply_patch.py`.
  4. Runs full end-to-end binary verification (`validate_isos.py`).
  5. Generates `.xdelta` patches via `xdelta3` and verifies 100% bit-exact round-trip (`xdelta3 -d`).
  6. Writes `LEIA-ME.txt`, `SHA256SUMS.txt`, and `RE1-Remake-GC-PTBR-<version>-xdelta.zip`.

Usage:
    python scripts/create_xdelta.py --version v1.1.0
    python scripts/create_xdelta.py --version v1.1.0 --disc1 "original/Resident Evil (USA) (Disc 1).iso" --disc2 "original/Resident Evil (USA) (Disc 2).iso"
"""
from __future__ import annotations

import argparse
import hashlib
import os
import shutil
import subprocess
import sys
import time
import zipfile
from pathlib import Path
from typing import Dict, List, Optional

import validate_isos
from apply_patch import DEFAULT_PATCH_FILE, DEFAULT_TEXTS_DIR, load_patch_bundle, patch_disc
from re1_codec import GC_MINI_DVD_SIZE
from validate_texts import validate_texts_dir

REPO_ROOT = Path(__file__).resolve().parent.parent
BASE_DIR = Path(os.environ.get("RE1_WORK_DIR", REPO_ROOT))
if not (BASE_DIR / "original").exists() and (REPO_ROOT.parent / "original").exists():
    BASE_DIR = REPO_ROOT.parent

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


def hash_file(path: Path, algo: str = "sha256") -> str:
    h = hashlib.new(algo)
    with open(path, "rb") as f:
        while True:
            chunk = f.read(8 * 1024 * 1024)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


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


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="Gera os patches .xdelta oficiais (Redump USA) e o .zip pronto para Delta Patcher / UniPatcher."
    )
    parser.add_argument("--version", required=True, help="Tag da versão (ex.: v1.1.0)")
    parser.add_argument("--disc1", type=Path, default=None, help="ISO Redump USA do Disco 1")
    parser.add_argument("--disc2", type=Path, default=None, help="ISO Redump USA do Disco 2")
    parser.add_argument("--xdelta3", type=Path, default=None, help="Caminho do executável xdelta3")
    parser.add_argument("--dolphin-tool", type=Path, default=None, help="Caminho do DolphinTool (opcional p/ .rvz)")
    parser.add_argument("--patch-file", type=Path, default=DEFAULT_PATCH_FILE, help="Caminho do re1_ptbr_assets.patch")
    parser.add_argument("--texts-dir", type=Path, default=DEFAULT_TEXTS_DIR, help="Pasta com os 8 JSONs de texto")
    parser.add_argument("--out-dir", type=Path, default=BASE_DIR / "release_xdelta", help="Pasta de saída dos .xdelta e .zip")
    parser.add_argument("--keep-isos", action="store_true", help="Mantém as ISOs PT-BR temporárias geradas")
    args = parser.parse_args(argv)

    t0 = time.time()
    xdelta_bin = find_executable(args.xdelta3, ["xdelta3", "xdelta3.exe"], ["xdelta3*.exe"])
    if not xdelta_bin:
        raise FileNotFoundError(
            "Executável 'xdelta3' não encontrado no PATH nem em tools/.\n"
            "Instale o xdelta3 ou coloque xdelta3.exe na pasta tools/ e tente novamente (ou passe --xdelta3)."
        )
    dolphin_bin = find_executable(args.dolphin_tool, ["DolphinTool", "DolphinTool.exe"], ["DolphinTool*.exe"])

    print(f"=== Gerador Oficial de Patches .xdelta ({args.version}) ===")
    print(f"  xdelta3: {xdelta_bin}")

    # 1. Verify Redump USA ISOs
    print("\n[1/6] Verificando ISOs Redump USA (GBIE08)...")
    orig_d1 = ensure_redump_iso(1, args.disc1, dolphin_bin)
    orig_d2 = ensure_redump_iso(2, args.disc2, dolphin_bin)

    # 2. Validate texts offline
    print("\n[2/6] Validando textos offline (validate_texts.py)...")
    text_errors, _ = validate_texts_dir(args.texts_dir)
    if text_errors:
        print(f"FALHA: {len(text_errors)} erros em texts/!")
        for err in text_errors[:20]:
            print(" ", err)
        return 1
    print("  [OK] Todos os 8 JSONs de texts/ passaram com 0 erros.")

    # 3. Build patched PT-BR ISOs
    work_dir = args.out_dir / "_work"
    work_dir.mkdir(parents=True, exist_ok=True)
    patched_d1 = work_dir / "Resident Evil (PT-BR) (Disc 1).iso"
    patched_d2 = work_dir / "Resident Evil (PT-BR) (Disc 2).iso"

    print("\n[3/6] Construindo ISOs PT-BR a partir das ISOs Redump...")
    patch_entries, patch_payload = load_patch_bundle(args.patch_file)
    patch_disc(orig_d1, patched_d1, 0, args.texts_dir, patch_entries, patch_payload)
    patch_disc(orig_d2, patched_d2, 1, args.texts_dir, patch_entries, patch_payload)

    # 4. End-to-end validation on built ISOs
    print("\n[4/6] Validando ISOs PT-BR ponta a ponta (validate_isos.py)...")
    val_rc = validate_isos.main(
        [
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
    d1_xd = args.out_dir / d1_xd_name
    d2_xd = args.out_dir / d2_xd_name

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
    readme_txt = args.out_dir / "LEIA-ME.txt"
    readme_txt.write_text(build_readme_txt(args.version, d1_xd_name, d2_xd_name), encoding="utf-8")

    zip_name = f"RE1-Remake-GC-PTBR-{args.version}-xdelta.zip"
    zip_path = args.out_dir / zip_name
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
    sums_path = args.out_dir / "SHA256SUMS.txt"
    sums_path.write_text("\n".join(sums_lines) + "\n", encoding="utf-8")

    if not args.keep_isos:
        shutil.rmtree(work_dir, ignore_errors=True)

    dt = time.time() - t0
    print(f"\nCONCLUÍDO em {dt:.1f}s!")
    print(f"  Pacote Release: {zip_path} ({zip_path.stat().st_size:,} bytes)")
    print(f"  Checksums:      {sums_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
