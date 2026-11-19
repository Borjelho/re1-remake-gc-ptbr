"""
Resident Evil Remake (GameCube - GBIE08) Binary Codec, DAT Container Repacker, and ISO Builder.
"""
from __future__ import annotations

import hashlib
import re
import struct
from pathlib import Path
from typing import Dict, List, Optional, Tuple


# ============================================================================
# 1. Exact 16-bit Big-Endian Character Table (Verified from core.dat font TPL)
# ============================================================================
CODE_TO_CHAR: Dict[int, str] = {
    0x0080: " ",
    0x0081: "{TRI_R}",
    0x0082: "{TRI_D}",
    **{0x0083 + i: str(i) for i in range(10)},
    0x008D: ":",
    0x008E: "%",
    0x008F: "&",
    0x0090: "+",
    0x0091: "-",
    0x0092: "/",
    0x0093: "=",
    0x0094: ",",
    0x0095: ".",
    0x0096: "·",
    0x0097: "…",
    0x0098: "(",
    0x0099: ")",
    0x009A: "!",
    0x009B: "?",
    0x009C: "“",
    0x009D: "”",
    0x009E: "~",
    0x009F: "{CM}",
    0x00A0: "—",
    0x00A1: "<",
    0x00A2: ">",
    0x00A3: "[",
    0x00A4: "]",
    0x00A5: "{CIRC1}",
    0x00A6: "{CIRC2}",
    **{0x00A7 + i: chr(ord("A") + i) for i in range(26)},
    **{0x00C1 + i: chr(ord("a") + i) for i in range(26)},
    # Circumflex
    0x00DB: "â", 0x00DC: "ê", 0x00DD: "î", 0x00DE: "ô", 0x00DF: "û",
    0x00E0: "Â", 0x00E1: "Ê", 0x00E2: "Î", 0x00E3: "Ô", 0x00E4: "Û",
    # Grave
    0x00E5: "à", 0x00E6: "è", 0x00E7: "ì", 0x00E8: "ò", 0x00E9: "ù",
    0x00EA: "À", 0x00EB: "È", 0x00EC: "Ì", 0x00ED: "Ò", 0x00EE: "Ù",
    # Acute
    0x00EF: "á", 0x00F0: "é", 0x00F1: "í", 0x00F2: "ó", 0x00F3: "ú", 0x00F4: "ý",
    0x00F5: "Á", 0x00F6: "É", 0x00F7: "Í", 0x00F8: "Ó", 0x00F9: "Ú", 0x00FA: "Ý",
    # Diaeresis
    0x00FB: "ä", 0x00FC: "ë", 0x00FD: "ï", 0x00FE: "ö", 0x00FF: "ü",
    0x0100: "ÿ", 0x0101: "Ä", 0x0102: "Ë", 0x0103: "Ï", 0x0104: "Ö", 0x0105: "Ü", 0x0106: "Ÿ",
    # Tilde / Nordic / Cedilla / Extended
    0x0107: "ã", 0x0108: "õ", 0x0109: "Ã", 0x010A: "Õ", 0x010B: "ñ", 0x010C: "Ñ",
    0x010D: "å", 0x010E: "Å", 0x010F: "ç", 0x0110: "Ç",
    0x0111: "ø", 0x0112: "Ø", 0x0113: "þ", 0x0114: "Þ",
    0x0115: "š", 0x0116: "Š", 0x0117: "ß", 0x0118: "Ð",
    0x0119: "ƒ", 0x011A: "µ", 0x011B: "ð", 0x011C: "æ", 0x011D: "œ", 0x011E: "Æ", 0x011F: "Œ",
    # Row 5 symbols
    0x0120: "º",
    0x0121: "¡",
    0x0122: "¿",
    0x0123: "'",
    0x0124: "™",
    0x0125: ";",
    0x0126: "#",
}

CHAR_TO_CODE: Dict[str, int] = {v: k for k, v in CODE_TO_CHAR.items() if not v.startswith("{")}
# Convenience ASCII/Unicode aliases when authoring PT-BR strings:
CHAR_TO_CODE["’"] = 0x0123
CHAR_TO_CODE["‘"] = 0x0123
CHAR_TO_CODE["°"] = 0x0120
# Note: straight double quote '"' will be smart-converted to “ / ” by normalize_quotes() if used,
# or authors can use “ and ” directly.

