# Catálogo de dados — FIELDWISE

> Mantido pela skill `catalogo-dados`. A escolha de quais dados usar é feita pela skill `pesquisa-dados-nasa`.
>
> **Legenda de status:**
> - ✅ verificado em resposta ou arquivo real
> - 🔎 versão confirmada no CMR em 15/11/2026, mas schema ainda vindo da documentação
> - ⚠️ não verificado
>
> **Área de referência:** Cascavel/PR (lat −24,96, lon −53,46).

---

## Escolha para o FIELDWISE (resumo)

| Necessidade do produto | Dado escolhido | Plano B | Por quê |
|---|---|---|---|
| Clima de 30 anos (geada, chuva, ETo) | **NASA POWER** diário | — | Sem login, API simples, desde 1981 |
| Umidade do solo **agora** | **SMAP L4** `SPL4SMGP` (zona radicular) | POWER `GWETROOT` | Inclui a zona das raízes (0–100 cm), 9 km, latência de ~3 dias |
| Histórico do talhão: dias com solo descoberto | **HLS** `HLSL30`+`HLSS30` (NDVI, 30 m) | **MODIS** `MOD13Q1` (250 m, desde 2000) | HLS distingue o talhão; MODIS dá 25 anos para padrões longos |
| Zonas de geada (baixadas) e erosão (declive) | **NASADEM** `NASADEM_HGT` (30 m) | SRTMGL1 | Relevo é estático, e 30 m serve para o talhão |
| Chuva intensa sobre solo exposto | **GPM IMERG** diário | POWER `PRECTOTCORR` | 0,1°, desde 1998 |
| Tendência regional de água | **GRACE/GRACE-FO** mascon | — | Só contexto regional (~300 km) |
| Estresse hídrico e ET em escala fina | ECOSTRESS `ECO_L3T_JET` | MODIS `MOD16A2GF` | Opcional: a revisita é irregular |
| Solo do talhão | **SoilGrids** (ISRIC) + laudo do produtor | Embrapa | API REST, 250 m |
| Validação das janelas | **ZARC** (MAPA) | — | Referência oficial do seguro rural |
| Biomassa | ~~GEDI~~ | — | **Descartado:** mede florestas e serve pouco para lavoura anual. O próprio Resources admite que ele é "mais eficaz em vegetação alta" |
| Rótulos de cultura por ano (equivale ao CDL dos EUA) | **MapBiomas** (classe Soja, 30 m) | — | Escolhe o talhão demo e serve de "gabarito" para a SI da Memória do Talhão |
| Microclima de geada (bônus) | **ECOSTRESS LST noturno** `ECO_L2T_LSTE` (70 m) | NASADEM TPI | O Resources destaca o "microclima no nível do talhão" |
| Clima contínuo (alternativa ao POWER) | GLDAS / ERA5-Land | POWER | Validação cruzada do clima. Opcional |
| Aptidão das culturas da rotação | FAO GAEZ | — | Checagem de sanidade das culturas E0–E2 |

---

## Datasets da NASA

### NASA POWER — API diária por ponto (comunidade AG) ✅
- **Mede:** meteorologia (reanálise MERRA-2) e radiação solar (CERES/GEWEX).
- **Usamos para:** ETo FAO-56, climatologia de geada e déficit, cenários What If.
- **Formato:** JSON/CSV via REST.
- **Resolução:** meteorologia 0,5° × 0,625° (~55 km); solar 1°; diária.
- **Período:** 1981 até ~2 dias atrás.
- **Acesso:** sem login.
- **Schema (JSON):** `properties.parameter.<PARAM>.<AAAAMMDD> = valor`. O valor de "sem dado" (fill) é **−999**.

  | Parâmetro | Unidade | Uso |
  |---|---|---|
  | `T2M`, `T2M_MAX`, `T2M_MIN` | °C | ETo, geada (Tmin), soma térmica |
  | `PRECTOTCORR` | mm/dia | Balanço hídrico, chuva erosiva |
  | `RH2M` | % | ETo |
  | `WS2M` | m/s | ETo |
  | `ALLSKY_SFC_SW_DWN` | MJ/m²/dia (comunidade AG) | ETo |
  | `T2MDEW` | °C | ETo e risco de geada |
  | `GWETTOP` / `GWETROOT` / `GWETPROF` | 0–1 (fração de saturação) | Umidade do solo modelada (plano B do SMAP) |

