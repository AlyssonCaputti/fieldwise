# Design 02 — Motor de decisão

## Estrutura

```
pipeline/
  config/
    crops.toml                    # parâmetros por cultura (FAO-56 + Embrapa/extensão), com fonte e status
    regions/br-parana.toml        # Perfil Regional: opções da janela, estratégias, limiares, praga-chave
    regions/us-cornbelt.toml
  src/fieldwise_engine/
    domain/
      crop.py                     # Crop, GrowthStage
      region.py                   # RegionProfile, WindowOption, Strategy
      scenario.py                 # Scenario(harvest_date, rain_factor, temp_delta_c), Priority, Constraints
      result.py                   # DecisionResult, TippingPoint, StrategyReport, Evidence
    climate/
      ensemble.py                 # ClimateEnsemble: os ~30 anos alinhados por dia do ano + perturbação do cenário
      reference_et.py             # ReferenceET: Penman-Monteith FAO-56 (vetorizado com numpy)
    soil/
      water_capacity.py           # SoilWaterCapacity: textura → água disponível (Saxton & Rawls 2006)
    criteria/
      base.py                     # Criterion (ABC): evaluate(option, sowing_dates, ensemble) → CriterionScore
      water_risk.py               # WaterRiskCriterion (balanço hídrico FAO-56)
      thermal_risk.py             # ThermalRiskCriterion (geada e calor)
      soil_health.py              # SoilHealthCriterion
      pest_break.py               # PestBreakCriterion
      income.py                   # IncomeCriterion (opcional)
    decision/
      scorer.py                   # WeightedScorer: pesos da Priority, normalização
      tipping_point.py            # TippingPointFinder: varre as datas e acha onde o líder muda
      explainer.py                # StrategyExplainer: monta os 5 campos + rastreabilidade
    engine.py                     # DecisionEngine: fachada única → DecisionResult
  tests/engine/
```

## Fluxo

```
DecisionEngine.decide(field, scenario, priority, constraints)
  1. ensemble   = ClimateEnsemble.load(field).apply(scenario)       # anos × dias
  2. options    = region.window_options - constraints
  3. para cada critério: evaluate(option, datas_de_semeadura, ensemble)   # vetorizado
  4. scorer     → score[opção, data]
  5. tipping    → faixas de data: [(até 10/mar, milho), (11–22/mar, milho+braq.), ...]
  6. explainer  → StrategyReport × N (5 campos + Evidence com InfoType/fonte/incerteza)
```

## Padrões usados

| Padrão | Onde | Por quê |
|---|---|---|
| **Strategy** | `Criterion` | Critério novo = classe nova |
| **Facade** | `DecisionEngine` | API e app falam com uma porta só |
| Value objects imutáveis | domínio | Resultados reproduzíveis |
| Configuração em vez de código | `RegionProfile` | É isso que torna o motor global |

## Decisões

- **Datas de semeadura** = colheita + 2 dias de operação (valor do perfil), varridas dia a dia na janela do perfil.
- **Balanço hídrico:** Kc simples da FAO-56 com profundidade de raiz crescente. O estado inicial vem do SMAP no ano corrente e, nos anos históricos, da climatologia do SMAP/POWER para a data.
- **Probabilidade** = fração dos ~30 anos com o evento. Mostramos também quantos anos entraram na conta (ex.: "4 em 30").
- **What If de clima:** chuva × fator e temperatura + delta, aplicados ao ensemble inteiro. O cenário é marcado como **hipótese**.
- **Performance:** a ETo e o ensemble são pré-calculados e guardados em cache por talhão; os critérios são vetorizados em numpy (anos × datas).
- **SI (etapa 3)** entra depois como mais uma fonte de evidência: os dias de solo descoberto observados alimentam o `SoilHealthCriterion`.

## Exemplo de Perfil Regional (resumo)

```toml
id = "br-parana"
main_crop = "soybean"
sowing_lag_days = 2
harvest_window = ["02-01", "04-15"]
key_pest = { name = "cigarrinha-do-milho", breaks_with = ["wheat", "oat_radish", "corn_brachiaria:partial"] }

[[window_options]]
id = "corn_safrinha"            # crop em crops.toml
[[window_options]]
id = "corn_brachiaria"
[[window_options]]
id = "wheat"
[[window_options]]
id = "oat_radish"

[[strategies]]
id = "current"
sequence = ["soybean", "corn_safrinha"]
```

## Ajustes feitos na implementação (15/11/2026)

Estes ajustes não mudam o fluxo. Eles detalham pontos que o design deixava em aberto.

