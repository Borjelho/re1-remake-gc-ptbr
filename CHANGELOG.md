# Changelog — Revisão Integral da Tradução PT-BR de Resident Evil Remake (GameCube)

Este documento registra todas as correções textuais, de gameplay, de *lore*, de sincronia e de integridade binária aplicadas sobre a tradução fã original de **Resident Evil Remake** (*Biohazard* / `GBIE08` — Nintendo GameCube, Discos 1 e 2).

> Para consultar **todas as 1.977 entradas modificadas linha por linha** (Original USA × Tradução Fã × Revisada), acesse [docs/DIFF_COMPLETO.md](docs/DIFF_COMPLETO.md).

---

## Resumo Estatístico

| Arquivo / Setor | Total de Entradas | Entradas Revisadas | Cobertura |
| :--- | :---: | :---: | :---: |
| `etc/core.dat` (`texts/core.json`) | 219 | 202 | 92,2% |
| `subscr/subscr.dat` — Tabela 1: Itens e Menus (`texts/subscr_items.json`) | 376 | 302 | 80,3% |
| `subscr/subscr.dat` — Tabela 2: Documentos (`texts/subscr_docs.json`) | 44 | 31 | 70,5% |
| Estágio 1 — Mansão 1º Andar (`texts/rooms_st1.json`) | 373 | 348 | 93,3% |
| Estágio 2 — Mansão 2º Andar e Cripta (`texts/rooms_st2.json`) | 230 | 223 | 97,0% |
| Estágio 3 — Pátio e Residência (`texts/rooms_st3.json`) | 245 | 233 | 95,1% |
| Estágio 4 — Cavernas, Aqua Ring e Altar (`texts/rooms_st4.json`) | 291 | 281 | 96,6% |
| Estágio 5 — Laboratório Subterrâneo (`texts/rooms_st5.json`) | 362 | 357 | 98,6% |
| **Total Geral (112 salas + arquivos globais)** | **2.140** | **1.977** | **92,4%** |

---

## [v1.1.0] — Revisão de Cutscenes (EN), Documentos/Menus e Menu da Tela de Título

### Polimento de Documentos, Diários, Itens e Menus
- Revisão manual adicional em `texts/subscr_docs.json`, `texts/subscr_items.json` e `texts/core.json` (polimento de documentos, diários, textos de menu e consistência geral).
- Buffers fixos de `subscr/subscr.dat`: Tabela 1 ocupando **`25.184 / 25.344 bytes`** (160 B livres); Tabela 2 ocupando **`51.744 / 55.360 bytes`** (3.616 B livres).
- Validador offline `scripts/validate_texts.py` (sem dependência de ISOs), `scripts/validate_isos.py` desacoplado de `tradFans/` (validando diretamente contra ISOs USA + `re1_ptbr_assets.patch`), `LICENSE` (MIT) e `CONTRIBUTING.md`.
- Distribuição pública padronizada em **`.xdelta`** (compatível com **Delta Patcher** no PC e **UniPatcher** no Android sobre as ISOs Redump USA `GBIE08`), com pipeline automatizado de geração e verificação *round-trip* em `scripts/create_xdelta.py`.

### Revisão Integral das Legendas de Cutscenes (187 entradas)

- Revisão completa das legendas de FMVs (`texts/core.json`, IDs `151–180` e `213–218`) e cenas de sala (`texts/rooms_st1..5.json`, Slot 12) comparadas diretamente ao inglês oficial extraído do HD Remaster:
  - **Falas ausentes restauradas:** 3 falas de Wesker atrás da porta na Residência (`st4/r405.dat:s12[14, 16, 18]`), `"Ah, Jill."` (`st1/r106.dat:s12[85]`) e `"Hm?"` (`st3/r303.dat:s12[15]`).
  - **Sentido, timing e duplicações corrigidos:** `st1/r10f.dat:s12[22]` (*"Você ficou bem lá dentro?"*), realinhamento de `"Eu sou um homem justo."` em `st5/r513.dat:s12[41..42]`, remoção de falas duplicadas/cortadas em `st5/r501.dat:s12[26..27]`, `st3/r30a.dat:s12[7..8]`, `st2/r20d.dat:s12[33]` e `st2/r20e.dat:s12[4]`.
  - **Fidelidade ao roteiro EN e consistência:** correções em `core[153–180]`, `st1/r100` (*"Não faça nada que eu não faria."* alinhado a `st2/r20e[12..13]`), `st2/r20d[21]`, `st4/r408[5, 13]` (*"preparar algo útil"*), `st5/r50c[3]`, `st5/r513` e unificação de termos/tom em todas as transmissões de rádio e cenas finais.
- Atualizados `docs/DIFF_COMPLETO.md` e `docs/revisao_visual.html` (validação completa `validate_isos.py` com **0 erros**).

