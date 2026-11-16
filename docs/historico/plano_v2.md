# FIELDWISE v2 — Relógio da Safrinha

> **Desafio:** Field Shift: Adapting Farms with NASA Data — NASA Space Apps Challenge 2026
> **Uma frase:** o FIELDWISE avisa ao produtor, toda semana e pelo WhatsApp, **até que dia** a rotação que ele planejou continua sendo a melhor escolha para o talhão, e **qual escolha passa a ser melhor** depois dessa data, considerando risco climático e saúde do solo.

---

## 1. O que o desafio pede, item por item

Enunciado (fonte secundária; o texto oficial deve ser conferido na página da NASA):

> "Your challenge is to create a decision‑support tool that uses **NASA Earth observations** along with **local soil information**, **crop characteristics**, and **farmer priorities** to help farmers **explore rotation strategies** that could **strengthen soil health** and **adapt their farms to changing conditions**."

| Exigência do desafio | Como o FIELDWISE v2 atende |
|---|---|
| Ferramenta de apoio à decisão | Recomendação semanal com justificativa, probabilidades e data de virada |
| Observações da Terra da NASA | POWER (clima de 30 anos), SMAP L4 (umidade do solo atual), HLS/Landsat (histórico do talhão), GPM IMERG (chuva erosiva) |
| Informação local de solo | Laudo de análise do produtor (foto ou digitação) + SoilGrids como valor padrão |
| Características das culturas | Ciclo, coeficientes Kc (FAO-56), fase sensível à geada, palhada, fixação de N |
| Prioridades do agricultor | O produtor escolhe uma de três prioridades (menos risco, mais solo, mais renda), que vira os pesos do score |
| Explorar estratégias de rotação | Comparação de 4 opções de 2ª safra + simulação "e se eu colher no dia X?" |
| Fortalecer a saúde do solo | "Saldo do Solo": dias com solo coberto, palhada, N fixado, chuva erosiva sobre solo exposto |
| Adaptar a condições que mudam | Probabilidades recalculadas toda semana com a umidade atual do solo e cenários de clima (−15% chuva, +2 °C) |

---

## 2. Para quem é, e como é o dia a dia dessas pessoas

**Usuário principal:** produtor de grãos médio do oeste e norte do Paraná (soja no verão, milho safrinha no outono e inverno).
**Usuário secundário:** agrônomo de cooperativa ou de extensão rural (Emater/IDR-PR). Ele atende dezenas de produtores e precisa priorizar visitas.

**Como é o dia a dia (hipótese a validar com produtores):**
- O produtor vive no WhatsApp: cotações, grupos da cooperativa e conversas com o agrônomo passam por lá. Ele não abre dashboards.
- **A decisão mais tensa do ano acontece entre fevereiro e março.** A colheita da soja atrasa por causa de chuva ou de um ciclo mais longo, e ele precisa decidir rápido:
  - plantar milho safrinha mesmo tarde e correr risco de geada e de seca na floração;
  - plantar milho consorciado com braquiária;
  - trocar por trigo;
  - ou fazer só cobertura (aveia com nabo) e proteger o solo.
- Hoje ele decide pelo "feeling", pelo vizinho ou pelo ZARC. O ZARC é o zoneamento oficial que define as janelas de plantio aceitas pelo seguro. Ele é **estático**: mostra uma janela média por município e não considera como está o solo **deste ano** nem a data real de colheita **deste talhão**.
- O solo paga a conta. Quando a safrinha é abandonada no meio do caminho ou não é plantada, o talhão fica descoberto no período chuvoso, com erosão e perda de palhada para o plantio direto.

**Impacto no curto prazo:** essa é uma decisão com prazo de **semanas**, que se repete **todo ano** e mexe ao mesmo tempo com renda, risco e solo. Uma decisão melhor aqui tem efeito já na safra seguinte.

---

## 3. A ideia inovadora

### 3.1. O "Ponto de Virada" da rotação

Para cada talhão, o FIELDWISE calcula **as datas a partir das quais a melhor opção de 2ª safra muda**:

