# Ferramentas de Tradução e Reempacotamento — Resident Evil Remake (GameCube PT-BR)

Este diretório contém a suíte Python de aplicação de patch, reempacotamento `.dat` / `FST`, auditoria linguística e validação utilizada na tradução PT-BR de *Resident Evil Remake* (`GBIE08` — Nintendo GameCube, Discos 1 e 2).

## Arquivos

- **`re1_codec.py`**: Biblioteca central com o codificador/decodificador 16-bit Big-Endian (incluindo todos os acentos nativos da fonte `TPL` da Capcom e todos os *opcodes* de controle), reconstrutor de tabelas de ponteiros (`0x7052973C`, `0x70F5993C`, `0xF018AB3C`), empacotador `.dat` alinhado a 32 bytes e reconstrutor de ISOs de GameCube.
- **`apply_patch.py`**: Patcher universal (aplica `patch/re1_ptbr_assets.patch` — baixável automaticamente via `--download-patch` a partir de `patch/assets_meta.json` — e `texts/` sobre dumps USA `.iso`/`.gcm`/`.ciso`, gerando as ISOs PT-BR prontas para jogar ou testar).
- **`create_patch.py`**: Regenera `patch/re1_ptbr_assets.patch` (deltas `XOR + LZMA` dos assets não textuais) quando há alterações gráficas (depois o arquivo é anexado na Release de assets e o SHA-256 é atualizado em `patch/assets_meta.json`).
- **`validate_texts.py`**: Validador **offline** (não precisa de ISOs) que verifica *round-trip* do codec 16-bit, limites dos buffers fixos de `subscr.dat`, encadeamentos 60Hz/documentos, preservação de *opcodes*, sincronia `{W:...}` e limites visuais de linha/página em todos os 8 JSONs de `../texts/`.
- **`validate_isos.py`**: Validador independente *end-to-end* das ISOs geradas pelo `apply_patch.py` — verifica integridade do `FST`, alinhamento de 32 bytes, SHA-256 dos 9 assets gráficos contra `re1_ptbr_assets.patch`, MD5 dos arquivos intocados contra as ISOs USA, sincronia Disco 1/2 e todos os textos decodificados.
- **`deep_linguistic_audit.py`**: Auditoria ortográfica, de pontuação e consistência de glossário em `../texts/` (com *whitelist* dos falsos positivos conhecidos; passe `--all` para listá-los).
- **`generate_review_viewer.py`**: Gera `docs/revisao_visual.html` (ferramenta visual interativa para revisar os textos lado a lado no navegador).
- **`generate_changelog_diff.py`**: Regenera `docs/DIFF_COMPLETO.md` a partir de `../texts/`.

## Variável de Ambiente Opcional

Scripts que localizam pastas de trabalho locais (`original/`, `corrigido/`) procuram na raiz do repositório por padrão (ignoradas pelo `.gitignore`), ou na pasta definida pela variável de ambiente `RE1_WORK_DIR`.

## Como Editar e Validar os Textos

1. Edite o campo `"text_pt"` no arquivo desejado em `texts/` (mantendo as tags de controle entre chaves: `{BTN}`, `{PAGE}`, `{W:...}`, `{YESNO}`, `{GRN}`, `{/C}`, etc.).
2. Rode as validações offline (não exigem nenhuma ISO):
   ```bash
   python scripts/validate_texts.py
   python scripts/deep_linguistic_audit.py
   ```
3. *(Opcional — requer suas ISOs originais USA `GBIE08`)* Gere as ISOs de teste e rode a validação ponta a ponta:
   ```bash
   python scripts/apply_patch.py --download-patch --disc1 "caminho/Disc 1.iso" --disc2 "caminho/Disc 2.iso" --out-dir ./patched
   python scripts/validate_isos.py --orig-disc1 "caminho/Disc 1.iso" --orig-disc2 "caminho/Disc 2.iso"
   ```
4. Opcionalmente, atualize o visualizador e o diff de documentação:
   ```bash
   python scripts/generate_review_viewer.py
   python scripts/generate_changelog_diff.py
   ```
