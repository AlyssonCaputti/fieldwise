# FIELDWISE v3 — Relógio da Safrinha

> **Status:** direção **Combo aprovada** em 15/11/2026: Relógio da Safrinha como núcleo, com os módulos Memória do Talhão, Quebra-ciclo, Mapa e Pluviômetro. A arquitetura ainda depende de aprovação, etapa por etapa.
> **Desafio:** Field Shift: Adapting Farms with NASA Data (NASA Space Apps 2026). Enunciado completo em [../desafio/enunciado.md](../desafio/enunciado.md).
> **Dados:** [../dados/catalogo_dados.md](../dados/catalogo_dados.md)

## 1. Em uma frase

Todo começo de semana, o produtor recebe no WhatsApp **até que dia** a rotação dele continua sendo a melhor escolha para o talhão, **o que fazer** se passar dessa data e **por quê**. As respostas vêm de 30 anos de dados da NASA, do estado atual do solo visto por satélite e do histórico do próprio talhão.

## 2. Para quem

| Usuário | Dia a dia | O que recebe |
|---|---|---|
| Produtor de soja + milho safrinha (oeste e norte do PR) | Vive no WhatsApp. Decide a 2ª safra em poucas semanas (fevereiro e março), sob pressão da colheita atrasada | Boletim semanal, recálculo do "e se" e explicação dos termos |
| Agrônomo de cooperativa ou extensão | Atende dezenas de produtores e prioriza visitas pelo celular | Painel web mobile com os talhões perto do Ponto de Virada e o mapa de vulnerabilidades |

## 3. Estratégias de rotação comparadas (mínimo exigido: 3, incluindo a atual)

| # | Estratégia (3 anos) | Ideia |
|---|---|---|
| E0 | **Atual:** soja → milho safrinha, todo ano | Base de comparação |
| E1 | Soja → milho + braquiária | Palha, solo coberto no inverno, forragem e renda extra |
| E2 | Soja → trigo / soja → aveia + nabo / soja → milho | Quebra o ciclo da cigarrinha, melhora a infiltração (nabo) e diversifica a renda |
| E3* | Gerada pela prioridade do produtor | Ex.: "tenho gado" → mais braquiária; "sem plantadeira de trigo" → corta o trigo |

Para cada estratégia, o sistema mostra os 5 campos que o enunciado pede:
1. por que foi sugerida;
2. evidências;
3. benefícios;
4. lacunas de informação;
5. riscos que pedem revisão local.

## 4. Módulos do produto

| Módulo | O que faz | Item do enunciado |
|---|---|---|
| **Relógio da Safrinha** (núcleo) | Calcula o Ponto de Virada da decisão desta safra dentro de cada estratégia | Explorar rotações, épocas de vulnerabilidade, adaptação |
| **Memória do Talhão** | Usa SI sobre o NDVI do HLS/MODIS para mostrar os dias de solo descoberto e as fases da cultura em cada ano | "Times when fields are typically bare", transições de estação |
| **Saldo do Solo** | Mostra cobertura, palhada, N fixado, infiltração e chuva erosiva sobre solo exposto | Saúde do solo, erosão, matéria orgânica, N |
| **Quebra-ciclo** | Indica o risco de cigarrinha e enfezamento quando milho segue milho, e quais estratégias interrompem o ciclo | "Interrupt pest cycles" |
| **Mapa do talhão** | Mostra zonas de geada (baixadas, via NASADEM), de erosão (declive) e de estresse hídrico | "Field-level vulnerabilities" |
| **Pluviômetro × Satélite** | Compara a chuva informada pelo produtor com GPM e POWER | "Satellite vs ground measurements" |
| **E se?** | Simula data de colheita, −15% de chuva, +2 °C e troca de prioridade | "Scenario sliders" |
| **Glossário no chat** | Responde perguntas como "o que é evapotranspiração?" | "Explaining scientific terms" |

## 5. Motor (resumo)

- **Água:** balanço hídrico diário da FAO-56.
  - ETo vem da NASA POWER.
  - A água disponível no solo vem do SoilGrids ou do laudo.
  - O estado inicial vem do SMAP L4.
- **Geada:** probabilidade de Tmin ≤ limiar durante a fase sensível, nos anos de 1995 a 2025. O risco é ajustado por zona do talhão (TPI).
- **Score:** soma ponderada dos critérios normalizados (risco, solo, pragas, renda/forragem). Os pesos vêm da prioridade escolhida, e as restrições eliminam estratégias antes do cálculo.
- **Ponto de Virada:** a primeira data de semeadura em que a estratégia de maior score muda.
- **SI comparada (o enunciado pede):**
  - para detectar solo descoberto e fases da cultura: regra de limiar × modelo de estados (HMM ou detecção de mudança);
  - medimos a concordância entre os dois e mostramos a incerteza.
- **Validação:**
  - comparar o Ponto de Virada com o fim da janela do ZARC;
  - conferir os dias de solo descoberto em imagens reais.

## 6. Escopo do MVP

**Dentro:**
- Cascavel/PR, 1–3 talhões demo;
- as estratégias E0–E2;
- os módulos da seção 4;
- WhatsApp (sandbox da Twilio), com chat web como plano B;
- painel mobile do agrônomo.

**Fora (visão de futuro):** outras regiões, sensores, previsão do tempo, leitura de laudo por foto, Digital Twin.

## 7. Etapas (cada uma com aprovação)

1. Dados → 2. Motor → 3. SI da Memória do Talhão → 4. API → 5. WhatsApp → 6. Painel → 7. Demo (vídeo, slides e página).

## 8. Pendências

- [x] Aba Resources → `docs/desafio/recursos.md`. Análise e equivalentes brasileiros estão no catálogo de dados.
- [x] Talhão demo: **área de exemplo em Cascavel/PR**, sem dono identificado (decidido em 15/11/2026). O ponto exato será escolhido na etapa 1 e só entra se o NDVI do satélite mostrar o padrão soja → milho.
- [ ] Agrônomo para revisar a tabela de culturas e pragas
- [ ] Login no Earthdata para SMAP, HLS e GPM
- [ ] Confirmar o significado de "SI" no enunciado (provavelmente IA)