```
Talhão 3 — Cascavel/PR — boletim de segunda-feira, 02/03

  Colhendo a soja até 10/03  → MILHO SAFRINHA continua a melhor opção
                               risco de geada no florescimento: 9% | déficit hídrico severo: 14%
  De 11/03 a 22/03           → MILHO + BRAQUIÁRIA passa a ser a melhor
                               (menos renda esperada, mas solo coberto no inverno)
  Depois de 22/03            → AVEIA + NABO (cobertura)
                               milho teria 31% de chance de geada na fase sensível

  Seu solo hoje: 68% da água disponível (SMAP, 9 km), acima da média para a data
  Seu talhão ficou 71 dias descoberto em 2025 (Landsat/HLS)
```

O produtor não recebe "a rotação ideal" abstrata. Ele recebe **um prazo concreto** que se encaixa na rotina dele ("se eu não colher até dia 10, mudo o plano").

### 3.2. Três peças que, até onde pesquisamos, ninguém juntou

1. **Probabilidades condicionadas ao ano atual.** Os 30 anos de clima da NASA POWER são simulados partindo da umidade **de hoje** medida pelo SMAP. O ZARC usa a média histórica, e as equipes que analisamos usam só o clima recente.
2. **Memória do talhão por satélite.** O histórico NDVI do HLS/Landsat (30 m, escala de talhão) mostra quantos dias o solo **deste talhão** ficou exposto em cada ano desde 2018. Assim, a saúde do solo vira um número que o produtor reconhece.
3. **Entrega pelo WhatsApp com o Ponto de Virada.** Nenhum dos projetos do mesmo desafio que analisamos tem canal de mensagem funcionando (aparece só como item de roadmap), e nenhum cobre a América Latina.

### 3.3. O que já existe, e por que não é a mesma coisa

| Já existe | Limitação que o FIELDWISE resolve |
|---|---|
| ZARC (MAPA/Embrapa) | Janela fixa por município, sem o estado do solo do ano corrente nem o talhão específico. **Usamos o ZARC para validar os nossos resultados, não para competir com ele.** |
| Apps de clima e previsão | Mostram chuva dos próximos dias, mas não traduzem isso numa decisão de rotação |
| Outros projetos do Field Shift 2026 | Só web, com scores fixos e sem data de virada. Regiões: Índia, Egito, Bangladesh, Nepal, Etiópia, EUA e Espanha |

> **Honestidade:** "não existe na internet" é uma afirmação forte. Comparamos com o ZARC, com apps de clima e com 6 repositórios públicos do mesmo desafio. Antes da apresentação, a equipe deve buscar de novo "janela safrinha app" e "ponto de virada rotação" e ajustar o discurso se encontrar algo parecido.

---

## 4. Como o motor funciona (o coração do projeto)

### 4.1. Opções comparadas (2ª safra após a soja)

| # | Opção | Por que entra |
|---|---|---|
| A | Milho safrinha | O padrão da região, com a maior renda esperada |
| B | Milho + braquiária | Renda menor e muita palha; é integração lavoura-pecuária |
| C | Trigo | Mais tolerante ao frio, mas com risco de chuva na colheita |
| D | Aveia + nabo forrageiro | Só cobertura: recupera o solo e tem renda quase zero |

Os parâmetros das culturas (ciclo, Kc, fase sensível, palhada) vêm da FAO-56 e da literatura da Embrapa. **Todos precisam de validação agronômica.**

### 4.2. Simulação

Para cada opção, cada data de semeadura possível (colheita + 2 dias) e cada ano histórico de 1995 a 2025:

1. **Água:** balanço hídrico diário da FAO-56, com ETo de Penman-Monteith calculada a partir da NASA POWER. A capacidade de água do solo vem da textura (laudo ou SoilGrids) e a umidade inicial vem do **SMAP L4 atual**.
   - Saída: P(déficit severo na fase crítica).