- **Verificação (15/11/2026):** a consulta de 01/03/2025 em Cascavel retornou `T2M_MIN` = 22,3, `PRECTOTCORR` = 0,11 e `GWETROOT` = 0,65.
- **Ingestão no pipeline ✅ (15/11/2026):** `fieldwise-data run` baixou 1995-01-01 → 2026-11-12 numa requisição só (~1,7 MB, ~2,5 s, API `v2.10.3`) para Cascavel-BR e Iowa-US → tabela `clima_diario` (11.639 dias por talhão). Os últimos dias vêm com −999 (sobretudo `ALLSKY_SFC_SW_DWN`, que atrasa mais), e o pipeline troca por nulo.
- **Armadilha:** temperatura a 2 m não é temperatura de relva. Geada no solo ocorre com Tmin a 2 m em torno de 2–4 °C. Validar o limiar.

### SMAP L4 Superfície e Zona Radicular — `SPL4SMGP` v008 ✅ (15/11/2026)
- **Mede:** umidade do solo por assimilação de dados do satélite SMAP num modelo de superfície.
- **Usamos para:** estado inicial do balanço hídrico no boletim semanal.
- **Formato:** HDF5. **Grade:** EASE-Grid 2.0 global, 9 km (3856 × 1624). **Temporal:** 3-horário.
- **Período:** 31/03/2015 até hoje, com latência de ~2–3 dias.
- **Acesso:** `earthaccess` (exige login no Earthdata). Cada arquivo tem ~140 MB, então baixe só o necessário.
- **Schema (grupo `Geophysical_Data/`):**

  | Variável | Unidade | Observação |
  |---|---|---|
  | `sm_surface` | m³/m³ | 0–5 cm |
  | `sm_rootzone` | m³/m³ | 0–100 cm ← **principal** |
  | `sm_profile` | m³/m³ | superfície até a rocha |
  | `sm_rootzone_wetness` | 0–1 | fração de saturação |
  | `surface_temp`, `soil_temp_layer1` | K | |
  | `precipitation_total_surface_flux` | kg m⁻² s⁻¹ | |

  As coordenadas estão em `cell_lat` e `cell_lon` (raiz do arquivo). Fill = −9999.
- **Verificado em 15/11/2026:** OPeNDAP do Earthdata Cloud (`opendap.earthdata.nasa.gov/collections/C3480440870-NSIDC_CPRD/granules/<GranuleUR>.dap.nc4?dap4.ce=/Geophysical_Data/sm_rootzone[1153][1353];...`) devolve 1 célula em NetCDF-4 (~25 KB, ~1,4 s). O `GranuleUR` traz um sufixo depois de `.h5` (ex.: `..._001.h5_u9loH5HD`). Grade x/y em EPSG:6933, célula 9008,055 m; Cascavel (talhão em −24,8531/−53,3617) = linha 1153, coluna 1356, recalculada em 15/11/2026 por EPSG:6933 a partir da célula anterior 1153/1353 (`cell_lat` −24,868, `cell_lon` −53,636), a confirmar no `cell_lat`/`cell_lon` do próximo download. Unidade `m3 m-3`, `_FillValue` −9999. A saída `.dap.csv` sai vazia para arrays 2D e pedir `cell_lat` e `cell_lon` juntos inteiros dá erro 500 (dimensão). Harmony só recorta por caixa. → tabela `umidade_solo`.
- **Armadilha:** 9 km cobre dezenas de talhões. Dizer "umidade da região", nunca "do seu talhão".

### SMAP L3 Enhanced — `SPL3SMP_E` v006 🔎 (alternativa)
- Diário, 9 km, só superfície (0–5 cm). Grupos `Soil_Moisture_Retrieval_Data_AM` e `_PM`, variável `soil_moisture` (cm³/cm³) e `retrieval_qual_flag`.
- É observação mais "pura" que o L4, mas tem falhas entre passagens e não mede a zona radicular. Fica como referência para comparar satélite com modelo.

