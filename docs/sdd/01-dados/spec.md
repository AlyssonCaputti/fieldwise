# Spec 01 — Dados

> ✅ Etapa aprovada pelo dono do projeto em 15/11/2026.

## Objetivo

Com **1 comando**, baixar e organizar os dados de **qualquer talhão do mundo** em tabelas limpas, rastreáveis e prontas para o motor.

## Escopo

| Bloco | Fontes | Login? | Status |
|---|---|---|---|
| 1.1 | Núcleo (talhão, proveniência, armazenamento, CLI) | — | nesta rodada |
| 1.2 | **NASA POWER** diário de 1995 até hoje → `clima_diario` | Não | nesta rodada |
| 1.3 | **SoilGrids** → `solo_talhao` | Não | nesta rodada |
| 1.4 | Talhões demo (Cascavel-BR, Iowa-US) com coordenada candidata | — | nesta rodada |
| 1.5 | NASADEM → `relevo_zonas` | Sim | acesso ✅ (15/11) · rodada 2 |
| 1.6 | HLS + MODIS → `ndvi_talhao` | Sim | acesso ✅ · rodada 2 |
| 1.7 | SMAP L4 → `umidade_solo` | Sim | acesso ✅ · rodada 2 |
| 1.8 | GPM IMERG → `chuva_satelite` | Sim | acesso ✅ (liberado em 15/11) · rodada 2 |
| 1.9 | Mapa de culturas (MapBiomas / CDL / WorldCereal) para validar o talhão | Varia | depois de 1.6 |

## Critérios de aceite

- [ ] `fieldwise-data run --field <id>` recria do zero todas as tabelas disponíveis.
- [ ] Rodar duas vezes não duplica dados (idempotente) e usa cache do bruto.
- [ ] Cada tabela tem `dataset_id`, que aponta para a tabela `proveniencia` (fonte, versão, URL, data do download, resolução, tipo de informação).
- [ ] Valores de "sem dado" (−999, −9999) viram nulos, nunca números.
- [ ] Unidades padronizadas: °C, mm/dia, m/s, MJ/m²/dia, %, fração 0–1, g/kg.
- [ ] Testes unitários sem internet (com fixtures) e testes de integração marcados `network`.
- [ ] Funciona para um talhão novo só adicionando ao arquivo de config.
- [ ] Catálogo de dados com POWER e SoilGrids marcados como ✅.
