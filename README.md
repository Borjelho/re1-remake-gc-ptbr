# Resident Evil Remake (GameCube) — Patch de Tradução PT-BR Revisada

Revisão completa e correção integral da tradução em Português do Brasil (PT-BR) de **Resident Evil Remake** (*Biohazard* / `GBIE08` — Nintendo GameCube, **Discos 1 e 2**), distribuída em formato de **patch universal** para aplicação sobre as ISOs originais em inglês (**USA**).

> [!IMPORTANT]
> **Aviso Legal:** Este repositório **não contém** ISOs, ROMs, executáveis ou arquivos proprietários da Capcom. O projeto distribui apenas scripts Python de código aberto, bancos de texto revisados e deltas binários (`XOR + LZMA`) que exigem a cópia original legítima em inglês do jogo para funcionar.

---

## O que foi corrigido nesta revisão?

A tradução fã original de GameCube trouxe um trabalho pioneiro incrível — incluindo tradução de gráficos, telas de menu, `main.dol`, texturas TPL e sincronização de legendas —, mas boa parte dos textos havia sido traduzida a partir do francês (PAL) ou limitada por ponteiros fixos, gerando falsos cognatos, erros de puzzles e abreviações forçadas.

Esta revisão auditou e corrigiu **1.970 de 2.140 entradas textuais (92,1% do jogo)** diretamente contra o roteiro original em inglês da ISO USA (`GBIE08`), mantendo intactos todos os gráficos traduzidos e a sincronia das legendas:

- **Puzzles e gameplay corrigidos:** regra dos *Crimson Heads* em *Descarte de Corpos* (`"2. DESTRUIÇÃO DA CABEÇA"`), fórmula completa do *V-JOLT* por extenso, sentido real da *Carta de John à Ada* e login ROPLS (`JOHN`/`ADA`), restauração do aviso/opcodes da *Cápsula de Nitro*, dicas de portas/chaves e gazua da Jill.
- **Zero abreviações forçadas e zero francês residual:** ponteiros reconstruídos dinamicamente (`"Escopeta Quebrada"` em vez de `"Doze ruim"`, `"Erva Vermelha"`, `"Água"`, `"Amarelo-6"`, `"Raio-X de CLARK/GAIL"`, `"Chave-Mestra"`, 4 Máscaras da Morte claramente diferenciadas, datas em português no *Diário do Zelador*, remoção de `"Ça va ?"`, `"LAs"`, `"morceau"`, `"Dernier"`, etc.).
- **Integridade técnica 100% validada:** zero opcodes truncados, sincronia 60Hz das legendas de abertura preservada, concordância de gênero de Jill/Rebecca e Chris/Barry/Wesker ajustada, e alinhamento estrito de 32 bytes em todos os arquivos `.dat`.

Leia o registro completo em **[CHANGELOG.md](CHANGELOG.md)** ou consulte todas as 1.970 alterações linha por linha em **[docs/DIFF_COMPLETO.md](docs/DIFF_COMPLETO.md)**.

---

## Como Aplicar o Patch (Passo a Passo)

O aplicador (`scripts/apply_patch.py`) é escrito em **Python 3 puro** (não exige `xdelta3`, Delta Patcher nem bibliotecas externas) e funciona diretamente em **qualquer dump íntegro da versão USA (`GBIE08`)** — seja **Redump `.iso`/`.gcm`** ou **`.ciso`**.

