"""
Gera `docs/DIFF_COMPLETO.md` automaticamente a partir dos 8 arquivos JSON em `texts/`,
listando todas as entradas em que `text_pt` difere de `trad_fan`.
"""
from __future__ import annotations

import json
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
TEXTS_DIR = REPO_ROOT / "texts"
OUT_MD = REPO_ROOT / "docs" / "DIFF_COMPLETO.md"

SECTIONS = [
    ("core.json", "Mensagens Globais e Sistema (`etc/core.dat` — Slot 11)"),
    ("subscr_items.json", "Itens, Armas, Mapas e Menus (`subscr/subscr.dat` — Tabela 1)"),
    ("subscr_docs.json", "Documentos, Diários e Manuais (`subscr/subscr.dat` — Tabela 2)"),
    ("rooms_st1.json", "Estágio 1 — Mansão 1º Andar (`st1/*.dat`)"),
    ("rooms_st2.json", "Estágio 2 — Mansão 2º Andar e Cripta (`st2/*.dat`)"),
    ("rooms_st3.json", "Estágio 3 — Pátio e Residência (`st3/*.dat`)"),
    ("rooms_st4.json", "Estágio 4 — Cavernas, Aqua Ring e Altar (`st4/*.dat`)"),
    ("rooms_st5.json", "Estágio 5 — Laboratório Subterrâneo (`st5/*.dat`)"),
]


def fmt_cell(s: str) -> str:
    if not s:
        return "`(vazio)`"
    s = s.replace("\\", "\\\\").replace("|", "\\|").replace("\r\n", "\n").replace("\n", "<br>")
    return s


def main() -> None:
    lines = [
        "# Diff Completo — Todas as Entradas Alteradas (Antes vs. Depois)",
        "",
        "Este documento foi gerado automaticamente por [`scripts/generate_changelog_diff.py`](../scripts/generate_changelog_diff.py) a partir dos 8 bancos JSON em [`texts/`](../texts/).",
        "",
        "Ele lista **todas as entradas modificadas** em relação à tradução fã base (`trad_fan` → `text_pt`), preservando a referência original em inglês da ISO USA (`orig`).",
        "",
    ]

    grand_total = 0
    grand_changed = 0

    for fname, title in SECTIONS:
        data = json.loads((TEXTS_DIR / fname).read_text(encoding="utf-8"))
        rows = []
        tot = 0
        if "entries" in data:
            for e in data["entries"]:
                tot += 1
                old = e.get("trad_fan", "")
                new = e.get("text_pt", "")
                if old != new:
                    rows.append((f"`[{e['id']}]`", e.get("orig", ""), old, new))
        else:
            for rpath, robj in sorted(data.items()):
                for sid, sobj in sorted(robj["slots"].items(), key=lambda kv: int(kv[0])):
                    for e in sobj["entries"]:
                        tot += 1
                        old = e.get("trad_fan", "")
                        new = e.get("text_pt", "")
                        if old != new:
                            rows.append((f"`{rpath}:s{sid}[{e['id']}]`", e.get("orig", ""), old, new))

        grand_total += tot
        grand_changed += len(rows)

        lines.append(f"## {title}")
        lines.append("")
        lines.append(f"- **Entradas alteradas:** `{len(rows)}` de `{tot}` (`{len(rows) / tot * 100:.1f}%`)")
        lines.append("")
        lines.append("<details>")
        lines.append(f"<summary>Expandir todas as {len(rows)} alterações desta seção</summary>")
        lines.append("")
        lines.append("| ID | Original (USA) | Antes (Tradução Fã) | Depois (Revisada) |")
        lines.append("| :--- | :--- | :--- | :--- |")
        for loc, orig, old, new in rows:
            lines.append(f"| {loc} | {fmt_cell(orig)} | {fmt_cell(old)} | {fmt_cell(new)} |")
        lines.append("")
        lines.append("</details>")
        lines.append("")

    summary_block = [
        f"> **Resumo Geral:** `{grand_changed}` entradas alteradas de `{grand_total}` totais (`{grand_changed / grand_total * 100:.1f}%`).",
        "",
    ]
    lines[4:4] = summary_block

    OUT_MD.parent.mkdir(parents=True, exist_ok=True)
    OUT_MD.write_text("\n".join(lines), encoding="utf-8")
    print(f"Wrote {OUT_MD} ({grand_changed}/{grand_total} entries, {OUT_MD.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
