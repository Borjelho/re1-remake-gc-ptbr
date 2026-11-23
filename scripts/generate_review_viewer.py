"""
Gera `docs/revisao_visual.html` — ferramenta interativa local para revisão manual
lado a lado dos textos de Resident Evil Remake (Original USA × Tradução Fã × Versão Atual),
com agrupamento automático de duplicatas.

Uso:
    python scripts/generate_review_viewer.py
"""
from __future__ import annotations

import json
import re
from collections import defaultdict
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
TEXTS_DIR = REPO_ROOT / "texts"
OUT_HTML = REPO_ROOT / "docs" / "revisao_visual.html"

SECTIONS = [
    ("core.json", "core", "Mensagens Globais", "etc/core.dat — Slot 11", 35),
    ("subscr_items.json", "items", "Itens, Armas e Menus", "subscr.dat — Tabela 1", 28),
    ("subscr_docs.json", "docs", "Documentos e Diários", "subscr.dat — Tabela 2", 42),
    ("rooms_st1.json", "st1", "Est. 1 — Mansão 1º Andar", "st1/*.dat", 35),
    ("rooms_st2.json", "st2", "Est. 2 — Mansão 2º Andar", "st2/*.dat", 35),
    ("rooms_st3.json", "st3", "Est. 3 — Pátio e Residência", "st3/*.dat", 35),
    ("rooms_st4.json", "st4", "Est. 4 — Cavernas e Altar", "st4/*.dat", 35),
    ("rooms_st5.json", "st5", "Est. 5 — Laboratório", "st5/*.dat", 35),
]

TAG_RE = re.compile(r"\{[^}]+\}")
NONDISPLAY_RE = re.compile(r"\{(SE|W|X|IF|BR1|BR2|VAR|OP\w+|CHOICE|RAW|BTN)(?::[^}]*)?\}")


def strip_tags(s: str) -> str:
    s = (s or "").replace("{CM}", "cm")
    return TAG_RE.sub("", s)


def normalize_for_dedup(s: str) -> str:
    s = (s or "").replace("{CM}", "cm")
    s = NONDISPLAY_RE.sub("", s)
    s = "\n".join(line.rstrip() for line in s.splitlines())
    return s.strip()


def max_line_width(s: str) -> int:
    clean = strip_tags(s)
    if not clean:
        return 0
    return max((len(line) for line in clean.splitlines()), default=0)


def is_empty_or_control_only(orig: str, fan: str, cur: str) -> bool:
    return not (strip_tags(orig).strip() or strip_tags(fan).strip() or strip_tags(cur).strip())


def load_all_entries() -> tuple[list[dict], list[dict], dict]:
    sections_meta = []
    items = []

    for fname, key, title, subtitle, max_w in SECTIONS:
        data = json.loads((TEXTS_DIR / fname).read_text(encoding="utf-8"))
        sec_total = 0
        sec_changed = 0
        sec_text = 0
        rooms_set: list[str] = []

        if "entries" in data:
            for e in data["entries"]:
                orig = e.get("orig", "")
                fan = e.get("trad_fan", "")
                cur = e.get("text_pt", "")
                changed = fan != cur
                empty = is_empty_or_control_only(orig, fan, cur)
                sec_total += 1
                if changed:
                    sec_changed += 1
                if not empty:
                    sec_text += 1
                uid = f"{key}:{e['id']}"
                loc = f"{fname} [{e['id']}]"
                items.append({
                    "uid": uid,
                    "loc": loc,
                    "sec": key,
                    "file": fname,
                    "room": None,
                    "slot": data.get("slot", None),
                    "id": e["id"],
                    "orig": orig,
                    "fan": fan,
                    "cur": cur,
                    "changed": changed,
                    "empty": empty,
                    "maxW": max_w,
                    "curW": max_line_width(cur),
                    "terminated": e.get("terminated", True),
                })
        else:
            for rpath, robj in sorted(data.items()):
                rooms_set.append(rpath)
                for sid, sobj in sorted(robj["slots"].items(), key=lambda kv: int(kv[0])):
                    slot_num = int(sid)
                    for e in sobj["entries"]:
                        orig = e.get("orig", "")
                        fan = e.get("trad_fan", "")
                        cur = e.get("text_pt", "")
                        changed = fan != cur
                        empty = is_empty_or_control_only(orig, fan, cur)
                        sec_total += 1
                        if changed:
                            sec_changed += 1
                        if not empty:
                            sec_text += 1
                        uid = f"{key}:{rpath}:s{slot_num}:{e['id']}"
                        loc = f"{rpath}:s{slot_num} [{e['id']}]"
                        items.append({
                            "uid": uid,
                            "loc": loc,
                            "sec": key,
                            "file": fname,
                            "room": rpath,
                            "slot": slot_num,
                            "id": e["id"],
                            "orig": orig,
                            "fan": fan,
                            "cur": cur,
                            "changed": changed,
                            "empty": empty,
                            "maxW": max_w,
                            "curW": max_line_width(cur),
                            "terminated": e.get("terminated", True),
                        })

        sections_meta.append({
            "key": key,
            "file": fname,
            "title": title,
            "subtitle": subtitle,
            "maxW": max_w,
            "total": sec_total,
            "textCount": sec_text,
            "changed": sec_changed,
            "rooms": rooms_set,
        })

    # Compute deduplication groups across all non-empty items
    groups: dict[str, list[dict]] = defaultdict(list)
    for it in items:
        if it["empty"]:
            it["dupKey"] = None
            it["isPrimary"] = True
            it["dupUids"] = [it["uid"]]
            it["dupLocs"] = [it["loc"]]
            continue
        dk = f"{normalize_for_dedup(it['orig'])}\x1f{normalize_for_dedup(it['cur'])}"
        it["dupKey"] = dk
        groups[dk].append(it)

    dup_removed = 0
    for dk, members in groups.items():
        uids = [m["uid"] for m in members]
        locs = [m["loc"] for m in members]
        # Prefer changed=True as primary if any member was changed
        primary_idx = next((i for i, m in enumerate(members) if m["changed"]), 0)
        for i, m in enumerate(members):
            m["isPrimary"] = (i == primary_idx)
            m["dupUids"] = uids
            m["dupLocs"] = locs
            if not m["isPrimary"]:
                dup_removed += 1

    non_empty_count = sum(1 for it in items if not it["empty"])
    dedup_stats = {
        "total": len(items),
        "nonEmpty": non_empty_count,
        "unique": non_empty_count - dup_removed,
        "duplicatesRemoved": dup_removed,
    }
    return sections_meta, items, dedup_stats


HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>RE1 Remake PT-BR — Revisão Manual Comparativa</title>
<style>
  :root {
    --bg: #0d1117;
    --bg-panel: #131922;
    --bg-card: #161d27;
    --bg-card-hover: #1b2431;
    --bg-input: #0d1117;
    --border: #263040;
    --border-focus: #58a6ff;
    --text: #e6edf3;
    --text-muted: #8b949e;
    --text-dim: #626c77;

    --usa: #58a6ff;
    --fan: #d29922;
    --cur: #3fb950;

    --ok: #3fb950;
    --warn: #d29922;
    --bad: #f85149;

    --game-grn: #4ade80;
    --game-red: #f87171;
    --game-blu: #60a5fa;

    --font-sans: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Oxygen, Ubuntu, sans-serif;
    --font-mono: "Cascadia Code", "JetBrains Mono", Consolas, "Courier New", monospace;
  }

  * { box-sizing: border-box; }
  html, body {
    margin: 0; padding: 0; height: 100%;
    background: var(--bg); color: var(--text);
    font-family: var(--font-sans); font-size: 14px; line-height: 1.5;
  }

  .app {
    display: grid;
    grid-template-columns: 270px 1fr;
    height: 100vh;
    overflow: hidden;
  }

  .sidebar {
    background: var(--bg-panel);
    border-right: 1px solid var(--border);
    display: flex;
    flex-direction: column;
    overflow: hidden;
  }
  .brand {
    padding: 16px 16px 12px;
    border-bottom: 1px solid var(--border);
  }
  .brand h1 {
    margin: 0; font-size: 15px; font-weight: 700; letter-spacing: 0.2px;
    display: flex; align-items: center; gap: 8px;
  }
  .brand .sub {
    font-size: 12px; color: var(--text-muted); margin-top: 4px;
  }

  .progress-box {
    padding: 12px 16px;
    border-bottom: 1px solid var(--border);
    background: rgba(255,255,255,0.015);
  }
  .progress-row {
    display: flex; justify-content: space-between; font-size: 12px; margin-bottom: 6px;
  }
  .progress-bar {
    height: 7px; background: #212936; border-radius: 99px; overflow: hidden;
    display: flex;
  }
  .pb-ok { background: var(--ok); transition: width .2s; }
  .pb-warn { background: var(--warn); transition: width .2s; }
  .pb-bad { background: var(--bad); transition: width .2s; }
  .stats-mini {
    display: flex; gap: 10px; margin-top: 8px; font-size: 11px; color: var(--text-muted);
  }
  .stats-mini span { display: inline-flex; align-items: center; gap: 4px; }
  .dedup-note {
    margin-top: 6px; font-size: 11px; color: #79c0ff;
  }

  .sec-list {
    flex: 1; overflow-y: auto; padding: 8px;
  }
  .sec-btn {
    width: 100%; text-align: left; background: transparent; border: 1px solid transparent;
    color: var(--text); padding: 9px 10px; border-radius: 8px; cursor: pointer;
    margin-bottom: 4px; display: flex; flex-direction: column; gap: 3px;
    transition: background .12s, border-color .12s;
  }
  .sec-btn:hover { background: rgba(255,255,255,0.04); }
  .sec-btn.active {
    background: rgba(88, 166, 255, 0.12);
    border-color: rgba(88, 166, 255, 0.45);
  }
  .sec-btn .top {
    display: flex; justify-content: space-between; align-items: center; gap: 6px;
    font-weight: 600; font-size: 13px;
  }
  .sec-btn .meta {
    display: flex; justify-content: space-between; font-size: 11px; color: var(--text-muted);
  }
  .sec-pill {
    font-size: 11px; padding: 1px 6px; border-radius: 99px;
    background: #212936; color: var(--text-muted); font-weight: 500;
  }

  .sidebar-footer {
    padding: 10px 12px;
    border-top: 1px solid var(--border);
    display: flex; flex-direction: column; gap: 6px;
  }
  .btn {
    background: #212936; color: var(--text); border: 1px solid var(--border);
    padding: 7px 11px; border-radius: 7px; font-size: 12px; font-weight: 600;
    cursor: pointer; display: inline-flex; align-items: center; justify-content: center; gap: 6px;
    transition: background .12s, border-color .12s;
  }
  .btn:hover { background: #2a3444; border-color: #3b495e; }
  .btn-primary { background: #1f6feb; border-color: #388bfd; color: #fff; }
  .btn-primary:hover { background: #2b7bf4; }
  .btn-row { display: flex; gap: 6px; }
  .btn-row .btn { flex: 1; }

  .main {
    display: flex; flex-direction: column; overflow: hidden;
  }

  .toolbar {
    padding: 10px 18px;
    background: var(--bg-panel);
    border-bottom: 1px solid var(--border);
    display: flex; flex-wrap: wrap; gap: 10px; align-items: center;
  }
  .search-wrap {
    flex: 1; min-width: 200px; position: relative;
  }
  .search-wrap input {
    width: 100%; background: var(--bg-input); border: 1px solid var(--border);
    color: var(--text); padding: 7px 12px; border-radius: 7px; font-size: 13px;
    outline: none;
  }
  .search-wrap input:focus { border-color: var(--border-focus); }

  select {
    background: var(--bg-input); border: 1px solid var(--border);
    color: var(--text); padding: 7px 10px; border-radius: 7px; font-size: 12px;
    outline: none; cursor: pointer;
  }
  select:focus { border-color: var(--border-focus); }

  .segmented {
    display: inline-flex; background: var(--bg-input);
    border: 1px solid var(--border); border-radius: 7px; overflow: hidden;
  }
  .segmented button {
    background: transparent; border: none; color: var(--text-muted);
    padding: 6px 11px; font-size: 12px; font-weight: 600; cursor: pointer;
    transition: background .12s, color .12s;
  }
  .segmented button:hover { color: var(--text); }
  .segmented button.active { background: #263347; color: #fff; }

  .chk-label {
    display: inline-flex; align-items: center; gap: 5px;
    font-size: 12px; color: var(--text-muted); cursor: pointer; user-select: none;
  }

  .subbar {
    padding: 7px 18px;
    background: rgba(255,255,255,0.015);
    border-bottom: 1px solid var(--border);
    display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 10px;
    font-size: 12px; color: var(--text-muted);
  }
  .col-headers {
    display: grid;
    grid-template-columns: 1fr 1fr 1fr;
    gap: 12px;
    padding: 8px 18px;
    background: #11161e;
    border-bottom: 1px solid var(--border);
    font-size: 12px; font-weight: 700; text-transform: uppercase; letter-spacing: 0.5px;
  }
  .col-h-usa { color: var(--usa); }
  .col-h-fan { color: var(--fan); }
  .col-h-cur { color: var(--cur); }

  .list-wrap {
    flex: 1; overflow-y: auto; padding: 14px 18px 60px;
    scroll-behavior: smooth;
  }

  .card {
    background: var(--bg-card);
    border: 1px solid var(--border);
    border-radius: 10px;
    margin-bottom: 12px;
    overflow: hidden;
    transition: border-color .15s, box-shadow .15s;
  }
  .card.focused {
    border-color: var(--border-focus);
    box-shadow: 0 0 0 1px rgba(88, 166, 255, 0.35);
  }
  .card.v-ok { border-left: 4px solid var(--ok); }
  .card.v-warn { border-left: 4px solid var(--warn); }
  .card.v-bad { border-left: 4px solid var(--bad); }

  .card-head {
    display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 8px;
    padding: 8px 12px;
    background: rgba(255,255,255,0.02);
    border-bottom: 1px solid var(--border);
  }
  .card-id {
    display: flex; align-items: center; gap: 8px; flex-wrap: wrap;
    font-family: var(--font-mono); font-size: 12px; font-weight: 600;
  }
  .badge {
    font-family: var(--font-sans); font-size: 11px; font-weight: 600;
    padding: 1px 7px; border-radius: 99px;
  }
  .b-changed { background: rgba(63, 185, 80, 0.15); color: #56d364; }
  .b-same { background: rgba(139, 148, 158, 0.15); color: var(--text-muted); }
  .b-slot12 { background: rgba(163, 113, 247, 0.18); color: #c297ff; }
  .b-slot11 { background: rgba(88, 166, 255, 0.14); color: #79c0ff; }
  .b-dup { background: rgba(210, 153, 34, 0.18); color: #e3b341; cursor: help; }
  .b-width { background: #212936; color: var(--text-muted); font-family: var(--font-mono); }
  .b-width.over { background: rgba(248, 81, 73, 0.2); color: #ff7b72; }

  .verdict-group {
    display: flex; align-items: center; gap: 5px;
  }
  .v-btn {
    background: #1c2430; border: 1px solid var(--border); color: var(--text-muted);
    padding: 4px 9px; border-radius: 6px; font-size: 12px; font-weight: 600;
    cursor: pointer; transition: all .12s;
  }
  .v-btn:hover { background: #263142; color: var(--text); }
  .v-btn.active-ok { background: rgba(63, 185, 80, 0.2); border-color: var(--ok); color: #56d364; }
  .v-btn.active-warn { background: rgba(210, 153, 34, 0.22); border-color: var(--warn); color: #e3b341; }
  .v-btn.active-bad { background: rgba(248, 81, 73, 0.22); border-color: var(--bad); color: #ff7b72; }

  .card-grid {
    display: grid;
    grid-template-columns: 1fr 1fr 1fr;
    gap: 1px;
    background: var(--border);
  }
  .cell {
    background: var(--bg-card);
    padding: 12px 14px;
    min-height: 54px;
    overflow-x: auto;
  }
  .cell-usa { background: linear-gradient(180deg, rgba(88,166,255,0.03), transparent 40px), var(--bg-card); }
  .cell-fan { background: linear-gradient(180deg, rgba(210,153,34,0.03), transparent 40px), var(--bg-card); }
  .cell-cur { background: linear-gradient(180deg, rgba(63,185,80,0.04), transparent 40px), var(--bg-card); }

  .game-pages { display: flex; flex-direction: column; gap: 8px; }
  .game-page {
    background: #0e131a;
    border: 1px solid #222b38;
    border-radius: 7px;
    padding: 8px 10px;
    white-space: pre-wrap;
    word-break: break-word;
    font-size: 13.5px;
    line-height: 1.55;
  }
  .page-tag {
    display: block; font-size: 10px; font-weight: 700; color: var(--text-dim);
    text-transform: uppercase; letter-spacing: 0.6px; margin-bottom: 4px;
    border-bottom: 1px dashed #222b38; padding-bottom: 2px;
  }
  .centered-line { display: block; text-align: center; }
  .c-grn { color: var(--game-grn); font-weight: 600; }
  .c-red { color: var(--game-red); font-weight: 600; }
  .c-blu { color: var(--game-blu); font-weight: 600; }
  .chip-yesno {
    display: inline-block; margin-top: 4px; padding: 1px 7px; border-radius: 4px;
    background: rgba(88, 166, 255, 0.14); border: 1px solid rgba(88, 166, 255, 0.35);
    color: #79c0ff; font-size: 11px; font-weight: 600;
  }
  .chip-btn {
    color: var(--text-dim); font-size: 11px; margin-left: 3px;
  }
  .empty-txt { color: var(--text-dim); font-style: italic; font-size: 12px; }

  .diff-del {
    background: rgba(248, 81, 73, 0.22); color: #ffa198;
    text-decoration: line-through; border-radius: 3px; padding: 0 2px;
  }
  .diff-ins {
    background: rgba(63, 185, 80, 0.24); color: #7ee787;
    border-radius: 3px; padding: 0 2px;
  }

  .tech-box {
    font-family: var(--font-mono); font-size: 12px; line-height: 1.6;
    white-space: pre-wrap; word-break: break-word;
    background: #0c1016; border: 1px solid #222b38; border-radius: 7px; padding: 8px 10px;
  }
  .tag-pill {
    display: inline-block; padding: 0 4px; margin: 0 1px; border-radius: 4px;
    font-size: 11px; background: #212936; color: #a5d6ff; border: 1px solid #303d52;
  }
  .tag-color { background: rgba(63, 185, 80, 0.16); color: #7ee787; border-color: rgba(63, 185, 80, 0.35); }
  .tag-page { background: rgba(210, 153, 34, 0.18); color: #e3b341; border-color: rgba(210, 153, 34, 0.4); }
  .tag-raw { background: rgba(248, 81, 73, 0.25); color: #ff7b72; border-color: var(--bad); }
  .ws-dot { color: #3d4859; }

  .note-row {
    padding: 8px 12px;
    background: #11161f;
    border-top: 1px solid var(--border);
    display: flex; gap: 8px; align-items: center;
  }
  .note-row input {
    flex: 1; background: var(--bg-input); border: 1px solid var(--border);
    color: var(--text); padding: 6px 10px; border-radius: 6px; font-size: 12.5px;
    outline: none;
  }
  .note-row input:focus { border-color: var(--border-focus); }

  .pager {
    display: flex; align-items: center; gap: 8px;
  }
  .pager button {
    background: #212936; border: 1px solid var(--border); color: var(--text);
    padding: 4px 10px; border-radius: 6px; font-size: 12px; cursor: pointer;
  }
  .pager button:disabled { opacity: 0.4; cursor: default; }

  .kbd-help {
    font-size: 11px; color: var(--text-dim);
  }
  kbd {
    background: #212936; border: 1px solid #334054; border-radius: 4px;
    padding: 1px 5px; font-family: var(--font-mono); font-size: 10.5px; color: var(--text-muted);
  }

  .empty-state {
    text-align: center; padding: 60px 20px; color: var(--text-muted);
  }

  @media (max-width: 1050px) {
    .app { grid-template-columns: 1fr; }
    .sidebar { display: none; }
    .col-headers, .card-grid { grid-template-columns: 1fr; }
  }
</style>
</head>
<body>
<div class="app">
  <aside class="sidebar">
    <div class="brand">
      <h1>🧟 RE1 Remake PT-BR</h1>
      <div class="sub">Revisão Manual: USA × Atual × Fã</div>
    </div>

    <div class="progress-box">
      <div class="progress-row">
        <span>Progresso da Revisão</span>
        <strong id="prog-text">0 / 0</strong>
      </div>
      <div class="progress-bar">
        <div class="pb-ok" id="pb-ok" style="width:0%"></div>
        <div class="pb-warn" id="pb-warn" style="width:0%"></div>
        <div class="pb-bad" id="pb-bad" style="width:0%"></div>
      </div>
      <div class="stats-mini">
        <span>✅ <b id="st-ok">0</b></span>
        <span>⚠️ <b id="st-warn">0</b></span>
        <span>❌ <b id="st-bad">0</b></span>
        <span>⏳ <b id="st-pend">0</b></span>
      </div>
      <div class="dedup-note" id="dedup-note"></div>
    </div>

    <div class="sec-list" id="sec-list"></div>

    <div class="sidebar-footer">
      <button class="btn btn-primary" id="btn-export-md">📥 Exportar Relatório (.md)</button>
      <div class="btn-row">
        <button class="btn" id="btn-backup">💾 Backup JSON</button>
        <button class="btn" id="btn-restore">📂 Restaurar</button>
        <input type="file" id="file-restore" accept=".json" style="display:none" />
      </div>
    </div>
  </aside>

  <main class="main">
    <div class="toolbar">
      <div class="search-wrap">
        <input type="text" id="q" placeholder="Buscar texto (USA, Fã, Atual), ID, sala ou anotação..." />
      </div>

      <select id="sel-room" style="display:none"></select>
      <select id="sel-slot" style="display:none">
        <option value="all">Todos os slots</option>
        <option value="11">Slot 11 (Exames/Puzzles)</option>
        <option value="12">Slot 12 (Legendas)</option>
      </select>

      <select id="sel-change">
        <option value="changed">Alteradas (Fã ≠ Atual)</option>
        <option value="all">Todas as entradas</option>
        <option value="same">Inalteradas (Fã = Atual)</option>
      </select>

      <select id="sel-status">
        <option value="all">Qualquer status</option>
        <option value="pending">⏳ Pendentes</option>
        <option value="ok">✅ Boas</option>
        <option value="warn">⚠️ Ajustar</option>
        <option value="bad">❌ Ruins</option>
        <option value="flagged">🚩 Sinalizadas (⚠️ + ❌)</option>
      </select>

      <label class="chk-label" title="Agrupa textos idênticos para você revisar cada frase apenas uma vez">
        <input type="checkbox" id="chk-dedup" checked />
        Agrupar duplicatas
      </label>

      <label class="chk-label">
        <input type="checkbox" id="chk-hide-empty" checked />
        Ocultar vazias
      </label>

      <div class="segmented" id="mode-switch">
        <button data-mode="game" class="active" title="Visualização limpa como no jogo">🎮 Jogo</button>
        <button data-mode="diff" title="Destaca diferenças entre Tradução Fã e Versão Atual">🔍 Diff</button>
        <button data-mode="tech" title="Exibe todas as tags/opcodes brutos">⚙️ Tags</button>
      </div>
    </div>

    <div class="subbar">
      <div id="result-info">Carregando...</div>
      <div class="kbd-help">
        Atalhos: <kbd>J</kbd>/<kbd>K</kbd> navegar · <kbd>1</kbd> Boa · <kbd>2</kbd> Ajustar · <kbd>3</kbd> Ruim · <kbd>N</kbd> nota · <kbd>T</kbd> modo
      </div>
      <div class="pager">
        <button id="btn-prev">◀ Anterior</button>
        <span id="page-info">1 / 1</span>
        <button id="btn-next">Próxima ▶</button>
      </div>
    </div>

    <div class="col-headers">
      <div class="col-h-usa">🇺🇸 Original (USA)</div>
      <div class="col-h-cur">✨ Versão Atual (PT-BR)</div>
      <div class="col-h-fan">🕰️ Tradução Fã (Antes)</div>
    </div>

    <div class="list-wrap" id="list-wrap"></div>
  </main>
</div>

<script id="re1-data" type="application/json">__EMBEDDED_JSON__</script>
<script>
(() => {
  const DATA = JSON.parse(document.getElementById("re1-data").textContent);
  const SECTIONS = DATA.sections;
  const ITEMS = DATA.items;
  const DEDUP_STATS = DATA.dedupStats;
  const ITEM_BY_UID = Object.fromEntries(ITEMS.map(it => [it.uid, it]));
  const STORAGE_KEY = "re1_ptbr_manual_review_v1";

  let reviews = {};
  try {
    reviews = JSON.parse(localStorage.getItem(STORAGE_KEY) || "{}");
  } catch { reviews = {}; }

  // Sync existing reviews across identical duplicate groups so already-reviewed texts aren't repeated
  function syncDuplicateReviews() {
    let changed = false;
    const seenKeys = new Set();
    for (const it of ITEMS) {
      if (!it.dupKey || seenKeys.has(it.dupKey) || it.dupUids.length <= 1) continue;
      seenKeys.add(it.dupKey);
      let source = null;
      for (const u of it.dupUids) {
        if (reviews[u] && (reviews[u].v || reviews[u].note)) {
          source = reviews[u];
          break;
        }
      }
      if (source) {
        for (const u of it.dupUids) {
          if (!reviews[u] || (!reviews[u].v && source.v)) {
            reviews[u] = { v: source.v || "", note: (reviews[u]?.note || source.note || "") };
            changed = true;
          }
        }
      }
    }
    if (changed) saveReviews();
  }

  const state = {
    sec: "core",
    room: "all",
    slot: "all",
    change: "changed",
    status: "all",
    hideEmpty: true,
    dedup: true,
    q: "",
    mode: "game",
    page: 1,
    perPage: 40,
    focusedIdx: 0,
    filtered: []
  };

  function saveReviews() {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(reviews));
  }

  function escHtml(s) {
    return (s || "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  function renderGameView(raw) {
    if (!raw || !raw.replace(/\{CM\}/g, "cm").replace(/\{[^}]+\}/g, "").trim()) {
      return '<span class="empty-txt">(vazio / apenas códigos de controle)</span>';
    }
    const pages = raw.split("{PAGE}");
    const hasMultiple = pages.length > 1;
    let html = '<div class="game-pages">';

    pages.forEach((p, idx) => {
      let hasYesNo = p.includes("{YESNO}");
      let hasBtn = p.includes("{BTN}");
      let cleaned = p
        .replace(/\{CM\}/g, "cm")
        .replace(/\{TRI_R\}/g, "▶")
        .replace(/\{TRI_D\}/g, "▼")
        .replace(/\{YESNO\}/g, "")
        .replace(/\{BTN\}/g, "")
        .replace(/\{(SE|W|X|IF|BR1|BR2|VAR|OP\w+|CHOICE|RAW):[^}]*\}/g, "")
        .replace(/\{(SE|W|X|IF|BR1|BR2|VAR|OP\w+|CHOICE|RAW)\}/g, "");

      if (!cleaned.replace(/\{[^}]+\}/g, "").trim() && !hasYesNo) return;

      let activeColor = null;
      const lines = cleaned.split("\n");
      const renderedLines = lines.map(line => {
        const isCenter = line.includes("{CENTER}");
        line = line.replace(/\{CENTER\}/g, "");
        const parts = line.split(/(\{(?:GRN|RED|BLU|\/C|C:[^}]+)\})/g);
        let out = activeColor ? `<span class="${activeColor}">` : "";
        for (const part of parts) {
          if (part === "{GRN}") {
            if (activeColor) out += "</span>";
            activeColor = "c-grn";
            out += '<span class="c-grn">';
          } else if (part === "{RED}") {
            if (activeColor) out += "</span>";
            activeColor = "c-red";
            out += '<span class="c-red">';
          } else if (part === "{BLU}") {
            if (activeColor) out += "</span>";
            activeColor = "c-blu";
            out += '<span class="c-blu">';
          } else if (part.startsWith("{C:")) {
            if (activeColor) out += "</span>";
            activeColor = "c-blu";
            out += '<span class="c-blu">';
          } else if (part === "{/C}") {
            if (activeColor) { out += "</span>"; activeColor = null; }
          } else {
            out += escHtml(part);
          }
        }
        if (activeColor) out += "</span>";
        return isCenter ? `<span class="centered-line">${out || "&nbsp;"}</span>` : out;
      });

      let body = renderedLines.join("\n").trimEnd();
      if (hasBtn) body += '<span class="chip-btn" title="Aguarda botão">▼</span>';
      if (hasYesNo) body += '\n<span class="chip-yesno">Sim / Não</span>';

      html += `<div class="game-page">${hasMultiple ? `<span class="page-tag">Pág. ${idx + 1}</span>` : ""}${body}</div>`;
    });

    html += "</div>";
    return html;
  }

  function cleanForDiff(raw) {
    return (raw || "")
      .replace(/\{CM\}/g, "cm")
      .replace(/\{PAGE\}/g, "\n── Pág ──\n")
      .replace(/\{YESNO\}/g, " [Sim/Não]")
      .replace(/\{[^}]+\}/g, "")
      .replace(/[ \t]+$/gm, "")
      .trim();
  }

  function diffWords(aStr, bStr) {
    const a = aStr.split(/(\s+)/);
    const b = bStr.split(/(\s+)/);
    if (a.length * b.length > 80000) {
      return {
        aHtml: `<div class="game-page">${escHtml(aStr)}</div>`,
        bHtml: `<div class="game-page">${escHtml(bStr)}</div>`
      };
    }
    const m = a.length, n = b.length;
    const dp = Array.from({ length: m + 1 }, () => new Uint16Array(n + 1));
    for (let i = m - 1; i >= 0; i--) {
      for (let j = n - 1; j >= 0; j--) {
        dp[i][j] = a[i] === b[j] ? dp[i + 1][j + 1] + 1 : Math.max(dp[i + 1][j], dp[i][j + 1]);
      }
    }
    let i = 0, j = 0, aOut = "", bOut = "";
    while (i < m && j < n) {
      if (a[i] === b[j]) {
        const t = escHtml(a[i]);
        aOut += t; bOut += t; i++; j++;
      } else if (dp[i + 1][j] >= dp[i][j + 1]) {
        aOut += a[i].trim() ? `<span class="diff-del">${escHtml(a[i])}</span>` : escHtml(a[i]);
        i++;
      } else {
        bOut += b[j].trim() ? `<span class="diff-ins">${escHtml(b[j])}</span>` : escHtml(b[j]);
        j++;
      }
    }
    while (i < m) {
      aOut += a[i].trim() ? `<span class="diff-del">${escHtml(a[i])}</span>` : escHtml(a[i]);
      i++;
    }
    while (j < n) {
      bOut += b[j].trim() ? `<span class="diff-ins">${escHtml(b[j])}</span>` : escHtml(b[j]);
      j++;
    }
    return {
      aHtml: `<div class="game-page">${aOut || '<span class="empty-txt">(vazio)</span>'}</div>`,
      bHtml: `<div class="game-page">${bOut || '<span class="empty-txt">(vazio)</span>'}</div>`
    };
  }

  function renderTechView(raw) {
    if (!raw) return '<span class="empty-txt">(vazio)</span>';
    const lines = raw.split("\n").map(line => {
      const m = line.match(/^(.*?)( +)$/);
      let main = m ? m[1] : line;
      let trail = m ? `<span class="ws-dot">${"·".repeat(m[2].length)}</span>` : "";
      const parts = main.split(/(\{[^}]+\})/g);
      const rendered = parts.map(p => {
        if (!p.startsWith("{")) return escHtml(p);
        let cls = "tag-pill";
        if (/^\{(GRN|RED|BLU|\/C|C:)/.test(p)) cls += " tag-color";
        else if (p === "{PAGE}" || p === "{BTN}" || p === "{YESNO}") cls += " tag-page";
        else if (p.startsWith("{RAW:")) cls += " tag-raw";
        return `<span class="${cls}">${escHtml(p)}</span>`;
      }).join("");
      return rendered + trail;
    });
    return `<div class="tech-box">${lines.join("\n")}</div>`;
  }

  function getRelevantItems() {
    return ITEMS.filter(it => !it.empty && (!state.dedup || it.isPrimary));
  }

  function updateProgress() {
    let ok = 0, warn = 0, bad = 0;
    const relevant = getRelevantItems();
    const total = relevant.length;
    for (const it of relevant) {
      const r = reviews[it.uid];
      if (!r || !r.v) continue;
      if (r.v === "ok") ok++;
      else if (r.v === "warn") warn++;
      else if (r.v === "bad") bad++;
    }
    const done = ok + warn + bad;
    document.getElementById("prog-text").textContent = `${done} / ${total}`;
    document.getElementById("pb-ok").style.width = `${(ok / total * 100).toFixed(2)}%`;
    document.getElementById("pb-warn").style.width = `${(warn / total * 100).toFixed(2)}%`;
    document.getElementById("pb-bad").style.width = `${(bad / total * 100).toFixed(2)}%`;
    document.getElementById("st-ok").textContent = ok;
    document.getElementById("st-warn").textContent = warn;
    document.getElementById("st-bad").textContent = bad;
    document.getElementById("st-pend").textContent = total - done;
    document.getElementById("dedup-note").textContent = state.dedup
      ? `✨ ${DEDUP_STATS.duplicatesRemoved} duplicatas agrupadas (${DEDUP_STATS.nonEmpty} → ${DEDUP_STATS.unique} únicas)`
      : `Exibindo todas as ${DEDUP_STATS.nonEmpty} entradas (sem agrupar)`;
  }

  function renderSidebar() {
    const el = document.getElementById("sec-list");
    let html = "";

    const allRelevant = getRelevantItems();
    const allReviewed = allRelevant.filter(it => reviews[it.uid]?.v).length;
    html += `
      <button class="sec-btn ${state.sec === "all" ? "active" : ""}" data-sec="all">
        <div class="top"><span>📚 Todas as Seções</span><span class="sec-pill">${allReviewed}/${allRelevant.length}</span></div>
        <div class="meta"><span>Todos os 8 arquivos JSON</span><span>${ITEMS.length} total</span></div>
      </button>
    `;

    for (const s of SECTIONS) {
      const secItems = allRelevant.filter(it => it.sec === s.key);
      const rev = secItems.filter(it => reviews[it.uid]?.v).length;
      const flagged = secItems.filter(it => ["warn", "bad"].includes(reviews[it.uid]?.v)).length;
      html += `
        <button class="sec-btn ${state.sec === s.key ? "active" : ""}" data-sec="${s.key}">
          <div class="top">
            <span>${escHtml(s.title)}</span>
            <span class="sec-pill">${rev}/${secItems.length}${flagged ? ` · 🚩${flagged}` : ""}</span>
          </div>
          <div class="meta">
            <span>${escHtml(s.subtitle)}</span>
            <span>${s.changed} alt.</span>
          </div>
        </button>
      `;
    }
    el.innerHTML = html;
    el.querySelectorAll(".sec-btn").forEach(btn => {
      btn.onclick = () => {
        state.sec = btn.dataset.sec;
        state.room = "all";
        state.slot = "all";
        state.page = 1;
        state.focusedIdx = 0;
        updateRoomSlotControls();
        applyFilters();
        renderSidebar();
      };
    });
  }

  function updateRoomSlotControls() {
    const selRoom = document.getElementById("sel-room");
    const selSlot = document.getElementById("sel-slot");
    const secObj = SECTIONS.find(s => s.key === state.sec);
    if (secObj && secObj.rooms.length > 0) {
      selRoom.style.display = "";
      selSlot.style.display = "";
      selRoom.innerHTML = `<option value="all">Todas as salas (${secObj.rooms.length})</option>` +
        secObj.rooms.map(r => `<option value="${r}">${r}</option>`).join("");
      selRoom.value = state.room;
      selSlot.value = state.slot;
    } else {
      selRoom.style.display = "none";
      selSlot.style.display = "none";
    }
  }

  function applyFilters() {
    const q = state.q.trim().toLowerCase();
    state.filtered = ITEMS.filter(it => {
      if (state.sec !== "all" && it.sec !== state.sec) return false;
      if (state.hideEmpty && it.empty) return false;
      if (state.dedup && !it.empty && !it.isPrimary) return false;
      if (state.room !== "all" && it.room !== state.room) return false;
      if (state.slot !== "all" && String(it.slot) !== state.slot) return false;
      if (state.change === "changed" && !it.changed) return false;
      if (state.change === "same" && it.changed) return false;

      const rv = reviews[it.uid]?.v || "";
      if (state.status === "pending" && rv) return false;
      if (state.status === "ok" && rv !== "ok") return false;
      if (state.status === "warn" && rv !== "warn") return false;
      if (state.status === "bad" && rv !== "bad") return false;
      if (state.status === "flagged" && rv !== "warn" && rv !== "bad") return false;

      if (q) {
        const note = (reviews[it.uid]?.note || "").toLowerCase();
        const locs = (it.dupLocs || []).join(" ").toLowerCase();
        const hay = `${it.uid} ${locs} ${it.orig} ${it.fan} ${it.cur} ${note}`.toLowerCase();
        if (!hay.includes(q)) return false;
      }
      return true;
    });

    const totalPages = Math.max(1, Math.ceil(state.filtered.length / state.perPage));
    if (state.page > totalPages) state.page = totalPages;
    renderList();
  }

  function renderList() {
    const wrap = document.getElementById("list-wrap");
    const total = state.filtered.length;
    const totalPages = Math.max(1, Math.ceil(total / state.perPage));
    const start = (state.page - 1) * state.perPage;
    const slice = state.filtered.slice(start, start + state.perPage);

    document.getElementById("result-info").textContent =
      `Exibindo ${total ? start + 1 : 0}–${Math.min(start + state.perPage, total)} de ${total} entradas`;
    document.getElementById("page-info").textContent = `Pág. ${state.page} / ${totalPages}`;
    document.getElementById("btn-prev").disabled = state.page <= 1;
    document.getElementById("btn-next").disabled = state.page >= totalPages;

    if (slice.length === 0) {
      wrap.innerHTML = '<div class="empty-state">Nenhuma entrada encontrada com os filtros atuais.</div>';
      return;
    }

    if (state.focusedIdx >= slice.length) state.focusedIdx = 0;

    let html = "";
    slice.forEach((it, idx) => {
      const r = reviews[it.uid] || {};
      const v = r.v || "";
      const note = r.note || "";
      const loc = it.room ? `${it.room} · #${it.id}` : `${it.file} · #${it.id}`;
      const slotBadge = it.room
        ? `<span class="badge ${it.slot === 12 ? "b-slot12" : "b-slot11"}">Slot ${it.slot}</span>`
        : "";
      const dupCount = it.dupUids ? it.dupUids.length : 1;
      const dupBadge = (state.dedup && dupCount > 1)
        ? `<span class="badge b-dup" title="Texto idêntico em ${dupCount} locais:\n${escHtml(it.dupLocs.join("\n"))}">×${dupCount} ocorrências</span>`
        : "";
      const widthOver = it.curW > it.maxW;

      let usaHtml, fanHtml, curHtml;
      if (state.mode === "game") {
        usaHtml = renderGameView(it.orig);
        fanHtml = renderGameView(it.fan);
        curHtml = renderGameView(it.cur);
      } else if (state.mode === "diff") {
        usaHtml = renderGameView(it.orig);
        const d = diffWords(cleanForDiff(it.fan), cleanForDiff(it.cur));
        fanHtml = d.aHtml;
        curHtml = d.bHtml;
      } else {
        usaHtml = renderTechView(it.orig);
        fanHtml = renderTechView(it.fan);
        curHtml = renderTechView(it.cur);
      }

      const showNote = note || v === "warn" || v === "bad";

      html += `
        <article class="card ${v ? "v-" + v : ""} ${idx === state.focusedIdx ? "focused" : ""}" data-idx="${idx}" data-uid="${escHtml(it.uid)}">
          <div class="card-head">
            <div class="card-id">
              <span>${escHtml(loc)}</span>
              ${slotBadge}
              ${dupBadge}
              <span class="badge ${it.changed ? "b-changed" : "b-same"}">${it.changed ? "Alterada" : "Igual à fã"}</span>
              <span class="badge b-width ${widthOver ? "over" : ""}" title="Maior linha na versão atual / limite visual">${it.curW}/${it.maxW} cols</span>
            </div>
            <div class="verdict-group">
              <button class="v-btn ${v === "ok" ? "active-ok" : ""}" data-v="ok">✅ Boa</button>
              <button class="v-btn ${v === "warn" ? "active-warn" : ""}" data-v="warn">⚠️ Ajustar</button>
              <button class="v-btn ${v === "bad" ? "active-bad" : ""}" data-v="bad">❌ Ruim</button>
              <button class="v-btn" data-toggle-note="1" title="Adicionar anotação">💬</button>
            </div>
          </div>
          <div class="card-grid">
            <div class="cell cell-usa">${usaHtml}</div>
            <div class="cell cell-cur">${curHtml}</div>
            <div class="cell cell-fan">${fanHtml}</div>
          </div>
          <div class="note-row" style="${showNote ? "" : "display:none"}">
            <span>📝</span>
            <input type="text" class="note-input" placeholder="Anotação ou sugestão de melhoria para esta entrada..." value="${escHtml(note)}" />
          </div>
        </article>
      `;
    });

    wrap.innerHTML = html;

    wrap.querySelectorAll(".card").forEach(card => {
      const uid = card.dataset.uid;
      const idx = Number(card.dataset.idx);
      const it = ITEM_BY_UID[uid];

      card.addEventListener("click", () => {
        if (state.focusedIdx !== idx) {
          state.focusedIdx = idx;
          wrap.querySelectorAll(".card.focused").forEach(c => c.classList.remove("focused"));
          card.classList.add("focused");
        }
      });

      card.querySelectorAll(".v-btn[data-v]").forEach(btn => {
        btn.addEventListener("click", (e) => {
          e.stopPropagation();
          setVerdict(uid, btn.dataset.v, card);
        });
      });

      const toggleBtn = card.querySelector("[data-toggle-note]");
      const noteRow = card.querySelector(".note-row");
      const noteInput = card.querySelector(".note-input");

      toggleBtn.addEventListener("click", (e) => {
        e.stopPropagation();
        noteRow.style.display = noteRow.style.display === "none" ? "" : "none";
        if (noteRow.style.display !== "none") noteInput.focus();
      });

      noteInput.addEventListener("input", () => {
        const targets = (state.dedup && it?.dupUids) ? it.dupUids : [uid];
        for (const u of targets) {
          if (!reviews[u]) reviews[u] = {};
          reviews[u].note = noteInput.value;
        }
        saveReviews();
      });
    });
  }

  function setVerdict(uid, v, cardEl) {
    const it = ITEM_BY_UID[uid];
    const current = reviews[uid]?.v || "";
    const nv = current === v ? "" : v;
    const targets = (state.dedup && it?.dupUids) ? it.dupUids : [uid];
    for (const u of targets) {
      if (!reviews[u]) reviews[u] = {};
      reviews[u].v = nv;
    }
    saveReviews();
    updateProgress();
    renderSidebar();

    if (cardEl) {
      cardEl.classList.remove("v-ok", "v-warn", "v-bad");
      if (nv) cardEl.classList.add("v-" + nv);
      cardEl.querySelectorAll(".v-btn[data-v]").forEach(b => {
        b.classList.remove("active-ok", "active-warn", "active-bad");
        if (b.dataset.v === nv) b.classList.add("active-" + nv);
      });
      if (nv === "warn" || nv === "bad") {
        const nr = cardEl.querySelector(".note-row");
        nr.style.display = "";
      }
    }
  }

  document.getElementById("q").addEventListener("input", e => {
    state.q = e.target.value; state.page = 1; applyFilters();
  });
  document.getElementById("sel-room").addEventListener("change", e => {
    state.room = e.target.value; state.page = 1; applyFilters();
  });
  document.getElementById("sel-slot").addEventListener("change", e => {
    state.slot = e.target.value; state.page = 1; applyFilters();
  });
  document.getElementById("sel-change").addEventListener("change", e => {
    state.change = e.target.value; state.page = 1; applyFilters();
  });
  document.getElementById("sel-status").addEventListener("change", e => {
    state.status = e.target.value; state.page = 1; applyFilters();
  });
  document.getElementById("chk-dedup").addEventListener("change", e => {
    state.dedup = e.target.checked; state.page = 1;
    updateProgress(); renderSidebar(); applyFilters();
  });
  document.getElementById("chk-hide-empty").addEventListener("change", e => {
    state.hideEmpty = e.target.checked; state.page = 1; applyFilters();
  });

  document.querySelectorAll("#mode-switch button").forEach(btn => {
    btn.addEventListener("click", () => {
      state.mode = btn.dataset.mode;
      document.querySelectorAll("#mode-switch button").forEach(b => b.classList.remove("active"));
      btn.classList.add("active");
      renderList();
    });
  });

  document.getElementById("btn-prev").addEventListener("click", () => {
    if (state.page > 1) { state.page--; state.focusedIdx = 0; renderList(); document.getElementById("list-wrap").scrollTop = 0; }
  });
  document.getElementById("btn-next").addEventListener("click", () => {
    const totalPages = Math.max(1, Math.ceil(state.filtered.length / state.perPage));
    if (state.page < totalPages) { state.page++; state.focusedIdx = 0; renderList(); document.getElementById("list-wrap").scrollTop = 0; }
  });

  document.addEventListener("keydown", e => {
    if (["INPUT", "TEXTAREA", "SELECT"].includes(document.activeElement.tagName)) {
      if (e.key === "Escape") document.activeElement.blur();
      return;
    }
    const cards = document.querySelectorAll("#list-wrap .card");
    if (!cards.length) return;

    if (e.key === "j" || e.key === "ArrowDown") {
      e.preventDefault();
      state.focusedIdx = Math.min(cards.length - 1, state.focusedIdx + 1);
      cards.forEach((c, i) => c.classList.toggle("focused", i === state.focusedIdx));
      cards[state.focusedIdx].scrollIntoView({ behavior: "smooth", block: "center" });
    } else if (e.key === "k" || e.key === "ArrowUp") {
      e.preventDefault();
      state.focusedIdx = Math.max(0, state.focusedIdx - 1);
      cards.forEach((c, i) => c.classList.toggle("focused", i === state.focusedIdx));
      cards[state.focusedIdx].scrollIntoView({ behavior: "smooth", block: "center" });
    } else if (["1", "2", "3"].includes(e.key)) {
      const map = { "1": "ok", "2": "warn", "3": "bad" };
      const card = cards[state.focusedIdx];
      if (card) setVerdict(card.dataset.uid, map[e.key], card);
    } else if (e.key === "n" || e.key === "N") {
      e.preventDefault();
      const card = cards[state.focusedIdx];
      if (card) {
        const nr = card.querySelector(".note-row");
        nr.style.display = "";
        nr.querySelector(".note-input").focus();
      }
    } else if (e.key === "t" || e.key === "T") {
      const order = ["game", "diff", "tech"];
      state.mode = order[(order.indexOf(state.mode) + 1) % order.length];
      document.querySelectorAll("#mode-switch button").forEach(b =>
        b.classList.toggle("active", b.dataset.mode === state.mode)
      );
      renderList();
    }
  });

  document.getElementById("btn-export-md").addEventListener("click", () => {
    const relevant = getRelevantItems();
    let ok = 0, warn = 0, bad = 0;
    const flagged = [];
    for (const it of relevant) {
      const r = reviews[it.uid];
      if (!r || !r.v) continue;
      if (r.v === "ok") ok++;
      if (r.v === "warn") { warn++; flagged.push({ it, r }); }
      if (r.v === "bad") { bad++; flagged.push({ it, r }); }
    }
    const lines = [
      "# Relatório de Revisão Manual — RE1 Remake PT-BR",
      "",
      `- **Total revisado:** ${ok + warn + bad} / ${relevant.length}${state.dedup ? " (textos únicos)" : ""}`,
      `- **✅ Boas:** ${ok}`,
      `- **⚠️ Ajustar:** ${warn}`,
      `- **❌ Ruins:** ${bad}`,
      "",
      "## Entradas Sinalizadas para Correção",
      ""
    ];
    if (!flagged.length) {
      lines.push("_Nenhuma entrada marcada como ⚠️ Ajustar ou ❌ Ruim até o momento._");
    } else {
      for (const { it, r } of flagged) {
        const icon = r.v === "bad" ? "❌ RUIM" : "⚠️ AJUSTAR";
        const loc = it.room ? `${it.file} -> ${it.room} (slot ${it.slot}) [${it.id}]` : `${it.file} [${it.id}]`;
        lines.push(`### ${icon} — \`${loc}\``);
        if (it.dupLocs && it.dupLocs.length > 1) {
          lines.push(`- **Ocorrências idênticas (${it.dupLocs.length}):** ${it.dupLocs.map(x => `\`${x}\``).join(", ")}`);
        }
        if (r.note) lines.push(`- **Comentário:** ${r.note}`);
        lines.push(`- **Original (USA):** \`${it.orig.replace(/\n/g, "\\n")}\``);
        lines.push(`- **Tradução Fã:** \`${it.fan.replace(/\n/g, "\\n")}\``);
        lines.push(`- **Versão Atual:** \`${it.cur.replace(/\n/g, "\\n")}\``);
        lines.push("");
      }
    }
    const blob = new Blob([lines.join("\n")], { type: "text/markdown;charset=utf-8" });
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = "relatorio_revisao_re1ptbr.md";
    a.click();
  });

  document.getElementById("btn-backup").addEventListener("click", () => {
    const blob = new Blob([JSON.stringify(reviews, null, 2)], { type: "application/json" });
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = "backup_revisao_re1ptbr.json";
    a.click();
  });
  document.getElementById("btn-restore").addEventListener("click", () => {
    document.getElementById("file-restore").click();
  });
  document.getElementById("file-restore").addEventListener("change", async (e) => {
    const file = e.target.files[0];
    if (!file) return;
    try {
      const parsed = JSON.parse(await file.text());
      reviews = { ...reviews, ...parsed };
      syncDuplicateReviews();
      saveReviews();
      updateProgress();
      renderSidebar();
      applyFilters();
      alert("Backup restaurado com sucesso!");
    } catch {
      alert("Arquivo JSON inválido.");
    }
  });

  syncDuplicateReviews();
  updateProgress();
  renderSidebar();
  updateRoomSlotControls();
  applyFilters();
})();
</script>
</body>
</html>
"""


def main() -> None:
    sections_meta, items, dedup_stats = load_all_entries()
    payload = json.dumps(
        {"sections": sections_meta, "items": items, "dedupStats": dedup_stats},
        ensure_ascii=False,
    )
    payload = payload.replace("</", "<\\/")
    html = HTML_TEMPLATE.replace("__EMBEDDED_JSON__", payload)
    OUT_HTML.parent.mkdir(parents=True, exist_ok=True)
    OUT_HTML.write_text(html, encoding="utf-8")
    print(
        f"Wrote {OUT_HTML} ({dedup_stats['total']} total, "
        f"{dedup_stats['nonEmpty']} non-empty -> {dedup_stats['unique']} unique, "
        f"-{dedup_stats['duplicatesRemoved']} duplicates, {OUT_HTML.stat().st_size:,} bytes)"
    )


if __name__ == "__main__":
    main()
