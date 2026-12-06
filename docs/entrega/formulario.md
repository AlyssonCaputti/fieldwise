# Formulário de entrega: textos prontos para colar

Os textos dos campos estão em inglês, porque os jurados são internacionais. Sem traços e sem promessas que o app não cumpre. Troque os trechos entre colchetes.

## Project Name
FIELDWISE

(O campo hoje mostra "Project competitive programmers". Apague e escreva FIELDWISE.)

## Summary (50 a 200 palavras, máximo 1500 caracteres)

```
After a main harvest, a farmer has only a few weeks to decide what comes next: a second cash crop, a soil cover crop, or leaving the field bare. FIELDWISE answers one practical question: until which date does the current plan still hold, and what is the best option after that date? We run 30 years of NASA POWER daily climate, SoilGrids soil data and crop parameters through a transparent rule based engine. It scores each option for water stress, frost or heat risk, soil cover and pest cycle break, weighted by the farmer's priority: less risk, soil health or income. The farmer sees one date and one crop, compared with their current rotation. An analyst tab shows maps, MODIS NDVI field history, terrain, soil moisture and the source of every number. It is designed to be global: each region is a profile file. Today it has two regions, Cascavel in Brazil and Iowa in the USA. It supports decisions and does not replace local agronomists.
```

## Project Demonstration (vídeo de no máximo 30 segundos OU até 7 slides)

Link: [cole aqui o link público do vídeo, por exemplo YouTube como "não listado"]

Roteiro de 30 segundos para gravar a tela (cerca de 60 palavras, fale devagar):

| Tempo | Na tela | Fala (em inglês ou português) |
|---|---|---|
| 0 a 5 s | App aberto em Cascavel | "After harvest, farmers have weeks to decide what to plant next." |
| 5 a 15 s | Arrastar a data de colheita, prioridade Renda | "FIELDWISE shows until which date the plan still works: corn until March 2, then oat and radish." |
| 15 a 22 s | Mostrar o cartão "Sua rotação atual" e depois trocar para Iowa | "It compares with the current rotation, and the same engine runs in Iowa." |
| 22 a 30 s | Aba Analista com o mapa | "Built on NASA POWER, MODIS, NASADEM and SMAP. Decision support, not a replacement for agronomists." |

Regras de gravação: use português na interface (a aba Analista ainda mistura idiomas em inglês e espanhol), cenário Normal e o caminho seguro do roteiro. Não passe de 30 segundos.

## Project (link público do projeto)

https://github.com/AlyssonCaputti/fieldwise

## Project Details

```
WHAT IT DOES
FIELDWISE is a decision support tool for the window right after a main harvest. For a field and a harvest date, it returns the "turning point": the last harvest date for which the current plan still wins, and the best option after it. It compares at least three rotation strategies, including the farmer's current one, and explains each with the reason, the evidence, benefits, information gaps and risks that need local review.

HOW IT WORKS
1. Climate: 30 years of daily NASA POWER data (about 55 km grid) feed a FAO 56 Penman Monteith evapotranspiration and a daily soil water balance.
2. Soil: SoilGrids 2.0 texture is converted to plant available water (Saxton and Rawls 2006).
3. For every possible sowing date and every historical year, the engine counts water deficit, frost or heat during the sensitive stage, soil cover days, residue and nitrogen, and whether the option breaks the key pest cycle. The result is shown as "x of 32 years", not as a prediction.
4. Scores are weighted by the farmer's priority (less risk, soil health, income). The turning point is where the leading option changes.
5. Scenarios: normal climate or 15% less rain.
6. Analyst tab: map with NASA GIBS layers (MODIS NDVI, SMAP soil moisture), MODIS NDVI history since 2000 with bare soil days per year, NASADEM terrain summary (share of low frost prone and steep area), SMAP soil moisture now, and the data source and type (observed, derived, estimated) of each number.

REGIONS
The engine has no region specific code. Each region is a profile file with crops, options, thresholds and key pest. Today there are two: Cascavel (Parana, Brazil: soybean followed by second crop corn, corn with brachiaria, wheat, oat and radish) and Boone County (Iowa, USA: corn and soybean followed by cereal rye cover, winter wheat or fallow). Both field points were checked as real cropland: by MODIS NDVI phenology in Brazil and by USDA Cropland Data Layer in Iowa.

LIMITS, STATED HONESTLY
1. Crop parameters and thresholds are marked "to validate" by agronomists.
2. NASA POWER is coarse and smooths cold nights, so frost risk in low spots is underestimated. The 30 m NASADEM terrain is shown but does not yet change the frost calculation.
3. SMAP soil moisture is displayed but not yet used in the calculation. The engine uses the POWER root zone wetness.
4. The turning point in Cascavel was compared only with the 2019 ZARC (Brazilian agricultural climate risk zoning) and comes about 10 days later.
5. Bare soil days come from a fixed, transparent rule on MODIS NDVI (below 0.35 in 16 day composites), not from a learned model.
6. Economic margins are reference values, not local prices.
7. The WhatsApp message is a preview inside the app. A real bot is future work.
8. Not built yet: Landsat or HLS 30 m, GPM rain, ECOSTRESS, GRACE, farmer rain gauge comparison, the +2 C scenario (removed until planting date limits are fixed).

TOOLS
Python (pandas, DuckDB, rasterio, pytest, ruff) for data and engine, 158 automated tests. Next.js, React, TypeScript, Tailwind, Recharts and MapLibre GL for the app, 28 tests. Data is pre calculated, so the app needs no server API.

IMPACT AND CREATIVITY
The tool turns 30 years of satellite and reanalysis data into one date a farmer can act on, instead of a dashboard. The turning point format is simple for farmers and gives analysts a way to test how sensitive a recommendation is to priorities and dry years.

USE OF SUPER INTELLIGENCE (SI)
Code, data pipeline, tests, documentation and text of this submission were written with the assistance of Claude (Anthropic), a large language model, under the direction and review of the team. SI assistance is also acknowledged in the README and in the project documentation. No images or videos were generated by SI. The app icons are hand coded SVG paths created with code assistance.
```

