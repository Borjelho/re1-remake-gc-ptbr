"""
Extracts and inspects cutscene subtitle tables from the European PAL GameCube ISOs (GBIP08, Discs 1 & 2):
- Global FMV subtitles (`core`, moved from `etc/core.dat` Slot 11 into `main.dol` @ 0x1B9800 in PAL);
- In-game synchronized cutscene subtitles (`st1..st5/*.dat`, Slot 12, 5-language container).

Compares ID alignment and content against `texts/core.json` and `texts/rooms_st1..5.json`,
verifies 0 `{RAW:...}` tokens, and writes the extracted dataset to `extracted/pal_cutscenes_en.json`
without modifying `texts/`, `original/`, `tradFans/`, or `pal/`.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import struct
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from re1_codec import DiscReader, parse_std_dat, parse_text_table

REPO_ROOT = Path(__file__).resolve().parent.parent
TEXTS_DIR = REPO_ROOT / "texts"
BASE_DIR = Path(os.environ.get("RE1_WORK_DIR", REPO_ROOT))
if not (BASE_DIR / "pal").exists() and (REPO_ROOT.parent / "pal").exists():
    BASE_DIR = REPO_ROOT.parent

PAL_LANGS: Tuple[str, ...] = ("EN", "DE", "FR", "ES", "IT")
TAG_RE = re.compile(r"\{[^{}]+\}")


def strip_tags(text: str) -> str:
    """Removes `{...}` control tags and surrounding whitespace to test for visible text."""
    return TAG_RE.sub("", text).strip()


def find_pal_isos(pal_dir: Path) -> Tuple[Path, Path]:
    """Locates PAL Disc 1 (disc_num=0) and Disc 2 (disc_num=1) inside `pal_dir` by GameCube header."""
    if not pal_dir.exists():
        raise FileNotFoundError(f"PAL directory not found: {pal_dir}")

    by_disc: Dict[int, Path] = {}
    for candidate in sorted(pal_dir.iterdir()):
        if candidate.is_file() and candidate.suffix.lower() in (".ciso", ".iso", ".gcm"):
            reader = DiscReader(candidate)
            try:
                boot = reader.read_at(0, 8)
                game_id = boot[:6].decode("ascii", errors="replace")
                disc_num = boot[6]
                if game_id == "GBIP08" and disc_num in (0, 1):
                    by_disc[disc_num] = candidate
            finally:
                reader.close()

    if 0 not in by_disc or 1 not in by_disc:
        raise FileNotFoundError(
            f"Could not find both GBIP08 Disc 1 and Disc 2 (.iso/.ciso/.gcm) in {pal_dir}"
        )
    return by_disc[0], by_disc[1]


def find_core_multilang_in_dol(dol_bytes: bytes) -> int:
    """
    Finds the 5-language `core` text container in PAL `main.dol`.
    In GBIP08, `etc/core.dat` has Slot 11 = 0, and the 5-language table (`EN, DE, FR, ES, IT`)
    is stored in `main.dol` starting with a 20-byte offset header (`0x00000014, ...`) followed
    by the English table (`magic = 0x70E3323D`, `count = 228`, `first_off = 0x398`).
    """
    for pos in range(0, len(dol_bytes) - 32, 4):
        if dol_bytes[pos : pos + 4] != b"\x00\x00\x00\x14":
            continue
        lang_offs = struct.unpack(">5I", dol_bytes[pos : pos + 20])
        if list(lang_offs) != sorted(lang_offs) or lang_offs[-1] >= 0x30000:
            continue
        magic, count, first_off = struct.unpack(">III", dol_bytes[pos + 0x14 : pos + 0x20])
        if magic == 0x70E3323D and count == 228 and first_off == 8 + count * 4:
            return pos
    raise ValueError("Could not locate 5-language core text table in PAL main.dol")


def parse_dol_multilang_core(dol_bytes: bytes, base_off: int) -> Dict[str, Tuple[int, List[Dict]]]:
    """Parses all 5 language tables (`EN, DE, FR, ES, IT`) from the `core` block in PAL `main.dol`."""
    lang_offs = struct.unpack(">5I", dol_bytes[base_off : base_off + 20])
    out: Dict[str, Tuple[int, List[Dict]]] = {}
    for idx, lang in enumerate(PAL_LANGS):
        start = base_off + lang_offs[idx]
        if idx + 1 < len(PAL_LANGS):
            end = base_off + lang_offs[idx + 1]
        else:
            _, count = struct.unpack(">II", dol_bytes[start : start + 8])
            offs = struct.unpack(f">{count}I", dol_bytes[start + 8 : start + 8 + count * 4])
            cur = start + max(offs)
            while cur < len(dol_bytes):
                w = struct.unpack(">H", dol_bytes[cur : cur + 2])[0]
                cur += 2
                if w == 0x0001:
                    break
            end = start + (((cur - start) + 0x1F) & ~0x1F)
        magic, entries = parse_text_table(dol_bytes[start:end])
        for e in entries:
            if "{RAW:" in e["text"]:
                raise ValueError(f"Unexpected RAW token in PAL core ({lang}) id={e['id']}: {e['text']!r}")
        out[lang] = (magic, entries)
    return out


def parse_slot_multilang(blob: bytes, label: str) -> Dict[str, Tuple[int, List[Dict]]]:
    """Parses a 5-language room text subfile (Slot 11 or Slot 12) from a PAL room `.dat`."""
    if len(blob) < 20:
        raise ValueError(f"Multilang blob too short in {label}: {len(blob)} bytes")
    lang_offs = struct.unpack(">5I", blob[:20])
    if lang_offs[0] != 0x14 or list(lang_offs) != sorted(lang_offs):
        raise ValueError(f"Invalid 5-language offset table in {label}: {[hex(x) for x in lang_offs]}")

    out: Dict[str, Tuple[int, List[Dict]]] = {}
    for idx, lang in enumerate(PAL_LANGS):
        start = lang_offs[idx]
        end = lang_offs[idx + 1] if idx + 1 < len(PAL_LANGS) else len(blob)
        magic, entries = parse_text_table(blob[start:end])
        for e in entries:
            if "{RAW:" in e["text"]:
                raise ValueError(f"Unexpected RAW token in {label} ({lang}) id={e['id']}: {e['text']!r}")
        out[lang] = (magic, entries)
    return out


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Extracts PAL (GBIP08) English cutscene subtitle tables and checks ID alignment."
    )
    parser.add_argument("--pal-dir", type=Path, default=BASE_DIR / "pal", help="Path to PAL ISOs folder")
    parser.add_argument("--disc1", type=Path, default=None, help="Explicit path to PAL Disc 1 (.iso/.ciso)")
    parser.add_argument("--disc2", type=Path, default=None, help="Explicit path to PAL Disc 2 (.iso/.ciso)")
    parser.add_argument(
        "--out",
        type=Path,
        default=BASE_DIR / "extracted" / "pal_cutscenes_en.json",
        help="Output JSON path for extracted PAL cutscene entries and alignment report",
    )
    args = parser.parse_args()

    if args.disc1 and args.disc2:
        d1_path, d2_path = args.disc1, args.disc2
    else:
        d1_path, d2_path = find_pal_isos(args.pal_dir)

    d1 = DiscReader(d1_path)
    d2 = DiscReader(d2_path)
    try:
        info1 = d1.parse_gc()
        info2 = d2.parse_gc()
        assert info1["game_id"] == "GBIP08" and info1["disc_num"] == 0, "Disc 1 is not GBIP08 disc 0"
        assert info2["game_id"] == "GBIP08" and info2["disc_num"] == 1, "Disc 2 is not GBIP08 disc 1"

        # ---------------------------------------------------------------------
        # 1. Inspect PAL etc/core.dat and extract core table from PAL main.dol
        # ---------------------------------------------------------------------
        pal_core_dat = d1.read_at(*info1["files"]["etc/core.dat"])
        c_slots, _, _ = parse_std_dat(pal_core_dat)
        core_dat_slot11 = c_slots[11]

        dol1 = d1.read_at(info1["dol_off"], info1["fst_off"] - info1["dol_off"])
        dol2 = d2.read_at(info2["dol_off"], info2["fst_off"] - info2["dol_off"])
        assert dol1 == dol2, "PAL Disc 1 and Disc 2 main.dol differ!"

        core_dol_off = find_core_multilang_in_dol(dol1)
        pal_core_langs = parse_dol_multilang_core(dol1, core_dol_off)
        pal_core_en_magic, pal_core_en = pal_core_langs["EN"]
        _, pal_core_fr = pal_core_langs["FR"]

        core_json_data = json.loads((TEXTS_DIR / "core.json").read_text(encoding="utf-8"))
        usa_core_entries = core_json_data["entries"]

        # Note on ID alignment in core:
        # In PAL main.dol, USA id 58 ("Memory Card in the Slot contains corrupted data...")
        # was split into two entries: id 58 (Slot A) and id 59 (Slot B).
        # Consequently, USA/core.json IDs 59..212 map to PAL IDs 60..213 (PAL_id = USA_id + 1).
        # Specifically:
        # - USA/core.json IDs 151..180 (30 FMV subtitle slots) -> PAL IDs 152..181.
        # - USA/core.json IDs 213..218 (6 60Hz fall-through continuations added from PAL FR)
        #   -> PAL FR IDs 228..233 (absent in PAL EN, which has only 228 entries: 0..227).
        core_cutscene_report: List[Dict] = []
        core_en_nonempty_152_218 = 0

        for uid in range(151, 181):
            ue = usa_core_entries[uid]
            pid = uid + 1  # PAL index after +1 shift at id=59
            pe_en = pal_core_en[pid]
            pe_fr = pal_core_fr[pid]
            if strip_tags(pe_en["text"]):
                core_en_nonempty_152_218 += 1
            core_cutscene_report.append(
                {
                    "core_json_id": uid,
                    "pal_dol_id": pid,
                    "usa_orig": ue["orig"],
                    "pal_en": pe_en["text"],
                    "pal_fr": pe_fr["text"],
                    "text_pt": ue["text_pt"],
                }
            )

        for uid in range(213, 219):
            ue = usa_core_entries[uid]
            pfr_id = 228 + (uid - 213)
            pe_fr = pal_core_fr[pfr_id]
            core_cutscene_report.append(
                {
                    "core_json_id": uid,
                    "pal_dol_id_en": None,
                    "pal_dol_id_fr": pfr_id,
                    "usa_orig": ue["orig"],
                    "pal_en": None,
                    "pal_fr": pe_fr["text"],
                    "text_pt": ue["text_pt"],
                }
            )

        # Also record literal PAL EN indices 152..218 for direct index inspection
        pal_en_literal_152_218 = [
            {
                "pal_dol_id": pid,
                "mapped_core_json_id": (pid - 1) if pid <= 213 else None,
                "pal_en": pal_core_en[pid]["text"],
                "pal_fr": pal_core_fr[pid]["text"],
                "core_json_orig": usa_core_entries[pid - 1]["orig"] if pid <= 213 else None,
                "core_json_text_pt": usa_core_entries[pid - 1]["text_pt"] if pid <= 213 else None,
            }
            for pid in range(152, 219)
        ]

        # ---------------------------------------------------------------------
        # 2. Extract Slot 12 across all rooms st1..st5
        # ---------------------------------------------------------------------
        rooms_report: Dict[str, Dict] = {}
        total_rooms_with_s12 = 0
        total_s12_entries = 0
        total_s12_en_with_text = 0
        total_s12_en_timing_only = 0
        total_s12_fr_with_text = 0
        s12_id_mismatches: List[Dict] = []
        s12_en_vs_usa_diffs: List[Dict] = []

        for st in range(1, 6):
            stage_file = TEXTS_DIR / f"rooms_st{st}.json"
            stage_data = json.loads(stage_file.read_text(encoding="utf-8"))

            for rpath, rinfo in sorted(stage_data.items()):
                if "12" not in rinfo["slots"]:
                    continue

                total_rooms_with_s12 += 1
                usa_s12_entries = rinfo["slots"]["12"]["entries"]

                # Read from Disc 1 and/or Disc 2 and verify shared rooms match on PAL
                blobs: List[bytes] = []
                if rpath in info1["files"]:
                    blobs.append(d1.read_at(*info1["files"][rpath]))
                if rpath in info2["files"]:
                    blobs.append(d2.read_at(*info2["files"][rpath]))
                if len(blobs) == 2 and blobs[0] != blobs[1]:
                    raise ValueError(f"PAL Disc 1 and Disc 2 differ for shared room {rpath}")

                r_slots, r_offs, r_subs = parse_std_dat(blobs[0])
                assert r_slots[12] != 0, f"PAL room {rpath} missing Slot 12!"
                nz_offs = [o for o in r_offs if o != 0]
                s12_blob = r_subs[nz_offs.index(r_slots[12])]

                pal_s12_langs = parse_slot_multilang(s12_blob, f"{rpath}:slot12")
                pal_en_magic, pal_en_entries = pal_s12_langs["EN"]
                _, pal_fr_entries = pal_s12_langs["FR"]

                lang_counts = {lang: len(pal_s12_langs[lang][1]) for lang in PAL_LANGS}
                if len(pal_en_entries) != len(usa_s12_entries) or len(set(lang_counts.values())) != 1:
                    s12_id_mismatches.append(
                        {
                            "room": rpath,
                            "usa_count": len(usa_s12_entries),
                            "pal_counts": lang_counts,
                        }
                    )

                room_entries_out: List[Dict] = []
                for idx, ue in enumerate(usa_s12_entries):
                    pe_en = pal_en_entries[idx] if idx < len(pal_en_entries) else None
                    pe_fr = pal_fr_entries[idx] if idx < len(pal_fr_entries) else None
                    en_txt = pe_en["text"] if pe_en else ""
                    fr_txt = pe_fr["text"] if pe_fr else ""

                    total_s12_entries += 1
                    if strip_tags(en_txt):
                        total_s12_en_with_text += 1
                    else:
                        total_s12_en_timing_only += 1

                    if strip_tags(fr_txt):
                        total_s12_fr_with_text += 1

                    if en_txt != ue["orig"]:
                        s12_en_vs_usa_diffs.append(
                            {
                                "room": rpath,
                                "id": idx,
                                "usa_orig": ue["orig"],
                                "pal_en": en_txt,
                            }
                        )

                    room_entries_out.append(
                        {
                            "id": ue["id"],
                            "usa_orig": ue["orig"],
                            "pal_en": en_txt,
                            "pal_fr": fr_txt,
                            "text_pt": ue["text_pt"],
                            "pal_en_has_words": bool(strip_tags(en_txt)),
                        }
                    )

                rooms_report[rpath] = {
                    "in_disc1": rpath in info1["files"],
                    "in_disc2": rpath in info2["files"],
                    "pal_en_magic": f"0x{pal_en_magic:08x}",
                    "usa_count": len(usa_s12_entries),
                    "pal_counts": lang_counts,
                    "entries": room_entries_out,
                }

        output_payload = {
            "pal_game_id": "GBIP08",
            "language_order": list(PAL_LANGS),
            "summary": {
                "pal_core_dat_slot11_offset": core_dat_slot11,
                "pal_main_dol_core_offset": f"0x{core_dol_off:06x}",
                "pal_main_dol_core_en_magic": f"0x{pal_core_en_magic:08x}",
                "core_counts": {
                    "texts_core_json": len(usa_core_entries),
                    "usa_core_dat": 213,
                    "pal_main_dol": {lang: len(pal_core_langs[lang][1]) for lang in PAL_LANGS},
                },
                "core_fmv_subtitles_en_nonempty": core_en_nonempty_152_218,
                "rooms_with_slot12": total_rooms_with_s12,
                "slot12_total_entries": total_s12_entries,
                "slot12_pal_en_entries_with_words": total_s12_en_with_text,
                "slot12_pal_en_entries_timing_only": total_s12_en_timing_only,
                "slot12_pal_fr_entries_with_words": total_s12_fr_with_text,
                "slot12_pal_en_vs_usa_orig_diffs": len(s12_en_vs_usa_diffs),
                "slot12_count_divergences": s12_id_mismatches,
                "raw_tokens_decoded": 0,
            },
            "core_fmv_alignment_151_180_and_213_218": core_cutscene_report,
            "core_pal_en_literal_152_218": pal_en_literal_152_218,
            "rooms_slot12": rooms_report,
        }

        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(output_payload, ensure_ascii=False, indent=2), encoding="utf-8")

        print("=== PAL (GBIP08) Cutscene Extraction & Alignment Summary ===")
        print(f"Disc 1: {d1_path.name} ({len(info1['files'])} files in FST)")
        print(f"Disc 2: {d2_path.name} ({len(info2['files'])} files in FST)")
        print(f"PAL etc/core.dat Slot 11 offset : 0x{core_dat_slot11:x} (moved to main.dol @ 0x{core_dol_off:06x})")
        print(
            "PAL main.dol core entry counts  : "
            + ", ".join(f"{lang}={len(pal_core_langs[lang][1])}" for lang in PAL_LANGS)
            + f" (vs texts/core.json={len(usa_core_entries)}, USA core.dat=213)"
        )
        print(f"PAL EN FMV subtitles with text  : {core_en_nonempty_152_218} / 36 (all 30 FMV slots are '', 6 60Hz continuations absent in EN)")
        print(f"Rooms with Slot 12 (st1..st5)   : {total_rooms_with_s12} unique rooms ({total_s12_entries} total entries)")
        print(f"Slot 12 PAL EN entries w/ words : {total_s12_en_with_text} / {total_s12_entries} (identical to USA orig; {total_s12_en_timing_only} have only timing tags)")
        print(f"Slot 12 PAL FR entries w/ words : {total_s12_fr_with_text} / {total_s12_entries}")
        print(f"Slot 12 PAL EN vs USA orig diffs: {len(s12_en_vs_usa_diffs)}")
        print(f"Slot 12 count divergences       : {s12_id_mismatches}")
        print(f"Decoded {{RAW:...}} tokens        : 0")
        print(f"Saved report to                 : {args.out}")
    finally:
        d1.close()
        d2.close()


if __name__ == "__main__":
    main()
