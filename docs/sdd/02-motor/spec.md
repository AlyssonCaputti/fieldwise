# Spec 02 — Motor de decisão

> ✅ Aprovada pelo dono do projeto em 15/11/2026.

## Objetivo

Dado um talhão, a data de colheita prevista, a prioridade do produtor e um cenário, o motor responde:
1. **Ponto de Virada:** as faixas de data de colheita e qual é a melhor opção em cada uma;
2. **Comparação de estratégias** (mínimo 3, incluindo a atual), cada uma com os 5 campos do desafio;
3. **What If:** a mesma resposta sob outro cenário (data de colheita, chuva ±%, temperatura ±°C, prioridade).

## Entradas

| Entrada | Origem |
|---|---|
| Clima diário de 1995 até hoje | `clima_diario` (POWER) |
| Solo | `solo_talhao` (SoilGrids), substituível pelo laudo do produtor |
| Umidade inicial | `umidade_solo` (SMAP L4). Plano B: `soil_wetness_root` do POWER |
| Culturas, opções da janela, estratégias e limiares | **Perfil Regional** (config): nada disso fica fixo no código |
| Prioridade | 🛡️ risco · 🌱 solo · 💰 renda |
| Restrições (opcional) | ex.: "sem plantadeira de trigo", "tenho gado" |

## O que o motor calcula, por opção e data de semeadura, em cada um dos ~30 anos históricos

| Critério | Como | Unidade de saída |
|---|---|---|
| Risco hídrico | Balanço hídrico diário FAO-56 (Kc simples, ETo de Penman-Monteith) → déficit na fase crítica | P(déficit severo) |
| Risco térmico | Tmin ≤ limiar de geada **ou** Tmax ≥ limiar de calor na fase sensível | P(evento) |
| Solo | Dias de solo coberto, palhada estimada, N fixado, chuva erosiva sobre solo descoberto | índice 0–1 |
| Pragas | A opção quebra o ciclo da praga-chave da região? (regra do perfil) | sim / parcial / não |
| Renda | Produtividade e preço do perfil ou do produtor × (1 − risco), opcional | relativa 0–1 |

**Score** = soma ponderada dos critérios normalizados, com pesos dados pela prioridade. As restrições eliminam opções antes do cálculo.

## Critérios de aceite

- [ ] Funciona para Cascavel-BR e Iowa-US sem nenhum `if região` no código, só com perfis diferentes.
- [ ] O Ponto de Virada de Cascavel para o milho safrinha é coerente com o fim da janela do ZARC. O de Iowa para o centeio de cobertura é coerente com as recomendações de semeadura do Midwest. Se divergir, a divergência fica explicada.
- [ ] Cada estratégia sai com: por que foi sugerida, evidências, benefícios, lacunas de informação e riscos para revisão local.
- [ ] Cada número tem tipo de informação, fonte e incerteza (ex.: "estimado, 30 anos, POWER ~55 km").
- [ ] O What If responde em menos de 2 s.
- [ ] Os parâmetros agronômicos ficam em tabela, com fonte e status "a validar".
- [ ] A ETo calculada confere com um exemplo publicado da FAO-56 (teste).