2. **Geada:** P(temperatura mínima ≤ 3 °C a 2 m durante a fase sensível). O limiar é um proxy de geada no solo e precisa ser validado.
3. **Solo:** dias com solo coberto, palhada estimada, N fixado e chuva erosiva (> 25 mm/dia, ou intensidade do GPM) caindo sobre solo exposto.
4. **Renda (opcional):** produtividade esperada e preço informados pelo produtor × (1 − risco). Se ele não informar, o critério fica de fora.

**Score:** soma ponderada dos critérios normalizados, com os pesos definidos pela prioridade escolhida.
**Ponto de Virada:** a primeira data de semeadura em que a opção com maior score muda.

### 4.3. What If? (mantido da v1, agora com significado concreto)

- "E se eu colher em 15/03 em vez de 05/03?" → desloca a data de semeadura.
- "E se chover 15% menos?" / "E se a média subir 2 °C?" → aplica a perturbação a todos os anos históricos e recalcula.
- "E se eu priorizar o solo?" → troca os pesos.

São sempre **cenários hipotéticos**, nunca previsões da NASA.

### 4.4. Rastreabilidade (princípios científicos da v1, mantidos)

Cada número mostra:
- o tipo de informação: **observado**, **derivado**, **informado pelo produtor**, **estimado** ou **desconhecido**;
- a fonte;
- a resolução espacial e temporal.

---

## 5. Dados (só o necessário)

| Fonte | Uso | Resolução | Risco / plano B |
|---|---|---|---|
| NASA POWER (diário, 1995–hoje) | Temperatura, chuva, umidade, vento e radiação → ETo; climatologia de geada | ~0,5° | API sem login, baixo risco |
| SMAP L4 umidade da zona radicular | Estado inicial da água no solo | 9 km, 3 h | Exige Earthdata. Plano B: POWER GWETROOT |
| HLS (Landsat + Sentinel-2) NDVI | Memória do talhão: dias com solo exposto | 30 m | Exige Earthdata e o volume é grande. Plano B: pré-processar só 1 talhão demo |
| GPM IMERG | Chuva intensa sobre solo exposto | 0,1°, 30 min | Opcional. Plano B: chuva diária do POWER |
| SoilGrids (ISRIC) | Argila, areia, carbono orgânico → capacidade de água | 250 m | Plano B: digitar o laudo |
| ZARC (MAPA) | **Validação** das janelas calculadas | município | Consulta manual |

Saíram da v1: **GRACE** (resolução inadequada para um talhão), **ECOSTRESS** (revisita irregular) e **MODIS** (substituído pelo HLS, que tem resolução de talhão).

---

## 6. Experiência

**Produtor, pelo WhatsApp:**
1. Cadastro em 1 minuto: manda a localização, o nome do talhão e a prioridade (menos risco, mais solo ou mais renda). A foto do laudo de solo é opcional.
2. Recebe o **boletim de segunda-feira** com o Ponto de Virada.
3. Pode perguntar: "e se eu colher dia 15?" → resposta com o recálculo.

**Agrônomo, pelo painel web:**
- mapa com os talhões dos produtores que ele atende;
- semáforo dos talhões que estão perto do Ponto de Virada (para saber quem visitar esta semana);
- o detalhe de cada talhão com as evidências e incertezas.

---

## 7. Arquitetura (resumo; o detalhamento só começa após aprovação)

```
NASA POWER ─┐
SMAP L4    ─┤                 ┌────────────────┐   ┌──────────────┐   ┌─ WhatsApp (Twilio sandbox)
HLS NDVI   ─┼─► ingest (Python) ─► Parquet/DuckDB ─► motor de      ─► FastAPI ─┤
GPM IMERG  ─┤   bruto → limpo → indicadores      │ simulação FAO-56│            └─ Painel agrônomo (mapa)
SoilGrids  ─┘                                    │ + score + virada│
                                                 └────────────────┘
```

- **Pré-processamento em lote** para o(s) talhão(ões) demo. Nada de Airflow ou PostGIS no MVP.
- O motor é Python puro e testável: entra um talhão + cenário, sai o ranking por data + Ponto de Virada.
- **Plano B do WhatsApp:** um chat web que imita o WhatsApp, caso o sandbox da Twilio dê problema na demo.

---

