# Contrato de dados: motor → app

O motor exporta **1 arquivo JSON por talhão** em `app/public/data/<field_id>.json`, além de um índice `app/public/data/fields.json` (lista de `{id, name, country}`).

Todos os What If ficam **pré-calculados** no arquivo, então o app não precisa de API: todas as datas de colheita × 3 cenários × 3 prioridades.

```jsonc
{
  "field": { "id": "cascavel-br", "name": "Cascavel, PR, Brasil", "lat": -24.8531, "lon": -53.3617,
             "region": "br-parana", "status": "validado", "main_crop": "soybean" },
  "generated_at": "2026-11-15T20:00:00Z",
  "harvest_dates": ["2026-02-15", "2026-02-16", "...", "2026-04-15"],   // um por dia
  "default_harvest_date": "2026-03-05",
  "options": [
    { "id": "corn_safrinha", "name": { "pt": "Milho safrinha", "en": "Second-crop corn", "es": "Maíz safrinha" },
      "kind": "cash" }   // kind: cash | cover | mixed
  ],
  "scenarios": [
    { "id": "base",  "label": { "pt": "Clima normal", "en": "Normal climate", "es": "Clima normal" }, "rain_factor": 1.0,  "temp_delta_c": 0 },
    { "id": "dry",   "label": { "pt": "15% menos chuva", "en": "15% less rain", "es": "15% menos lluvia" }, "rain_factor": 0.85, "temp_delta_c": 0 },
    { "id": "hot",   "label": { "pt": "+2 °C", "en": "+2 °C", "es": "+2 °C" }, "rain_factor": 1.0, "temp_delta_c": 2 }
  ],
  "priorities": ["risk", "soil", "income"],
  "results": {
    "base": {                       // scenario id
      "risk": {                     // priority
        "bands": [ { "from": "2026-02-15", "to": "2026-03-10", "best": "corn_safrinha" },
                   { "from": "2026-03-11", "to": "2026-03-22", "best": "corn_brachiaria" },
                   { "from": "2026-03-23", "to": "2026-04-15", "best": "oat_radish" } ],
        "by_date": {
          "2026-03-05": {
            "corn_safrinha": {
              "score": 0.72,
              "water_risk":   { "p": 0.14, "years": 4, "of": 30 },
              "thermal_risk": { "p": 0.09, "years": 3, "of": 30, "kind": "frost" },  // frost | heat
              "soil": 0.55,        // 0–1, maior = melhor
              "pest": "keeps",     // breaks | partial | keeps
              "income": 0.80       // 0–1 relativo, ou null
            }
          }
        }
      }
    }
  },
  "strategies": [
    { "id": "current", "is_current": true,
      "name": { "pt": "Atual: soja → milho safrinha", "en": "...", "es": "..." },
      "sequence": ["soybean", "corn_safrinha"],
      "why": "texto curto (pt)",
      "evidence": [ { "text": "4 de 30 anos com déficit severo no florescimento", "info_type": "estimated",
                      "source": "NASA POWER v2.10 · 0,5° · 1995–2026" } ],
      "benefits": ["..."], "gaps": ["..."], "risks": ["..."] }
  ],
  "field_memory": {              // opcional (precisa do NDVI)
    "bare_days_by_year": { "2019": 71, "2020": 64 },
    "ndvi": [ { "date": "2024-01-01", "ndvi": 0.81, "source": "MODIS MOD13Q1" } ]
  },
  "terrain": {                   // opcional (NASADEM)
    "frost_prone_share": 0.18, "steep_share": 0.07, "mean_slope_pct": 4.2
  },
  "soil_now": {                  // opcional (SMAP / POWER); rootzone_wetness = sm_rootzone ÷ saturação do solo (Saxton & Rawls), teto 1
    "rootzone_wetness": 0.68, "date": "2026-11-12", "source": "SMAP L4 · 9 km", "info_type": "estimated"
  },
  "data_sources": [ { "source": "NASA POWER", "product": "daily AG", "version": "v2.10.3",
                      "spatial_res": "0.5° x 0.625°", "temporal_res": "daily", "info_type": "estimated" } ]
}
```

`info_type` ∈ `observed | derived | farmer | estimated | unknown`.
