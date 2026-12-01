# Como Contribuir

Obrigado pelo interesse em melhorar a tradução PT-BR de **Resident Evil Remake** (*GameCube / `GBIE08`*)! Toda ajuda é bem-vinda — desde apontar um erro de digitação até abrir um Pull Request com correções revisadas.

> [!IMPORTANT]
> **Regra legal inegociável:** nunca envie, anexe ou versione ISOs, ROMs, `.ciso`, `.gcm`, `.dol`, `.dat`, `.tpl` ou qualquer arquivo proprietário da Capcom em Issues ou Pull Requests.

---

## 1. Reportando erros sem programar

Se você encontrou um erro de digitação, concordância, quebra de linha ou tradução estranha jogando:

1. Abra uma **Issue** informando:
   - **Onde aparece** (nome do item, documento, sala/cutscene ou screenshot);
   - **Texto atual** exibido no jogo;
   - **Sugestão de correção** (se possível, explicando o contexto ou comparando com o inglês original).
2. **Dica — Revisor Visual Offline:** se quiser revisar vários textos de uma vez, gere ou abra [`docs/revisao_visual.html`](docs/revisao_visual.html) no navegador (`python scripts/generate_review_viewer.py`). Nele você compara *Original (EN) × Tradução Fã × Versão Atual*, marca entradas com ✅/⚠️/❌, adiciona notas e clica em **Exportar Relatório (.md)** para colar diretamente em uma Issue.

---

## 2. Editando textos via Pull Request

### Onde editar
Todos os 2.140 textos do jogo ficam nos 8 arquivos JSON em [`texts/`](texts/):

| Arquivo | Conteúdo |
| :--- | :--- |
| `texts/core.json` | Mensagens globais, portas, chaves, Memory Card e legendas de FMVs (`etc/core.dat`) |
| `texts/subscr_items.json` | Nomes e descrições de itens, armas, mapas e menus (`subscr/subscr.dat` — Tabela 1) |
| `texts/subscr_docs.json` | Documentos, cartas, diários e manuais (`subscr/subscr.dat` — Tabela 2) |
| `texts/rooms_st1.json` .. `rooms_st5.json` | Exames de cenário, puzzles (Slot 11) e legendas de cutscenes (Slot 12) das 112 salas |

**Regra de ouro do JSON:**
- Edite **apenas** o campo `"text_pt"`.
- **Nunca altere** `id`, `phys_rank`, `shared_with`, `lead_zero`, `terminated`, `orig` nem `trad_fan` — eles controlam a estrutura binária (incluindo o encadeamento de legendas 60Hz e documentos em múltiplas partes) e o histórico de comparação.

---

## 3. Regras técnicas e de estilo

### Referência e fidelidade
- Use sempre o **inglês original (`"orig"`)** como referência de sentido, tom e pistas — não a tradução fã antiga (`"trad_fan"`).
- Mantenha fidelidade ao **Remake de 2002**, não ao RE1 de 1996.
- Preserve a **concordância de gênero** (Jill e Rebecca no feminino; Chris, Barry, Wesker, Richard e Enrico no masculino).
- Preserve pistas de puzzles (login ROPLS `JOHN`/`ADA`, radiografias `CELL`, fórmula do V-JOLT por extenso, 4 Máscaras da Morte distintas).

### Opcodes e tags `{...}`
- Mantenha todos os opcodes estruturais (`{IF:...}`, `{BR1:...}`, `{BR2:...}`, `{VAR:...}`, `{YESNO}`, `{CHOICE}`, `{OPA:...}`, `{OPD:...}`, `{OP10}`–`{OP1A}`) **idênticos ao original e na mesma ordem**.
- Preserve efeitos sonoros `{SE:...}`, posicionamento `{X:...}`, cores `{RED}`/`{GRN}`/`{BLU}`/`{/C}`, pausas `{BTN}` e quebras de página `{PAGE}`.
- No **Slot 12 (legendas)**, preserve os tempos `{W:n}` para não dessincronizar com o áudio.

### Limites visuais e de memória
O validador verifica automaticamente todos os limites abaixo:

| Contexto | Largura máx. (caracteres/linha) | Linhas por página |
| :--- | :---: | :---: |
| `core.json` | 35 | 3 *(9 nas faixas 50–70, 101–117, 181–212)* |
| `subscr_items.json` | 28 | 3 *(4 no id 368)* |
| `subscr_docs.json` | 42 | 11 |
| Salas — Slot 11 | 35 | máx(2, linhas do original); até 3 com `{YESNO}` |
| Salas — Slot 12 | 35 | 3 |

Além disso, `subscr/subscr.dat` possui **buffers fixos** que não podem ser ultrapassados:
- **Tabela 1 (`subscr_items.json`):** máximo de **25.344 bytes**
- **Tabela 2 (`subscr_docs.json`):** máximo de **55.360 bytes**

### Glossário canônico
| Inglês (USA) | PT-BR padrão | Evitar |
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
| Death Mask | Máscara da Morte *(sem os Três / sem Olhos / sem Nariz / sem Boca)* | Máscara sem traços |
| Itchy. Tasty. | Coceira. Gostoso. | — |

---

## 4. Validando suas alterações localmente

### Validação rápida (não precisa de ISOs)
Antes de abrir o Pull Request, rode obrigatoriamente os dois comandos abaixo (Python 3.8+, sem dependências externas):

```bash
python scripts/validate_texts.py
python scripts/deep_linguistic_audit.py
```

Ambos devem terminar com **0 erros** (código de saída `0`).

### Teste completo em emulador/console (opcional, usando suas próprias ISOs Redump USA `GBIE08`)
Se você possui dumps Redump originais USA (`GBIE08` em formato `.iso`), pode compilar as ISOs PT-BR para testar no Dolphin/console e rodar a validação binária ponta a ponta:

```bash
# 1. Gera as ISOs PT-BR (baixa re1_ptbr_assets.patch da release assets-v1 automaticamente na 1ª vez)
python scripts/apply_patch.py --download-patch \
  --disc1 "caminho/Resident Evil (USA) (Disc 1).iso" \
  --disc2 "caminho/Resident Evil (USA) (Disc 2).iso" \
  --out-dir ./patched

# 2. Valida FST, alinhamento 32B, SHA-256 dos assets gráficos, sincronia D1/D2 e todos os textos
python scripts/validate_isos.py \
  --orig-disc1 "caminho/Resident Evil (USA) (Disc 1).iso" \
  --orig-disc2 "caminho/Resident Evil (USA) (Disc 2).iso"
```

---

## 5. Commits e Pull Requests

- Escreva mensagens de commit em **PT-BR** seguindo o padrão *Conventional Commits* (`fix:`, `feat:`, `docs:`, `chore:`).
- Descreva no PR quais trechos foram corrigidos e o motivo (ex.: fidelidade ao original EN, concordância, quebra de linha).
- Não é necessário regenerar `docs/DIFF_COMPLETO.md` ou `docs/revisao_visual.html` em PRs pequenos — os mantenedores atualizam esses arquivos gerados antes das releases.