### GPM IMERG Final diário — `GPM_3IMERGDF` v07 ✅ acesso (15/11/2026), ingestão pendente
- **Mede:** precipitação combinando satélites de micro-ondas e infravermelho.
- **Usamos para:** chuva erosiva sobre solo exposto e comparação com o pluviômetro do produtor.
- **Formato:** NetCDF4. **Grade:** 0,1° (3600 × 1800). **Temporal:** diário.
- **Período:** 1998 até hoje. O Final tem latência de ~3,5 meses. Para dados recentes use o Late (`GPM_3IMERGDL`, ~14 h).
- **Acesso:** `earthaccess` (login).
- **Schema:**

  | Variável | Unidade | Observação |
  |---|---|---|
  | `precipitation` | mm/dia | Principal |
  | `precipitation_cnt` | — | Nº de amostras válidas |
  | `MWprecipitation` | mm/dia | Só micro-ondas |
  | `randomError` | mm/dia | **Incerteza** (útil para a rastreabilidade) |
  | `probabilityLiquidPrecipitation` | % | |

  Dimensões: `time`, `lon`, `lat`.
- **Verificado em 15/11/2026:** o Final V07 **termina em 2025-09-30** no CMR; o Late (`GPM_3IMERGDL`, V07B/V07C) vai até ontem. A API `https://api.giovanni.earthdata.nasa.gov/timeseries?data=GPM_3IMERGDF_07_precipitation&location=[lat,lon]&time=ini/fim` (Bearer) devolve a série por ponto em CSV: 2001→2025-09 em ~5 s e 190 KB, `undef` −9999,9, célula 0,1° (Cascavel: −24,85/−53,65). O mesmo serviço está no Harmony como `giovanni-time-series-adapter` (EDR `position`), mas o link do resultado exige login por navegador. A `timeseries.cgi` do hydro1 (data rods) não tem IMERG.

### HLS Landsat e Sentinel-2 — `HLSL30` e `HLSS30` v2.0 ✅ (15/11/2026)
- **Mede:** reflectância de superfície harmonizada entre Landsat 8/9 e Sentinel-2A/B/C.
- **Usamos para:** NDVI do talhão, detecção de solo descoberto e fases da cultura (o componente de SI).
- **Formato:** um Cloud-Optimized GeoTIFF por banda, em tiles MGRS de 109,8 km. **Resolução:** 30 m.
- **Revisita:** combinada de ~2–3 dias, menos quando há nuvem.
- **Período:** L30 desde 2013; S30 desde 11/2015.
- **Acesso:** `earthaccess` (login). Dá para ler só o recorte do talhão por HTTP, sem baixar o tile inteiro.
- **Schema:**

  | Banda | L30 | S30 | Uso |
  |---|---|---|---|
  | Vermelho | `B04` | `B04` | NDVI |
  | NIR | `B05` | **`B8A`** | NDVI |
  | SWIR1/2 | `B06`/`B07` | `B11`/`B12` | Índice de palha (resíduo) |
  | Máscara | `Fmask` | `Fmask` | Bits: cirrus, nuvem, adjacente, sombra, neve, água, aerossol |

  Escala da reflectância = 0,0001. Fill = −9999.
  NDVI = (NIR − Vermelho) / (NIR + Vermelho).
- **Armadilha:** a banda NIR **muda de nome** entre L30 e S30. Filtre sempre pela Fmask antes de calcular o NDVI.
- **Verificado em 15/11/2026:** COGs int16 em UTM (Cascavel: EPSG:32621, tiles `21JZN` e `22JBT` se sobrepõem), escala 0,0001, nodata −9999; Fmask uint8 com nodata 255 (valor típico limpo = 64, aerossol baixo). URL: `data.lpdaac.earthdatacloud.nasa.gov/lp-prod-protected/HLSS30.020/<id>/<id>.B8A.tif`. Alguns grânulos novos vêm no CMR **sem** os links de dados; monto a URL pelo `GranuleUR`. O GDAL com `GDAL_HTTP_BEARER` falha (repassa o token ao CloudFront); resolver o 303 com `requests` e abrir a URL assinada funciona (~2,5 s por banda para uma janela 3×3). Cascavel tem ~480 cenas com nuvem ≤ 70 % em 3 anos (L30 + S30, 1 tile só ≈ metade). Fonte pronta (`HlsNdviSource`), ainda não registrada.

