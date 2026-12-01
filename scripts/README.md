# Ferramentas de Desenvolvimento, Validação e Build — Resident Evil Remake (GameCube PT-BR)

Este diretório contém a suíte Python usada para validar textos, reempacotar `.dat` / `FST`, compilar as ISOs PT-BR e gerar os patches **`.xdelta`** oficiais (Redump USA `GBIE08`, Discos 1 e 2).

> **Para jogadores:** você não precisa rodar nenhum script daqui — baixe o `.zip` pronto com os arquivos `.xdelta` na aba **Releases** e aplique com Delta Patcher (PC) ou UniPatcher (Android).

## Arquivos

- **`re1_codec.py`**: Biblioteca central com o codificador/decodificador 16-bit Big-Endian (todos os acentos nativos da fonte `TPL` da Capcom e *opcodes* de controle), reconstrutor de tabelas de ponteiros (`0x7052973C`, `0x70F5993C`, `0xF018AB3C`), empacotador `.dat` alinhado a 32 bytes e reconstrutor de ISOs de GameCube.
- **`apply_patch.py`**: Motor de build das ISOs PT-BR sobre as ISOs originais USA (`GBIE08`) combinando `patch/re1_ptbr_assets.patch` (baixável via `--download-patch`) e `texts/*.json`.
- **`create_xdelta.py`**: Pipeline completo de release — verifica o SHA-1 Redump oficial das ISOs USA, valida `texts/`, gera e valida as ISOs PT-BR (`validate_isos.py`), cria os dois `.xdelta` via `xdelta3` com teste *round-trip* (`xdelta3 -d`) e monta o `.zip` + `SHA256SUMS.txt`.
- **`create_patch.py`**: Regenera `patch/re1_ptbr_assets.patch` (deltas `XOR + LZMA` dos assets não textuais) quando há alterações gráficas.
- **`validate_texts.py`**: Validador **offline** (não precisa de ISOs) que verifica *round-trip* do codec 16-bit, limites dos buffers fixos de `subscr.dat`, encadeamentos 60Hz/documentos, preservação de *opcodes*, sincronia `{W:...}` e limites visuais de linha/página em todos os 8 JSONs de `../texts/`.
- **`validate_isos.py`**: Validador independente *end-to-end* das ISOs PT-BR geradas — verifica integridade do `FST`, alinhamento de 32 bytes, SHA-256 dos 9 assets gráficos contra `re1_ptbr_assets.patch`, MD5 dos arquivos intocados contra as ISOs USA, sincronia Disco 1/2 e todos os textos decodificados.
- **`deep_linguistic_audit.py`**: Auditoria ortográfica, de pontuação e consistência de glossário em `../texts/` (com *whitelist* dos falsos positivos conhecidos; passe `--all` para listá-los).
- **`generate_review_viewer.py`**: Gera `docs/revisao_visual.html` (ferramenta visual interativa para revisar os textos lado a lado no navegador).
- **`generate_changelog_diff.py`**: Regenera `docs/DIFF_COMPLETO.md` a partir de `../texts/`.

## Variável de Ambiente Opcional

Scripts que localizam pastas de trabalho locais (`original/`, `corrigido/`) procuram na raiz do repositório por padrão (ignoradas pelo `.gitignore`), ou na pasta definida pela variável de ambiente `RE1_WORK_DIR`.

## Fluxo de Desenvolvimento e Release

1. Edite `"text_pt"` no arquivo desejado em `texts/` e rode as validações offline (não exigem ISOs):
   ```bash
   python scripts/validate_texts.py
   python scripts/deep_linguistic_audit.py
   ```
2. *(Opcional — requer suas ISOs Redump USA `GBIE08`)* Teste as ISOs PT-BR ou gere o `.zip` de `.xdelta` para uma release:
   ```bash
   python scripts/apply_patch.py --download-patch --disc1 "original/Resident Evil (USA) (Disc 1).iso" --disc2 "original/Resident Evil (USA) (Disc 2).iso" --out-dir ./patched
   python scripts/validate_isos.py --orig-disc1 "original/Resident Evil (USA) (Disc 1).iso" --orig-disc2 "original/Resident Evil (USA) (Disc 2).iso"
   ```
   Ou gere e valide os `.xdelta` + `.zip` em um único comando (requer `xdelta3` no PATH ou em `tools/`):
   ```bash
   python scripts/create_xdelta.py --version v1.1.0
   ```
3. Atualize o visualizador e o diff de documentação quando necessário:
   ```bash
   python scripts/generate_review_viewer.py
   python scripts/generate_changelog_diff.py
   ```