### Pré-requisitos
- **Python 3.8 ou superior** instalado ([python.org](https://www.python.org/downloads/))
- Suas cópias originais em inglês (**USA / `GBIE08`**):
  - `Resident Evil (USA) (Disc 1).iso` (ou `.ciso` / `.gcm`)
  - `Resident Evil (USA) (Disc 2).iso` (ou `.ciso` / `.gcm`)

### Passo a passo

1. **Clone ou baixe este repositório:**
   ```bash
   git clone https://github.com/Borjelho/re1-remake-gc-ptbr.git
   cd re1-remake-gc-ptbr
   ```

2. **Execute o patcher informando o caminho dos seus discos originais USA:**
   ```bash
   python scripts/apply_patch.py \
     --disc1 "caminho/para/Resident Evil (USA) (Disc 1).iso" \
     --disc2 "caminho/para/Resident Evil (USA) (Disc 2).iso" \
     --out-dir ./patched
   ```
   > No Windows (PowerShell), você pode rodar em uma linha só:
   > ```powershell
   > python scripts\apply_patch.py --disc1 "C:\jogos\Resident Evil (USA) (Disc 1).ciso" --disc2 "C:\jogos\Resident Evil (USA) (Disc 2).ciso" --out-dir .\patched
   > ```
   > Também é possível aplicar em apenas um disco por vez passando somente `--disc1` ou `--disc2`.

3. **Pronto!** Em ~3 segundos por disco, serão geradas as ISOs finais em `patched/`:
   - `patched/Resident Evil (PT-BR) (Disc 1).iso` (`1.459.978.240 bytes`)
   - `patched/Resident Evil (PT-BR) (Disc 2).iso` (`1.459.978.240 bytes`)

### Como jogar
- **PC / Android (Dolphin Emulator):** abra diretamente os arquivos `.iso` gerados.
- **Nintendo Wii (Nintendont):** renomeie o Disco 1 para `game.iso` e o Disco 2 para `disc2.iso` dentro da pasta `games/Resident Evil [GBIE08]/` no seu SD/USB.
- **Nintendo GameCube (Swiss / PicoBoot / SD2SP2):** copie as `.iso` para o cartão SD normalmente.

---

## Estrutura do Repositório

```text
re1-remake-gc-ptbr/
├── README.md                    # Documentação principal e guia de uso
├── CHANGELOG.md                 # Resumo detalhado das correções por categoria
├── docs/
│   └── DIFF_COMPLETO.md         # Tabela completa com todas as 1.970 entradas alteradas
├── patch/
│   ├── README.md                # Detalhes técnicos e SHA-256 do patch
│   └── re1_ptbr_assets.patch    # Deltas XOR+LZMA dos gráficos traduzidos e main.dol (7,95 MB)
├── texts/                       # 8 bancos JSON com 100% dos textos revisados (2.140 entradas)
│   ├── core.json                # etc/core.dat (219 entradas)
│   ├── subscr_items.json        # subscr/subscr.dat Tabela 1 (376 entradas)
│   ├── subscr_docs.json         # subscr/subscr.dat Tabela 2 (44 entradas)
│   └── rooms_st1.json..st5.json # 112 salas do jogo (1.501 entradas)
└── scripts/                     # Suíte completa de engenharia reversa, build e validação
    ├── README.md                # Guia técnico para editar textos e recompilar
    ├── re1_codec.py             # Codec 16-bit Big-Endian, empacotador .dat e construtor ISO
    ├── apply_patch.py           # Aplicador universal de patch (usuário final)
    ├── create_patch.py          # Gerador do pacote de deltas binários
    ├── extract_texts.py         # Extrator de tabelas de texto das ISOs
    ├── revise_*.py              # Scripts de revisão estruturada (core, itens, documentos)
    ├── build_isos.py            # Reempacotador completo a partir de uma ISO base
    ├── validate_isos.py         # Validador independente ponta a ponta (FST, opcodes, MD5)
    ├── deep_linguistic_audit.py # Auditoria linguística e de glossário
    └── generate_changelog_diff.py # Gerador automático do docs/DIFF_COMPLETO.md
```

---

## Créditos e Agradecimentos

Este projeto só foi possível graças ao trabalho pioneiro da comunidade brasileira de tradução de jogos:

- **Tradução Fã Original para Nintendo GameCube (Base Gráfica, Menus, `main.dol`, Texturas TPL e Sincronia de Legendas):**
  - **Lobo Nintendista** e **Valclark Junior** — responsáveis pela tradução e adaptação original de *Resident Evil Remake* para o GameCube, incluindo telas de título, menus, avisos, texturas do computador ROPLS e sincronização base das legendas `{W:...}` preservados integralmente neste patch.
  - *(Caso algum outro colaborador da tradução original de GameCube não esteja listado aqui, sinta-se à vontade para abrir uma Issue ou Pull Request para incluirmos os devidos créditos.)*
- **Revisão Integral PT-BR, Engenharia Reversa do Codec 16-bit / `.dat` e Patcher Universal:**
  - Revisão completa das 2.140 entradas textuais contra o roteiro original em inglês (`GBIE08`), desenvolvimento da suíte em Python (`re1_codec.py`, `apply_patch.py`, `validate_isos.py`) e empacotamento do patch universal.
- **Jogo Original:**
  - *Resident Evil* (*Biohazard*) © **Capcom Co., Ltd.** Todos os direitos sobre o jogo original pertencem à Capcom.
