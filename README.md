# Resident Evil Remake (GameCube) — Patch de Tradução PT-BR Revisada

Revisão completa e correção integral da tradução em Português do Brasil (PT-BR) de **Resident Evil Remake** (*Biohazard* / `GBIE08` — Nintendo GameCube, **Discos 1 e 2**), distribuída em formato de **patch universal** para aplicação sobre as ISOs originais em inglês (**USA**).

> [!IMPORTANT]
> **Aviso Legal:** Este repositório **não contém** ISOs, ROMs, executáveis ou arquivos proprietários da Capcom. O projeto distribui apenas scripts Python de código aberto, bancos de texto revisados e deltas binários (`XOR + LZMA`) que exigem a cópia original legítima em inglês do jogo para funcionar.

---

## O que foi corrigido nesta revisão?

A tradução fã original de GameCube trouxe um trabalho pioneiro incrível — incluindo tradução de gráficos, telas de menu, `main.dol`, texturas TPL e sincronização de legendas —, mas boa parte dos textos havia sido traduzida a partir do francês (PAL) ou limitada por ponteiros fixos, gerando falsos cognatos, erros de puzzles e abreviações forçadas.

Esta revisão auditou e corrigiu **1.977 de 2.140 entradas textuais (92,4% do jogo)** diretamente contra o roteiro original em inglês (`GBIE08` e legendas oficiais EN das cutscenes), mantendo intactos os gráficos traduzidos e a sincronia das legendas:

- **Puzzles e gameplay corrigidos:** regra dos *Crimson Heads* em *Descarte de Corpos* (`"2. DESTRUIÇÃO DA CABEÇA"`), fórmula completa do *V-JOLT* por extenso, sentido real da *Carta de John à Ada* e login ROPLS (`JOHN`/`ADA`), restauração do aviso/opcodes da *Cápsula de Nitro*, dicas de portas/chaves e gazua da Jill.
- **Zero abreviações forçadas e zero francês residual:** ponteiros reconstruídos dinamicamente (`"Escopeta Quebrada"` em vez de `"Doze ruim"`, `"Erva Vermelha"`, `"Água"`, `"Amarelo-6"`, `"Raio-X de CLARK/GAIL"`, `"Chave-Mestra"`, 4 Máscaras da Morte claramente diferenciadas, datas em português no *Diário do Zelador*, remoção de `"Ça va ?"`, `"LAs"`, `"morceau"`, `"Dernier"`, etc.).
- **Menu da tela de título e cutscenes revisados:** 9 sprites do menu inicial (`etc/title.dat`) refeitos com tipografia proporcional fiel ao original (`NOVO JOGO`, `CARREGAR JOGO`, `SOBREVIVÊNCIA REAL`, `INIMIGO INVISÍVEL`) e revisão integral de 187 legendas de cutscenes contra o roteiro inglês.
- **Integridade técnica 100% validada:** zero opcodes truncados, sincronia 60Hz das legendas de abertura preservada, concordância de gênero de Jill/Rebecca e Chris/Barry/Wesker ajustada, e alinhamento estrito de 32 bytes em todos os arquivos `.dat`.

Leia o registro completo em **[CHANGELOG.md](CHANGELOG.md)** ou consulte todas as 1.977 alterações linha por linha em **[docs/DIFF_COMPLETO.md](docs/DIFF_COMPLETO.md)**.

---

## Como Aplicar o Patch (Passo a Passo)

O aplicador (`scripts/apply_patch.py`) é escrito em **Python 3 puro** (não exige `xdelta3`, Delta Patcher nem bibliotecas externas) e funciona diretamente em **qualquer dump íntegro da versão USA (`GBIE08`)** — seja **Redump `.iso`/`.gcm`** ou **`.ciso`**.

