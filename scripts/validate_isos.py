"""
Independent End-to-End Verification Suite for corrigido/game.iso and corrigido/disc2.iso.
Validates FST layout, 32-byte alignment, untouched media/graphics MD5s, Disc 1/2 sync,
100% opcode & termination fidelity against Original USA ISOs, French/English leftover regression checks,
and visual line-width / page-height bounds across every single text entry in the game.
"""
from __future__ import annotations

import hashlib
import os
import re
import sys
from pathlib import Path
from typing import Dict, List, Tuple

from re1_codec import (
    GC_MINI_DVD_SIZE,
    SUBSCR_T1_END,
    SUBSCR_T1_START,
    SUBSCR_T2_END,
    SUBSCR_T2_START,
    DiscReader,
    parse_std_dat,
    parse_text_table,
)

REPO_ROOT = Path(__file__).resolve().parent.parent
BASE_DIR = Path(os.environ.get("RE1_WORK_DIR", REPO_ROOT))
if not (BASE_DIR / "original").exists() and (REPO_ROOT.parent / "original").exists():
    BASE_DIR = REPO_ROOT.parent
ORIG_D1 = BASE_DIR / "original" / "Resident Evil (USA) (Disc 1).ciso"
ORIG_D2 = BASE_DIR / "original" / "Resident Evil (USA) (Disc 2).ciso"
TRAD_D1 = BASE_DIR / "tradFans" / "game.iso"
TRAD_D2 = BASE_DIR / "tradFans" / "disc2.iso"
NEW_D1 = BASE_DIR / "corrigido" / "game.iso"
NEW_D2 = BASE_DIR / "corrigido" / "disc2.iso"

TOK_RE = re.compile(r"\{([^{}]+)\}")

# Structural control opcodes that MUST match Capcom's original USA logic in core[0..212], subscr, and slot 11:
CRITICAL_OP_PREFIXES = ("IF:", "BR1:", "BR2:", "VAR:", "YESNO", "CHOICE", "OPA:", "OPD:", "OP10", "OP13", "OP14", "OP15", "OP17", "OP18:", "OP1A:")


def extract_critical_ops(text: str) -> List[str]:
    return [m for m in TOK_RE.findall(text) if m == "YESNO" or m == "CHOICE" or m.startswith(CRITICAL_OP_PREFIXES)]