## Use of Super Intelligence (SI)

Marque **todas** as opções que se aplicam, ou seja, as que falam de **código**, **dados** e **texto**. Não marque "I did not use SI": isso não é verdade para este projeto e a regra do evento exige declarar. Não marque imagens ou vídeos, porque não geramos nenhum.

Declare também no repositório. O README da raiz já traz a declaração.

## NASA Data (Link Text e Link Url, uma linha por recurso)

| Link Text | Link Url |
|---|---|
| NASA POWER Agroclimatology | https://power.larc.nasa.gov/ |
| SMAP L4 Soil Moisture SPL4SMGP (NSIDC) | https://nsidc.org/data/spl4smgp/versions/8 |
| MODIS Terra Vegetation Indices MOD13Q1 (LP DAAC) | https://lpdaac.usgs.gov/products/mod13q1v061/ |
| NASADEM Digital Elevation Model (LP DAAC) | https://lpdaac.usgs.gov/products/nasadem_hgtv001/ |
| NASA GIBS (map layers: MODIS NDVI, SMAP) | https://nasa-gibs.github.io/gibs-api-docs/ |
| ORNL DAAC MODIS Web Service | https://modis.ornl.gov/data/modis_webservice.html |
| NASA Earthdata CMR (data search) | https://cmr.earthdata.nasa.gov/search |

Confira se cada link abre antes de enviar. Se algum não abrir, use a página inicial https://www.earthdata.nasa.gov/.

## Space Agency Partner & Other Data (Link Text e Link Url)

| Link Text | Link Url |
|---|---|
| SoilGrids 2.0 (ISRIC) soil properties | https://www.isric.org/explore/soilgrids |
| USDA Cropland Data Layer (CropScape) | https://nassgeodata.gmu.edu/CropScape/ |
| ZARC agricultural climate risk zoning (MAPA, Brazil) | https://www.gov.br/agricultura/pt-br/assuntos/riscos-seguro/programa-nacional-de-zoneamento-agricola-de-risco-climatico |
| FAO Irrigation and Drainage Paper 56 (crop evapotranspiration) | https://www.fao.org/4/x0490e/x0490e00.htm |
| Saxton and Rawls 2006 soil water characteristics | https://doi.org/10.2136/sssaj2005.0117 |
| Esri World Imagery (satellite basemap) | https://www.arcgis.com/home/item.html?id=10df2279f9684e4a9f6a7f08febac2a9 |
| OpenStreetMap (fallback basemap) | https://www.openstreetmap.org/copyright |
| MapLibre GL JS (map library) | https://maplibre.org/ |
| Next.js, React and Tailwind CSS | https://nextjs.org/ |
| Recharts (charts) | https://recharts.org/ |
| Fontsource: Fraunces, Hanken Grotesk, JetBrains Mono (open source fonts) | https://fontsource.org/ |
| Embrapa (crop guidance used for parameters) | https://www.embrapa.br/ |
| Iowa State University Extension (cover crop seeding guidance) | https://www.extension.iastate.edu/ |

## As duas caixas finais
Marque as duas, depois de ler os termos. A segunda diz que todo recurso externo está listado nos dois campos acima. Por isso a lista de "Other Data" precisa estar completa.

## Antes de enviar, confira
1. O vídeo tem no máximo 30 segundos e o link abre sem login (teste numa janela anônima).
2. O repositório está público e abre sem login.
3. Nenhum arquivo do repositório tem senha ou token (já conferi: zero ocorrências).
4. Todos os links começam com https://.