SPECIAL_TOKEN_TO_CODE: Dict[str, int] = {
    v: k for k, v in CODE_TO_CHAR.items() if v.startswith("{")
}

COLOR_NAMES = {0: "/C", 1: "RED", 2: "GRN", 3: "BLU"}
COLOR_CODES = {v: k for k, v in COLOR_NAMES.items()}


# ============================================================================
# 2. String Decoder & Encoder (16-bit Big-Endian Word Stream)
# ============================================================================
def decode_words(u16s: Tuple[int, ...] | List[int]) -> Tuple[str, bool, bool]:
    """
    Decodes a slice of u16 words up to 0x0001 ([END]).
    Returns (decoded_text, has_lead_zero, terminated_cleanly).
    """
    if not u16s:
        return "", False, False

    out: List[str] = []
    i = 0
    n = len(u16s)
    has_lead_zero = False

    if u16s[0] == 0x0000:
        has_lead_zero = True
        i = 1

    terminated = False
    while i < n:
        w = u16s[i]
        if w == 0x0001:
            terminated = True
            break
        elif w == 0x0000:
            # Unexpected 0x0000 before 0x0001 (unterminated string hitting padding)
            out.append("{RAW:0000}")
            i += 1
        elif w == 0x0002 and i + 1 < n:
            out.append(f"{{OP2:{u16s[i+1]:x}}}")
            i += 2
        elif w == 0x0003 and i + 1 < n:
            cname = COLOR_NAMES.get(u16s[i + 1], f"C:{u16s[i+1]:x}")
            out.append(f"{{{cname}}}")
            i += 2
        elif w == 0x0004:
            out.append("{CHOICE}")
            i += 1
        elif w == 0x0005:
            out.append("{BTN}")
            i += 1
        elif w == 0x0006:
            out.append("\n")
            i += 1
        elif w == 0x0007:
            out.append("{PAGE}")
            i += 1
        elif w == 0x0008 and i + 1 < n:
            out.append(f"{{W:{u16s[i+1]}}}")
            i += 2
        elif w == 0x0009 and i + 1 < n:
            sub = u16s[i + 1]
            if sub == 1 and i + 2 < n:
                out.append(f"{{BR1:{u16s[i+2]:x}}}")
                i += 3
            elif sub == 2 and i + 3 < n:
                out.append(f"{{BR2:{u16s[i+2]:x},{u16s[i+3]:x}}}")
                i += 4
            else:
                out.append(f"{{RAW:{w:04x}}}")
                i += 1
        elif w == 0x000A and i + 1 < n:
            out.append(f"{{OPA:{u16s[i+1]:x}}}")
            i += 2
        elif w == 0x000B and i + 2 < n:
            out.append(f"{{SE:{u16s[i+1]:x},{u16s[i+2]:x}}}")
            i += 3
        elif w == 0x000C and i + 1 < n:
            out.append(f"{{VAR:{u16s[i+1]:x}}}")
            i += 2
        elif w == 0x000D and i + 3 < n:
            out.append(f"{{OPD:{u16s[i+1]:x},{u16s[i+2]:x},{u16s[i+3]:x}}}")
            i += 4
        elif w == 0x000E and i + 2 < n:
            out.append(f"{{IF:{u16s[i+1]:x},{u16s[i+2]:x}}}")
            i += 3
        elif w == 0x0010:
            out.append("{OP10}")
            i += 1
        elif w == 0x0011 and i + 1 < n:
            out.append(f"{{X:{u16s[i+1]}}}")
            i += 2
        elif w == 0x0012:
            out.append("{YESNO}")
            i += 1
        elif w == 0x0013:
            out.append("{OP13}")
            i += 1
        elif w == 0x0014:
            out.append("{OP14}")
            i += 1
        elif w == 0x0015:
            out.append("{OP15}")
            i += 1
        elif w == 0x0016:
            out.append("{CENTER}")
            i += 1
        elif w == 0x0017:
            out.append("{OP17}")
            i += 1
        elif w == 0x0018 and i + 1 < n:
            out.append(f"{{OP18:{u16s[i+1]:x}}}")
            i += 2
        elif w == 0x001A and i + 1 < n:
            out.append(f"{{OP1A:{u16s[i+1]:x}}}")
            i += 2
        elif w in CODE_TO_CHAR:
            out.append(CODE_TO_CHAR[w])
            i += 1
        else:
            out.append(f"{{RAW:{w:04x}}}")
            i += 1

    return "".join(out), has_lead_zero, terminated


