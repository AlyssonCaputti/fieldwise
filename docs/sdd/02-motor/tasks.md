# Tasks 02 — Motor

Marque `[x]` só com o teste passando. Depende das tabelas `clima_diario` e `solo_talhao` da etapa 1.

- [x] M1 Pacote `fieldwise_engine` no mesmo `pyproject.toml` + domínio (Crop, GrowthStage, RegionProfile, WindowOption, Strategy, Scenario, Priority, Constraints, results), com testes
- [x] M2 `config/crops.toml` (soja, milho safrinha, milho+braquiária, trigo, aveia+nabo, milho e soja dos EUA, centeio de cobertura) com fonte e status "a validar" + leitor, com teste
- [x] M3 Perfis `br-parana.toml` e `us-cornbelt.toml` + leitor, com teste
- [x] M4 `ReferenceET` Penman-Monteith, com teste contra o exemplo publicado da FAO-56 (Ex. 18 / Box 11)
- [x] M5 `SoilWaterCapacity` (Saxton & Rawls), com teste de valores conhecidos
- [x] M6 `ClimateEnsemble` + perturbação do cenário, com teste
- [x] M7 `WaterRiskCriterion` (balanço hídrico FAO-56 vetorizado), com teste
- [x] M8 `ThermalRiskCriterion` (geada e calor), com teste
- [x] M9 `SoilHealthCriterion` + `PestBreakCriterion` + `IncomeCriterion`, com teste
- [x] M10 `WeightedScorer` + `TippingPointFinder`, com teste em caso sintético onde a virada é conhecida
- [x] M11 `StrategyExplainer` (5 campos + Evidence), com teste
- [x] M12 `DecisionEngine` (fachada) + CLI própria `fieldwise-engine decide --field ... --harvest ...` (em `fieldwise_engine/cli.py`), com teste
- [x] M13 Teste de desempenho: What If em menos de 2 s
- [x] M14 Rodar Cascavel e Iowa, comparar com o ZARC e as recomendações do Midwest e registrar no `docs/sdd/02-motor/validacao.md`
- [x] M15 (extra, pedido do coordenador) `fieldwise-engine export --field <id> | --all --out app/public/data/` no contrato `docs/sdd/05-app/contrato-dados.md`, com teste