| # | Ajuste | Por quê |
|---|---|---|
| 1 | Novos módulos: `config.py` (`CropCatalog`, `RegionCatalog`), `data/field_data.py` (`FieldData` ABC + `ParquetFieldData`) e `criteria/crop_curves.py` (`CropCalendar`: curvas de Kc, raiz e cobertura) | Leitura do TOML e dos Parquet fica fora do domínio. Os testes usam dados em memória |
| 2 | `Criterion.evaluate(context, ensemble, previous)`: o critério recebe os anteriores | A renda usa os anos com evento de água e de temperatura, sem recalcular nada |
| 3 | Os critérios são avaliados **de uma vez para todas as datas** da janela de colheita do perfil, com cache por cenário de clima | What If de data ou de prioridade só repondera (~5 ms). Clima novo recalcula (~0,3 s) |
| 4 | Semeadura = máx(colheita + `sowing_lag_days`, `earliest_sowing` da opção) | Trigo no PR e trigo de inverno nos EUA (data livre da mosca-de-hesse) não se semeiam logo após a colheita |
| 5 | Umidade inicial: em cada ano histórico, uso o `GWETROOT` do POWER daquele dia × saturação (Saxton & Rawls). Se existir `umidade_solo` com a coluna `sm_rootzone` (m³/m³), uso o SMAP nos dias que ele cobre | O valor do ano é mais fiel que a climatologia. O SMAP entra sozinho quando a etapa 1 gravar a tabela |
| 6 | Risco térmico ganhou: `establishment` (graus-dia mínimos logo após semear; cobertura e trigo de inverno) e `thermal_window_days` (janela em dias, ex.: espigamento do trigo) | Para o centeio em Iowa, o risco é não se estabelecer antes do frio, e não geada na floração |
| 7 | Cobertura do solo por graus-dia (`canopy_thermal`) para culturas com dormência | Por dias corridos, o centeio só cobriria o solo em abril |
| 8 | Score suavizado por média móvel de 7 dias. Faixas com menos de 5 dias são juntadas à vizinha | Com ~30 anos, a probabilidade pula de um dia pro outro e criava faixas de 1 dia |
| 9 | Altitude da ETo = `default_elevation_m` do perfil | O `fields.toml` não tem altitude. Trocar pela do NASADEM quando a tabela de relevo existir |
| 10 | Probabilidade sai com contagem ("4 de 32") e intervalo de Wilson de 90 % | Mostra que 30 anos é pouca amostra |
| 11 | Pesos por prioridade ficam no Perfil Regional. O índice de solo usa 0,4 cobertura + 0,3 palhada + 0,2 chuva erosiva protegida + 0,1 N fixado | Pesos são escolha de produto e podem mudar por região. Os do índice de solo são metodologia minha, a validar |
| 12 | `export.py` (`FieldExporter`) + `engine.scan()`: pré-calcula todas as datas × {base, seco 0,85, quente +2 °C} × 3 prioridades no JSON do app. O perfil ganhou `default_harvest`, `kind` e `name_en`/`name_es` nas opções e estratégias | Pedido do coordenador: o app roda sem API |
| 13 | Simplificações conscientes (prazo de 2 h): fases das culturas de verão em dias fixos (sem graus-dia), balanço hídrico sem escoamento superficial, altitude do perfil e pousio com `kind = "fallow"` no JSON | O efeito de cada uma está no `validacao.md` |
| 14 | Ajuste fino pós-validação (15/11, todos "a validar"): `failure_loss_fraction` 0,5 → 0,8; novo `max_event_risk` = 0,40 em `[thresholds]` de cada região (corte estilo ZARC: na prioridade renda, a opção com chance de evento acima disso, suavizada como o score, tem total zerado e não lidera; se todas passam do corte, ninguém é cortado); pousio (`kind = "fallow"`) recebe nota neutra 0,5 em água e temperatura, sem eventos, em vez de entrar na soma ponderada; limiar de estabelecimento do centeio 250 → 150 °C·dia (base 0), citando MCCC e Iowa State (CROP 3158); trigo de inverno segue em 400 | O `validacao.md` mostrou renda do milho safrinha tarde demais frente ao ZARC, pousio ganhando água e temperatura de graça e centeio ~1–2 semanas conservador frente à ISU. Mantive a opção simples: valor neutro, sem renormalizar pesos. Os nomes do contrato JSON não mudaram |
| 15 | Ajuste 2 (15/11, "a validar"): `earliest_sowing = "03-01"` para `oat_radish` em `br-parana` (trigo já tinha 04-01); `MIN_BAND_DAYS` 5 → 7 em `TippingPointFinder` | O base de Cascavel (risco) dava aveia+nabo → milho+braquiária → aveia+nabo (sanduíche A-B-A), com aveia semeada em fevereiro, o que não é realista no PR (Embrapa Trigo/IAPAR: aveia-preta de março em diante). O mínimo de 7 dias evita faixas de empate que confundem o produtor |
