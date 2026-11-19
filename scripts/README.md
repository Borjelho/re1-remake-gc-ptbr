# Ferramentas de Tradução e Reempacotamento — Resident Evil Remake (GameCube PT-BR)

Este diretório contém toda a suíte Python de extração, revisão, reempacotamento `.dat` / `FST` e validação binária utilizada na revisão integral da tradução PT-BR de *Resident Evil Remake* (`GBIE08` — Nintendo GameCube, Discos 1 e 2).

## Arquivos

- **`re1_codec.py`**: Biblioteca central com o codificador/decodificador 16-bit Big-Endian (incluindo todos os acentos nativos da fonte `TPL` da Capcom e todos os *opcodes* de controle), reconstrutor de tabelas de ponteiros (`0x7052973C`, `0x70F5993C`, `0xF018AB3C`), empacotador `.dat` alinhado a 32 bytes e reconstrutor de ISOs de GameCube.
- **`extract_texts.py`**: Extrai 100% dos textos das ISOs originais (EN) e da tradução base (PT-BR) para JSONs estruturados.
- **`revise_core.py`**: Gera `texts/core.json` (219 mensagens globais de `etc/core.dat`).
- **`revise_subscr_items.py`**: Gera `texts/subscr_items.json` (376 entradas de itens, armas, mapas e menus de `subscr/subscr.dat` Tabela 1).
- **`revise_subscr_docs.py`**: Gera `texts/subscr_docs.json` (44 documentos, arquivos, cartas e diários de `subscr/subscr.dat` Tabela 2).
- **`build_isos.py`**: Compila todos os 8 JSONs em `../texts/` e gera `corrigido/game.iso` (Disco 1) e `corrigido/disc2.iso` (Disco 2).
- **`validate_isos.py`**: Validador independente *end-to-end* que verifica integridade do `FST`, alinhamento de 32 bytes, MD5 de todos os gráficos/áudios/código intocados, sincronia Disco 1/2, preservação de *opcodes* e limites visuais de linha/página.
- **`deep_linguistic_audit.py`**: Auditoria ortográfica, de pontuação e consistência de glossário em todos os arquivos em `../texts/`.

## Variável de Ambiente Opcional

Os scripts procuram as pastas de ISOs (`original/`, `tradFans/`, `corrigido/`) na raiz do repositório por padrão (todas ignoradas pelo `.gitignore`), ou na pasta definida pela variável de ambiente `RE1_WORK_DIR`.

## Como Editar e Revalidar os Textos

1. Edite o campo `"text_pt"` no arquivo desejado em `texts/` (mantendo as tags de controle entre chaves: `{BTN}`, `{PAGE}`, `{W:...}`, `{YESNO}`, `{GRN}`, `{/C}`, etc.).
2. Rode a auditoria linguística:
   ```bash
   python scripts/deep_linguistic_audit.py
   ```
3. Recompile as ISOs (com as ISOs base disponíveis em `RE1_WORK_DIR` ou na raiz):
   ```bash
   python scripts/build_isos.py
   ```
4. Execute a validação completa:
   ```bash
   python scripts/validate_isos.py
   ```
