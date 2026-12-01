# Resident Evil Remake (GameCube) — Tradução PT-BR Revisada

Revisão completa e correção integral da tradução em Português do Brasil (PT-BR) de **Resident Evil Remake** (*Biohazard* / `GBIE08` — Nintendo GameCube, **Discos 1 e 2**), distribuída em formato **`.xdelta`** para aplicação com **Delta Patcher** (PC) ou **UniPatcher** (Android) sobre as ISOs originais em inglês (**USA / Redump**).

> **[⬇️ Baixar a última versão do patch (.xdelta)](https://github.com/Borjelho/re1-remake-gc-ptbr/releases/latest)**

> [!IMPORTANT]
> **Aviso Legal:** Este repositório **não contém** ISOs, ROMs, executáveis ou arquivos proprietários da Capcom. O projeto distribui apenas scripts Python de código aberto, bancos de texto revisados e patches diferenciais (`.xdelta`) que exigem as cópias originais legítimas em inglês do jogo para funcionar.

---

## Como Aplicar o Patch (3 passos)

### Pré-requisitos
- **ISOs originais em inglês — USA (`GBIE08`, formato `.iso` Redump):**
  - **Disco 1:** `1.459.978.240 bytes` · CRC32 `24519740` · SHA-1 `a176666f7d48dde2f464788ea8f2cef28c182537`
  - **Disco 2:** `1.459.978.240 bytes` · CRC32 `8e5597c1` · SHA-1 `a44bcc7dc3ab10f68727d0ecf722c80a2be41156`
  - *(Se seus arquivos estiverem em **`.rvz`** do Dolphin, converta antes para **`.iso`**: no Dolphin, clique com o botão direito no jogo → **Converter arquivo…** → formato **ISO**.)*
- **Aplicador `.xdelta`:**
  - **PC (Windows / Linux / macOS):** [Delta Patcher](https://github.com/marco-calautti/DeltaPatcher/releases)
  - **Android:** [UniPatcher](https://play.google.com/store/apps/details?id=org.emunix.unipatcher)

### Passo a passo
1. **Baixe o pacote de patches** na aba **[Releases](https://github.com/Borjelho/re1-remake-gc-ptbr/releases/latest)** (`RE1-Remake-GC-PTBR-v*-xdelta.zip`) e extraia o arquivo `.zip`.
2. **Abra o Delta Patcher** (PC) ou **UniPatcher** (Android).
3. **Aplique cada `.xdelta` no disco correspondente:**
   - **Original file:** `Resident Evil (USA) (Disc 1).iso` + **XDelta patch:** `... (Disc 1) - PT-BR.xdelta` → **Apply patch**
   - **Original file:** `Resident Evil (USA) (Disc 2).iso` + **XDelta patch:** `... (Disc 2) - PT-BR.xdelta` → **Apply patch**

*(Recomendação: clique na engrenagem do Delta Patcher e marque **"Backup original file"** ou salve em outra pasta para manter suas ISOs originais intactas.)*

### Como jogar
- **PC / Android (Dolphin Emulator):** abra diretamente os arquivos `.iso` gerados (se quiser economizar espaço depois, pode reconverter para `.rvz` no próprio Dolphin).
- **Nintendo Wii (Nintendont):** renomeie o Disco 1 para `game.iso` e o Disco 2 para `disc2.iso` dentro da pasta `games/Resident Evil [GBIE08]/` no seu SD/USB.
- **Nintendo GameCube (Swiss / PicoBoot / SD2SP2):** copie as `.iso` geradas para o cartão SD normalmente.

### Dúvidas frequentes
- **Funciona na versão Europeia (PAL / `GBIP08`) ou Japonesa (`GBIJ08`)?** Não — apenas na versão **Americana (USA / `GBIE08`)**.
- **Deu erro de checksum no Delta Patcher / UniPatcher (`XD3_INVALID_INPUT`)?** Sua ISO não corresponde ao dump Redump USA exato (ex.: está em `.rvz`, `.ciso`, `.nkit.iso` ou é a versão PAL). Converta `.rvz → .iso` no Dolphin ou confira o SHA-1/CRC32 acima.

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

## Estrutura do Repositório (Para Contribuidores)

```text
re1-remake-gc-ptbr/
├── README.md                    # Documentação principal e guia de uso (.xdelta)
├── CHANGELOG.md                 # Resumo detalhado das correções por categoria
├── CONTRIBUTING.md              # Guia para reportar erros, editar textos e validar
├── LICENSE                      # Licença MIT para os scripts e ferramentas
├── docs/
│   ├── DIFF_COMPLETO.md         # Tabela completa com todas as alterações
│   └── revisao_visual.html      # Revisor visual interativo offline (Original × Fã × Atual)
├── patch/
│   ├── README.md                # Metadados dos deltas gráficos internos (build)
│   └── assets_meta.json         # SHA-256 e URL do re1_ptbr_assets.patch (release assets-v1)
├── texts/                       # 8 bancos JSON com 100% dos textos revisados (2.140 entradas)
│   ├── core.json                # etc/core.dat (219 entradas)
│   ├── subscr_items.json        # subscr/subscr.dat Tabela 1 (376 entradas)
│   ├── subscr_docs.json         # subscr/subscr.dat Tabela 2 (44 entradas)
│   └── rooms_st1.json..st5.json # 112 salas do jogo (1.501 entradas)
└── scripts/                     # Ferramentas de desenvolvimento, validação e build dos .xdelta
    ├── README.md                # Guia técnico das ferramentas
    ├── re1_codec.py             # Codec 16-bit Big-Endian, empacotador .dat e construtor ISO
    ├── apply_patch.py           # Motor de build das ISOs PT-BR a partir das ISOs Redump USA
    ├── create_xdelta.py         # Gera e valida os patches .xdelta oficiais + .zip de Release
    ├── create_patch.py          # Regenera re1_ptbr_assets.patch (manutenção gráfica)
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
- **Revisão Integral PT-BR, Engenharia Reversa do Codec 16-bit / `.dat` e Suíte de Validação:**
  - Revisão completa das 2.140 entradas textuais contra o roteiro original em inglês (`GBIE08`), desenvolvimento da suíte em Python (`re1_codec.py`, `validate_texts.py`, `validate_isos.py`, `create_xdelta.py`) e empacotamento dos patches `.xdelta`.
- **Jogo Original:**
  - *Resident Evil* (*Biohazard*) © **Capcom Co., Ltd.** Todos os direitos sobre o jogo original pertencem à Capcom.

## Licença

Os scripts Python e ferramentas deste repositório são distribuídos sob a licença **[MIT](LICENSE)**. A marca e os conteúdos originais de *Resident Evil* pertencem exclusivamente à **Capcom Co., Ltd.**, e os créditos da tradução fã base permanecem atribuídos aos seus autores originais.
