# Tasks 01 — Dados

Marque `[x]` só com o teste passando.

## Rodada 1 (sem login)

- [x] T1 `pipeline/pyproject.toml`, `.gitignore` (data/, .venv/), ruff e pytest configurados
- [x] T2 `domain/`: Field, DateRange, InfoType e Provenance, com testes
- [x] T3 `config/fields.toml` + leitor (Cascavel-BR e Iowa-US como `candidato`), com teste
- [x] T4 `storage/`: RawStore (cache por chave), TableStore (Parquet + proveniência) e Warehouse (DuckDB), com testes
- [x] T5 `sources/base.py`: DataSource (ABC) + RawAsset
- [x] T6 `NasaPowerSource`: fetch + to_table + fill → nulo, com teste usando fixture real gravada
- [x] T7 `SoilGridsSource`: API REST com plano B, com teste usando fixture
- [x] T8 `DataPipeline` + CLI (`run`, `list-fields`, `show`), em que erro numa fonte não derruba as outras, com teste
- [x] T9 Teste de integração `network` rodando os 2 talhões de verdade
- [x] T10 Atualizar o catálogo de dados (POWER e SoilGrids ✅) e o README do pipeline

## Rodada 2 (com login no Earthdata)

- [x] T11 NASADEM → relevo_zonas (+ resumo `relevo_resumo`: parcela de baixada, de declive forte e declive médio)
- [x] T12a MODIS MOD13Q1 (ORNL) → ndvi_talhao (+ `solo_exposto_ano`: dias de solo exposto por ano)
- [ ] T12b HLS → ndvi_talhao: `HlsNdviSource` pronto e com testes unitários, mas **fora do `default_sources()`** até rodar o histórico real (prazo de 15/11)
- [x] T13 SMAP L4 → umidade_solo (últimos 30 dias, média diária)
- [ ] T14 GPM IMERG → chuva_satelite — **pendente** (prazo). Acesso testado: API de séries do Giovanni devolve 2001→2025-09-30 (Final) num CSV de 190 KB; Late cobre depois disso
- [x] T15 Mapa de culturas → validar talhão. **Iowa:** USDA CDL = milho/soja alternados em 7 de 7 anos (2019–2025) no ponto → `validado`. **Cascavel:** o ponto antigo (−24,86; −53,62) era pixel misto com mata ciliar (NDVI nunca < 0,47, TPI −7 m). Movi para −24,8531; −53,3617 (~14 km a NE da cidade): o pixel e os 8 vizinhos têm NDVI < 0,35 duas vezes por ano e pico > 0,75 em 2024 e 2025 → `validado`. MapBiomas segue sem API leve. Evidência anotada em `pipeline/config/fields.toml`

## Revisão da rodada 1 (15/11)

- [x] Cache não guarda bruto que não virou tabela (teste `test_invalid_answer_is_not_cached`)
- [x] SoilGrids: REST com 200 mas corpo inválido cai no WCS (teste)
- [x] `fields.toml`: id repetido e chave faltando dão `ValueError` claro; o CLI mostra sem traceback (testes)
- [ ] Fixture real da REST do SoilGrids (a API segue fora do ar)