TOKEN_RE = re.compile(r"\{([^{}]+)\}")


def normalize_quotes(text: str) -> str:
    """Convert straight ASCII double quotes outside {...} tags into alternating “ and ”."""
    if '"' not in text:
        return text
    parts = TOKEN_RE.split(text)
    open_q = True
    out = []
    for idx, part in enumerate(parts):
        if idx % 2 == 1:
            out.append("{" + part + "}")
        else:
            buf = []
            for ch in part:
                if ch == '"':
                    buf.append("“" if open_q else "”")
                    open_q = not open_q
                else:
                    buf.append(ch)
            out.append("".join(buf))
    return "".join(out)


def encode_words(text: str, has_lead_zero: bool = True, terminated: bool = True) -> List[int]:
    """Encodes a marked-up string into a list of u16 words, optionally terminated by 0x0001."""
    text = normalize_quotes(text)
    words: List[int] = []
    if has_lead_zero:
        words.append(0x0000)

    pos = 0
    n = len(text)
    while pos < n:
        if text[pos] == "{":
            m = TOKEN_RE.match(text, pos)
            if not m:
                raise ValueError(f"Unclosed '{{' at position {pos} in: {text!r}")
            full_tok = m.group(0)
            body = m.group(1)
            pos = m.end()

            if full_tok in SPECIAL_TOKEN_TO_CODE:
                words.append(SPECIAL_TOKEN_TO_CODE[full_tok])
            elif body in COLOR_CODES:
                words.extend([0x0003, COLOR_CODES[body]])
            elif body.startswith("C:"):
                words.extend([0x0003, int(body[2:], 16)])
            elif body == "CHOICE":
                words.append(0x0004)
            elif body == "BTN":
                words.append(0x0005)
            elif body == "PAGE":
                words.append(0x0007)
            elif body == "OP10":
                words.append(0x0010)
            elif body == "YESNO":
                words.append(0x0012)
            elif body == "OP13":
                words.append(0x0013)
            elif body == "OP14":
                words.append(0x0014)
            elif body == "OP15":
                words.append(0x0015)
            elif body == "CENTER":
                words.append(0x0016)
            elif body == "OP17":
                words.append(0x0017)
            elif body.startswith("OP2:"):
                words.extend([0x0002, int(body[4:], 16)])
            elif body.startswith("W:"):
                words.extend([0x0008, int(body[2:], 10)])
            elif body.startswith("BR1:"):
                words.extend([0x0009, 0x0001, int(body[4:], 16)])
            elif body.startswith("BR2:"):
                a, b = body[4:].split(",")
                words.extend([0x0009, 0x0002, int(a, 16), int(b, 16)])
            elif body.startswith("OPA:"):
                words.extend([0x000A, int(body[4:], 16)])
            elif body.startswith("SE:"):
                a, b = body[3:].split(",")
                words.extend([0x000B, int(a, 16), int(b, 16)])
            elif body.startswith("VAR:"):
                words.extend([0x000C, int(body[4:], 16)])
            elif body.startswith("OPD:"):
                a, b, c = body[4:].split(",")
                words.extend([0x000D, int(a, 16), int(b, 16), int(c, 16)])
            elif body.startswith("IF:"):
                a, b = body[3:].split(",")
                words.extend([0x000E, int(a, 16), int(b, 16)])
            elif body.startswith("X:"):
                words.extend([0x0011, int(body[2:], 10)])
            elif body.startswith("OP18:"):
                words.extend([0x0018, int(body[5:], 16)])
            elif body.startswith("OP1A:"):
                words.extend([0x001A, int(body[5:], 16)])
            elif body.startswith("RAW:"):
                words.append(int(body[4:], 16))
            else:
                raise ValueError(f"Unknown opcode tag {full_tok!r} in: {text!r}")
        elif text[pos] == "\n":
            words.append(0x0006)
            pos += 1
        else:
            ch = text[pos]
            if ch not in CHAR_TO_CODE:
                raise ValueError(f"Unsupported character {ch!r} (U+{ord(ch):04X}) in: {text!r}")
            words.append(CHAR_TO_CODE[ch])
            pos += 1

    if terminated:
        words.append(0x0001)
    return words


