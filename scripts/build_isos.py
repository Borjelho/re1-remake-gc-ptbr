"""
Master Repacker & GameCube ISO Builder for Resident Evil Remake PT-BR (GBIE08).
Reads revised JSONs from tools/revised/ and builds corrigido/game.iso (Disc 1) and corrigido/disc2.iso (Disc 2)
without modifying original/ or tradFans/.
"""
from __future__ import annotations

import json
import os
import time
from pathlib import Path
from typing import Dict

from re1_codec import (
    DiscReader,
    build_text_table,
    rebuild_gc_iso,
    repack_std_dat,
    repack_subscr_dat,
)

REPO_ROOT = Path(__file__).resolve().parent.parent
REVISED_DIR = REPO_ROOT / "texts"
BASE_DIR = Path(os.environ.get("RE1_WORK_DIR", REPO_ROOT))
if not (BASE_DIR / "tradFans").exists() and (REPO_ROOT.parent / "tradFans").exists():
    BASE_DIR = REPO_ROOT.parent
TRAD_D1 = BASE_DIR / "tradFans" / "game.iso"
TRAD_D2 = BASE_DIR / "tradFans" / "disc2.iso"
OUT_D1 = BASE_DIR / "corrigido" / "game.iso"
OUT_D2 = BASE_DIR / "corrigido" / "disc2.iso"


def main() -> None:
    t0 = time.time()
    required = [
        "core.json",
        "subscr_items.json",
        "subscr_docs.json",
        "rooms_st1.json",
        "rooms_st2.json",
        "rooms_st3.json",
        "rooms_st4.json",
        "rooms_st5.json",
    ]
    for fn in required:
        if not (REVISED_DIR / fn).exists():
            raise FileNotFoundError(f"Missing revised file: {REVISED_DIR / fn}")

    trad1 = DiscReader(TRAD_D1)
    trad2 = DiscReader(TRAD_D2)
    t1_files = trad1.parse_gc()["files"]
    t2_files = trad2.parse_gc()["files"]

    replacements_d1: Dict[str, bytes] = {}
    replacements_d2: Dict[str, bytes] = {}

    # 1. Build etc/core.dat
    core_data = json.loads((REVISED_DIR / "core.json").read_text(encoding="utf-8"))
    core_tbl = build_text_table(int(core_data["magic"], 16), core_data["entries"], text_field="text_pt", align=32)
    base_core = trad1.read_at(*t1_files["etc/core.dat"])
    new_core = repack_std_dat(base_core, {11: core_tbl})
    replacements_d1["etc/core.dat"] = new_core
    replacements_d2["etc/core.dat"] = new_core
    print(f"[1/3] Packed etc/core.dat ({len(new_core):,} bytes)")

    # 2. Build subscr/subscr.dat
    sub1_data = json.loads((REVISED_DIR / "subscr_items.json").read_text(encoding="utf-8"))
    sub2_data = json.loads((REVISED_DIR / "subscr_docs.json").read_text(encoding="utf-8"))
    sub1_tbl = build_text_table(int(sub1_data["magic"], 16), sub1_data["entries"], text_field="text_pt", align=32)
    sub2_tbl = build_text_table(int(sub2_data["magic"], 16), sub2_data["entries"], text_field="text_pt", align=32)
    base_subscr = trad1.read_at(*t1_files["subscr/subscr.dat"])
    new_subscr = repack_subscr_dat(base_subscr, sub1_tbl, sub2_tbl)
    replacements_d1["subscr/subscr.dat"] = new_subscr
    replacements_d2["subscr/subscr.dat"] = new_subscr
    print(f"[2/3] Packed subscr/subscr.dat ({len(new_subscr):,} bytes | T1={len(sub1_tbl)}/25344, T2={len(sub2_tbl)}/55360)")

    # 3. Build all 112 room .dat files across st1..st5
    room_count = 0
    for stage in range(1, 6):
        rooms_data = json.loads((REVISED_DIR / f"rooms_st{stage}.json").read_text(encoding="utf-8"))
        for rpath, robj in sorted(rooms_data.items()):
            # Read base room .dat from trad2 (or trad1) to preserve any translated room textures (e.g. st5/r506.dat)
            if rpath in t2_files:
                base_room = trad2.read_at(*t2_files[rpath])
            else:
                base_room = trad1.read_at(*t1_files[rpath])

            slot_repls: Dict[int, bytes] = {}
            for sid_str, sobj in robj["slots"].items():
                sid = int(sid_str)
                stbl = build_text_table(int(sobj["magic"], 16), sobj["entries"], text_field="text_pt", align=32)
                slot_repls[sid] = stbl

            new_room = repack_std_dat(base_room, slot_repls)
            if robj["in_disc1"]:
                replacements_d1[rpath] = new_room
            if robj["in_disc2"]:
                replacements_d2[rpath] = new_room
            room_count += 1

    trad1.close()
    trad2.close()
    print(f"[3/3] Packed {room_count} room .dat archives (D1 files={len(replacements_d1)}, D2 files={len(replacements_d2)})")

    print(f"Writing {OUT_D1} ...")
    rebuild_gc_iso(TRAD_D1, OUT_D1, replacements_d1)
    print(f"Writing {OUT_D2} ...")
    rebuild_gc_iso(TRAD_D2, OUT_D2, replacements_d2)

    dt = time.time() - t0
    print(f"DONE in {dt:.1f}s! Built:\n  - {OUT_D1} ({OUT_D1.stat().st_size:,} bytes)\n  - {OUT_D2} ({OUT_D2.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
