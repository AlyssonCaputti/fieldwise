# Design 01 — Dados

## Estrutura

```
pipeline/
  pyproject.toml                  # pacote fieldwise_data, CLI "fieldwise-data"
  config/fields.toml              # talhões (id, nome, lat, lon, região, status)
  src/fieldwise_data/
    config.py                     # FieldCatalog: lê o fields.toml
    domain/
      field.py                    # Field (dataclass imutável)
      provenance.py               # Provenance + InfoType (enum)
      period.py                   # DateRange
    sources/
      base.py                     # DataSource (ABC): fetch() → RawAsset; to_table() → DataFrame
      nasa_power.py               # NasaPowerSource
      registry.py                 # default_sources(): onde uma fonte nova é registrada
      soilgrids.py                # SoilGridsSource (API REST; plano B: WCS da ISRIC, 1 pixel GeoTIFF)
    storage/
      raw_store.py                # RawStore: guarda o bruto em data/raw/<fonte>/ com cache
      table_store.py              # TableStore: grava Parquet e registra a proveniência
      warehouse.py                # Warehouse: views no DuckDB para consulta
    pipeline.py                   # DataPipeline: roda as fontes de um talhão
    cli.py                        # comandos: run, list-fields, show
  tests/
    fixtures/                     # respostas reais gravadas (pequenas)
    unit/  integration/
data/                             # fora do git
  raw/<fonte>/...   processed/<tabela>.parquet   fieldwise.duckdb
```

## Classes principais

```text
Field(id, name, lat, lon, region, status)            # status: "candidato" | "validado"
DateRange(start, end)
InfoType: OBSERVED | DERIVED | FARMER | ESTIMATED | UNKNOWN
Provenance(dataset_id, source, product, version, url, retrieved_at,
           spatial_res, temporal_res, info_type, notes)

DataSource (ABC)
  name: str
  table: str                     # tabela de destino
  cache_key(field, period) -> str   # nome do arquivo bruto no cache
  fetch(field, period) -> RawAsset  # só rede; não grava nada
  to_table(raw, field) -> pd.DataFrame
  provenance(raw) -> Provenance

RawAsset(source, key, content: bytes, url, retrieved_at, metadata)

DataPipeline(sources, raw_store, table_store)
  run(field, period, use_cache=True) -> list[Report]   # erro numa fonte não derruba as outras
  # O cache fica no pipeline: se o RawStore já tem a cache_key, ele não chama fetch().
```

O padrão é **Strategy**: cada fonte é uma classe intercambiável. Fonte nova = classe nova + registro, sem mexer no pipeline.

## Tabelas

**proveniencia:** as colunas são os campos de `Provenance`.

**clima_diario:**

| coluna | tipo | unidade |
|---|---|---|
| field_id | str | — |
| date | date | — |
| t2m, t2m_max, t2m_min, t2m_dew | float | °C |
| precip | float | mm/dia |
| rh2m | float | % |
| ws2m | float | m/s |
| radiation | float | MJ/m²/dia |
| soil_wetness_root | float | 0–1 |
| dataset_id | str | — |

**solo_talhao:**

| coluna | tipo | observação |
|---|---|---|
| field_id | str | |
| property | str | clay, sand, silt, soc, bdod, phh2o, cec |
| depth_top_cm, depth_bottom_cm | int | |
| mean, q05, q95 | float | já convertidos para a unidade convencional |
| unit | str | |
| dataset_id | str | |

## Decisões

- Período padrão do clima: de 1995-01-01 até 3 dias atrás. Os 30 anos dão as probabilidades do motor.
- O POWER é chamado com `community=AG` e a resposta inteira é guardada no bruto.
- Os fatores de conversão do SoilGrids (ex.: argila em g/kg × 10) ficam numa tabela explícita no código.
- **Sem banco de dados nesta etapa:** Parquet + DuckDB bastam. O PostgreSQL entra junto com o app.
- `dataset_id` = `<fonte>/<cache_key>`. É determinístico, então rodar de novo substitui (não duplica) as linhas do talhão e a linha de proveniência.
- **SoilGrids, plano B (mudança de 15/11/2026):** a API REST estava fora do ar. Os VRT em `files.isric.org` têm ~6 MB cada e levam ~75 s por camada (são 7 propriedades × 6 profundidades × 3 estatísticas = 126 camadas), o que fica lento demais. O plano B passou a ser o **WCS da ISRIC** (`maps.isric.org/mapserv`), que devolve um GeoTIFF de 1 pixel (~600 bytes, ~1 s) lido com rasterio. O resultado do WCS é guardado no bruto no mesmo formato JSON da API REST, então há um único parser. O nodata do SoilGrids é −32768.
- O InfoType do POWER (reanálise) e do SoilGrids (modelo de ML) é `ESTIMATED`.
- O Python roda num ambiente isolado em `.venv/` na raiz. Dependências mínimas: requests, pandas, pyarrow, duckdb, pytest e rasterio (exigido pelo plano B do SoilGrids; tem wheel para Python 3.14).