# ============================================================================
# 3. Text Table Parser & Builder (0x7052973C / 0x70F5993C / 0xF018AB3C)
# ============================================================================
def parse_text_table(blob: bytes) -> Tuple[int, List[Dict]]:
    magic, count = struct.unpack(">II", blob[:8])
    offs = struct.unpack(f">{count}I", blob[8 : 8 + count * 4])
    sorted_offs = sorted(set(offs))
    off_to_rank = {o: r for r, o in enumerate(sorted_offs)}
    slice_map: Dict[int, Tuple[int, ...]] = {}
    for idx, off in enumerate(sorted_offs):
        end = sorted_offs[idx + 1] if idx + 1 < len(sorted_offs) else len(blob)
        slice_map[off] = struct.unpack(f">{(end - off)//2}H", blob[off:end])

    # Track first entry id for each physical offset (shared-pointer detection)
    first_id_for_off: Dict[int, int] = {}
    entries = []
    for i, off in enumerate(offs):
        if off not in first_id_for_off:
            first_id_for_off[off] = i
        raw_u16 = slice_map[off]
        txt, lead_zero, terminated = decode_words(raw_u16)
        entries.append(
            {
                "id": i,
                "offset": off,
                "phys_rank": off_to_rank[off],
                "shared_with": first_id_for_off[off] if first_id_for_off[off] != i else None,
                "lead_zero": lead_zero,
                "terminated": terminated,
                "text": txt,
            }
        )
    return magic, entries


def build_text_table(
    magic: int,
    entries: List[Dict],
    text_field: str = "text_pt",
    align: int = 32,
) -> bytes:
    """
    Builds a binary text table preserving Capcom's exact physical layout order,
    shared-offset pointers, and fall-through (unterminated) interior branch targets!
    Each dict in `entries` must have: id, phys_rank, shared_with, lead_zero, terminated, and `text_field`.
    """
    count = len(entries)
    header_size = 8 + count * 4
    offsets = [0] * count
    payload = bytearray()

    # Primary (non-shared) entries ordered by phys_rank, then id
    primaries = [e for e in entries if e.get("shared_with") is None]
    primaries.sort(key=lambda e: (e["phys_rank"], e["id"]))

    for e in primaries:
        cur_off = header_size + len(payload)
        offsets[e["id"]] = cur_off
        words = encode_words(
            e[text_field],
            has_lead_zero=e["lead_zero"],
            terminated=e["terminated"],
        )
        payload.extend(struct.pack(f">{len(words)}H", *words))

    # Fill in shared-pointer aliases
    for e in entries:
        sw = e.get("shared_with")
        if sw is not None:
            offsets[e["id"]] = offsets[sw]

    out = bytearray()
    out.extend(struct.pack(">II", magic, count))
    out.extend(struct.pack(f">{count}I", *offsets))
    out.extend(payload)

    if align > 1 and (len(out) % align) != 0:
        out.extend(b"\x00" * (align - (len(out) % align)))
    return bytes(out)


