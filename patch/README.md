# Patch de Assets Gráficos e Código (`re1_ptbr_assets.patch`)

Este diretório armazena os metadados do pacote de deltas binários **`re1_ptbr_assets.patch`** ([`assets_meta.json`](assets_meta.json)), utilizado pelo script [`../scripts/apply_patch.py`](../scripts/apply_patch.py) em conjunto com os textos revisados em [`../texts/`](../texts/) para converter as ISOs originais em inglês (**USA / `GBIE08`**) dos Discos 1 e 2 em ISOs completas em Português do Brasil (PT-BR).

> [!IMPORTANT]
> Para manter o repositório Git leve, o arquivo binário `re1_ptbr_assets.patch` (`7,91 MB`) **não é versionado no Git** — ele é distribuído pela aba **Releases** do GitHub e empacotado automaticamente pelo workflow [`.github/workflows/release.yml`](../.github/workflows/release.yml).

## Como obter o arquivo

- **Pacote completo (usuário final):** baixe o `.zip` mais recente na aba **Releases** (já inclui `patch/re1_ptbr_assets.patch`, scripts e textos).
- **Via Git / desenvolvedor:** rode o patcher com `--download-patch` para baixar e validar o SHA-256 automaticamente:
  ```bash
  python scripts/apply_patch.py --download-patch
  ```
  Ou baixe `re1_ptbr_assets.patch` manualmente da release `assets-v1` (ou da release mais recente) e salve nesta pasta (`patch/re1_ptbr_assets.patch`).

## Integridade e Conteúdo

- **Arquivo:** `re1_ptbr_assets.patch`
- **Tamanho:** `8.295.842 bytes` (`7,91 MB`)
- **SHA-256:** `3e2fe39b993ecde55ad8c3716576a0ea9c386a37a440e9d728c8432cb5738edf`
- **Release base:** `assets-v1` (ver [`assets_meta.json`](assets_meta.json))
- **Formato:** `RE1P v1` — deltas diferenciais `XOR + LZMA` com verificação SHA-256 de origem e destino para os 9 componentes não-textuais traduzidos (`main.dol`, `etc/title.dat`, `etc/diedemo.dat`, `etc/disc_chg.dat`, `etc/ending.dat`, `subscr/subopt.dat`, `subscr/subsel.dat`, texturas TPL de `subscr/subscr.dat` e tela do computador ROPLS em `st5/r506.dat`).
- **Compatibilidade:** Funciona diretamente sobre qualquer dump íntegro da versão **USA (`GBIE08`)** — tanto **Redump `.iso`/`.gcm`** quanto **`.ciso`** (ambos os discos).

> [!NOTE]
> Este arquivo **não contém nenhum asset proprietário da Capcom em claro** — apenas diferenças binárias (XOR) que exigem a cópia original legítima em inglês para reconstrução.
