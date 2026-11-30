# AGENTS.md — Guia para Agentes de IA

Instruções para agentes (IA ou humanos) que forem trabalhar na **revisão da tradução PT-BR de Resident Evil Remake (GameCube, `GBIE08`, Discos 1 e 2)**. Antes de editar qualquer coisa, leia este arquivo inteiro.

---

## 1. Objetivo do Projeto

- Revisar e corrigir a tradução fã PT-BR (feita originalmente por **Lobo Nintendista** e **Valclark Junior**). Essa tradução partiu do **francês (PAL)** e ficou com falsos cognatos, abreviações forçadas, opcodes corrompidos e erros de puzzle.
- A **referência de sentido, opcodes, flags e sons** é sempre o **inglês da ISO USA**. Nunca use a tradução fã nem o francês como referência.
- **Preserve 100% dos gráficos já traduzidos** pela equipe original: `main.dol`, `title.dat`, `diedemo.dat`, `disc_chg.dat`, `ending.dat`, `subopt.dat`, `subsel.dat`, as TPLs de `subscr.dat` e a tela ROPLS (`st5/r506.dat`, subarquivo 20).
- O projeto é distribuído **apenas como patch** sobre a ISO USA. **Nunca versione** ISOs, `.dat`, `.dol`, `.tpl` ou qualquer outro asset da Capcom. O [.gitignore](.gitignore) já bloqueia esses arquivos.

## 2. Estrutura e Fonte da Verdade

| Caminho | Papel |
| :--- | :--- |
| `texts/*.json` | **Fonte da verdade dos textos** (2.140 entradas). Edite apenas o campo `text_pt`. |
| `scripts/re1_codec.py` | Codec 16-bit BE, tabelas de ponteiros, repack `.dat`/`subscr.dat`, `DiscReader` (`.iso`/`.ciso`) e `rebuild_gc_iso`. |
| `scripts/apply_patch.py` | Patcher universal: ISO USA + `patch/re1_ptbr_assets.patch` + `texts/` → ISOs PT-BR (usuário final e testes). |
| `scripts/create_patch.py` | Regenera o patch de assets (deltas XOR+LZMA com SHA-256 de origem e destino). |
| `scripts/validate_texts.py` | Validador offline (sem ISOs) de codec 16-bit, buffers `subscr.dat`, opcodes e layout (gate obrigatório). |
| `scripts/validate_isos.py` | Validador independente ponta a ponta das ISOs geradas contra ISOs USA + `re1_ptbr_assets.patch`. |
| `scripts/deep_linguistic_audit.py` | Auditoria de ortografia, glossário e resíduos FR/EN. |
| `scripts/generate_review_viewer.py` | Regenera `docs/revisao_visual.html` (revisor visual offline). |
| `scripts/generate_changelog_diff.py` | Regenera `docs/DIFF_COMPLETO.md`. |

As pastas de trabalho locais (ignoradas pelo Git) ficam na raiz do repositório ou em `RE1_WORK_DIR`:
`original/` (ISOs USA `.ciso`), `tradFans/` (`game.iso` e `disc2.iso` da tradução fã), `corrigido/` (saída) e `extracted/`.
**Nunca escreva em `original/` nem em `tradFans/`.**

### Formato de cada entrada JSON

```json
{ "id": 2, "phys_rank": 2, "shared_with": null, "lead_zero": true, "terminated": true,
  "orig": "<inglês USA>", "trad_fan": "<tradução fã antiga>", "text_pt": "<versão revisada>" }
```
- **Não altere** `id`, `phys_rank`, `shared_with`, `lead_zero`, `terminated`, `orig` nem `trad_fan`. Eles definem a estrutura binária e servem de histórico para o changelog.
- `rooms_stN.json` é um mapa `"stN/rXXX.dat" -> { in_disc1, in_disc2, slots: { "11": {...}, "12": {...} } }`.

## 3. Formato Binário (o essencial)

- **Texto:** palavras de 16 bits Big-Endian. `0x0001` é o terminador. Os opcodes viram tags entre chaves: `{BTN}`, `{PAGE}`, `{W:n}`, `{YESNO}`, `{SE:a,b}`, `{X:n}`, `{IF:a,b}`, `{BR2:a,b}`, `{VAR:ffff}`, `{OP18:0}`, `{CENTER}`, cores `{RED}`/`{GRN}`/`{BLU}`/`{/C}`, etc. O codificador rejeita tags desconhecidas; `{RAW:...}` é sempre erro.
- **Acentos (fonte TPL da Capcom):** `0x00F6`=`É`, `0x0107`=`ã`, `0x0108`=`õ`, `0x0109`=`Ã`, `0x010A`=`Õ`. Consulte o mapa completo em `re1_codec.py`. Aspas curvas `“ ”` são suportadas.
- **Magics das tabelas de ponteiros:** `0x7052973C`, `0x70F5993C` e `0xF018AB3C`.
- **`.dat` padrão:** 16 slots tipados + tabela de offsets. O **slot 11** guarda os textos de exame/puzzles/sistema e o **slot 12** as legendas sincronizadas. Todo subarquivo é alinhado a **32 bytes (`0x20`)**.
- **`subscr/subscr.dat`** tem regiões fixas que não podem crescer:
  - Tabela 1 (itens/menus): `0x106320..0x10C620` = **25.344 bytes** (uso atual: 25.184).
  - Tabela 2 (documentos): `0x1CCD00..0x1DA540` = **55.360 bytes** (uso atual: 51.744).