### Menu da Tela de Título (`etc/title.dat`)

- **Refeitos os 9 sprites RGBA8 do menu inicial (`etc/title.dat`, TPL `0x76700`)** com tipografia serifada proporcional (*Palatino Linotype*) e canal RGB branco puro (`255, 255, 255`) fiel ao original USA, preservando integralmente a tela de splash/créditos da equipe original (`0x60`):
  - `CARREGAR PARTIDA` → **`CARREGAR JOGO`** (`LOAD GAME`)
  - `NOVA PARTIDA` → **`NOVO JOGO`** (`NEW GAME`)
  - `OPÇÕES` *(esticado)* → **`OPÇÕES`** *(proporcional)* (`OPTION`)
  - `FÁCIL` / `NORMAL` / `DIFÍCIL` *(re-renderizados com altura e brilho uniformes)*
  - `MAIS UMA VEZ` → **`MAIS UMA VEZ...`** (`ONCE AGAIN....`)
  - `MODO SOBREVIVÊNCIA` → **`SOBREVIVÊNCIA REAL`** (`REAL SURVIVAL`)
  - `MODO INVISÍVEL` → **`INIMIGO INVISÍVEL`** (`INVISIBLE ENEMY`)
- Atualizado `patch/re1_ptbr_assets.patch` (`8.295.842 bytes`, SHA-256 `3e2fe39b993ecde55ad8c3716576a0ea9c386a37a440e9d728c8432cb5738edf`).

---

## [v1.0.1] — Segunda Revisão Integral (Tradução, Lore, Gênero e Consistência)

Revisão completa das 2.140 entradas textuais com **86 correções adicionais** distribuídas pelos 8 bancos JSON em `texts/`:

### 1. Correções Críticas de Sentido, Lore e Gênero (7)

- **Carta de Jessica Trevor (`Doc [42]`):** corrigida inversão de sentido herdada da tradução fã — as injeções devolvem temporariamente a lucidez a Jessica (*"consegue pensar direito, mas fica chocada e triste"*).
- **Diário de Lisa Trevor (`Doc [43]`):** corrigido falso cognato residual do francês (*attaché* → `"papai colado"` / `"mamãe colada"` e `"qundo colei maMãe"` em 1ª pessoa, alinhado a `Doc [23]`).
- **Vaso de ervas esgotado (`core[98]`):** corrigida inversão de sentido em gameplay de `"Você não precisa mais tratar seus ferimentos."` para **`"Você não pode mais tratar seus ferimentos."`**.
- **Salão Principal — abertura de Chris (`st1/r106.dat:s12[5]`):** corrigida legenda de Jill de `"Nada."` para **`"Não..."`** conforme o áudio inglês da cena.
- **Altar — Wesker e Lisa Trevor (`st3/r315.dat:s12[0]`):** corrigido erro de concordância de gênero e interlocutor (`"péssimo"` no masculino) para **`"Você é um belo desastre..."`**.
- **Estátua da águia (`st2/r215.dat:s11[4]`):** corrigida concordância feminina referente à joia (*"Está presa a alguma coisa..."*).
- **Richard no Quarto dos Soro (`st2/r20d.dat:s12[39]`):** corrigida fala de `"Certo..."` para **`"Estou bem..."`** (*"I'm okay... The others..."*).

### 2. Fidelidade ao Roteiro/Áudio do Remake de 2002

- Removidos resquícios do RE1 de 1996 e da base PAL francesa nas legendas de cena:
  - **Mansão 1º Andar:** `st1/r105.dat:s12[13]` (Kenneth morto por *"essa coisa"*), `st1/r106.dat:s12[8, 33, 87]` (Wesker protegendo a área; Barry instruindo a não sair do salão; *"Vão vocês dois"*), `st1/r100.dat:s12[11]` (fala de Rebecca restaurada sem `"produtos químicos"` inventados).
  - **Mansão 2º Andar:** `st2/r210.dat:s12[0]` (**`"Hora do troco!"`** para *"Payback time!"*), `st2/r20e.dat:s12[12..13]` (diálogo de Rebecca e Chris fiel ao áudio), `st2/r20d.dat:s12[4, 26]` (*"Demônios... por toda parte..."* e *"O que fez isso com você?"*).
  - **Laboratório e Final:** `st5/r513.dat:s12[101]` (**`"Você e a Umbrella fizeram a família dele de refém!"`**, restaurando o gatilho da réplica imediata de Wesker em `s12[103]`) e `core[171..172]` (eco dramático na FMV final: *"Esse caso foi estranho demais."* / *"Estranho demais…"*).

### 3. Glossário, Consistência, Puzzles e Gramática

