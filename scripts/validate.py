"""
Unified Technical Validator for Resident Evil Remake PT-BR (GBIE08).

Two modes:
  1. Offline text & codec validation (default — requires NO ISOs, ~0.2s):
       python scripts/validate.py

     Checks the 4 technical safety rails that prevent in-game breakage:
     - JSON schema, 16-bit Big-Endian codec round-trip (0 `{RAW:...}`, 0 `{C:...}`), 32-byte alignment
     - Fixed binary buffers in `subscr/subscr.dat` (Table 1 <= 25,344 B, Table 2 <= 55,360 B)
     - Structural opcodes, Slot 12 `{W:...}` timing / `{YESNO}`, and 60Hz/document fall-through chains
     - Visual screen bounds (max line width and max lines per page)

  2. Full end-to-end ISO validation (`--isos`):
       python scripts/validate.py --isos \
         --orig-disc1 "original/Resident Evil (USA) (Disc 1).iso" \
         --orig-disc2 "original/Resident Evil (USA) (Disc 2).iso" \
         --patched-disc1 "patched/Resident Evil (PT-BR) (Disc 1).iso" \
         --patched-disc2 "patched/Resident Evil (PT-BR) (Disc 2).iso"

     Validates FST integrity, 0 overlaps, 32B alignment, SHA-256 of all 9 graphical/DOL assets
     against `patch/re1_ptbr_assets.patch`, MD5 of untouched files against USA, Disc 1/2 sync,
     and full decoded text parity against `texts/*.json`.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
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
    parse_text_table,
)

REPO_ROOT = Path(__file__).resolve().parent.parent
BASE_DIR = Path(os.environ.get("RE1_WORK_DIR", REPO_ROOT))
if not (BASE_DIR / "original").exists() and (REPO_ROOT.parent / "original").exists():
    BASE_DIR = REPO_ROOT.parent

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

# Critical 60Hz FMV fall-through chains in etc/core.dat (id -> expected next id)
CORE_60HZ_CHAINS: Dict[int, int] = {
    152: 213,
    153: 214,
    154: 215,
    155: 216,
    216: 217,
    161: 218,
}

# Critical multi-part chains in subscr_docs.json / subscr_items.json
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


def check_text_layout(
    loc: str,
    text: str,
    max_width: int,
    max_lines: int,
    errors: List[str],
    allow_wide_sig: bool = False,
) -> None:
    if "{RAW:" in text:
        errors.append(f"[CODEC] {loc}: corrupted/raw opcode token -> {text!r}")
    if "{C:" in text:
        errors.append(f"[CODEC] {loc}: invalid color tag '{{C:...}}' -> {text!r}")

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
        check_text_layout(loc, e["text_pt"], max_width=35, max_lines=max_ln, errors=errors)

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
        check_text_layout(loc, e["text_pt"], max_width=28, max_lines=max_ln, errors=errors)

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
        check_text_layout(loc, e["text_pt"], max_width=42, max_lines=11, errors=errors)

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
                        check_text_layout(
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
                        check_text_layout(loc, pt_txt, max_width=35, max_lines=3, errors=errors)

    stats["room_tables"] = room_tables
    stats["room_entries"] = room_entries
    stats["total_entries"] = (
        stats["core_entries"]
        + stats["subscr_items_entries"]
        + stats["subscr_docs_entries"]
        + stats["room_entries"]
    )
    return errors, stats


def find_default_orig(disc_num: int) -> Path:
    orig_dir = BASE_DIR / "original"
    for ext in (".iso", ".ciso", ".gcm"):
        cand = orig_dir / f"Resident Evil (USA) (Disc {disc_num}){ext}"
        if cand.exists():
            return cand
    return orig_dir / f"Resident Evil (USA) (Disc {disc_num}).iso"


def validate_isos_mode(args: argparse.Namespace) -> int:
    from build_release import (
        GRAPHIC_DAT_FILES,
        load_patch_bundle,
        mask_subscr_text_regions,
        sha256_hex,
    )

    errors: List[str] = []

    print("=== Resident Evil Remake PT-BR End-to-End ISO Validator ===")
    for label, p in (
        ("orig-disc1", args.orig_disc1),
        ("orig-disc2", args.orig_disc2),
        ("patched-disc1", args.patched_disc1),
        ("patched-disc2", args.patched_disc2),
        ("patch-file", args.patch_file),
    ):
        if not p.exists():
            print(f"FATAL: {label} not found: {p}")
            return 1

    for p in (args.patched_disc1, args.patched_disc2):
        sz = p.stat().st_size
        if sz != GC_MINI_DVD_SIZE:
            errors.append(f"[ISO] {p.name} size {sz} != {GC_MINI_DVD_SIZE}")

    patch_entries, _ = load_patch_bundle(args.patch_file)
    graphic_set = set(GRAPHIC_DAT_FILES)

    orig1 = DiscReader(args.orig_disc1)
    orig2 = DiscReader(args.orig_disc2)
    new1 = DiscReader(args.patched_disc1)
    new2 = DiscReader(args.patched_disc2)

    try:
        o1_i, o2_i = orig1.parse_gc(), orig2.parse_gc()
        n1_i, n2_i = new1.parse_gc(), new2.parse_gc()

        # 1. FST Integrity, Non-Overlap, Alignment, Graphic Asset SHA-256 & Untouched File MD5
        for dlabel, orig_r, new_r, oi, ni in [
            ("Disc1", orig1, new1, o1_i, n1_i),
            ("Disc2", orig2, new2, o2_i, n2_i),
        ]:
            if set(oi["files"]) != set(ni["files"]):
                errors.append(f"[FST] {dlabel}: File list mismatch vs USA original!")
                continue

            if orig_r.hash_at(0, 0x440) != new_r.hash_at(0, 0x440):
                errors.append(f"[SYS] {dlabel}: boot.bin changed unexpectedly!")

            new_dol = new_r.read_at(ni["dol_off"], ni["fst_off"] - ni["dol_off"])
            if sha256_hex(new_dol) != patch_entries["main.dol"]["target_sha256"]:
                errors.append(f"[SYS] {dlabel}: main.dol SHA-256 mismatch vs patch manifest!")

            sorted_f = sorted(ni["files"].items(), key=lambda kv: kv[1][0])
            prev_end = ni["fst_off"] + ni["fst_size"]
            mod_text_count = 0
            checked_graphic_count = 0

            for fpath, (foff, fsz) in sorted_f:
                is_text_target = fpath in ("etc/core.dat", "subscr/subscr.dat") or (
                    fpath.startswith("st") and fpath.endswith(".dat")
                )
                is_graphic_target = fpath in graphic_set

                if is_text_target:
                    if foff % 32 != 0 or fsz % 32 != 0:
                        errors.append(f"[ALIGN] {dlabel}:{fpath} off=0x{foff:x} sz=0x{fsz:x} not 32B aligned!")
                else:
                    if foff % 4 != 0:
                        errors.append(f"[ALIGN] {dlabel}:{fpath} offset 0x{foff:x} not 4B aligned!")

                if foff < prev_end:
                    errors.append(f"[OVERLAP] {dlabel}:{fpath} at 0x{foff:x} overlaps previous end 0x{prev_end:x}!")
                prev_end = foff + fsz

                if is_graphic_target:
                    blob = new_r.read_at(foff, fsz)
                    if sha256_hex(blob) != patch_entries[fpath]["target_sha256"]:
                        errors.append(f"[SHA256] {dlabel}: Graphic asset {fpath} does not match patch target_sha256!")
                    checked_graphic_count += 1
                elif not is_text_target:
                    if orig_r.hash_at(*oi["files"][fpath]) != new_r.hash_at(foff, fsz):
                        errors.append(f"[MD5] {dlabel}: Untouched file {fpath} differs from USA original!")
                else:
                    if orig_r.hash_at(*oi["files"][fpath]) != new_r.hash_at(foff, fsz):
                        mod_text_count += 1

            print(
                f"  [{dlabel}] FST valid ({len(sorted_f)} files, 0 overlaps, 32B aligned, "
                f"{checked_graphic_count} graphics SHA-256 verified, {mod_text_count} text archives updated, "
                f"all audio/FMVs/untouched files match USA)."
            )

        # 2. Verify Disc 1 vs Disc 2 Sync on all shared files (except opening.bnr)
        for fpath in sorted(set(n1_i["files"]) & set(n2_i["files"])):
            if fpath == "opening.bnr":
                continue
            if new1.hash_at(*n1_i["files"][fpath]) != new2.hash_at(*n2_i["files"][fpath]):
                errors.append(f"[SYNC] Shared file {fpath} differs between Disc 1 and Disc 2!")
        print("  [SYNC] Disc 1 and Disc 2 shared files are 100% byte-identical.")

        # 3. Verify subscr.dat non-text slices (UI TPL textures) & st5/r506.dat sub[20] (ROPLS UI)
        n_sub = new1.read_at(*n1_i["files"]["subscr/subscr.dat"])
        if sha256_hex(mask_subscr_text_regions(n_sub)) != patch_entries["subscr/subscr.dat#nontext"]["target_sha256"]:
            errors.append("[SUBSCR] Non-text TPL texture bytes in subscr/subscr.dat do not match patch target_sha256!")

        _, _, n_r506_subs = parse_std_dat(new2.read_at(*n2_i["files"]["st5/r506.dat"]))
        if sha256_hex(n_r506_subs[20]) != patch_entries["st5/r506.dat#sub20"]["target_sha256"]:
            errors.append("[R506] Translated ROPLS computer TPL texture in st5/r506.dat does not match patch target_sha256!")

        # 4. Deep Text, Opcode, Termination & Layout Validation on core.dat, subscr.dat, and all rooms
        core_json = json.loads((args.texts_dir / "core.json").read_text(encoding="utf-8"))
        o_c_slots, o_c_offs, o_c_subs = parse_std_dat(orig1.read_at(*o1_i["files"]["etc/core.dat"]))
        n_c_slots, n_c_offs, n_c_subs = parse_std_dat(new1.read_at(*n1_i["files"]["etc/core.dat"]))
        _, o_core_e = parse_text_table(o_c_subs[[x for x in o_c_offs if x].index(o_c_slots[11])])
        _, n_core_e = parse_text_table(n_c_subs[[x for x in n_c_offs if x].index(n_c_slots[11])])

        if len(n_core_e) != len(core_json["entries"]):
            errors.append(f"[COUNT] core.dat entry count {len(n_core_e)} != texts/core.json {len(core_json['entries'])}")
        for i, (je, ne) in enumerate(zip(core_json["entries"], n_core_e)):
            loc = f"core[{i}]"
            if ne["text"] != je["text_pt"]:
                errors.append(f"[DIFF] {loc}: ISO decoded text differs from texts/core.json")
            if 151 <= i <= 180 or i >= len(o_core_e):
                ref_term = je["terminated"]
                ref_rank = je["phys_rank"]
                ref_ops = extract_critical_ops(je["trad_fan"])
            else:
                oe = o_core_e[i]
                ref_term = oe["terminated"]
                ref_rank = oe["phys_rank"]
                ref_ops = extract_critical_ops(oe["text"])
            if ne["terminated"] != ref_term:
                errors.append(f"[TERM] {loc}: ref={ref_term} != new={ne['terminated']}")
            if not ne["terminated"] and ne["phys_rank"] != ref_rank:
                errors.append(f"[RANK] {loc}: fallthrough phys_rank {ne['phys_rank']} != {ref_rank}")
            if ref_ops != extract_critical_ops(ne["text"]):
                errors.append(f"[OPCODE] {loc}: ref={ref_ops} != new={extract_critical_ops(ne['text'])}")
            max_ln = 9 if (50 <= i <= 70 or 101 <= i <= 117 or 181 <= i <= 212) else 3
            check_text_layout(loc, ne["text"], max_width=35, max_lines=max_ln, errors=errors)

        sub1_json = json.loads((args.texts_dir / "subscr_items.json").read_text(encoding="utf-8"))
        sub2_json = json.loads((args.texts_dir / "subscr_docs.json").read_text(encoding="utf-8"))
        o_sub = orig1.read_at(*o1_i["files"]["subscr/subscr.dat"])

        _, o_t1_e = parse_text_table(o_sub[SUBSCR_T1_START:SUBSCR_T1_END])
        _, n_t1_e = parse_text_table(n_sub[SUBSCR_T1_START:SUBSCR_T1_END])
        for oe, je, ne in zip(o_t1_e, sub1_json["entries"], n_t1_e):
            loc = f"subscr_items[{ne['id']}]"
            if ne["text"] != je["text_pt"]:
                errors.append(f"[DIFF] {loc}: ISO decoded text differs from texts/subscr_items.json")
            if oe["terminated"] != ne["terminated"]:
                errors.append(f"[TERM] {loc} termination mismatch!")
            if extract_critical_ops(oe["text"]) != extract_critical_ops(ne["text"]):
                errors.append(f"[OPCODE] {loc}: orig={extract_critical_ops(oe['text'])} != new={extract_critical_ops(ne['text'])}")
            max_ln = 4 if ne["id"] == 368 else 3
            check_text_layout(loc, ne["text"], max_width=28, max_lines=max_ln, errors=errors)

        _, o_t2_e = parse_text_table(o_sub[SUBSCR_T2_START:SUBSCR_T2_END])
        _, n_t2_e = parse_text_table(n_sub[SUBSCR_T2_START:SUBSCR_T2_END])
        for oe, je, ne in zip(o_t2_e, sub2_json["entries"], n_t2_e):
            loc = f"subscr_docs[{ne['id']}]"
            if ne["text"] != je["text_pt"]:
                errors.append(f"[DIFF] {loc}: ISO decoded text differs from texts/subscr_docs.json")
            if oe["terminated"] != ne["terminated"]:
                errors.append(f"[TERM] {loc} termination mismatch!")
            if extract_critical_ops(oe["text"]) != extract_critical_ops(ne["text"]):
                errors.append(f"[OPCODE] {loc}: orig={extract_critical_ops(oe['text'])} != new={extract_critical_ops(ne['text'])}")
            check_text_layout(loc, ne["text"], max_width=42, max_lines=11, errors=errors)

        rooms_json_map: Dict[str, Dict] = {}
        for st in range(1, 6):
            rooms_json_map.update(json.loads((args.texts_dir / f"rooms_st{st}.json").read_text(encoding="utf-8")))

        checked_rooms = 0
        checked_room_entries = 0
        for rpath in sorted(p for p in n2_i["files"] if p.startswith("st") and p.endswith(".dat")):
            o_slots, o_offs, o_subs = parse_std_dat(orig2.read_at(*o2_i["files"][rpath]))
            n_slots, n_offs, n_subs = parse_std_dat(new2.read_at(*n2_i["files"][rpath]))
            nz_o = [x for x in o_offs if x]
            nz_n = [x for x in n_offs if x]

            text_sub_indices = set()
            for sid in (11, 12):
                if n_slots[sid]:
                    idx = nz_n.index(n_slots[sid])
                    if len(n_subs[idx]) >= 8 and n_subs[idx][:4] in (b"\x70\x52\x97\x3c", b"\x70\xf5\x99\x3c"):
                        text_sub_indices.add(idx)

            for sidx, (ob, nb) in enumerate(zip(o_subs, n_subs)):
                if sidx in text_sub_indices:
                    continue
                if rpath == "st5/r506.dat" and sidx == 20:
                    continue
                if ob != nb:
                    errors.append(f"[DAT] {rpath} non-text subfile[{sidx}] differs from USA original!")

            for sid in (11, 12):
                if not n_slots[sid]:
                    continue
                nb = n_subs[nz_n.index(n_slots[sid])]
                if len(nb) < 8 or nb[:4] not in (b"\x70\x52\x97\x3c", b"\x70\xf5\x99\x3c"):
                    continue
                ob = o_subs[nz_o.index(o_slots[sid])]
                _, o_ents = parse_text_table(ob)
                _, n_ents = parse_text_table(nb)
                j_ents = rooms_json_map[rpath]["slots"][str(sid)]["entries"]
                if len(o_ents) != len(n_ents) or len(j_ents) != len(n_ents):
                    errors.append(f"[COUNT] {rpath}:s{sid} entry count mismatch!")
                    continue

                checked_rooms += 1
                for oe, je, ne in zip(o_ents, j_ents, n_ents):
                    checked_room_entries += 1
                    loc = f"{rpath}:s{sid}[{ne['id']}]"
                    if ne["text"] != je["text_pt"]:
                        errors.append(f"[DIFF] {loc}: ISO decoded text differs from texts JSON")
                    if sid == 11:
                        if oe["terminated"] != ne["terminated"]:
                            errors.append(f"[TERM] {loc} termination mismatch vs orig!")
                        if extract_critical_ops(oe["text"]) != extract_critical_ops(ne["text"]):
                            errors.append(
                                f"[OPCODE] {loc}: orig={extract_critical_ops(oe['text'])} != new={extract_critical_ops(ne['text'])}"
                            )
                        orig_max_ln = max(len(TOK_RE.sub("", pg).split("\n")) for pg in oe["text"].split("{PAGE}"))
                        allowed_ln = max(2, orig_max_ln)
                        if "{YESNO}" in ne["text"]:
                            allowed_ln = max(allowed_ln, 3)
                        check_text_layout(
                            loc, ne["text"], max_width=35, max_lines=allowed_ln, errors=errors, allow_wide_sig=True
                        )
                    else:
                        if not ne["terminated"]:
                            errors.append(f"[TERM] {loc} unterminated in slot 12!")
                        if ("{YESNO}" in oe["text"]) != ("{YESNO}" in ne["text"]):
                            errors.append(f"[YESNO] {loc}: YESNO mismatch vs orig!")
                        orig_is_untimed_prompt = "{YESNO}" in oe["text"] and "{W:" not in oe["text"]
                        fan_txt = je.get("trad_fan") or ""
                        if "{W:" in fan_txt and ne["text"].strip() and not orig_is_untimed_prompt and "{W:" not in ne["text"]:
                            errors.append(f"[TIMING] {loc}: Lost {{W:...}} subtitle sync timing!")
                        check_text_layout(loc, ne["text"], max_width=35, max_lines=3, errors=errors)

        print(
            f"  [TEXT] Audited core (219), subscr_items (376), subscr_docs (44), "
            f"and {checked_room_entries} entries across {checked_rooms} room text tables."
        )
    finally:
        for r in (orig1, orig2, new1, new2):
            r.close()

    if errors:
        print(f"\nISO VALIDATION FAILED WITH {len(errors)} ERRORS:")
        for err in errors[:50]:
            print(" ", err)
        return 1

    print("\nALL ISO QUALITY GATES PASSED WITH 0 ERRORS!")
    return 0


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="Validador técnico unificado: valida texts/ offline (padrão) ou ISOs PT-BR ponta a ponta (--isos)."
    )
    parser.add_argument("--texts-dir", type=Path, default=DEFAULT_TEXTS_DIR, help="Pasta com os 8 arquivos JSON")
    parser.add_argument("--isos", action="store_true", help="Valida também as ISOs PT-BR geradas ponta a ponta")
    parser.add_argument("--orig-disc1", type=Path, default=find_default_orig(1), help="ISO original USA do Disco 1")
    parser.add_argument("--orig-disc2", type=Path, default=find_default_orig(2), help="ISO original USA do Disco 2")
    parser.add_argument(
        "--patched-disc1",
        type=Path,
        default=REPO_ROOT / "patched" / "Resident Evil (PT-BR) (Disc 1).iso",
        help="ISO PT-BR gerada do Disco 1",
    )
    parser.add_argument(
        "--patched-disc2",
        type=Path,
        default=REPO_ROOT / "patched" / "Resident Evil (PT-BR) (Disc 2).iso",
        help="ISO PT-BR gerada do Disco 2",
    )
    parser.add_argument(
        "--patch-file",
        type=Path,
        default=REPO_ROOT / "patch" / "re1_ptbr_assets.patch",
        help="Caminho do re1_ptbr_assets.patch",
    )
    args = parser.parse_args(argv)

    if args.isos:
        return validate_isos_mode(args)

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

    print("\nALL OFFLINE QUALITY GATES PASSED WITH 0 ERRORS!")
    return 0


if __name__ == "__main__":
    sys.exit(main())