- **`etc/core.dat` — legendas da FMV de abertura (60Hz):** as entradas `152→213`, `153→214`, `154→215`, `155→216→217` e `161→218` são **`terminated: false`** e continuam (*fall-through*) na entrada fisicamente seguinte, por meio de `{IF:7,13}{BR2:ffff,...}`. **Não adicione terminador e não mude `phys_rank`**, senão as legendas em 60Hz quebram. `subscr_docs` 30→31→32 também são encadeados.
- **Arquivos compartilhados:** `etc/core.dat`, `subscr/subscr.dat` e as salas presentes nos dois discos precisam ficar **idênticos byte a byte** no Disco 1 e no Disco 2. `st5/*` existe só no Disco 2.

## 4. Regras de Edição de Texto

1. **Opcodes estruturais** (`IF`, `BR1`, `BR2`, `VAR`, `YESNO`, `CHOICE`, `OPA`, `OPD`, `OP10`–`OP1A`) precisam ser **idênticos ao inglês USA**, na mesma ordem. Mantenha também `{SE:...}`, `{X:...}`, `{BTN}` e `{PAGE}` equivalentes.
2. **Slot 12 (legendas):** mantenha os tempos `{W:n}` (vieram da base fã, sincronizados com o áudio). Toda entrada termina com `0x0001`, e `{YESNO}` só aparece onde o original tem.
3. **Limites visuais** (o validador cobra):

   | Contexto | Largura máx. | Linhas por página |
   | :--- | :---: | :---: |
   | `core` | 35 | 3 (9 nas faixas 50–70, 101–117, 181–212) |
   | `subscr_items` | 28 | 3 (4 no id 368) |
   | `subscr_docs` | 42 | 11 |
   | Salas, slot 11 | 35 | máx(2, linhas do original); 3 com `{YESNO}` |
   | Salas, slot 12 | 35 | 3 |
4. **Fidelidade ao Remake de 2002**, não ao RE1 de 1996. Exemplos: Barry entrega a **gazua** (*"It's a lockpick..."*) e depois os **Projéteis Ácidos** (*"A can of fizz!..."*). Não reintroduza o *"master of unlocking"*.
5. **Concordância de gênero:** Jill e Rebecca no feminino; Chris, Barry, Wesker, Richard e Enrico no masculino. Pense em quem fala e com quem fala.
6. **Puzzles:** preserve as pistas e a lógica. Login ROPLS = `JOHN` / `ADA` (alinhado às labels `Usuário`/`Senha` da textura e à carta `subscr_docs[15]`). As radiografias formam **`CELL`** (`st5/r509.dat`) pelas iniciais em inglês. V-JOLT com cores por extenso. 4 Máscaras da Morte distintas.
7. **Tipografia:** use `É` maiúsculo no início de frase, sem espaço antes de `?`/`!` (vício do francês), sem `..`, sem espaços de preenchimento no fim, e mantenha aspas balanceadas.

### Glossário Canônico

| Inglês (USA) | PT-BR correto | Não usar (tradução fã/FR) |
| :--- | :--- | :--- |
| Lock Pick | Gazua | — |
| Master Key | Chave-Mestra | Gazua |
| X-Ray (CLARK/GAIL) | Raio-X de CLARK / GAIL | Rádio de… |
| Coin | Moeda | Peça |
| Book of Curse | Livro da Maldição | Grimório |
| Shotgun / Broken Shotgun | Escopeta / Escopeta Quebrada | Doze boa / Doze ruim |
| Red / Green / Blue Herb | Erva Vermelha / Verde / Azul | Erva Verm. / Verd. |
| Battery (elevador) | Bateria | — |
| Battery Pack (arma de choque) | Pacote de Baterias | Bateria |
| Last Book Vol. 1/2 | Último Livro Vol. 1/2 | Dernier livro |
| Death Mask | Máscara da Morte (examinadas: Máscara sem os Três / sem Olhos / sem Nariz / sem Boca) | Máscara sem traços |
| Itchy. Tasty. | Coceira. Gostoso. | — |

