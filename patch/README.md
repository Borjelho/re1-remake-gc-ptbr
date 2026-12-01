# Patch Interno de Assets Gráficos (`re1_ptbr_assets.patch`)

Este diretório armazena os metadados do pacote interno de deltas binários **`re1_ptbr_assets.patch`** ([`assets_meta.json`](assets_meta.json)), usado pelas ferramentas de desenvolvimento ([`../scripts/apply_patch.py`](../scripts/apply_patch.py) e [`../scripts/create_xdelta.py`](../scripts/create_xdelta.py)) junto com os textos em [`../texts/`](../texts/) para gerar as ISOs PT-BR e compilar os patches **`.xdelta`** distribuídos aos jogadores.

> [!NOTE]
> **Jogadores finais não precisam deste arquivo** — basta baixar o `.zip` com os patches `.xdelta` na aba **[Releases](https://github.com/Borjelho/re1-remake-gc-ptbr/releases/latest)** e aplicar com Delta Patcher ou UniPatcher.

## Como obter o arquivo (desenvolvedores / build)

Para manter o repositório Git leve, o binário `re1_ptbr_assets.patch` (`7,91 MB`) **não é versionado no Git** — ele fica anexado na release base `assets-v1`. Para baixá-lo e validar o SHA-256 automaticamente:

```bash
python scripts/apply_patch.py --download-patch
```

## Integridade e Conteúdo

- **Arquivo:** `re1_ptbr_assets.patch`
- **Tamanho:** `8.295.842 bytes` (`7,91 MB`)
- **SHA-256:** `3e2fe39b993ecde55ad8c3716576a0ea9c386a37a440e9d728c8432cb5738edf`
- **Release base:** `assets-v1` (ver [`assets_meta.json`](assets_meta.json))
- **Formato:** `RE1P v1` — deltas diferenciais `XOR + LZMA` com verificação SHA-256 de origem e destino para os 9 componentes não-textuais traduzidos (`main.dol`, `etc/title.dat`, `etc/diedemo.dat`, `etc/disc_chg.dat`, `etc/ending.dat`, `subscr/subopt.dat`, `subscr/subsel.dat`, texturas TPL de `subscr/subscr.dat` e tela do computador ROPLS em `st5/r506.dat`).
- **Aviso Legal:** Este arquivo **não contém nenhum asset proprietário da Capcom em claro** — apenas diferenças binárias (XOR) que exigem a cópia original legítima em inglês para reconstrução.
