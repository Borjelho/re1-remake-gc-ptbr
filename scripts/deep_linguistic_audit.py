"""
Deep Linguistic, Orthography, Punctuation & Glossary Consistency Audit across all 8 revised JSON files.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
REVISED_DIR = REPO_ROOT / "texts"
TOK_RE = re.compile(r"\{[^{}]+\}")

SUSPICIOUS_CHECKS = [
    (re.compile(r"\bEsta\s+(trancad|abert|fechad|quebrad|vazi|mort|escur|bloquead|carregad|danificad|tudo|bem)", re.I), "Possible 'Esta' missing accent ('Está')"),
    (re.compile(r"(?:^|[\n.!?”]\s*)E\s+(um|uma|o|a|melhor|hora|fácil|difícil|perigoso|verdade|possível|impossível|preciso|necessário|muito|tarde|isso|isto|ele|ela|você|só|apenas|mesmo)\b"), "Possible 'E ' missing accent ('É ')"),
    (re.compile(r"\b(nao|voce|tambem|ninguem|alguem| atras| entao| sera| estao| sao)\b", re.I), "Unaccented PT word"),
    (re.compile(r"\S\s+[?!]"), "French space before ? or !"),
    (re.compile(r"\b(Grimório|Chave Velha|reservatório|Doze|dossiê|jardim interno|maman|morceau|Dernier|toupeira)\b", re.I), "Deprecated fan/French glossary term"),
    (re.compile(r"\b(the|with|from|your|this|that|there's|it's|can't|don't|vous|les|dans|avec|pour|mais oui|ça)\b", re.I), "Untranslated EN/FR word"),
    (re.compile(r"(?<!\.)\.\.(?!\.)"), "Double period '..' instead of '.' or '...'"),
]


def iter_all_entries():
    for fn in sorted(REVISED_DIR.glob("*.json")):
        d = json.loads(fn.read_text(encoding="utf-8"))
        if "entries" in d:
            for e in d["entries"]:
                yield f"{fn.stem}[{e['id']}]", e.get("orig"), e["text_pt"]
        else:
            for rpath, robj in sorted(d.items()):
                for sid, sobj in sorted(robj["slots"].items()):
                    for e in sobj["entries"]:
                        yield f"{rpath}:s{sid}[{e['id']}]", e.get("orig"), e["text_pt"]


def main() -> None:
    findings = []
    total = 0
    for loc, orig, txt in iter_all_entries():
        total += 1
        if not txt or txt == "dummy":
            continue
        clean = TOK_RE.sub("", txt)

        # Quote balance check
        if clean.count("“") != clean.count("”"):
            findings.append((loc, f"Unbalanced curly quotes (“={clean.count('“')}, ”={clean.count('”')})", txt))

        for pat, desc in SUSPICIOUS_CHECKS:
            m = pat.search(clean)
            if m:
                findings.append((loc, f"{desc}: {m.group(0)!r}", txt))

    print(f"Audited {total} total entries across all 8 revised JSON files.")
    print(f"Suspicious linguistic/orthography findings: {len(findings)}")
    for loc, reason, txt in findings:
        print(f"  - {loc} | {reason}\n      {txt!r}")


if __name__ == "__main__":
    main()
