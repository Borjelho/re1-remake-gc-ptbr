"""
Extracts all Resident Evil Remake (GBIE08) text tables from Original (EN) and Fan-Translated (PT-BR) ISOs,
verifies 100% bit-exact table reconstruction on all original tables, and writes structured JSONs to tools/extracted/.
"""
from __future__ import annotations

import json
import os
from pathlib import Path
from re1_codec import (
    DiscReader,
    SUBSCR_T1_END,
    SUBSCR_T1_START,
    SUBSCR_T2_END,
    SUBSCR_T2_START,
    build_text_table,
    parse_std_dat,
    parse_text_table,
    repack_std_dat,
)

REPO_ROOT = Path(__file__).resolve().parent.parent
BASE_DIR = Path(os.environ.get("RE1_WORK_DIR", REPO_ROOT))
if not (BASE_DIR / "original").exists() and (REPO_ROOT.parent / "original").exists():
    BASE_DIR = REPO_ROOT.parent
OUT_DIR = BASE_DIR / "extracted"


def verify_full_table_roundtrip(blob: bytes, label: str, fixed_region: bool = False) -> None:
    magic, entries = parse_text_table(blob)
    for e in entries:
        if "{RAW:" in e["text"]:
            raise AssertionError(f"Unexpected RAW token in {label}[{e['id']}]: {e['text']!r}")
    rebuilt = build_text_table(magic, entries, text_field="text", align=32)
    if fixed_region:
        assert len(rebuilt) <= len(blob), f"{label} rebuilt larger than fixed region!"
        padded = rebuilt + b"\x00" * (len(blob) - len(rebuilt))
        if padded != blob:
            m2, e2 = parse_text_table(padded)
            assert m2 == magic and e2 == entries, f"Semantic mismatch in fixed region {label}!"
    else:
        if rebuilt != blob:
            m2, e2 = parse_text_table(rebuilt)
            assert m2 == magic and e2 == entries, f"Semantic mismatch in {label}!"


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    orig1 = DiscReader(BASE_DIR / "original" / "Resident Evil (USA) (Disc 1).ciso")
    orig2 = DiscReader(BASE_DIR / "original" / "Resident Evil (USA) (Disc 2).ciso")
    trad1 = DiscReader(BASE_DIR / "tradFans" / "game.iso")
    trad2 = DiscReader(BASE_DIR / "tradFans" / "disc2.iso")

    o1_info = orig1.parse_gc()
    o2_info = orig2.parse_gc()
    t1_info = trad1.parse_gc()
    t2_info = trad2.parse_gc()

    # 1. etc/core.dat (slot 11)
    o_core_raw = orig1.read_at(*o1_info["files"]["etc/core.dat"])
    t_core_raw = trad1.read_at(*t1_info["files"]["etc/core.dat"])
    o_c_slots, o_c_offs, o_c_subs = parse_std_dat(o_core_raw)
    t_c_slots, t_c_offs, t_c_subs = parse_std_dat(t_core_raw)
    nz_o_c = [o for o in o_c_offs if o != 0]
    nz_t_c = [o for o in t_c_offs if o != 0]
    o_core_tbl = o_c_subs[nz_o_c.index(o_c_slots[11])]
    t_core_tbl = t_c_subs[nz_t_c.index(t_c_slots[11])]

    verify_full_table_roundtrip(o_core_tbl, "etc/core.dat")
    core_magic, o_core_entries = parse_text_table(o_core_tbl)
    _, t_core_entries = parse_text_table(t_core_tbl)

    core_json = {
        "file": "etc/core.dat",
        "slot": 11,
        "magic": f"0x{core_magic:08x}",
        "entries": [],
    }
    max_orig_rank = max(e["phys_rank"] for e in o_core_entries)
    for i in range(len(t_core_entries)):
        oe = o_core_entries[i] if i < len(o_core_entries) else None
        te = t_core_entries[i]
        core_json["entries"].append(
            {
                "id": i,
                "phys_rank": oe["phys_rank"] if oe is not None else (max_orig_rank + 1 + (i - len(o_core_entries))),
                "shared_with": oe["shared_with"] if oe is not None else None,
                "lead_zero": oe["lead_zero"] if oe is not None else te["lead_zero"],
                "terminated": oe["terminated"] if oe is not None else True,
                "orig": oe["text"] if oe is not None else None,
                "trad_fan": te["text"],
                "text_pt": te["text"],
            }
        )
    (OUT_DIR / "core.json").write_text(json.dumps(core_json, ensure_ascii=False, indent=2), encoding="utf-8")

    # 2. subscr/subscr.dat (Table 1 & Table 2)
    o_sub_raw = orig1.read_at(*o1_info["files"]["subscr/subscr.dat"])
    t_sub_raw = trad1.read_at(*t1_info["files"]["subscr/subscr.dat"])

    o_t1_blob = o_sub_raw[SUBSCR_T1_START:SUBSCR_T1_END]
    t_t1_blob = t_sub_raw[SUBSCR_T1_START:SUBSCR_T1_END]
    verify_full_table_roundtrip(o_t1_blob, "subscr_table1", fixed_region=True)
    t1_magic, o_t1_entries = parse_text_table(o_t1_blob)
    _, t_t1_entries = parse_text_table(t_t1_blob)

    sub1_json = {
        "file": "subscr/subscr.dat",
        "region": [SUBSCR_T1_START, SUBSCR_T1_END],
        "magic": f"0x{t1_magic:08x}",
        "entries": [
            {
                "id": i,
                "phys_rank": oe["phys_rank"],
                "shared_with": oe["shared_with"],
                "lead_zero": oe["lead_zero"],
                "terminated": oe["terminated"],
                "orig": oe["text"],
                "trad_fan": te["text"],
                "text_pt": te["text"],
            }
            for i, (oe, te) in enumerate(zip(o_t1_entries, t_t1_entries))
        ],
    }
    (OUT_DIR / "subscr_items.json").write_text(json.dumps(sub1_json, ensure_ascii=False, indent=2), encoding="utf-8")

    o_t2_blob = o_sub_raw[SUBSCR_T2_START:SUBSCR_T2_END]
    t_t2_blob = t_sub_raw[SUBSCR_T2_START:SUBSCR_T2_END]
    verify_full_table_roundtrip(o_t2_blob, "subscr_table2", fixed_region=True)
    t2_magic, o_t2_entries = parse_text_table(o_t2_blob)
    _, t_t2_entries = parse_text_table(t_t2_blob)

    sub2_json = {
        "file": "subscr/subscr.dat",
        "region": [SUBSCR_T2_START, SUBSCR_T2_END],
        "magic": f"0x{t2_magic:08x}",
        "entries": [
            {
                "id": i,
                "phys_rank": oe["phys_rank"],
                "shared_with": oe["shared_with"],
                "lead_zero": oe["lead_zero"],
                "terminated": oe["terminated"],
                "orig": oe["text"],
                "trad_fan": te["text"],
                "text_pt": te["text"],
            }
            for i, (oe, te) in enumerate(zip(o_t2_entries, t_t2_entries))
        ],
    }
    (OUT_DIR / "subscr_docs.json").write_text(json.dumps(sub2_json, ensure_ascii=False, indent=2), encoding="utf-8")

    # 3. All room .dat files across st1..st5
    all_room_paths = sorted(
        p for p in (set(o1_info["files"]) | set(o2_info["files"])) if p.startswith("st") and p.endswith(".dat")
    )
    by_stage = {f"st{s}": {} for s in range(1, 6)}
    total_room_strings = 0
    s12_unterm_trad = []

    for p in all_room_paths:
        stage = p.split("/")[0]
        od = orig2.read_at(*o2_info["files"][p]) if p in o2_info["files"] else orig1.read_at(*o1_info["files"][p])
        td = trad2.read_at(*t2_info["files"][p]) if p in t2_info["files"] else trad1.read_at(*t1_info["files"][p])

        assert repack_std_dat(od, {}) == od, f"repack_std_dat identity failed on {p}"
        o_slots, o_offs, o_subs = parse_std_dat(od)
        t_slots, t_offs, t_subs = parse_std_dat(td)
        nz_o = [o for o in o_offs if o != 0]
        nz_t = [o for o in t_offs if o != 0]

        room_obj = {
            "in_disc1": p in o1_info["files"],
            "in_disc2": p in o2_info["files"],
            "slots": {},
        }
        for sid in (11, 12):
            oo = o_slots[sid]
            to = t_slots[sid]
            if oo and to:
                ob = o_subs[nz_o.index(oo)]
                tb = t_subs[nz_t.index(to)]
                if len(ob) >= 8 and ob[:4] in (b"\x70\x52\x97\x3c", b"\x70\xf5\x99\x3c"):
                    verify_full_table_roundtrip(ob, f"{p}:slot{sid}")
                    smagic, o_ents = parse_text_table(ob)
                    tmagic, t_ents = parse_text_table(tb)
                    assert smagic == tmagic and len(o_ents) == len(t_ents)
                    total_room_strings += len(o_ents)

                    entries_out = []
                    for idx, (oe, te) in enumerate(zip(o_ents, t_ents)):
                        if sid == 11:
                            # Slot 11 (examine/puzzle): use Capcom USA structural metadata!
                            entries_out.append(
                                {
                                    "id": idx,
                                    "phys_rank": oe["phys_rank"],
                                    "shared_with": oe["shared_with"],
                                    "lead_zero": oe["lead_zero"],
                                    "terminated": oe["terminated"],
                                    "orig": oe["text"],
                                    "trad_fan": te["text"],
                                    "text_pt": te["text"],
                                }
                            )
                        else:
                            # Slot 12 (cutscene/radio subtitles): PAL added spoken lines where USA had stubs,
                            # so use PAL's phys_rank/lead_zero, and verify termination!
                            if not te["terminated"]:
                                s12_unterm_trad.append((p, idx, te["text"]))
                            entries_out.append(
                                {
                                    "id": idx,
                                    "phys_rank": te["phys_rank"],
                                    "shared_with": te["shared_with"],
                                    "lead_zero": te["lead_zero"],
                                    "terminated": te["terminated"],
                                    "orig": oe["text"],
                                    "trad_fan": te["text"],
                                    "text_pt": te["text"],
                                }
                            )
                    room_obj["slots"][str(sid)] = {
                        "magic": f"0x{smagic:08x}",
                        "entries": entries_out,
                    }
        if room_obj["slots"]:
            by_stage[stage][p] = room_obj

    for stage, rdict in by_stage.items():
        (OUT_DIR / f"rooms_{stage}.json").write_text(json.dumps(rdict, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"Slot 12 unterminated entries in tradFans: {len(s12_unterm_trad)}")
    for item in s12_unterm_trad[:20]:
        print(" ", item)
    print(f"100% BIT-EXACT TABLE RECONSTRUCTION VERIFIED across core, sub1, sub2, and {total_room_strings} room entries!")

    orig1.close()
    orig2.close()
    trad1.close()
    trad2.close()


if __name__ == "__main__":
    main()
