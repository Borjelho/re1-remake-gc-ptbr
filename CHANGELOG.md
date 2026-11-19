# Changelog — Revisão Integral da Tradução PT-BR de Resident Evil Remake (GameCube)

Este documento registra todas as correções textuais, de gameplay, de *lore*, de sincronia e de integridade binária aplicadas sobre a tradução fã original de **Resident Evil Remake** (*Biohazard* / `GBIE08` — Nintendo GameCube, Discos 1 e 2).

> Para consultar **todas as 1.970 entradas modificadas linha por linha** (Original USA × Tradução Fã × Revisada), acesse [docs/DIFF_COMPLETO.md](docs/DIFF_COMPLETO.md).

---

## Resumo Estatístico

| Arquivo / Setor | Total de Entradas | Entradas Revisadas | Cobertura |
| :--- | :---: | :---: | :---: |
| `etc/core.dat` (`texts/core.json`) | 219 | 202 | 92,2% |
| `subscr/subscr.dat` — Tabela 1: Itens e Menus (`texts/subscr_items.json`) | 376 | 301 | 80,1% |
| `subscr/subscr.dat` — Tabela 2: Documentos (`texts/subscr_docs.json`) | 44 | 31 | 70,5% |
| Estágio 1 — Mansão 1º Andar (`texts/rooms_st1.json`) | 373 | 347 | 93,0% |
| Estágio 2 — Mansão 2º Andar e Cripta (`texts/rooms_st2.json`) | 230 | 223 | 97,0% |
| Estágio 3 — Pátio e Residência (`texts/rooms_st3.json`) | 245 | 231 | 94,3% |
| Estágio 4 — Cavernas, Aqua Ring e Altar (`texts/rooms_st4.json`) | 291 | 278 | 95,5% |
| Estágio 5 — Laboratório Subterrâneo (`texts/rooms_st5.json`) | 362 | 357 | 98,6% |
| **Total Geral (112 salas + arquivos globais)** | **2.140** | **1.970** | **92,1%** |

---

## [v1.0.0] — Revisão Integral + Patch Universal (Discos 1 e 2)

### 1. Erros Críticos de Gameplay, Puzzles e Estabilidade

| Setor / ID | Antes (Tradução Fã) | Original (USA) | Depois (Revisada) |
| :--- | :--- | :--- | :--- |
| **Descarte de Corpos** (`Doc [06]`) | *"2. Destruição dos cadáveres"* | *"2. Destruction of the head"* | **"2. DESTRUIÇÃO DA CABEÇA"** (corrige falso cognato do francês que ocultava a regra contra *Crimson Heads*) |
| **Cápsula de Nitro** (`Item [138]`) | Opcodes `{IF:6,81}{BR2:177,ffff}` truncados | Alerta dinâmico de explosão se correr | **Opcodes e aviso de explosão restaurados 100%** |
| **Carta de John à Ada** (`Doc [15]`) | Sentido invertido (*não* tornar público) | *"make this accident public"* | **"tornar este acidente público"** + instrução alinhada ao terminal ROPLS (*"meu nome como usuário e o seu nome como senha"*) |
| **Relatório V-JOLT** (`Doc [12]`) | Abreviações ambíguas (*"Ag. 1"*, *"Amar.-6"*) | Cores e proporções exatas | **Cores e fórmulas escritas por extenso** (*Água*, *Amarelo-6*, *Vermelho*, *Verde*, *Laranja*, *Azul*, *Marrom-escuro*) |
| **Dica da Gazua** (`core[2]`) | Dica suprimida (*"Fechadura antiga..."*) | *"If I had a lock pick I could probably open it."* | **"Com uma Gazua, eu provavelmente a abriria."** |
| **Portas e Chaves** (`core[1..19]`) | Efeitos sonoros `{SE:1,25}` zerados para `{SE:1,0}` e dicas trocadas | Sons de tranca + dicas de emblemas corretas | **Todos os `{SE:...}` e emblemas das chaves restaurados** |
| **Memory Card** (`core[11..40]`) | Falta de `{X:35}`, textos desalinhados e gênero incorreto | Menus centralizados com `{YESNO}` | **Posicionamento `{X:...}`, gênero (*"O Memory Card"*) e confirmações restaurados** |

### 2. Itens, Armas, Mapas e Menus (`subscr/subscr.dat` — Tabela 1)

- **Reconstrução dinâmica da tabela de ponteiros** (dentro do limite fixo de `25.344 bytes`, ocupando `25.056 bytes`), eliminando 100% das abreviações forçadas e espaços extras no fim das strings:
  - *"Doze ruim"* / *"Doze boa"* → **"Escopeta Quebrada"** / **"Escopeta"**
  - *"Erva Verm."* / *"Erva Verd."* → **"Erva Vermelha"** / **"Erva Verde"**
  - *"Ag."* → **"Água"**
  - *"Amar.-6"* → **"Amarelo-6"**
  - *"Lança-chamas qbr."* → **"Lança-chamas Quebrado"**
