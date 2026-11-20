"""
Extracts official English cutscene subtitles from the PC version of Resident Evil HD Remaster
(MT Framework `.arc` / `.gmd` archives) for all cutscene entries that had empty or timing-only
`"orig"` fields in the GameCube USA release (`GBIE08`):
- `core.json` entries `152..180` and `213..218` (`EventMes_Opening_eng` + `EventMes_Ending_eng`);
- `rooms_st1.json`..`rooms_st5.json` Slot 12 (`EventMes_eXXX_eng` inside `mes_rXXX.arc`).

Converts GMD tags (`<SPD 0>`, `<PAGE>`, `<TIME N>`, `<YN>`) to GameCube codec tags
(`{OP2:0}`, `{PAGE}`, `{W:N//2}`, `{YESNO}`), verifies 100% compatibility with `re1_codec.py`
(0 `{RAW:...}` tokens), writes `extracted/hd_cutscenes_en.json`, and populates only the missing
`"orig"` fields in `texts/core.json` and `texts/rooms_st1..5.json` without touching `text_pt`,
`trad_fan`, or any binary layout metadata (`id`, `phys_rank`, `shared_with`, `lead_zero`, `terminated`).
"""
from __future__ import annotations

import argparse
import json
import os
import re
import struct
import zlib
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from re1_codec import decode_words, encode_words

REPO_ROOT = Path(__file__).resolve().parent.parent
TEXTS_DIR = REPO_ROOT / "texts"
BASE_DIR = Path(os.environ.get("RE1_WORK_DIR", REPO_ROOT))
if not (BASE_DIR / "original").exists() and (REPO_ROOT.parent / "original").exists():
    BASE_DIR = REPO_ROOT.parent

TAG_RE = re.compile(r"\{[^{}]+\}")
GMD_TYPE_HASH = 0x242BB29A


def strip_tags(text: Optional[str]) -> str:
    """Removes `{...}` control tags and surrounding whitespace to test for visible English words."""
    if not text:
        return ""
    return TAG_RE.sub("", text).strip()


def find_hd_remaster_dir(explicit_dir: Optional[Path] = None) -> Path:
    """Locates the Resident Evil HD Remaster installation directory via CLI, env var, or default Steam paths."""
    candidates: List[Path] = []
    if explicit_dir:
        candidates.append(explicit_dir)
    if "RE1_HD_DIR" in os.environ:
        candidates.append(Path(os.environ["RE1_HD_DIR"]))
    if (BASE_DIR / "hd_remaster").exists():
        candidates.append(BASE_DIR / "hd_remaster")

    program_files_x86 = os.environ.get("PROGRAMFILES(X86)", r"C:\Program Files (x86)")
    candidates.append(Path(program_files_x86) / "Steam" / "steamapps" / "common" / "Resident Evil Biohazard HD REMASTER")

    for cand in candidates:
        if (cand / "nativePC" / "arc" / "id" / "e_rom").exists():
            return cand
    raise FileNotFoundError(
        "Could not locate Resident Evil HD Remaster directory. Pass --hd-dir or set RE1_HD_DIR."
    )


def parse_arc(arc_path: Path) -> Dict[str, Tuple[int, bytes]]:
    """Decompresses all zlib subfiles from a PC MT Framework `.arc` container."""
    data = arc_path.read_bytes()
    magic, _version, count = struct.unpack("<4sHH", data[:8])
    if magic != b"ARC\x00":
        raise ValueError(f"Unexpected ARC magic {magic!r} in {arc_path}")
    entries: Dict[str, Tuple[int, bytes]] = {}
    for i in range(count):
        off = 8 + i * 80
        name_raw, type_hash, zsize, usize_flags, data_off = struct.unpack("<64sIIII", data[off : off + 80])
        name = name_raw.split(b"\x00", 1)[0].decode("ascii", errors="replace")
        usize = usize_flags & 0x1FFFFFFF
        blob = zlib.decompress(data[data_off : data_off + zsize])
        if len(blob) != usize:
            raise ValueError(f"Decompressed size mismatch in {arc_path}:{name} ({len(blob)} != {usize})")
        entries[name] = (type_hash, blob)
    return entries