### MODIS Índices de Vegetação — `MOD13Q1` v061 ✅ (15/11/2026)
- **Usamos para:** histórico longo (25 anos) de solo descoberto e estresse da vegetação. É o plano B do HLS.
- **Formato:** HDF4-EOS, projeção sinusoidal. Cascavel fica no tile **h13v11** ✅.
- **Resolução:** 250 m, composições de 16 dias. **Período:** desde 02/2000.
- **Schema:**

  | Camada (SDS) | Escala | Observação |
  |---|---|---|
  | `250m 16 days NDVI`, `250m 16 days EVI` | 0,0001 | |
  | `250m 16 days pixel reliability` | — | 0 = bom |
  | `250m 16 days composite day of the year` | — | Data real da observação dentro da janela |
  | `250m 16 days VI Quality` | — | Bits de qualidade |

- **Verificado em 15/11/2026 (serviço por ponto da ORNL, sem login):** `https://modis.ornl.gov/rst/api/v1/MOD13Q1/subset?latitude=..&longitude=..&band=250m_16_days_NDVI&startDate=A2024001&endDate=A2024140&kmAboveBelow=0&kmLeftRight=0`. Nomes das bandas com `_`: `250m_16_days_NDVI` (fill −3000, escala 0,0001), `250m_16_days_pixel_reliability` (fill −1), `250m_16_days_composite_day_of_the_year` (fill −1). Máximo de **10 datas por pedido**, ~50 s cada; com 12 em paralelo dá HTTP 502. 614 compostos de 2000-02-18 a 2026-10-16. Cascavel 01/01/2024: NDVI 0,8656, confiabilidade 0. → tabela `ndvi_talhao` e `solo_exposto_ano`. O AppEEARS devolve 403 com o token Bearer.

### MODIS Evapotranspiração — `MOD16A2GF` v061 🔎 (opcional)
- 500 m, 8 dias, desde 2000. Camadas `ET_500m` e `PET_500m` (kg/m²/8 dias, escala 0,1) e `ET_QC`.
- **Usamos para:** comparar a nossa ETc FAO-56 com a ET observada.

### ECOSTRESS ET — `ECO_L3T_JET` v002/v003 🔎 (opcional)
- **Formato:** COG em tiles MGRS. **Resolução:** 70 m. **Período:** desde 07/2018.
- **Revisita:** irregular, porque o sensor está na órbita da ISS.
- **Camadas:** ET instantânea e diária, com incerteza. ⚠️ Os nomes exatos das camadas precisam ser verificados num arquivo real.
- **Armadilha:** poucas cenas sem nuvem na janela de fevereiro a abril. Não depender dele na demo.

### GRACE/GRACE-FO Mascon JPL — `TELLUS_GRAC-GRFO_MASCON_CRI_GRID_RL06.3_V4` 🔎
- **Mede:** anomalia de armazenamento total de água (equivalente em altura de água).
- **Formato:** NetCDF. **Grade:** 0,5°, mas a resolução real é de mascons de ~3° (~300 km). **Temporal:** mensal.
- **Período:** desde 2002, com lacuna entre 2017 e 2018.
- **Schema:** `lwe_thickness` (cm, anomalia em relação à média 2004–2009) e `uncertainty`. O `scale_factor` (CRI) vem em um arquivo separado.
- **Usamos para:** só uma camada de contexto regional ("a água da sua região está caindo?").

### NASADEM — `NASADEM_HGT` v001 ✅ (15/11/2026)
- **Formato:** tiles de 1° × 1° em zip com arquivo `.hgt` (int16, metros). **Resolução:** 1″ (~30 m). Data de referência: 2000.
- **Usamos para:**
  - **declive**, que indica risco de erosão;
  - **TPI (posição relativa no relevo)**, que indica baixadas onde o ar frio acumula e há risco de geada.
- **Verificado em 15/11/2026:** `data.lpdaac.earthdatacloud.nasa.gov/lp-prod-protected/NASADEM_HGT.001/NASADEM_HGT_s25w054/NASADEM_HGT_s25w054.zip` (9,1 MB; Iowa `n42w094` 5,8 MB). O zip tem `s25w054.hgt` (3601 × 3601 int16, void −32768), `.num` e `.swb`. Tile que não existe (mar) → HTTP 404. Iowa (42,00° N) fica na borda entre `n41w094` e `n42w094`. → tabelas `relevo_zonas` e `relevo_resumo`.

### GEDI L4A/L4B Biomassa — descartado
- `GEDI_L4A_AGB_Density_V2_1_2056` (pontos de 25 m) e `GEDI_L4B_Gridded_Biomass_V2_1_2299` (1 km), de 2019 a 2023.
- Mede biomassa lenhosa e tem amostragem esparsa. Pouco útil para soja e milho. Citar no pitch como avaliado e descartado.