- **Erradicação de falsos cognatos do francês:**
  - *"Rádio de CLARK"* / *"Rádio de GAIL"* (`[248, 249]`) → **"Raio-X de CLARK"** / **"Raio-X de GAIL"**
  - *"Gazua"* na *Master Key* (`[181]`) → **"Chave-Mestra"**
  - *"Peça"* (`[170]`) → **"Moeda"**
  - *"Grimório"* (`[175]`) → **"Livro das Maldições"**
  - *"Dernier livro"*, *"morceau"*, *"Item o..."* → eliminados integralmente
- **Diferenciação clara das 4 Máscaras da Morte** (`[341, 343, 345, 347]`):
  - **"Máscara da Morte (sem os Três)"**, **"Máscara da Morte (sem Olhos)"**, **"Máscara da Morte (sem Nariz)"** e **"Máscara da Morte (sem Boca)"**
- **Desambiguação de itens homônimos:**
  - **"Bateria"** (elevador do pátio) vs. **"Pacote de Baterias"** (munição da arma de choque da Jill)
- **Restauração de opcodes e tipografia:**
  - Opcodes corrompidos em `[126]`, `[138]`, `[285]` e `[349]` restaurados comparando com a ISO USA.
  - Frases iniciadas com `'é'` minúsculo corrigidas para `'É'` maiúsculo (`0x00F6`).

### 3. Documentos, Diários e Manuais (`subscr/subscr.dat` — Tabela 2)

- **Diário do Zelador (`Doc [07]`):** todas as datas em francês (*"9 mai 1998"*, *"11 mai"*, etc.) traduzidas para o português (*"9 de maio de 1998"*...), mantendo o clássico *"Coceira. Gostoso."* (*Itchy. Tasty.*).
- **Diário de Lisa Trevor (`Doc [43]`):** retraduzido preservando a escrita infantil/fonética original de 1967 (*"sinto fauta de vose"* para *"I mis yuo"*).
- **Manual dos S.T.A.R.S. (`Doc [30]` e `Doc [31]`):** removido vazamento de texto em francês no fim de `Doc [30]` e restaurado integralmente o `Doc [31]` (que estava sobrescrito), mantendo encadeamento *fall-through* e limite de `55.360 bytes` (ocupando `51.232 bytes`).
- **Paginação `{PAGE}` e largura de linha:** revisadas em todos os 44 documentos para evitar corte de palavras na tela de leitura do GameCube.

### 4. Mensagens Globais e Abertura 60Hz (`etc/core.dat`)

- **Locais de save da máquina de escrever:** padronizados com nomenclatura limpa (*Mansão 1º Andar*, *Mansão 2º Andar*, *Pátio*, *Residência*, *Cavernas*, *Laboratório*) preservando os efeitos sonoros de tecla `{SE:0,20}`/`{SE:0,21}`/`{SE:0,22}`.
- **Legendas da FMV de abertura em 60Hz (`core[152..218]`):** restaurado o encadeamento físico (`phys_rank` e `terminated: false` nas entradas `152→213`, `153→214`, `154→215`, `155→216→217`, `161→218`), preservando a sincronia de legendas em 60Hz.

### 5. Todas as 112 Salas — Cenários, Puzzles e Legendas (`st1` a `st5`)

- **Remoção de 100% dos resquícios de francês:** *"Ça va ?"*, *"LAs lombadas"*, *"ÇEles"*, *"preços de atacado"*, *"...ma...man..."* → *"...ma...mãe..."*.
- **Fidelidade ao áudio regravado do Remake de 2002 (GameCube):**
  - Hall Principal (`st1/r106.dat`): Barry entrega a **Gazua** para Jill (*"É uma gazua. Você fará melhor uso dela."*), alinhado ao áudio original.
  - Projéteis Ácidos (`st1/r108.dat`): *"Uma latinha efervescente! Com certeza vai derreter e acalmar essas coisas."*
  - Quarto do Piano (`st1/r10f.dat`): pergunta `{YESNO}` corrigida para **"Deixar Rebecca praticar?"**.
  - Diálogos de Barry, Rebecca, Richard, Enrico, Lisa e Wesker revisados mantendo sincronia de frames `{W:...}` e `{PAGE}`.
- **Concordância de gênero rigorosa:** Jill e Rebecca tratadas e falando no feminino; Chris, Barry, Wesker e Richard no masculino.
- **Puzzles preservados:** quadros, armaduras, relógio, joias, bilhar, livros, terminal `JOHN`/`ADA` e radiografias `CELL` (`st5/r509.dat`).

### 6. Engenharia Reversa, Patch Universal e Validação

- Codificador/decodificador 16-bit Big-Endian verificado em *round-trip* com 0 tokens desconhecidos (`{RAW:}`).
- Patch universal (`scripts/apply_patch.py` + `patch/re1_ptbr_assets.patch`, `7,95 MB`) compatível com qualquer dump legítimo **USA (`GBIE08`)** — Redump `.iso`/`.gcm` ou `.ciso`.
- Validação independente aprovada com **0 erros** nos dois discos: FST sem sobreposições, alinhamento estrito de 32 bytes em todos os `.dat`, sincronia bit a bit dos arquivos compartilhados entre Disco 1 e Disco 2, e preservação integral de gráficos, áudios e FMVs.
