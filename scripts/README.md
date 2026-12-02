# Ferramentas de Desenvolvimento, Validação e Build — Resident Evil Remake (GameCube PT-BR)

Este diretório contém a suíte Python minimalista (apenas 3 scripts, Python 3.8+ puro) usada para validar textos, reempacotar `.dat` / `FST`, compilar ISOs PT-BR para teste e gerar os patches **`.xdelta`** oficiais (Redump USA `GBIE08`, Discos 1 e 2).

> **Para jogadores:** você não precisa rodar nenhum script daqui — baixe o `.zip` pronto com os arquivos `.xdelta` na aba **Releases** e aplique com Delta Patcher (PC) ou UniPatcher (Android).

## Arquivos

- **`re1_codec.py`**: Biblioteca central com o codificador/decodificador 16-bit Big-Endian (todos os acentos nativos da fonte `TPL` da Capcom e *opcodes* de controle), reconstrutor de tabelas de ponteiros (`0x7052973C`, `0x70F5993C`, `0xF018AB3C`), empacotador `.dat` alinhado a 32 bytes e reconstrutor de ISOs de GameCube.
- **`build_release.py`**: Ferramenta unificada de build e release — compila ISOs PT-BR para teste local sobre ISOs USA (`GBIE08`) combinando `patch/re1_ptbr_assets.patch` (baixável via `--download-patch`) e `texts/*.json`, e no modo `--xdelta --version <tag>` valida o SHA-1 Redump oficial, valida `texts/` e as ISOs, gera os dois `.xdelta` via `xdelta3` com teste *round-trip* (`xdelta3 -d`) e monta o `.zip` + `SHA256SUMS.txt`.
- **`validate.py`**: Validador técnico unificado com dois modos:
  - **Offline (padrão, sem ISOs):** verifica *round-trip* do codec 16-bit, limites dos buffers fixos de `subscr.dat`, encadeamentos 60Hz/documentos, preservação de *opcodes*, sincronia `{W:...}` e limites visuais de linha/página em todos os 8 JSONs de `../texts/`.
  - **Ponta a ponta (`--isos`):** valida FST, alinhamento de 32 bytes, SHA-256 dos 9 assets gráficos contra `re1_ptbr_assets.patch`, MD5 dos arquivos intocados contra as ISOs USA, sincronia Disco 1/2 e todos os textos decodificados nas ISOs geradas.

## Variável de Ambiente Opcional

Scripts que localizam pastas de trabalho locais (`original/`, `tools/`) procuram na raiz do repositório por padrão (ignoradas pelo `.gitignore`), ou na pasta definida pela variável de ambiente `RE1_WORK_DIR`.

## Fluxo de Desenvolvimento e Release

1. Edite `"text_pt"` no arquivo desejado em `texts/` e rode a validação técnica offline (não exige ISOs):
   ```bash
   python scripts/validate.py
   ```
2. *(Opcional — requer suas ISOs Redump USA `GBIE08`)* Compile as ISOs PT-BR para testar no Dolphin e rode a validação ponta a ponta:
   ```bash
   python scripts/build_release.py --download-patch --disc1 "original/Resident Evil (USA) (Disc 1).iso" --disc2 "original/Resident Evil (USA) (Disc 2).iso" --out-dir ./patched
   python scripts/validate.py --isos --orig-disc1 "original/Resident Evil (USA) (Disc 1).iso" --orig-disc2 "original/Resident Evil (USA) (Disc 2).iso"
   ```
3. Para gerar o `.zip` oficial de patches `.xdelta` de uma release (requer `xdelta3` no PATH ou em `tools/`):
   ```bash
   python scripts/build_release.py --xdelta --version v1.1.0
   ```