def parse_gmd(blob: bytes) -> Tuple[str, List[Tuple[str, str]]]:
    """Parses an MT Framework GMD v1.3.2 (`0x00010302`) text table into `(label, string)` pairs."""
    magic, _ver, _lang, _u1, _u2, label_cnt, str_cnt, label_sz, str_sz, name_len = struct.unpack(
        "<4sIIII5I", blob[:40]
    )
    if magic != b"GMD\x00":
        raise ValueError(f"Unexpected GMD magic {magic!r}")
    gname = blob[40 : 40 + name_len].decode("ascii", errors="replace")
    str_start = len(blob) - str_sz
    label_start = str_start - label_sz
    labels = [s.decode("utf-8") for s in blob[label_start:str_start].split(b"\x00")[:-1]]
    strings = [s.decode("utf-8") for s in blob[str_start:].split(b"\x00")[:-1]]
    if len(labels) != label_cnt or len(strings) != str_cnt:
        raise ValueError(f"GMD count mismatch in {gname}: labels {len(labels)}/{label_cnt}, strings {len(strings)}/{str_cnt}")
    return gname, list(zip(labels, strings))


def gmd_to_gc_tags(text: str) -> str:
    """
    Converts HD Remaster GMD control tags and typography into GameCube `re1_codec.py` format:
    - `<SPD 0>...</SPD>` -> `{OP2:0}`
    - `<PAGE>\\r\\n` / `<PAGE>` -> `{PAGE}`
    - `<TIME N>` (60fps frames) -> `{W:N//2}` (30fps GameCube wait units; `<TIME 217>` -> `{W:65497}`)
    - `<YN>` -> `{YESNO}`
    - Normalizes fullwidth `！` (`U+FF01`) to `!` and curly apostrophes to `'`.
    """
    if text == "Invalid Message":
        return ""
    s = text.replace("\r\n", "\n").replace("！", "!").replace("’", "'").replace("‘", "'")
    has_spd0 = "<SPD 0>" in s
    s = s.replace("<SPD 0>", "").replace("</SPD>", "")
    s = s.replace("<PAGE>\n", "{PAGE}").replace("<PAGE>", "{PAGE}")
    s = s.replace("<YN>", "{YESNO}")

    def repl_time(m: re.Match) -> str:
        t = int(m.group(1))
        if t == 217:
            return "{W:65497}"
        return f"{{W:{t // 2}}}"

    s = re.sub(r"<TIME (\d+)>", repl_time, s)
    if has_spd0 and s.strip():
        s = "{OP2:0}" + s
    return s


def verify_codec_clean(text: str, loc: str) -> None:
    """Verifies that a converted string encodes and decodes via `re1_codec.py` with 0 `{RAW:...}` tokens."""
    words = encode_words(text)
    decoded, _, _ = decode_words(words)
    if "{RAW:" in decoded:
        raise ValueError(f"Unexpected RAW token after roundtrip in {loc}: {decoded!r}")


