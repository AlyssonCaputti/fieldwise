# fieldwise-data — etapa 1 (Dados)

Com **1 comando**, eu baixo e organizo os dados de um talhão em tabelas Parquet limpas e rastreáveis, prontas para o motor.

Spec, design e tasks: [`docs/sdd/01-dados/`](../docs/sdd/01-dados/). Schemas: [`docs/dados/catalogo_dados.md`](../docs/dados/catalogo_dados.md).

## O que sai

| Tabela | Fonte | Conteúdo |
|---|---|---|
| `clima_diario` | NASA POWER (comunidade AG) | 1 linha por dia, de 1995-01-01 até 3 dias atrás: temperaturas (°C), chuva (mm/dia), UR (%), vento (m/s), radiação (MJ/m²/dia), umidade da zona radicular (0–1) |
| `solo_talhao` | ISRIC SoilGrids 2.0 | 7 propriedades × 6 profundidades, com média, Q0.05 e Q0.95 em unidade convencional (%, g/kg, g/cm³, pH, cmol(c)/kg) |
| `relevo_zonas` | NASADEM (LP DAAC, login) | 1 linha por célula de 30 m num quadrado de 2 km: cota (m), declive (%), TPI (m), `frost_prone` (TPI ≤ −2 m) e `erosion_class` |
| `relevo_resumo` | calculada de `relevo_zonas` | parcela de baixada, parcela com declive ≥ 8 %, declive médio |
| `ndvi_talhao` | MODIS MOD13Q1 (ORNL, sem login) | NDVI de 250 m a cada 16 dias desde 2000, com `pixel_reliability` e o dia real do composto. Coluna `source` (o HLS entra aqui depois) |
| `solo_exposto_ano` | calculada de `ndvi_talhao` | dias de solo exposto por ano (NDVI < 0,35 em compostos confiáveis × 16 dias) |
| `umidade_solo` | SMAP L4 `SPL4SMGP` (OPeNDAP, login) | média diária dos últimos 30 dias de `sm_rootzone` e `sm_surface` (m³/m³) na célula de 9 km |
| `proveniencia` | — | Uma ficha por `dataset_id`: fonte, versão, URL, data do download, resolução e tipo de informação |

Toda linha tem `dataset_id`, que aponta para a `proveniencia`. "Sem dado" (−999, −9999, −32768) vira nulo.

```
data/                          # na raiz do repositório, fora do git
  raw/<fonte>/<chave>          # resposta bruta + <chave>.meta.json (URL e data do download)
  processed/<tabela>.parquet
  fieldwise.duckdb             # views sobre os Parquet, pra consultar com SQL
```

## Login no Earthdata

NASADEM e SMAP pedem o token do Earthdata na variável **`EARTHDATA_TOKEN`** (no Windows eu também leio a variável de usuário no registro). O token vai só no cabeçalho `Authorization: Bearer`, nunca em log, bruto ou proveniência.

## Quanto demora

- MODIS (ORNL): ~25 min por talhão na primeira vez (o serviço aceita 10 datas por pedido e leva ~50 s cada). Depois vem do cache, renovado 1 vez por mês.
- NASADEM: ~10 s (baixo o tile de 6–9 MB em memória e guardo só o recorte de ~6 KB).
- SMAP L4: ~1 min (240 pedidos pequenos ao OPeNDAP).

## Setup

Na raiz do repositório (Windows, Git Bash):

```bash
python -m venv .venv                                   # só se ainda não existir
.venv/Scripts/python -m pip install -e "pipeline[dev]"
```

## Como rodar

```bash
.venv/Scripts/fieldwise-data list-fields                  # talhões do config
.venv/Scripts/fieldwise-data run --field cascavel-br      # recria as tabelas do talhão
.venv/Scripts/fieldwise-data run --field iowa-us --no-cache   # baixa o bruto de novo
.venv/Scripts/fieldwise-data show --field cascavel-br     # amostra + proveniência
```

- `run` é idempotente: rodar de novo troca as linhas do talhão, não duplica, e usa o bruto do cache.
- Uma fonte que falha não derruba as outras. O comando sai com código 1 e mostra qual falhou.
- `--start` / `--end` (AAAA-MM-DD) mudam o período do clima.
- Talhão novo: adicione um bloco `[[field]]` em [`config/fields.toml`](config/fields.toml).
- Fonte nova: crie uma classe que herda de `DataSource` e registre em `sources/registry.py`.

### SoilGrids: plano B

A API REST (`rest.isric.org`) estava fora do ar em 15/11/2026. Ela é chamada com timeout de 10 s. Se falhar, eu leio cada camada pelo **WCS da ISRIC** (`maps.isric.org`), que devolve um GeoTIFF de 1 pixel. São 126 pedidos pequenos (~12 s por talhão). O bruto é guardado no mesmo formato JSON da REST, e a `proveniencia` registra qual caminho foi usado.

## Como testar

```bash
.venv/Scripts/python -m pytest pipeline -q              # unitários, sem internet (padrão)
.venv/Scripts/python -m pytest pipeline -m network -q   # integração: baixa os 2 talhões de verdade (~1 min)
.venv/Scripts/ruff check pipeline && .venv/Scripts/ruff format --check pipeline
```

Os testes unitários usam respostas reais gravadas em `tests/fixtures/`:

- `power_cascavel_20261108_20261114.json`: 7 dias do POWER, já com −999 de verdade nos últimos dias.
- `soilgrids_wcs_clay_0-5cm_mean_cascavel.tif`: GeoTIFF de 1 pixel do WCS.
- `soilgrids_cascavel_wcs.json`: o bruto de Cascavel montado pelo plano B. A REST estava fora do ar, então o formato segue a documentação dela, mas os valores são reais.