---

## Dados complementares (não NASA)

| Fonte | Schema principal | Acesso | Status |
|---|---|---|---|
| SoilGrids 2.0 (ISRIC) | Propriedades `clay`, `sand`, `silt` (g/kg; ÷10 = %), `soc` (dg/kg; ÷10 = g/kg), `bdod` (cg/cm³; ÷100 = g/cm³), `phh2o` (pH ×10), `cec` (mmol(c)/kg; ÷10 = cmol(c)/kg). Camadas de profundidade 0–5, 5–15, 15–30, 30–60, 60–100 e 100–200 cm, com média e quantis Q0.05/Q0.95. Nodata = −32768 | API REST por ponto; plano B: WCS `maps.isric.org/mapserv` (GeoTIFF de 1 pixel) | ✅ 15/11/2026: a REST deu timeout, e o WCS trouxe as 126 camadas em ~12 s por talhão → `solo_talhao`. Cascavel 0–5 cm: argila 54,2 %, pH 5,5, SOC 48,4 g/kg |
| ZARC (MAPA/Embrapa) | Janelas de plantio por município, cultura, tipo de solo e ciclo, com risco de 20/30/40% | Portal / painel | ⚠️ |
| Laudo de solo do produtor | Argila %, MO %, pH, P, K, V% | Digitado | — |
| Pluviômetro do produtor | mm/dia | WhatsApp | — |

## Recursos oficiais (aba Resources) → o que usamos no Brasil

A aba Resources é muito focada nos EUA: das 22 fontes, 13 cobrem só os EUA. Para cada uma, usamos o equivalente brasileiro. ⚠️ = equivalente ainda não verificado.

| Recurso oficial | Cobre o Brasil? | O que usamos | Status |
|---|---|---|---|
| SMAP, GPM/IMERG, Landsat, MODIS/VIIRS, POWER, SRTM, ECOSTRESS, GEDI | Sim (global) | O próprio dado. O VIIRS (`VNP13`) é a continuação do MODIS | ver seções acima |
| NLDAS / **GLDAS** | Só o GLDAS | GLDAS Noah (0,25°) como validação opcional | ⚠️ |
| **Sentinel-2** (ESA) | Sim | Já está dentro do HLS S30 | 🔎 |
| **ERA5** (ECMWF) | Sim | ERA5-Land (0,1°), opcional. Exige conta no Copernicus CDS | ⚠️ |
| FAO **GAEZ** | Sim | Aptidão das culturas | ⚠️ |
| CDL / CropScape, NLCD, NAIP | Não | **MapBiomas** (uso do solo anual de 30 m, com classe Soja) | CDL ✅ 15/11: `GetCDLValue` (ponto em EPSG:5070) responde em ~5 s; Iowa = milho/soja alternados 2019–2025. MapBiomas ⚠️: o bucket público `mapbiomas-public` devolve 403 |
| SSURGO/STATSGO2, Web Soil Survey | Não | SoilGrids + Embrapa + laudo do produtor | ⚠️ |
| PRISM | Não | POWER + estações do INMET | ⚠️ |
| **CoCoRaHS** (rede de pluviômetros de voluntários) | Não | **Pluviômetro do produtor via WhatsApp**, que é o nosso módulo Pluviômetro × Satélite | — |
| NASS QuickStats | Não | IBGE PAM (produtividade por município) | ⚠️ |
| AMS Market News | Não | CEPEA / CONAB (preços) | ⚠️ |
| NWIS | Não | ANA HidroWeb | Fora do MVP |
| OpenET, LANDFIRE | Não | — | Fora do MVP |
| USDA Ag Data Commons | Parcial | Literatura agronômica (Kc, ciclos) | — |

## Pendências
- [x] Aba Resources do desafio → `docs/desafio/recursos.md` (colada em 15/11/2026).
- [ ] Baixar 1 arquivo de cada dataset 🔎 e marcar ✅ (precisa de login no Earthdata).
- [x] Confirmar o tile MODIS (h13v11) e o tile MGRS do HLS (21JZN, com 22JBT sobreposto) de Cascavel.
- [ ] Ingerir GPM IMERG (`chuva_satelite`) e registrar o HLS no pipeline.