# ============================================================================
# 4. Standard .DAT Archive Parser & Repacker + subscr.dat Repacker
# ============================================================================
def parse_std_dat(data: bytes) -> Tuple[List[int], List[int], List[bytes]]:
    """
    Parses a standard REmake .dat archive (core.dat, stX/rXXX.dat).
    Returns (slots_16, raw_offset_table, subfile_blobs_for_nonzero_entries).
    """
    slots = list(struct.unpack(">16I", data[:0x40]))
    first_off = struct.unpack(">I", data[0x40:0x44])[0]
    table_len = (first_off - 0x40) // 4
    raw_offs = list(struct.unpack(f">{table_len}I", data[0x40:first_off]))
    nz_offs = [o for o in raw_offs if o != 0]
    subfiles = []
    for i, off in enumerate(nz_offs):
        end = nz_offs[i + 1] if i + 1 < len(nz_offs) else len(data)
        subfiles.append(data[off:end])
    return slots, raw_offs, subfiles


def repack_std_dat(orig_data: bytes, slot_replacements: Dict[int, bytes]) -> bytes:
    """
    Replaces subfiles pointed to by typed slots (e.g. slot 11 = 0x2c, slot 12 = 0x30)
    and recalculates all offsets in both 0x00..0x3f and 0x40..first_off with 32-byte alignment.
    """
    slots, raw_offs, subfiles = parse_std_dat(orig_data)
    first_off = struct.unpack(">I", orig_data[0x40:0x44])[0]
    nz_offs = [o for o in raw_offs if o != 0]

    # Map old offset -> subfile index
    off_to_sub_idx = {o: idx for idx, o in enumerate(nz_offs)}
    new_subfiles = list(subfiles)

    for slot_id, new_blob in slot_replacements.items():
        old_off = slots[slot_id]
        if old_off == 0 or old_off not in off_to_sub_idx:
            raise ValueError(f"Slot {slot_id} has invalid original offset 0x{old_off:x}")
        if len(new_blob) % 0x20 != 0:
            new_blob = new_blob + b"\x00" * (0x20 - (len(new_blob) % 0x20))
        new_subfiles[off_to_sub_idx[old_off]] = new_blob

    # Recompute offsets sequentially starting at first_off
    new_nz_offs: List[int] = []
    cur = first_off
    for blob in new_subfiles:
        if len(blob) % 0x20 != 0:
            raise ValueError("Subfile not 32-byte aligned!")
        new_nz_offs.append(cur)
        cur += len(blob)

    old_to_new = dict(zip(nz_offs, new_nz_offs))
    new_slots = [old_to_new[s] if s != 0 else 0 for s in slots]

    new_raw_offs: List[int] = []
    nz_iter = iter(new_nz_offs)
    for o in raw_offs:
        new_raw_offs.append(next(nz_iter) if o != 0 else 0)

    out = bytearray()
    out.extend(struct.pack(">16I", *new_slots))
    out.extend(struct.pack(f">{len(new_raw_offs)}I", *new_raw_offs))
    assert len(out) == first_off
    for blob in new_subfiles:
        out.extend(blob)
    return bytes(out)


SUBSCR_T1_START, SUBSCR_T1_END = 0x106320, 0x10C620  # 25,344 bytes
SUBSCR_T2_START, SUBSCR_T2_END = 0x1CCD00, 0x1DA540  # 55,360 bytes


def repack_subscr_dat(base_subscr: bytes, table1_blob: bytes, table2_blob: bytes) -> bytes:
    cap1 = SUBSCR_T1_END - SUBSCR_T1_START
    cap2 = SUBSCR_T2_END - SUBSCR_T2_START
    if len(table1_blob) > cap1:
        raise ValueError(f"subscr Table 1 overflow: {len(table1_blob)} > {cap1} bytes")
    if len(table2_blob) > cap2:
        raise ValueError(f"subscr Table 2 overflow: {len(table2_blob)} > {cap2} bytes")

    out = bytearray(base_subscr)
    out[SUBSCR_T1_START:SUBSCR_T1_END] = table1_blob + b"\x00" * (cap1 - len(table1_blob))
    out[SUBSCR_T2_START:SUBSCR_T2_END] = table2_blob + b"\x00" * (cap2 - len(table2_blob))
    return bytes(out)