- **Glossário e nomes unificados:**
  - *Diário do Zelador* (`Doc [07]`): alinhado ao glossário canônico com **`"Coceira. Gostoso."`**, `"Coceira coceira"` e `"pegajosa"` (em vez de `"suada"`).
  - `subscr_items[372, 373]`: unificados de `"Radiografia"` para **`"Raio-X"`** (em consistência com `[329, 331]` `"Raio-X de CLARK/GAIL"`).
  - *Esquiva de Emergência* (`Doc [21]`): padronizado `"menu ITEM DE DEFESA"` (em vez de `"OBJ. DE DEFESA"`).
  - Itens e chaves: Lança-foguetes infinito (`subscr_items[98]` → *"Dispara foguetes em sequência contínua."*), **`"Chave Sala de Controle"`** (`subscr_items[311]` e `core[32]`), **`"Carregador de Pistola"`** (`[104]`), **`"Objeto de Pedra e Metal"`** (`[177]`), **`"Cilindro com Eixo"`** (`[339]`), além de ajustes descritivos em `[8, 74, 96, 130, 334]`.
- **Pistas, avisos, gramática e estilo:**
  - Pistas e mecânicas: `core[19]` (`"NÃO SE ABRE EXCETO EM EMERGÊNCIA MÁXIMA"`), `st1/r106.dat:s11[10]` (pista do encaixe vazio), válvulas e comporta do Aquário (`st4/r411.dat:s11[1, 3..5, 19..20, 27, 30..31]`), risco de impacto além de agitação na Cápsula de Combustível (`st5/r50a.dat:s11[10]`, `st5/r50f.dat:s11[0..1]`).
  - Correções gramaticais e de estilo: `st3/r312.dat:s11[1]` (`"Brasão/Brasões encaixado(s)."`), rádio de Brad (`st3/r304.dat:s12[7]` no plural `"Estão me ouvindo?!"`), `st3/r317.dat:s11[1]` (sujeito explícito para a pólvora), `st4/r40d.dat:s11[0]` (`"amontoados"`), `Doc [11]` (clareza de sujeito) e polimentos pontuais em `core`, `subscr_docs` e `st1`–`st5`.
- **Buffers fixos de `subscr/subscr.dat`:** Tabela 1 ocupando **`25.088 / 25.344 bytes`** (256 B livres); Tabela 2 ocupando **`51.360 / 55.360 bytes`** (4.000 B livres).

---

## [v1.0.0] — Revisão Integral + Patch Universal (Discos 1 e 2)

### 1. Erros Críticos de Gameplay, Puzzles e Estabilidade

| Setor / ID | Antes (Tradução Fã) | Original (USA) | Depois (Revisada) |
| :--- | :--- | :--- | :--- |
| **Descarte de Corpos** (`Doc [06]`) | *"2. Destruição dos cadáveres"* | *"2. Destruction of the head"* | **"2. DESTRUIÇÃO DA CABEÇA"** (corrige falso cognato do francês que ocultava a regra contra *Crimson Heads*) |
| **Cápsula de Combustível / Nitro** (`Item [138]`) e **Partitura** (`Item [349]`) | `[138]`: 2ª página truncada após `{RED}` (sem aviso nem `{/C}`); `[349]`: opcodes `{IF:6,81}{BR2:177,ffff}` truncados | `[138]`: alerta de explosão se correr; `[349]`: ramificação de texto | **Aviso de explosão do `[138]` e opcodes `{IF:6,81}{BR2:177,ffff}` do `[349]` restaurados 100%** |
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
- **Diferenciação clara das 4 Máscaras da Morte** (`[341, 343, 345, 347]` após examinar; `[374]` `"Máscara da Morte"` antes de examinar):
  - **"Máscara sem os Três"**, **"Máscara sem Olhos"**, **"Máscara sem Nariz"** e **"Máscara sem Boca"**
- **Desambiguação de itens homônimos:**
  - **"Bateria"** (elevador do pátio) vs. **"Pacote de Baterias"** (munição da arma de choque da Jill)
- **Restauração de opcodes e tipografia:**
  - Opcodes corrompidos em `[126]`, `[138]`, `[285]` e `[349]` restaurados comparando com a ISO USA.
  - Frases iniciadas com `'é'` minúsculo corrigidas para `'É'` maiúsculo (`0x00F6`).

### 3. Documentos, Diários e Manuais (`subscr/subscr.dat` — Tabela 2)

- **Diário do Zelador (`Doc [07]`):** todas as datas em francês (*"9 mai 1998"*, *"11 mai"*, etc.) traduzidas para o português (*"9 de maio de 1998"*...), mantendo o clássico *"Itchy. Tasty."* (padronizado para *"Coceira. Gostoso."* na v1.0.1).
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