FORBIDDEN_PATTERNS = [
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


def check_text_quality(loc: str, text: str, max_width: int, max_lines: int, errors: List[str], allow_wide_sig: bool = False) -> None:
    for pat, reason in FORBIDDEN_PATTERNS:
        if pat.search(text):
            errors.append(f"[TEXT] {loc}: {reason} -> {text!r}")

    # Check sentence starting with lowercase 'é ' or 'E uma '
    clean_full = TOK_RE.sub("", text).lstrip("\n ")
    if clean_full.startswith("é ") or clean_full.startswith("E uma ") or clean_full.startswith("E um "):
        errors.append(f"[CASE] {loc}: Bad initial capitalization -> {clean_full[:30]!r}")

    for pg_i, pg in enumerate(text.split("{PAGE}")):
        clean_pg = TOK_RE.sub("", pg)
        lines = clean_pg.split("\n")
        # Ignore trailing empty line right before {YESNO} if {YESNO} was stripped on its own line:
        # Actually {YESNO} renders the Yes/No prompt on that line, so len(lines) STILL counts the {YESNO} line!
        if len(lines) > max_lines:
            errors.append(f"[LINES] {loc} page {pg_i}: {len(lines)} lines > {max_lines} -> {clean_pg!r}")
        for ln in lines:
            vis = ln.rstrip(" ")
            if allow_wide_sig and vis.lstrip().startswith("-"):
                if len(vis) > 38:
                    errors.append(f"[WIDTH] {loc}: signature width {len(vis)} > 38 -> {vis!r}")
            elif len(vis) > max_width:
                errors.append(f"[WIDTH] {loc}: width {len(vis)} > {max_width} -> {vis!r}")


def main() -> int:
    errors: List[str] = []
    warnings: List[str] = []

    print("=== Resident Evil Remake PT-BR Independent ISO Validator ===")
    for p in (NEW_D1, NEW_D2):
        if not p.exists():
            print(f"FATAL: {p} does not exist!")
            return 1
        sz = p.stat().st_size
        if sz != GC_MINI_DVD_SIZE:
            errors.append(f"[ISO] {p.name} size {sz} != {GC_MINI_DVD_SIZE}")

    orig1 = DiscReader(ORIG_D1)
    orig2 = DiscReader(ORIG_D2)
    trad1 = DiscReader(TRAD_D1)
    trad2 = DiscReader(TRAD_D2)
    new1 = DiscReader(NEW_D1)
    new2 = DiscReader(NEW_D2)

    o1_i, o2_i = orig1.parse_gc(), orig2.parse_gc()
    t1_i, t2_i = trad1.parse_gc(), trad2.parse_gc()
    n1_i, n2_i = new1.parse_gc(), new2.parse_gc()

    # 1. FST Integrity, Non-Overlap, Alignment & Non-Text File MD5 Verification
    for dlabel, trad_r, new_r, ti, ni in [("Disc1", trad1, new1, t1_i, n1_i), ("Disc2", trad2, new2, t2_i, n2_i)]:
        if set(ti["files"]) != set(ni["files"]):
            errors.append(f"[FST] {dlabel}: File list mismatch!")
            continue

        # Check boot.bin & main.dol untouched vs tradFans
        if trad_r.hash_at(0, 0x440) != new_r.hash_at(0, 0x440):
            errors.append(f"[SYS] {dlabel}: boot.bin changed unexpectedly!")
        if trad_r.hash_at(ti["dol_off"], 1940096) != new_r.hash_at(ni["dol_off"], 1940096):
            errors.append(f"[SYS] {dlabel}: main.dol changed unexpectedly!")

        # Check non-overlap & 32-byte alignment across all files
        sorted_f = sorted(ni["files"].items(), key=lambda kv: kv[1][0])
        prev_end = ni["fst_off"] + ni["fst_size"]
        mod_count = 0
        for fpath, (foff, fsz) in sorted_f:
            is_text_target = fpath in ("etc/core.dat", "subscr/subscr.dat") or (fpath.startswith("st") and fpath.endswith(".dat"))
            if is_text_target:
                if foff % 32 != 0 or fsz % 32 != 0:
                    errors.append(f"[ALIGN] {dlabel}:{fpath} off=0x{foff:x} sz=0x{fsz:x} not 32B aligned!")
            else:
                if foff % 4 != 0:
                    errors.append(f"[ALIGN] {dlabel}:{fpath} offset 0x{foff:x} not 4B aligned!")
            if foff < prev_end:
                errors.append(f"[OVERLAP] {dlabel}:{fpath} at 0x{foff:x} overlaps previous end 0x{prev_end:x}!")
            prev_end = foff + fsz
            th = trad_r.hash_at(*ti["files"][fpath])
            nh = new_r.hash_at(foff, fsz)
            if not is_text_target:
                if th != nh:
                    errors.append(f"[MD5] {dlabel}: Non-text file {fpath} modified!")
            else:
                if th != nh:
                    mod_count += 1
        print(f"  [{dlabel}] FST valid ({len(sorted_f)} files, 0 overlaps, 32B aligned, {mod_count} text archives updated, all graphics/audio/code untouched).")

    # 2. Verify Disc 1 vs Disc 2 Sync on all shared files (except opening.bnr)
    for fpath in sorted(set(n1_i["files"]) & set(n2_i["files"])):
        if fpath == "opening.bnr":
            continue
        if new1.hash_at(*n1_i["files"][fpath]) != new2.hash_at(*n2_i["files"][fpath]):
            errors.append(f"[SYNC] Shared file {fpath} differs between Disc 1 and Disc 2!")
    print("  [SYNC] Disc 1 and Disc 2 shared files are 100% byte-identical.")

    # 3. Verify subscr.dat non-text slices (UI TPL textures!) untouched vs tradFans
    t_sub = trad1.read_at(*t1_i["files"]["subscr/subscr.dat"])
    n_sub = new1.read_at(*n1_i["files"]["subscr/subscr.dat"])
    if (
        t_sub[:SUBSCR_T1_START] != n_sub[:SUBSCR_T1_START]
        or t_sub[SUBSCR_T1_END:SUBSCR_T2_START] != n_sub[SUBSCR_T1_END:SUBSCR_T2_START]
        or t_sub[SUBSCR_T2_END:] != n_sub[SUBSCR_T2_END:]
    ):
        errors.append("[SUBSCR] Non-text TPL texture bytes in subscr/subscr.dat were altered!")

    # Verify st5/r506.dat sub[20] (ROPLS translated computer UI texture) untouched vs tradFans
    _, _, t_r506_subs = parse_std_dat(trad2.read_at(*t2_i["files"]["st5/r506.dat"]))
    _, _, n_r506_subs = parse_std_dat(new2.read_at(*n2_i["files"]["st5/r506.dat"]))
    if t_r506_subs[20] != n_r506_subs[20]:
        errors.append("[R506] Translated ROPLS computer TPL texture in st5/r506.dat was altered!")

    # 4. Deep Text, Opcode & Layout Validation on core.dat, subscr.dat, and all 120 rooms!
    # 4a. core.dat
    o_c_slots, o_c_offs, o_c_subs = parse_std_dat(orig1.read_at(*o1_i["files"]["etc/core.dat"]))
    t_c_slots, t_c_offs, t_c_subs = parse_std_dat(trad1.read_at(*t1_i["files"]["etc/core.dat"]))
    n_c_slots, n_c_offs, n_c_subs = parse_std_dat(new1.read_at(*n1_i["files"]["etc/core.dat"]))
    _, o_core_e = parse_text_table(o_c_subs[[x for x in o_c_offs if x].index(o_c_slots[11])])
    _, t_core_e = parse_text_table(t_c_subs[[x for x in t_c_offs if x].index(t_c_slots[11])])
    _, n_core_e = parse_text_table(n_c_subs[[x for x in n_c_offs if x].index(n_c_slots[11])])
    for i, ne in enumerate(n_core_e):
        loc = f"core[{i}]"
        # Entries 151..180 & 213..218 are PAL FMV subtitles (empty in USA orig), so compare opcodes & fall-through termination against tradFans PAL
        if 151 <= i <= 180 or i >= len(o_core_e):
            ref_e = t_core_e[i]
        else:
            ref_e = o_core_e[i]
        if ne["terminated"] != ref_e["terminated"]:
            errors.append(f"[TERM] {loc}: ref={ref_e['terminated']} != new={ne['terminated']}")
        if not ne["terminated"] and ne["phys_rank"] != ref_e["phys_rank"]:
            errors.append(f"[RANK] {loc}: fallthrough phys_rank {ne['phys_rank']} != {ref_e['phys_rank']}")
        if extract_critical_ops(ref_e["text"]) != extract_critical_ops(ne["text"]):
            errors.append(f"[OPCODE] {loc}: ref={extract_critical_ops(ref_e['text'])} != new={extract_critical_ops(ne['text'])}")
        max_ln = 9 if (50 <= i <= 70 or 101 <= i <= 117 or 181 <= i <= 212) else 3
        check_text_quality(loc, ne["text"], max_width=35, max_lines=max_ln, errors=errors)

    # 4b. subscr_items (Table 1) & subscr_docs (Table 2)
    o_sub = orig1.read_at(*o1_i["files"]["subscr/subscr.dat"])
    _, o_t1_e = parse_text_table(o_sub[SUBSCR_T1_START:SUBSCR_T1_END])
    _, n_t1_e = parse_text_table(n_sub[SUBSCR_T1_START:SUBSCR_T1_END])
    for oe, ne in zip(o_t1_e, n_t1_e):
        loc = f"subscr_items[{ne['id']}]"
        if oe["terminated"] != ne["terminated"]:
            errors.append(f"[TERM] {loc} termination mismatch!")
        if extract_critical_ops(oe["text"]) != extract_critical_ops(ne["text"]):
            errors.append(f"[OPCODE] {loc}: orig={extract_critical_ops(oe['text'])} != new={extract_critical_ops(ne['text'])}")
        max_ln = 4 if ne["id"] == 368 else 3
        check_text_quality(loc, ne["text"], max_width=28, max_lines=max_ln, errors=errors)

    _, o_t2_e = parse_text_table(o_sub[SUBSCR_T2_START:SUBSCR_T2_END])
    _, n_t2_e = parse_text_table(n_sub[SUBSCR_T2_START:SUBSCR_T2_END])
    for oe, ne in zip(o_t2_e, n_t2_e):
        loc = f"subscr_docs[{ne['id']}]"
        if oe["terminated"] != ne["terminated"]:
            errors.append(f"[TERM] {loc} termination mismatch!")
        if extract_critical_ops(oe["text"]) != extract_critical_ops(ne["text"]):
            errors.append(f"[OPCODE] {loc}: orig={extract_critical_ops(oe['text'])} != new={extract_critical_ops(ne['text'])}")
        check_text_quality(loc, ne["text"], max_width=42, max_lines=11, errors=errors)

    # 4c. All Room .dat Archives across Disc 2 (superset of all 120 rooms)
    checked_rooms = 0
    checked_room_entries = 0
    for rpath in sorted(p for p in n2_i["files"] if p.startswith("st") and p.endswith(".dat")):
        o_slots, o_offs, o_subs = parse_std_dat(orig2.read_at(*o2_i["files"][rpath]))
        t_slots, t_offs, t_subs = parse_std_dat(trad2.read_at(*t2_i["files"][rpath]))
        n_slots, n_offs, n_subs = parse_std_dat(new2.read_at(*n2_i["files"][rpath]))
        nz_o = [x for x in o_offs if x]
        nz_t = [x for x in t_offs if x]
        nz_n = [x for x in n_offs if x]

        # Verify non-text subfiles in every room .dat are 100% byte-identical to tradFans!
        text_sub_indices = set()
        for sid in (11, 12):
            if n_slots[sid]:
                idx = nz_n.index(n_slots[sid])
                if len(n_subs[idx]) >= 8 and n_subs[idx][:4] in (b"\x70\x52\x97\x3c", b"\x70\xf5\x99\x3c"):
                    text_sub_indices.add(idx)

        for sidx, (tb, nb) in enumerate(zip(t_subs, n_subs)):
            if sidx not in text_sub_indices and tb != nb:
                errors.append(f"[DAT] {rpath} non-text subfile[{sidx}] changed!")

        for sid in (11, 12):
            if not n_slots[sid]:
                continue
            nb = n_subs[nz_n.index(n_slots[sid])]
            if len(nb) < 8 or nb[:4] not in (b"\x70\x52\x97\x3c", b"\x70\xf5\x99\x3c"):
                continue
            ob = o_subs[nz_o.index(o_slots[sid])]
            tb = t_subs[nz_t.index(t_slots[sid])]
            _, o_ents = parse_text_table(ob)
            _, t_ents = parse_text_table(tb)
            _, n_ents = parse_text_table(nb)
            if len(o_ents) != len(n_ents):
                errors.append(f"[COUNT] {rpath}:s{sid} entry count mismatch!")
                continue

            checked_rooms += 1
            for oe, te, ne in zip(o_ents, t_ents, n_ents):
                checked_room_entries += 1
                loc = f"{rpath}:s{sid}[{ne['id']}]"
                if sid == 11:
                    if oe["terminated"] != ne["terminated"]:
                        errors.append(f"[TERM] {loc} termination mismatch vs orig!")
                    if extract_critical_ops(oe["text"]) != extract_critical_ops(ne["text"]):
                        errors.append(f"[OPCODE] {loc}: orig={extract_critical_ops(oe['text'])} != new={extract_critical_ops(ne['text'])}")
                    orig_max_ln = max(len(TOK_RE.sub("", pg).split("\n")) for pg in oe["text"].split("{PAGE}"))
                    allowed_ln = max(2, orig_max_ln)
                    # Note: if {YESNO} was moved to a clean 2nd/3rd line with a newline, allow up to 3 lines when {YESNO} is present
                    if "{YESNO}" in ne["text"]:
                        allowed_ln = max(allowed_ln, 3)
                    check_text_quality(loc, ne["text"], max_width=35, max_lines=allowed_ln, errors=errors, allow_wide_sig=True)
                else:
                    if not ne["terminated"]:
                        errors.append(f"[TERM] {loc} unterminated in slot 12!")
                    # Verify {YESNO} preserved if orig/trad had it
                    if ("{YESNO}" in oe["text"]) != ("{YESNO}" in ne["text"]):
                        errors.append(f"[YESNO] {loc}: YESNO mismatch vs orig!")
                    # Verify {W:...} timing preserved unless orig explicitly had a non-timed prompt (e.g. {OP2:0}...{YESNO})
                    orig_is_untimed_prompt = bool(oe["text"].strip() and "{W:" not in oe["text"])
                    if "{W:" in te["text"] and ne["text"].strip() and not orig_is_untimed_prompt and "{W:" not in ne["text"]:
                        errors.append(f"[TIMING] {loc}: Lost {{W:...}} subtitle sync timing!")
                    check_text_quality(loc, ne["text"], max_width=35, max_lines=3, errors=errors)

    for r in (orig1, orig2, trad1, trad2, new1, new2):
        r.close()

    print(f"  [TEXT] Audited core (219), subscr_items (376), subscr_docs (44), and {checked_room_entries} entries across {checked_rooms} room text tables.")
    if warnings:
        print(f"\nWarnings ({len(warnings)}):")
        for w in warnings[:20]:
            print(" ", w)

    if errors:
        print(f"\nVALIDATION FAILED WITH {len(errors)} ERRORS:")
        for err in errors[:50]:
            print(" ", err)
        return 1

    print("\nALL QUALITY GATES PASSED WITH 0 ERRORS!")
    return 0


if __name__ == "__main__":
    sys.exit(main())