# ============================================================================
# 5. GameCube Disc Reader (.iso / .ciso) & ISO Rebuilder
# ============================================================================
class DiscReader:
    def __init__(self, path: Path):
        self.path = path
        self.f = open(path, "rb")
        magic = self.f.read(4)
        if magic == b"CISO":
            self.is_ciso = True
            self.block_size = struct.unpack("<I", self.f.read(4))[0]
            block_map = self.f.read(0x8000 - 8)
            self.phys_map: Dict[int, Optional[int]] = {}
            phys_idx = 0
            for virt_idx, present in enumerate(block_map):
                if present:
                    self.phys_map[virt_idx] = 0x8000 + phys_idx * self.block_size
                    phys_idx += 1
                else:
                    self.phys_map[virt_idx] = None
        else:
            self.is_ciso = False

    def close(self):
        self.f.close()

    def read_at(self, offset: int, size: int) -> bytes:
        if not self.is_ciso:
            self.f.seek(offset)
            return self.f.read(size)
        out = bytearray()
        rem = size
        cur = offset
        while rem > 0:
            blk = cur // self.block_size
            in_blk = cur % self.block_size
            take = min(rem, self.block_size - in_blk)
            phys_base = self.phys_map.get(blk)
            if phys_base is None:
                out.extend(b"\x00" * take)
            else:
                self.f.seek(phys_base + in_blk)
                out.extend(self.f.read(take))
            cur += take
            rem -= take
        return bytes(out)

    def hash_at(self, offset: int, size: int) -> str:
        h = hashlib.md5()
        chunk = 1024 * 1024
        cur = offset
        rem = size
        while rem > 0:
            take = min(rem, chunk)
            h.update(self.read_at(cur, take))
            cur += take
            rem -= take
        return h.hexdigest()

    def parse_gc(self) -> Dict:
        boot = self.read_at(0, 0x440)
        game_id = boot[:6].decode("ascii", errors="replace")
        disc_num = boot[6]
        dol_off, fst_off, fst_size, max_fst_size = struct.unpack(">IIII", boot[0x420:0x430])
        fst = self.read_at(fst_off, fst_size)
        num_entries = struct.unpack(">I", fst[8:12])[0]
        str_table_off = num_entries * 12

        def get_name(name_off: int) -> str:
            end = fst.find(b"\x00", str_table_off + name_off)
            return fst[str_table_off + name_off : end].decode("latin1")

        files: Dict[str, Tuple[int, int]] = {}
        fst_index_map: Dict[str, int] = {}
        dir_stack = [("", num_entries)]
        for i in range(1, num_entries):
            while dir_stack and i >= dir_stack[-1][1]:
                dir_stack.pop()
            entry = fst[i * 12 : (i + 1) * 12]
            flags_name, offset_or_parent, length_or_next = struct.unpack(">III", entry)
            is_dir = (flags_name >> 24) & 1
            name_off = flags_name & 0x00FFFFFF
            name = get_name(name_off)
            cur_path = f"{dir_stack[-1][0]}/{name}" if dir_stack[-1][0] else name
            if is_dir:
                dir_stack.append((cur_path, length_or_next))
            else:
                files[cur_path] = (offset_or_parent, length_or_next)
                fst_index_map[cur_path] = i

        return {
            "game_id": game_id,
            "disc_num": disc_num,
            "dol_off": dol_off,
            "fst_off": fst_off,
            "fst_size": fst_size,
            "max_fst_size": max_fst_size,
            "fst_raw": fst,
            "files": files,
            "fst_index_map": fst_index_map,
        }


GC_MINI_DVD_SIZE = 1459978240  # 0x57058000