Termos proibidos (o validador e a auditoria procuram): `Ça`, `LAs`, `ÇEles`, `morceau`, `Dernier`, `maman`, `Item o`, `mai 1998`, `Grimório`, `Doze`, `preços de atacado`.

## 5. Fluxo de Trabalho

- **ISOs locais (`patched/` e `dist/`):** **não é necessário regerar as ISOs após cada alteração ou commit.** Rode `apply_patch.py` e a validação apenas quando precisar validar um lote de mudanças ou gerar builds para teste/release.
- **Patches binários:** o arquivo `patch/re1_ptbr_assets.patch` fica ignorado pelo Git (`patch/*.patch`) e é distribuído via **GitHub Releases** (tag definida em `patch/assets_meta.json`, empacotado automaticamente pelo workflow `.github/workflows/release.yml`). Sempre que houver alteração em **gráficos ou assets binários**, gere o novo `.patch` (`create_patch.py`), suba na nova release de assets (`assets-vN`) e atualize `patch/assets_meta.json` e `patch/README.md`. Para mudanças apenas de texto, não é necessário regerar o `.patch`, pois os textos são compilados de `texts/` na hora da aplicação.

```bash
# Validação offline rápida (sempre após editar texts/*.json):
python scripts/validate_texts.py               # PRECISA terminar com "ALL OFFLINE TEXT QUALITY GATES PASSED WITH 0 ERRORS!"
python scripts/deep_linguistic_audit.py        # PRECISA terminar com 0 achados suspeitos (use --all para ver falsos positivos conhecidos)

# Validação completa com ISOs (antes de release ou após lote grande de mudanças):
python scripts/apply_patch.py --disc1 original/"Resident Evil (USA) (Disc 1).ciso" \
                              --disc2 original/"Resident Evil (USA) (Disc 2).ciso" --out-dir dist
python scripts/validate_isos.py --patched-disc1 dist/"Resident Evil (PT-BR) (Disc 1).iso" \
                                --patched-disc2 dist/"Resident Evil (PT-BR) (Disc 2).iso"
# apague dist/ após validar
python scripts/generate_review_viewer.py       # atualiza docs/revisao_visual.html
python scripts/generate_changelog_diff.py      # atualiza docs/DIFF_COMPLETO.md
```
- Falsos positivos conhecidos da auditoria: `E você?` / `E a minha família?` (conjunção "E", correta), `reservatório` em `st4/r407` e `st5/r500` (uso literal, correto) e `:\n{VAR}?` em `subscr_items[23,26]` (o `?` vem depois de uma variável).
- Atualize o `CHANGELOG.md` quando houver mudanças relevantes.

## 6. Armadilhas Já Encontradas (não repita)

- **PowerShell + `python -c "..."`:** as aspas quebram. Escreva um `.py` temporário e execute o arquivo.
- **Alinhamento no FST:** na ISO da tradução fã, os assets não textuais (`.evs`, `.adp` etc.) ficam alinhados só a **4 bytes**, por causa do GCRebuilder. Exija 32 B **somente nos `.dat`** que foram reempacotados.
- **Slots em `parse_std_dat`:** `slots[i]` são offsets, não IDs. Para mapear um slot ao seu subarquivo, use o índice em `[o for o in raw_offs if o != 0]`.
- **Diferenças USA × fã fora do texto:** apenas `main.dol`, os 6 `.dat` gráficos, as TPLs de `subscr.dat` (fora das tabelas T1/T2) e `st5/r506.dat` (subarquivo 20). O resto dos `.dat` das salas é idêntico ao USA, exceto os slots 11 e 12.
- **Espaço em disco:** quando um arquivo cresce, `rebuild_gc_iso` o realoca na maior região livre (Disco 1 ≈ 214 MB livres no fim, Disco 2 ≈ 68 MB) e alinha a `0x800`.
- **Encadeamentos de 60Hz e de documentos:** o validador compara `terminated` e `phys_rank` com o original. Nunca "conserte" uma entrada sem terminador.

## 7. Convenções do Repositório

- Idioma da documentação e dos commits: **PT-BR**, no padrão *Conventional Commits* (`feat:`, `fix:`, `docs:`, `chore:`).
- Scripts com caminhos **relativos** a `REPO_ROOT` (com suporte a `RE1_WORK_DIR`). Nunca use caminhos absolutos da máquina local.
- Python 3.8+ puro, sem dependências externas.
- Créditos: mantenha sempre **Lobo Nintendista** e **Valclark Junior** como autores da tradução original de GameCube (seção de créditos do `README.md`), e Capcom como detentora do jogo.
