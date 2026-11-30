"""
Deep Linguistic, Orthography, Punctuation & Glossary Consistency Audit across all 8 revised JSON files.

Usage:
    python scripts/deep_linguistic_audit.py
    python scripts/deep_linguistic_audit.py --all
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Dict, List, Optional, Tuple

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_TEXTS_DIR = REPO_ROOT / "texts"
TOK_RE = re.compile(r"\{[^{}]+\}")

SUSPICIOUS_CHECKS: List[Tuple[re.Pattern[str], str]] = [
    (re.compile(r"\bEsta\s+(trancad|abert|fechad|quebrad|vazi|mort|escur|bloquead|carregad|danificad|tudo|bem)", re.I), "Possible 'Esta' missing accent ('Está')"),
    (re.compile(r"(?:^|[\n.!?”]\s*)E\s+(um|uma|o|a|melhor|hora|fácil|difícil|perigoso|verdade|possível|impossível|preciso|necessário|muito|tarde|isso|isto|ele|ela|você|só|apenas|mesmo)\b"), "Possible 'E ' missing accent ('É ')"),
    (re.compile(r"\b(nao|voce|tambem|ninguem|alguem| atras| entao| sera| estao| sao)\b", re.I), "Unaccented PT word"),
    (re.compile(r"\S\s+[?!]"), "French space before ? or !"),
    (re.compile(r"\b(Grimório|reservatório|Doze|dossiê|jardim interno|maman|morceau|Dernier|toupeira)\b", re.I), "Deprecated fan/French glossary term"),
    (re.compile(r"\b(the|with|from|your|this|that|there's|it's|can't|don't|vous|les|dans|avec|pour|mais oui|ça)\b", re.I), "Untranslated EN/FR word"),
    (re.compile(r"(?<!\.)\.\.(?!\.)"), "Double period '..' instead of '.' or '...'"),
]

# Falsos positivos verificados manualmente (conjunção "E", uso literal de "reservatório" e ? após {VAR})
KNOWN_FALSE_POSITIVES: Dict[Tuple[str, str], str] = {
    ("st1/r106.dat:s12[70]", "Possible 'E ' missing accent ('É '): 'E você'"): "Conjunção 'E' ('E você?')",
    ("st4/r405.dat:s12[17]", "Possible 'E ' missing accent ('É '): 'E a'"): "Conjunção 'E' ('E a minha família?!')",
    ("st4/r407.dat:s11[0]", "Deprecated fan/French glossary term: 'reservatório'"): "Uso literal (reservatório de água)",
    ("st5/r500.dat:s11[0]", "Deprecated fan/French glossary term: 'reservatório'"): "Uso literal (reservatório de água)",
    ("subscr_items[23]", "French space before ? or !: ':\\n?'"): "Ponto de interrogação após {VAR:ffff}",
    ("subscr_items[26]", "French space before ? or !: ':\\n?'"): "Ponto de interrogação após {VAR:ffff}",
}


def iter_all_entries(texts_dir: Path):
    for fn in sorted(texts_dir.glob("*.json")):
        d = json.loads(fn.read_text(encoding="utf-8"))
        if "entries" in d:
            for e in d["entries"]:
                yield f"{fn.stem}[{e['id']}]", e.get("orig"), e["text_pt"]
        else:
            for rpath, robj in sorted(d.items()):
                for sid, sobj in sorted(robj["slots"].items()):
                    for e in sobj["entries"]:
                        yield f"{rpath}:s{sid}[{e['id']}]", e.get("orig"), e["text_pt"]


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="Auditoria ortográfica, de pontuação e de glossário nos 8 JSONs de texts/."
    )
    parser.add_argument("--texts-dir", type=Path, default=DEFAULT_TEXTS_DIR, help="Pasta com os arquivos JSON")
    parser.add_argument(
        "--all",
        action="store_true",
        help="Exibe também os falsos positivos conhecidos",
    )
    args = parser.parse_args(argv)

    findings = []
    ignored = []
    total = 0

    for loc, _orig, txt in iter_all_entries(args.texts_dir):
        total += 1
        if not txt or txt == "dummy":
            continue
        clean = TOK_RE.sub("", txt)

        if clean.count("“") != clean.count("”"):
            reason = f"Unbalanced curly quotes (“={clean.count('“')}, ”={clean.count('”')})"
            findings.append((loc, reason, txt))

        for pat, desc in SUSPICIOUS_CHECKS:
            m = pat.search(clean)
            if m:
                reason = f"{desc}: {m.group(0)!r}"
                if (loc, reason) in KNOWN_FALSE_POSITIVES:
                    ignored.append((loc, reason, KNOWN_FALSE_POSITIVES[(loc, reason)], txt))
                else:
                    findings.append((loc, reason, txt))

    print(f"Audited {total} total entries across all 8 JSON files.")
    print(f"Suspicious findings: {len(findings)} (known false positives ignored: {len(ignored)})")

    for loc, reason, txt in findings:
        print(f"  - {loc} | {reason}\n      {txt!r}")

    if args.all and ignored:
        print("\nKnown false positives:")
        for loc, reason, note, txt in ignored:
            print(f"  - [IGNORED] {loc} | {note}\n      {txt!r}")

    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