def rebuild_gc_iso(
    base_iso_path: Path,
    out_iso_path: Path,
    replacements: Dict[str, bytes],
    dol_replacement: Optional[bytes] = None,
) -> None:
    """
    Creates a clean GameCube ISO from base_iso_path (.iso, .gcm, or .ciso), replacing specified files
    and optionally patching main.dol.
    - If a replacement file fits within the original allocated gap before the next file on disc,
      it is written in-place!
    - If it grows beyond its original gap, it is allocated cleanly in the largest free region on disc
      (aligned to 0x800 = 2048 bytes, standard DVD sector alignment, which also satisfies 32B!),
      and the old slot is zeroed cleanly.
    - Updates fst.bin offsets & sizes accurately.
    """
    reader = DiscReader(base_iso_path)
    info = reader.parse_gc()
    files = info["files"]
    fst_idx_map = info["fst_index_map"]
    fst = bytearray(info["fst_raw"])

    # Verify all replacement paths exist in FST
    for rpath in replacements:
        if rpath not in files:
            raise KeyError(f"Replacement file {rpath!r} not found in {base_iso_path.name} FST!")

    # Compute available gap for each file sorted by physical offset
    sorted_by_off = sorted(files.items(), key=lambda kv: kv[1][0])
    max_gap: Dict[str, int] = {}
    for idx, (fpath, (foff, fsz)) in enumerate(sorted_by_off):
        if idx + 1 < len(sorted_by_off):
            next_off = sorted_by_off[idx + 1][1][0]
            max_gap[fpath] = next_off - foff
        else:
            max_gap[fpath] = GC_MINI_DVD_SIZE - foff

    # Choose the largest contiguous free region (either after last file or between FST and first file)
    fst_end = ((info["fst_off"] + info["fst_size"]) + 0x7FF) & ~0x7FF
    first_off = sorted_by_off[0][1][0]
    head_free = max(0, first_off - fst_end)
    last_off, last_sz = sorted_by_off[-1][1]
    tail_start = ((last_off + last_sz) + 0x7FF) & ~0x7FF
    tail_free = max(0, GC_MINI_DVD_SIZE - tail_start)

    if tail_free >= head_free:
        alloc_cursor = tail_start
        alloc_limit = GC_MINI_DVD_SIZE
    else:
        alloc_cursor = fst_end
        alloc_limit = first_off

    out_iso_path.parent.mkdir(parents=True, exist_ok=True)

    # Copy base image in 8MB chunks (seamlessly decompresses .ciso to standard 1.46GB .iso)
    chunk_size = 8 * 1024 * 1024
    with open(out_iso_path, "wb") as dst:
        if not reader.is_ciso:
            with open(base_iso_path, "rb") as src:
                while True:
                    buf = src.read(chunk_size)
                    if not buf:
                        break
                    dst.write(buf)
        else:
            pos = 0
            while pos < GC_MINI_DVD_SIZE:
                take = min(chunk_size, GC_MINI_DVD_SIZE - pos)
                dst.write(reader.read_at(pos, take))
                pos += take

    with open(out_iso_path, "r+b") as dst:
        if dol_replacement is not None:
            max_dol_sz = info["fst_off"] - info["dol_off"]
            if len(dol_replacement) > max_dol_sz:
                raise ValueError(f"Patched main.dol ({len(dol_replacement)}) exceeds space before FST ({max_dol_sz})")
            dst.seek(info["dol_off"])
            dst.write(dol_replacement)

        for rpath, new_bytes in sorted(replacements.items()):
            old_off, old_sz = files[rpath]
            new_sz = len(new_bytes)
            gap = max_gap[rpath]

            if new_sz <= gap:
                new_off = old_off
                dst.seek(old_off)
                dst.write(new_bytes)
                if new_sz < old_sz:
                    dst.write(b"\x00" * (old_sz - new_sz))
            else:
                # Zero old region and place at alloc_cursor
                dst.seek(old_off)
                dst.write(b"\x00" * old_sz)
                new_off = alloc_cursor
                if new_off + new_sz > alloc_limit:
                    raise ValueError(f"Disc full! Cannot fit {rpath} ({new_sz} bytes) at 0x{new_off:x}")
                dst.seek(new_off)
                dst.write(new_bytes)
                alloc_cursor = ((new_off + new_sz) + 0x7FF) & ~0x7FF

            # Update FST entry (bytes 4..8 = offset, bytes 8..12 = length)
            fidx = fst_idx_map[rpath]
            struct.pack_into(">II", fst, fidx * 12 + 4, new_off, new_sz)

        # Write updated FST back to ISO
        dst.seek(info["fst_off"])
        dst.write(fst)

    reader.close()