def build_core_fmv_orig_map(
    op_pairs: List[Tuple[str, str]],
    ed_pairs: List[Tuple[str, str]],
) -> Dict[int, str]:
    """
    Maps `EventMes_Opening_eng` (17 entries) and `EventMes_Ending_eng` (13 entries)
    onto `core.json` IDs `152..180` and the 6 60Hz fall-through continuation entries `213..218`,
    preserving the exact 50Hz/60Hz fall-through branching tags of the GameCube table.
    """
    if len(op_pairs) != 17 or len(ed_pairs) != 13:
        raise ValueError(f"Unexpected Opening/Ending entry counts: {len(op_pairs)}, {len(ed_pairs)}")

    # For non-chained FMV entries (156..160, 162..180), convert directly 1-to-1
    all_fmv = op_pairs + ed_pairs
    out: Dict[int, str] = {}
    for idx, (_lbl, raw_s) in enumerate(all_fmv):
        cid = 151 + idx
        if cid == 151:
            # movie_op_00 is empty in English because "July 1998 / Raccoon Forest" is burned into the video
            continue
        out[cid] = gmd_to_gc_tags(raw_s)

    # Split the 5 60Hz fall-through chains (152->213, 153->214, 154->215, 155->216->217, 161->218)
    # to mirror the exact GameCube fall-through structure in core.json:
    # 1) 152 -> 213 (movie_op_01)
    out[152] = "{OP2:0}Alpha team is flying around the\nforest zone {IF:7,13}{BR2:ffff,d5}{W:14}"
    out[213] = "{W:66}{PAGE}situated in northwest Raccoon City"

    # 2) 153 -> 214 (movie_op_02)
    out[153] = "{OP2:0}where we are searching for the\nhelicopter of our compatriots, {IF:7,13}{BR2:ffff,d6}{W:18}"
    out[214] = "{W:89}{PAGE}Bravo team, who disappeared during\nthe middle of their mission."

    # 3) 154 -> 215 (movie_op_03)
    out[154] = "{OP2:0}Bizarre murder cases have recently\noccurred in {IF:7,13}{BR2:ffff,d7}{W:13}"
    out[215] = "{W:62}{PAGE}Raccoon City."

    # 4) 155 -> 216 -> 217 (movie_op_04)
    out[155] = "{OP2:0}There are outlandish reports of\nfamilies {IF:7,13}{BR2:ffff,d8}{W:14}"
    out[216] = "{W:66}{PAGE}being attacked by a group of about\nten people. {IF:7,13}{BR2:ffff,d9}{W:14}"
    out[217] = "{W:66}{PAGE}Victims were apparently eaten."

    # 5) 161 -> 218 (movie_op_10)
    out[161] = "{OP2:0}We continued our search for the\nother {IF:7,13}{BR2:ffff,da}{W:10}"
    out[218] = "{W:50}{PAGE}members."

    for cid, txt in out.items():
        verify_codec_clean(txt, f"core[{cid}]")
    return out


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Extracts missing English cutscene subtitles from Resident Evil HD Remaster (PC)."
    )
    parser.add_argument("--hd-dir", type=Path, default=None, help="Path to Resident Evil Biohazard HD REMASTER")
    parser.add_argument(
        "--out",
        type=Path,
        default=BASE_DIR / "extracted" / "hd_cutscenes_en.json",
        help="Output path for the standalone extracted JSON report",
    )
    parser.add_argument(
        "--update-texts",
        action="store_true",
        default=True,
        help="Populate missing 'orig' fields in texts/core.json and texts/rooms_st1..5.json (default: True)",
    )
    parser.add_argument(
        "--no-update-texts",
        dest="update_texts",
        action="store_false",
        help="Do not modify texts/*.json; only write the standalone report to --out",
    )
    args = parser.parse_args()

    hd_dir = find_hd_remaster_dir(args.hd_dir)
    erom_dir = hd_dir / "nativePC" / "arc" / "id" / "e_rom"
    mes_dir = erom_dir / "text" / "eng" / "mes"

    # 1. Extract Opening & Ending FMV subtitles from gallery_eng.arc
    gal_entries = parse_arc(erom_dir / "gallery" / "gallery_eng.arc")
    _, op_pairs = parse_gmd(gal_entries["id\\e_rom\\common\\text\\eng\\EventMes_Opening_eng"][1])
    _, ed_pairs = parse_gmd(gal_entries["id\\e_rom\\common\\text\\eng\\EventMes_Ending_eng"][1])
    core_fmv_map = build_core_fmv_orig_map(op_pairs, ed_pairs)

    core_path = TEXTS_DIR / "core.json"
    core_data = json.loads(core_path.read_text(encoding="utf-8"))
    core_extracted_list: List[Dict] = []
    core_updated_count = 0

    for entry in core_data["entries"]:
        cid = entry["id"]
        if cid in core_fmv_map:
            new_orig = core_fmv_map[cid]
            old_orig = entry["orig"]
            if not strip_tags(old_orig):
                if args.update_texts:
                    entry["orig"] = new_orig
                core_updated_count += 1
            core_extracted_list.append(
                {
                    "id": cid,
                    "old_orig": old_orig,
                    "hd_orig": new_orig,
                    "text_pt": entry["text_pt"],
                }
            )

    if args.update_texts:
        core_path.write_text(json.dumps(core_data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    # 2. Extract Slot 12 room cutscene subtitles from mes_rXXX.arc (EventMes_eXXX_eng)
    rooms_extracted: Dict[str, List[Dict]] = {}
    total_s12_entries = 0
    s12_already_had_en = 0
    s12_filled_from_hd = 0
    s12_silent_in_both = 0

    for st in range(1, 6):
        stage_path = TEXTS_DIR / f"rooms_st{st}.json"
        stage_data = json.loads(stage_path.read_text(encoding="utf-8"))
        stage_modified = False

        for rpath, rinfo in sorted(stage_data.items()):
            if "12" not in rinfo["slots"]:
                continue

            rcode = rpath.split("/")[1].split(".")[0]  # e.g. r100
            ecode = "e" + rcode[1:]                    # e.g. e100
            arc_path = mes_dir / f"mes_{rcode}.arc"
            arc_entries = parse_arc(arc_path)
            ev_key = f"id\\e_rom\\common\\text\\eng\\EventMes_{ecode}_eng"
            _, gmd_pairs = parse_gmd(arc_entries[ev_key][1])

            s12_entries = rinfo["slots"]["12"]["entries"]
            if len(gmd_pairs) < len(s12_entries):
                raise ValueError(f"{rpath}: GMD has fewer entries ({len(gmd_pairs)}) than GC ({len(s12_entries)})")

            room_out: List[Dict] = []
            for idx, entry in enumerate(s12_entries):
                total_s12_entries += 1
                lbl, raw_hd = gmd_pairs[idx]
                hd_conv = gmd_to_gc_tags(raw_hd)
                verify_codec_clean(hd_conv, f"{rpath}:s12[{idx}]")

                old_orig = entry["orig"]
                if strip_tags(old_orig):
                    s12_already_had_en += 1
                    status = "preserved_usa_orig"
                elif strip_tags(hd_conv):
                    s12_filled_from_hd += 1
                    status = "filled_from_hd"
                    if args.update_texts:
                        entry["orig"] = hd_conv
                        stage_modified = True
                else:
                    s12_silent_in_both += 1
                    status = "silent_in_both"

                room_out.append(
                    {
                        "id": entry["id"],
                        "gmd_label": lbl,
                        "status": status,
                        "old_orig": old_orig,
                        "hd_orig": hd_conv,
                        "final_orig": entry["orig"],
                        "text_pt": entry["text_pt"],
                    }
                )
            rooms_extracted[rpath] = room_out

        if args.update_texts and stage_modified:
            stage_path.write_text(json.dumps(stage_data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    report = {
        "source": str(hd_dir),
        "summary": {
            "core_fmv_filled": core_updated_count,
            "rooms_with_slot12": len(rooms_extracted),
            "slot12_total_entries": total_s12_entries,
            "slot12_preserved_usa_orig": s12_already_had_en,
            "slot12_filled_from_hd": s12_filled_from_hd,
            "slot12_silent_in_both": s12_silent_in_both,
            "total_missing_subtitles_filled": core_updated_count + s12_filled_from_hd,
            "raw_tokens_decoded": 0,
            "texts_json_updated": args.update_texts,
        },
        "core_fmv_subtitles": core_extracted_list,
        "rooms_slot12": rooms_extracted,
    }

    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print("=== Resident Evil HD Remaster (PC) Cutscene Subtitle Extraction ===")
    print(f"HD Remaster directory           : {hd_dir}")
    print(f"core.json FMV entries filled    : {core_updated_count} (IDs 152..180 and 213..218)")
    print(f"Slot 12 rooms processed         : {len(rooms_extracted)} rooms ({total_s12_entries} total entries)")
    print(f"Slot 12 preserved USA 'orig'    : {s12_already_had_en} (interactive prompts / examine lines)")
    print(f"Slot 12 filled from HD Remaster : {s12_filled_from_hd} (voiced cutscene subtitles)")
    print(f"Slot 12 silent/pause in both    : {s12_silent_in_both}")
    print(f"Total missing subtitles filled  : {core_updated_count + s12_filled_from_hd}")
    print(f"Codec roundtrip {{RAW:...}} count : 0")
    print(f"Updated texts/*.json 'orig'     : {args.update_texts}")
    print(f"Standalone extraction report    : {args.out}")


if __name__ == "__main__":
    main()