## Rodada 2 (com login no Earthdata) — decisões de 15/11/2026

Testei cada serviço barato antes de escolher. Baixar grânulo inteiro por 30 anos está fora de cogitação: tudo abaixo é recorte no servidor ou leitura parcial.

```
src/fieldwise_data/
  sources/
    earthdata.py      # EarthdataAuth: token de EARTHDATA_TOKEN (env → registro do Windows); sessão com Bearer
    nasadem.py        # NasademSource        → relevo_zonas
    modis_ndvi.py     # ModisNdviSource      → ndvi_talhao (source = "MOD13Q1")
    hls_ndvi.py       # HlsNdviSource        → ndvi_talhao (source = "HLSL30" | "HLSS30")
    smap_l4.py        # SmapL4Source         → umidade_solo
    gpm_imerg.py      # GpmImergSource       → chuva_satelite
  validation/
    field_check.py    # CdlValidator (EUA) e NdviPhenologyValidator (resto do mundo) → comando `validate`
```

**Token:** leio `EARTHDATA_TOKEN` do ambiente; se não houver, no Windows leio a variável de usuário no registro (`HKCU\Environment`). O token nunca vai para log, bruto, proveniência ou arquivo. O `requests` tira o cabeçalho `Authorization` sozinho quando o servidor redireciona para outro host.

**Duas fontes na mesma tabela:** `ndvi_talhao` recebe MODIS e HLS. Por isso o `TableStore.write` passou a trocar só as linhas do talhão **daquela fonte** (o prefixo `<fonte>/` do `dataset_id`). Antes trocava todas as linhas do talhão, e o HLS apagaria o MODIS.

**Cache sem envenenar (revisão da rodada 1):** o pipeline só grava o bruto no `RawStore` depois que `to_table()` deu certo. Resposta HTTP 200 inválida não fica no cache.

### T11 NASADEM → `relevo_zonas`
- Baixo só o(s) tile(s) de 1°×1° (`NASADEM_HGT_<tile>.zip`, 6–9 MB) que cobrem a janela e leio o `.hgt` em memória. O tile **não** vai para o bruto: guardo só o recorte da janela em GeoTIFF int16 (~20 KB). Se a janela cruzar a borda do tile (Iowa está em 42,00° N), junto os tiles vizinhos.
- Janela de análise: `ANALYSIS_HALF_SIZE_M = 1000` (quadrado de 2 km). Leio uma margem extra de `TPI_RADIUS_M = 300` para o TPI não perder as bordas.
- Declive (%) por diferenças centrais, com o tamanho do pixel em metros (1″ ≈ 30,9 m; no eixo x vezes cos(lat)).
- TPI (m) = cota − média das cotas num círculo de 300 m.
- Classes: `frost_prone` = TPI ≤ −2 m (baixada onde o ar frio acumula). `erosion_class` pelo declive (Embrapa): `plano` < 3 %, `suave` 3–8 %, `ondulado` 8–20 %, `forte` ≥ 20 %.
- Void (−32768) vira nulo. InfoType `DERIVED`.

### T12 MODIS + HLS → `ndvi_talhao`
- **MODIS `MOD13Q1` v061** pelo serviço por ponto da ORNL DAAC (`modis.ornl.gov/rst/api/v1`), sem login, de 2000-02-18 até hoje. Ele aceita no máximo 10 datas por pedido e leva ~50 s por pedido; com 6 pedidos em paralelo (8+ dá HTTP 502) são ~25 min por talhão na primeira vez. Bandas: `250m_16_days_NDVI`, `250m_16_days_pixel_reliability`, `250m_16_days_composite_day_of_the_year`. Pixel de 250 m no ponto. Fill: NDVI −3000, as outras −1 → nulo. `date` = dia real da observação (composite day); `composite_start` = início da janela de 16 dias.
- O AppEEARS (que faria isso num pedido só) devolve 403 com o token Bearer, por isso fiquei com a ORNL.
- **HLS `HLSL30`/`HLSS30` v2.0**: só as últimas `HLS_LOOKBACK_DAYS = 3 × 365` dias. Busco no CMR com `cloud_cover ≤ 70 %` e fico com **um** tile MGRS (o que mais aparece), porque o ponto às vezes cai em dois tiles. Leio só uma janela 3×3 pixels (90 m) de `B04`, NIR (`B05` no L30, `B8A` no S30) e `Fmask`. O GDAL repassava o Bearer para o CloudFront e falhava, então eu resolvo o redirecionamento com `requests` e abro a URL assinada no rasterio sem token.
- Pixel limpo = `Fmask & 0b0011_1111 == 0` (sem cirro, nuvem, adjacente, sombra, neve ou água), reflectâncias válidas (≠ −9999). `ndvi` = média do NDVI dos pixels limpos; `clear_pixels` = quantos (0–9). Sem pixel limpo → `ndvi` nulo.
- Colunas: `field_id, date, source, ndvi, pixel_reliability, composite_start, clear_pixels, tile, dataset_id`. InfoType `OBSERVED`.
- Cache: a chave leva o mês do fim do período, então o histórico é baixado de novo no máximo 1 vez por mês.