## 8. Escopo do MVP e corte

**Dentro:** 1 região (Cascavel/PR), 1–3 talhões demo, 4 opções de rotação, Ponto de Virada, What If de data/clima/prioridade, boletim no WhatsApp, painel simples do agrônomo, rastreabilidade.
**Fora (vira visão de futuro):** Digital Twin, outras regiões, sensores de campo, leitura automática de laudo por foto (no MVP o laudo é digitado), pragas e doenças, previsão meteorológica.

---

## 9. Plano de execução

| Bloco | Entrega | Critério de pronto |
|---|---|---|
| 1. Fundamentos | Talhão demo definido; parâmetros das 4 culturas em tabela | Tabela revisada (de preferência por um agrônomo) |
| 2. Dados | POWER 1995–2025 + SMAP atual + SoilGrids para o talhão | Parquet gerado e reproduzível com 1 comando |
| 3. Motor | Balanço hídrico, geada, saldo do solo, score, Ponto de Virada | Testes unitários; datas comparadas com o ZARC de Cascavel |
| 4. Memória do talhão | NDVI HLS 2018–2025 → dias com solo exposto por ano | Gráfico conferido visualmente com a imagem do satélite |
| 5. API + canais | FastAPI, bot WhatsApp, painel do agrônomo | Fluxo completo da demo funcionando ponta a ponta |
| 6. Demo | Vídeo, slides e página do projeto | Roteiro abaixo cabe no tempo exigido |

**Roteiro da demo:**
1. "Seu João colheu a soja atrasado. E agora?"
2. Chega o boletim no WhatsApp.
3. Ele pergunta "e se eu colher dia 15?" e recebe o recálculo.
4. O agrônomo vê no mapa os talhões em risco.
5. Mostramos como o cálculo vem da NASA e onde ele é incerto.

---

## 10. Critérios de sucesso

- O Ponto de Virada calculado para Cascavel fica **coerente com o fim da janela do ZARC** para o milho safrinha. Se divergir, sabemos explicar o motivo.
- Cada número rastreia até a fonte e o tipo de informação.
- O What If responde em menos de 2 s.
- Um produtor ou agrônomo real entende o boletim sem explicação (testar com pelo menos 1 pessoa).

Não prometemos produtividade, lucro ou recuperação do solo. Mostramos **probabilidades históricas condicionadas** e cenários.

---

## 11. Riscos

| Risco | Mitigação |
|---|---|
| Resolução da NASA (POWER ~50 km, SMAP 9 km) grosseira para um talhão | Declarar a escala na interface; o HLS (30 m) dá o componente local |
| Parâmetros agronômicos errados | Tabela única e editável, revisada por agrônomo, com fonte citada em cada linha |
| Earthdata ou download falhando | Planos B na seção 5; dados da demo pré-baixados |
| WhatsApp falhar ao vivo | Chat web espelho + vídeo gravado |
| Afirmar "inédito" e um jurado conhecer algo parecido | Discurso apoiado na comparação da seção 3.3 |

---

## 12. Pendências para a equipe decidir

1. Confirmar o texto oficial do desafio e as regras de entrega de 2026. A página oficial não pôde ser lida automaticamente.
2. Confirmar o município e o talhão demo (é possível usar um talhão real de alguém conhecido?).
3. Arranjar um agrônomo para revisar a tabela de culturas por 30 minutos.
4. Decidir a stack do frontend: React + MapLibre ou Streamlit.

---

### Fontes consultadas
- Enunciado (fonte secundária): https://edeon.sonoma.edu/nasaspaceapps-26/
- Página oficial (conferir): https://www.spaceappschallenge.org/2026/challenges/adapting-farms-with-nasa-data/
- Projetos do mesmo desafio analisados: github.com/sagar25446-prog/FieldShift-NASA, umar-essayed/BlinkFarms-NASA-SpaceApps, XtremeseOISHEE/RotaShift, Spongly/FarmShift, xosirat/farmshift, ethiomaths2-ctrl/ESM-FieldShift

**FIELDWISE — From Earth Observations to Better Agricultural Decisions.**
