"""
Offline Text & Codec Quality Gate for Resident Evil Remake PT-BR (GBIE08).

Validates all 8 JSON files in `texts/` WITHOUT requiring any GameCube ISO:
- JSON structure, expected entry counts, sequential IDs, and valid table magics
- 16-bit Big-Endian codec round-trip via `re1_codec.py` (0 unknown tags, 0 `{RAW:...}`)
- Fixed binary buffer budgets for `subscr/subscr.dat` Table 1 (25,344 B) and Table 2 (55,360 B)
- 60Hz FMV fall-through chains (`core.json`) and multi-part document chains (`subscr_docs.json`)
- Structural opcode fidelity against `orig` (or `trad_fan` for PAL FMV subtitles)
- Subtitle sync `{W:...}` and `{YESNO}` preservation in room Slot 12
- Visual line-width / page-height bounds and forbidden regression patterns

Usage:
    python scripts/validate_texts.py
    python scripts/validate_texts.py --texts-dir ./texts
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from re1_codec import (
    SUBSCR_T1_END,
    SUBSCR_T1_START,
    SUBSCR_T2_END,
    SUBSCR_T2_START,
    build_text_table,
    parse_text_table,
)

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_TEXTS_DIR = REPO_ROOT / "texts"

TOK_RE = re.compile(r"\{([^{}]+)\}")

# Structural control opcodes that MUST match Capcom's original USA logic in core[0..212], subscr, and slot 11:
CRITICAL_OP_PREFIXES = (
    "IF:",
    "BR1:",
    "BR2:",
    "VAR:",
    "YESNO",
    "CHOICE",
    "OPA:",
    "OPD:",
    "OP10",
    "OP13",
    "OP14",
    "OP15",
    "OP17",
    "OP18:",
    "OP1A:",
)

FORBIDDEN_PATTERNS: List[Tuple[re.Pattern[str], str]] = [
    (re.compile(r"\{RAW:"), "Corrupted/raw opcode token"),
    (re.compile(r"\{C:"), "Invalid color argument"),
    (re.compile(r"\bÇa\b"), "Untranslated French 'Ça'"),
    (re.compile(r"\bmorceau\b", re.I), "Untranslated French 'morceau'"),
    (re.compile(r"\bDernier\b", re.I), "Untranslated French 'Dernier'"),
    (re.compile(r"Tout en maintenant", re.I), "French draft leak"),
    (re.compile(r"\b\d+\s+mai\s+1998\b", re.I), "French date 'mai'"),
    (re.compile(r"\bItem o\b"), "Broken find-and-replace 'Item o'"),
    (re.compile(r"Rádio de CLARK"), "French false friend 'Rádio de CLARK'"),
    (re.compile(r"Doze ruim"), "Slang/abbreviated 'Doze ruim'"),
    (re.compile(r"\bLAs\b"), "Leftover French 'L' before 'As'"),
    (re.compile(r"ÇEles"), "Leftover French 'Ç' before 'Eles'"),
    (re.compile(r"está-estão"), "Clumsy 'está-estão'"),
    (re.compile(r"preços de atacado", re.I), "Mistranslated 'preços de atacado'"),
    (re.compile(r"ninguém saiba deste acidente", re.I), "Inverted plot in John's letter"),
    (re.compile(r"Destruição dos cadáveres", re.I), "Broken Crimson Head headshot clue"),
    (re.compile(r"[A-Z]{2,}[áéíóúâêôãõç]"), "Lowercase accent inside ALL-CAPS word"),
    (re.compile(r"    +$"), "Trailing space padding bloat (>=4 spaces)"),
]

# Critical 60Hz FMV fall-through chains in etc/core.dat (id -> expected next id)
CORE_60HZ_CHAINS: Dict[int, int] = {
    152: 213,
    153: 214,
    154: 215,
    155: 216,
    216: 217,
    161: 218,
}

# Critical multi-part document chains in subscr_docs.json
SUBSCR_DOCS_UNTERMINATED_IDS = {0, 3, 8, 13, 24, 29, 30, 31, 33, 34, 35, 37, 39, 40}
SUBSCR_ITEMS_UNTERMINATED_IDS = {285, 368}


def extract_critical_ops(text: Optional[str]) -> List[str]:
    if not text:
        return []
    return [
        m
        for m in TOK_RE.findall(text)
        if m == "YESNO" or m == "CHOICE" or m.startswith(CRITICAL_OP_PREFIXES)
    ]


def check_text_quality(
    loc: str,
    text: str,
    max_width: int,
    max_lines: int,
    errors: List[str],
    allow_wide_sig: bool = False,
) -> None:
    for pat, reason in FORBIDDEN_PATTERNS:
        if pat.search(text):
            errors.append(f"[TEXT] {loc}: {reason} -> {text!r}")

    clean_full = TOK_RE.sub("", text).lstrip("\n ")
    if clean_full.startswith("é ") or clean_full.startswith("E uma ") or clean_full.startswith("E um "):
        errors.append(f"[CASE] {loc}: Bad initial capitalization -> {clean_full[:30]!r}")

    for pg_i, pg in enumerate(text.split("{PAGE}")):
        clean_pg = TOK_RE.sub("", pg)
        lines = clean_pg.split("\n")
        if len(lines) > max_lines:
            errors.append(f"[LINES] {loc} page {pg_i}: {len(lines)} lines > {max_lines} -> {clean_pg!r}")
        for ln in lines:
            vis = ln.rstrip(" ")
            if allow_wide_sig and vis.lstrip().startswith("-"):
                if len(vis) > 38:
                    errors.append(f"[WIDTH] {loc}: signature width {len(vis)} > 38 -> {vis!r}")
            elif len(vis) > max_width:
                errors.append(f"[WIDTH] {loc}: width {len(vis)} > {max_width} -> {vis!r}")


def verify_table_codec_roundtrip(
    label: str,
    magic_hex: str,
    entries: List[Dict],
    errors: List[str],
    max_bytes: Optional[int] = None,
) -> Optional[bytes]:
    try:
        magic = int(magic_hex, 16)
    except (TypeError, ValueError) as exc:
        errors.append(f"[SCHEMA] {label}: invalid magic {magic_hex!r} ({exc})")
        return None

    for idx, e in enumerate(entries):
        if e.get("id") != idx:
            errors.append(f"[SCHEMA] {label}: entry index {idx} has non-sequential id={e.get('id')!r}")
        if "text_pt" not in e or not isinstance(e["text_pt"], str):
            errors.append(f"[SCHEMA] {label}[{idx}]: missing or non-string 'text_pt'")

    try:
        blob = build_text_table(magic, entries, text_field="text_pt", align=32)
    except Exception as exc:
        errors.append(f"[CODEC] {label}: failed to encode text table -> {exc}")
        return None

    if len(blob) % 32 != 0:
        errors.append(f"[ALIGN] {label}: encoded table size {len(blob)} is not 32-byte aligned")

    if max_bytes is not None and len(blob) > max_bytes:
        errors.append(f"[SIZE] {label}: encoded table size {len(blob):,} > fixed limit {max_bytes:,} bytes")

    try:
        dec_magic, dec_entries = parse_text_table(blob)
    except Exception as exc:
        errors.append(f"[CODEC] {label}: failed to decode rebuilt table -> {exc}")
        return blob

    if dec_magic != magic or len(dec_entries) != len(entries):
        errors.append(f"[CODEC] {label}: round-trip header/count mismatch")
        return blob

    for src_e, dec_e in zip(entries, dec_entries):
        if "{RAW:" in dec_e["text"]:
            errors.append(f"[CODEC] {label}[{src_e['id']}]: unexpected RAW token after decode -> {dec_e['text']!r}")
        if dec_e["terminated"] != src_e["terminated"]:
            errors.append(
                f"[TERM] {label}[{src_e['id']}]: round-trip terminated={dec_e['terminated']} != json={src_e['terminated']}"
            )
    return blob


def validate_texts_dir(texts_dir: Path) -> Tuple[List[str], Dict[str, int]]:
    errors: List[str] = []
    stats: Dict[str, int] = {}

    required_files = [
        "core.json",
        "subscr_items.json",
        "subscr_docs.json",
        "rooms_st1.json",
        "rooms_st2.json",
        "rooms_st3.json",
        "rooms_st4.json",
        "rooms_st5.json",
    ]
    for fn in required_files:
        if not (texts_dir / fn).exists():
            errors.append(f"[FILE] Missing required text file: {texts_dir / fn}")
    if errors:
        return errors, stats

    # 1. core.json
    core_data = json.loads((texts_dir / "core.json").read_text(encoding="utf-8"))
    core_entries: List[Dict] = core_data["entries"]
    if len(core_entries) != 219:
        errors.append(f"[SCHEMA] core.json: expected 219 entries, got {len(core_entries)}")
    core_blob = verify_table_codec_roundtrip("core.json", core_data["magic"], core_entries, errors)
    stats["core_entries"] = len(core_entries)
    stats["core_bytes"] = len(core_blob) if core_blob is not None else 0

    by_id = {e["id"]: e for e in core_entries}
    for src_id, nxt_id in CORE_60HZ_CHAINS.items():
        if src_id in by_id and nxt_id in by_id:
            if by_id[src_id]["terminated"]:
                errors.append(f"[CHAIN] core[{src_id}]: must keep terminated=false (60Hz FMV fall-through -> {nxt_id})")
            if by_id[nxt_id]["phys_rank"] != by_id[src_id]["phys_rank"] + 1:
                errors.append(
                    f"[CHAIN] core[{src_id}->{nxt_id}]: phys_rank must be contiguous "
                    f"({by_id[src_id]['phys_rank']} -> {by_id[nxt_id]['phys_rank']})"
                )

    for e in core_entries:
        cid = e["id"]
        loc = f"core[{cid}]"
        ref = e["trad_fan"] if (151 <= cid <= 180 or cid >= 213) else e["orig"]
        if extract_critical_ops(ref) != extract_critical_ops(e["text_pt"]):
            errors.append(
                f"[OPCODE] {loc}: ref={extract_critical_ops(ref)} != text_pt={extract_critical_ops(e['text_pt'])}"
            )
        max_ln = 9 if (50 <= cid <= 70 or 101 <= cid <= 117 or 181 <= cid <= 212) else 3
        check_text_quality(loc, e["text_pt"], max_width=35, max_lines=max_ln, errors=errors)

    # 2. subscr_items.json (Table 1 — fixed 25,344-byte buffer)
    t1_limit = SUBSCR_T1_END - SUBSCR_T1_START
    sub1_data = json.loads((texts_dir / "subscr_items.json").read_text(encoding="utf-8"))
    sub1_entries: List[Dict] = sub1_data["entries"]
    if len(sub1_entries) != 376:
        errors.append(f"[SCHEMA] subscr_items.json: expected 376 entries, got {len(sub1_entries)}")
    t1_blob = verify_table_codec_roundtrip(
        "subscr_items.json", sub1_data["magic"], sub1_entries, errors, max_bytes=t1_limit
    )
    stats["subscr_items_entries"] = len(sub1_entries)
    stats["subscr_t1_bytes"] = len(t1_blob) if t1_blob is not None else 0
    stats["subscr_t1_limit"] = t1_limit

    for e in sub1_entries:
        sid = e["id"]
        loc = f"subscr_items[{sid}]"
        if sid in SUBSCR_ITEMS_UNTERMINATED_IDS and e["terminated"]:
            errors.append(f"[CHAIN] {loc}: must keep terminated=false")
        if extract_critical_ops(e["orig"]) != extract_critical_ops(e["text_pt"]):
            errors.append(
                f"[OPCODE] {loc}: orig={extract_critical_ops(e['orig'])} != text_pt={extract_critical_ops(e['text_pt'])}"
            )
        max_ln = 4 if sid == 368 else 3
        check_text_quality(loc, e["text_pt"], max_width=28, max_lines=max_ln, errors=errors)

    # 3. subscr_docs.json (Table 2 — fixed 55,360-byte buffer)
    t2_limit = SUBSCR_T2_END - SUBSCR_T2_START
    sub2_data = json.loads((texts_dir / "subscr_docs.json").read_text(encoding="utf-8"))
    sub2_entries: List[Dict] = sub2_data["entries"]
    if len(sub2_entries) != 44:
        errors.append(f"[SCHEMA] subscr_docs.json: expected 44 entries, got {len(sub2_entries)}")
    t2_blob = verify_table_codec_roundtrip(
        "subscr_docs.json", sub2_data["magic"], sub2_entries, errors, max_bytes=t2_limit
    )
    stats["subscr_docs_entries"] = len(sub2_entries)
    stats["subscr_t2_bytes"] = len(t2_blob) if t2_blob is not None else 0
    stats["subscr_t2_limit"] = t2_limit

    for e in sub2_entries:
        did = e["id"]
        loc = f"subscr_docs[{did}]"
        if did in SUBSCR_DOCS_UNTERMINATED_IDS and e["terminated"]:
            errors.append(f"[CHAIN] {loc}: must keep terminated=false (multi-part document)")
        if extract_critical_ops(e["orig"]) != extract_critical_ops(e["text_pt"]):
            errors.append(
                f"[OPCODE] {loc}: orig={extract_critical_ops(e['orig'])} != text_pt={extract_critical_ops(e['text_pt'])}"
            )
        check_text_quality(loc, e["text_pt"], max_width=42, max_lines=11, errors=errors)

    # 4. rooms_st1.json .. rooms_st5.json
    room_tables = 0
    room_entries = 0
    for stage in range(1, 6):
        fname = f"rooms_st{stage}.json"
        rooms_data = json.loads((texts_dir / fname).read_text(encoding="utf-8"))
        for rpath, robj in sorted(rooms_data.items()):
            for sid_str, sobj in sorted(robj["slots"].items(), key=lambda kv: int(kv[0])):
                sid = int(sid_str)
                entries = sobj["entries"]
                verify_table_codec_roundtrip(f"{rpath}:s{sid}", sobj["magic"], entries, errors)
                room_tables += 1
                for e in entries:
                    room_entries += 1
                    loc = f"{rpath}:s{sid}[{e['id']}]"
                    orig_txt = e.get("orig") or ""
                    fan_txt = e.get("trad_fan") or ""
                    pt_txt = e["text_pt"]

                    if sid == 11:
                        if extract_critical_ops(orig_txt) != extract_critical_ops(pt_txt):
                            errors.append(
                                f"[OPCODE] {loc}: orig={extract_critical_ops(orig_txt)} != text_pt={extract_critical_ops(pt_txt)}"
                            )
                        orig_max_ln = max(len(TOK_RE.sub("", pg).split("\n")) for pg in orig_txt.split("{PAGE}"))
                        allowed_ln = max(2, orig_max_ln)
                        if "{YESNO}" in pt_txt:
                            allowed_ln = max(allowed_ln, 3)
                        check_text_quality(
                            loc, pt_txt, max_width=35, max_lines=allowed_ln, errors=errors, allow_wide_sig=True
                        )
                    else:
                        if not e["terminated"]:
                            errors.append(f"[TERM] {loc}: unterminated entry in slot 12")
                        if ("{YESNO}" in orig_txt) != ("{YESNO}" in pt_txt):
                            errors.append(f"[YESNO] {loc}: YESNO mismatch vs orig")
                        orig_is_untimed_prompt = "{YESNO}" in orig_txt and "{W:" not in orig_txt
                        if "{W:" in fan_txt and pt_txt.strip() and not orig_is_untimed_prompt and "{W:" not in pt_txt:
                            errors.append(f"[TIMING] {loc}: lost {{W:...}} subtitle sync timing")
                        check_text_quality(loc, pt_txt, max_width=35, max_lines=3, errors=errors)

    stats["room_tables"] = room_tables
    stats["room_entries"] = room_entries
    stats["total_entries"] = (
        stats["core_entries"]
        + stats["subscr_items_entries"]
        + stats["subscr_docs_entries"]
        + stats["room_entries"]
    )
    return errors, stats


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="Valida todos os 8 JSONs em texts/ offline (sem precisar de ISOs): codec 16-bit, limites de buffer, opcodes e layout visual."
    )
    parser.add_argument("--texts-dir", type=Path, default=DEFAULT_TEXTS_DIR, help="Pasta com os 8 arquivos JSON")
    args = parser.parse_args(argv)

    print("=== Resident Evil Remake PT-BR Offline Text & Codec Validator ===")
    errors, stats = validate_texts_dir(args.texts_dir)

    if stats:
        t1_free = stats["subscr_t1_limit"] - stats["subscr_t1_bytes"]
        t2_free = stats["subscr_t2_limit"] - stats["subscr_t2_bytes"]
        print(
            f"  [CODEC] Round-trip verified across {stats['total_entries']:,} entries "
            f"(core={stats['core_entries']}, items={stats['subscr_items_entries']}, "
            f"docs={stats['subscr_docs_entries']}, {stats['room_entries']:,} across {stats['room_tables']} room tables)."
        )
        print(
            f"  [SPACE] subscr T1: {stats['subscr_t1_bytes']:,} / {stats['subscr_t1_limit']:,} B ({t1_free:,} B free) | "
            f"T2: {stats['subscr_t2_bytes']:,} / {stats['subscr_t2_limit']:,} B ({t2_free:,} B free)"
        )

    if errors:
        print(f"\nVALIDATION FAILED WITH {len(errors)} ERRORS:")
        for err in errors[:50]:
            print(" ", err)
        return 1

    print("\nALL OFFLINE TEXT QUALITY GATES PASSED WITH 0 ERRORS!")
    return 0


if __name__ == "__main__":
    sys.exit(main())