### T13 SMAP L4 → `umidade_solo`
- `SPL4SMGP` v008 pelo **OPeNDAP do Earthdata Cloud** (`opendap.earthdata.nasa.gov`, DAP4 → NetCDF-4), pedindo só 1 célula de `sm_rootzone`, `sm_surface`, `cell_lat`, `cell_lon` por grânulo (~25 KB, ~1,4 s).
- O Harmony só oferece recorte por caixa (sem série temporal) para esta coleção, e o Giovanni não tem SMAP L4.
- Linha/coluna da célula calculadas na grade EASE-Grid 2.0 de 9 km (EPSG:6933) com constantes, sem baixar os eixos.
- Últimos `SMAP_LOOKBACK_DAYS = 30` dias (o prazo pediu só o valor recente; 90 dias custam ~720 pedidos), os 8 passos de 3 h por dia → média diária (`n_steps` diz quantos entraram). Fill −9999 → nulo. Histórico mais longo: POWER `GWETROOT`. InfoType `ESTIMATED` (modelo com assimilação).
- Colunas: `field_id, date, sm_rootzone, sm_surface (m³/m³), n_steps, cell_lat, cell_lon, dataset_id`.

### T14 GPM IMERG → `chuva_satelite`
- Série por ponto pela **API de séries do Giovanni** (`api.giovanni.earthdata.nasa.gov/timeseries`, Bearer), a mesma que o Harmony usa no `giovanni-time-series-adapter`. 25 anos chegam num CSV de ~190 KB em ~5 s.
- Final (`GPM_3IMERGDF_07_precipitation`) de 2001-01-01 até o fim da coleção no CMR (hoje 2025-09-30). Depois disso, Late (`GPM_3IMERGDL_07_precipitation`) até o fim do período. A coluna `run` diz qual entrou.
- Colunas: `field_id, date, precip (mm/dia), run, dataset_id`. Fill −9999,9 → nulo. InfoType `OBSERVED`.

### T15 Validar o talhão
- Comando `fieldwise-data validate --field <id>`, que só mostra a evidência. Quem muda o `fields.toml` é a pessoa (ou o agente), com a evidência anotada no próprio arquivo.
- **EUA:** USDA CDL via CropScape (`GetCDLValue`, ponto em EPSG:5070) nos anos `CDL_YEARS` (2019–2025). Validado se ≥ 6 de 7 anos forem cultura anual (milho, soja, trigo…).
- **Fora dos EUA:** o MapBiomas não tem API leve (o bucket público devolve 403). Uso a fenologia do MODIS em `ndvi_talhao`: por ano-safra (jul–jun), amplitude do NDVI ≥ 0,3 (tem solo exposto, então não é mata nem pasto perene) e 2 picos ≥ 0,6 (soja + safrinha). Validado se isso acontece em ≥ 3 dos últimos 5 anos-safra.

### Tabelas derivadas (prazo de 15/11)
- `derived.py` roda depois das fontes, sem rede, e grava com InfoType `DERIVED`:
  - `solo_exposto_ano`: por ano, compostos MOD13Q1 confiáveis (`pixel_reliability` 0–1) com NDVI < `BARE_SOIL_NDVI_MAX = 0,35`, × 16 dias → `bare_days`. Colunas: `field_id, year, composites, valid_composites, bare_composites, bare_days, dataset_id`.
  - `relevo_resumo`: `cells, mean_slope_pct, steep_share` (declive ≥ 8 %), `frost_prone_share` (TPI ≤ −2 m), `field_cell_slope_pct, field_cell_tpi_m`.

### Fora desta rodada (prazo)
- `HlsNdviSource` está pronto e testado, mas não registrado. GPM IMERG (T14) e validação (T15) ficaram só com o acesso testado.

### Validação dos talhões (15/11/2026)
- **Iowa:** `validado` (CDL: milho/soja alternando em 7 de 7 anos).
- **Cascavel:** o ponto antigo (−24,86; −53,62) era pixel misto com mata ciliar. O novo ponto (−24,8531; −53,3617, ~14 km a NE) saiu de uma varredura da grade MODIS 17×17 (±2 km) na ORNL: escolhi um pixel cujos 8 vizinhos também têm NDVI < 0,35 duas vezes por ano e pico > 0,75 em 2024 e 2025. `validado`.
- Evidência fica em comentário no `fields.toml` (o `Field` não tem campo de evidência).

### Contrato do export (`terrain`, `field_memory`, `soil_now`)
- `terrain` ← `relevo_resumo`; `field_memory` ← `ndvi_talhao` + `solo_exposto_ano`; `soil_now` ← `umidade_solo`.
- `sm_rootzone` é m³/m³. O `rootzone_wetness` do export é `sm_rootzone ÷ saturação` (Saxton & Rawls do solo do talhão), com teto 1. A umidade inicial do motor usa a mesma conversão (`WaterRetention.wetness_of`).