### Pré-requisitos
- **Python 3.8 ou superior** instalado ([python.org](https://www.python.org/downloads/))
- Suas cópias originais em inglês (**USA / `GBIE08`**):
  - `Resident Evil (USA) (Disc 1).iso` (ou `.ciso` / `.gcm`)
  - `Resident Evil (USA) (Disc 2).iso` (ou `.ciso` / `.gcm`)

### Passo a passo

1. **Baixe o pacote pronto (recomendado):**
   - Acesse a aba **[Releases](https://github.com/Borjelho/re1-remake-gc-ptbr/releases)** e baixe o arquivo `re1-remake-gc-ptbr-v*.zip` mais recente (já inclui os scripts, os textos e o `patch/re1_ptbr_assets.patch`).
   - Extraia o `.zip` e abra o terminal dentro da pasta extraída.
   - *(Opcional — via Git)*: se preferir clonar o repositório, passe `--download-patch` na primeira execução para baixar automaticamente o `re1_ptbr_assets.patch` da aba Releases com verificação SHA-256:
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
   > Se clonou via Git (sem o `.zip` da Release), adicione `--download-patch` ao comando acima na primeira vez.
   >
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
├── CONTRIBUTING.md              # Guia para reportar erros, editar textos e validar
├── LICENSE                      # Licença MIT para os scripts e ferramentas
├── .github/workflows/
│   └── release.yml              # Empacotamento e publicação automática das Releases
├── docs/
│   ├── DIFF_COMPLETO.md         # Tabela completa com todas as alterações
│   └── revisao_visual.html      # Revisor visual interativo offline (Original × Fã × Atual)
├── patch/
│   ├── README.md                # Detalhes técnicos, SHA-256 e instruções de download do patch
│   └── assets_meta.json         # Metadados e SHA-256 do re1_ptbr_assets.patch (distribuído via Releases)
├── texts/                       # 8 bancos JSON com 100% dos textos revisados (2.140 entradas)
│   ├── core.json                # etc/core.dat (219 entradas)
│   ├── subscr_items.json        # subscr/subscr.dat Tabela 1 (376 entradas)
│   ├── subscr_docs.json         # subscr/subscr.dat Tabela 2 (44 entradas)
│   └── rooms_st1.json..st5.json # 112 salas do jogo (1.501 entradas)
└── scripts/                     # Suíte Python de patch, revisão e validação
    ├── README.md                # Guia técnico para editar textos e testar
    ├── re1_codec.py             # Codec 16-bit Big-Endian, empacotador .dat e construtor ISO
    ├── apply_patch.py           # Aplicador universal de patch (usuário final e testes)
    ├── create_patch.py          # Gerador do pacote de deltas binários (manutenção gráfica)
    ├── validate_texts.py        # Validador offline de textos, codec 16-bit e limites (sem ISOs)
    ├── validate_isos.py         # Validador independente ponta a ponta das ISOs geradas
    ├── deep_linguistic_audit.py # Auditoria linguística e de glossário
    ├── generate_review_viewer.py # Gerador do docs/revisao_visual.html
    └── generate_changelog_diff.py # Gerador automático do docs/DIFF_COMPLETO.md
```

---

## Como Contribuir

Encontrou algum erro de tradução, concordância ou quebra de linha? Você pode abrir uma **Issue** (inclusive usando [`docs/revisao_visual.html`](docs/revisao_visual.html) para revisar lado a lado e exportar o relatório pronto) ou enviar um **Pull Request** editando os arquivos em `texts/`.

Consulte o guia completo, o glossário canônico e os comandos de validação em **[CONTRIBUTING.md](CONTRIBUTING.md)**.

---

## Créditos e Agradecimentos

Este projeto só foi possível graças ao trabalho pioneiro da comunidade brasileira de tradução de jogos:

- **Tradução Fã Original para Nintendo GameCube (Base Gráfica, Menus, `main.dol`, Texturas TPL e Sincronia de Legendas):**
  - **Lobo Nintendista** e **Valclark Junior** — responsáveis pela tradução e adaptação original de *Resident Evil Remake* para o GameCube, incluindo telas de título, menus, avisos, texturas do computador ROPLS e sincronização base das legendas `{W:...}` preservados integralmente neste patch.
  - *(Caso algum outro colaborador da tradução original de GameCube não esteja listado aqui, sinta-se à vontade para abrir uma Issue ou Pull Request para incluirmos os devidos créditos.)*
- **Revisão Integral PT-BR, Engenharia Reversa do Codec 16-bit / `.dat` e Patcher Universal:**
  - Revisão completa das 2.140 entradas textuais contra o roteiro original em inglês (`GBIE08`), desenvolvimento da suíte em Python (`re1_codec.py`, `apply_patch.py`, `validate_texts.py`, `validate_isos.py`) e empacotamento do patch universal.
- **Jogo Original:**
  - *Resident Evil* (*Biohazard*) © **Capcom Co., Ltd.** Todos os direitos sobre o jogo original pertencem à Capcom.

## Licença

Os scripts Python e ferramentas deste repositório são distribuídos sob a licença **[MIT](LICENSE)**. A marca e os conteúdos originais de *Resident Evil* pertencem exclusivamente à **Capcom Co., Ltd.**, e os créditos da tradução fã base permanecem atribuídos aos seus autores originais.
