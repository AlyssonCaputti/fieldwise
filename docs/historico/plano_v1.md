# FIELDWISE — Agricultural Intelligence & Rotation Simulator

## 1. Visão do projeto

**Desafio:** Field Shift: Adapting Farms with NASA Data  
**Evento:** NASA Space Apps Challenge 2026  
**Projeto:** FIELDWISE  
**Categoria:** Inteligência agrícola, Engenharia de Dados e Geointeligência.

### Conceito

Uma plataforma de inteligência agrícola que integra observações da NASA, informações locais sobre o solo, características das culturas e prioridades dos agricultores para apoiar decisões sobre rotação de culturas e resiliência climática.

**Proposta de valor:**

Transformar dados ambientais e agronômicos em inteligência territorial, permitindo que agricultores analisem vulnerabilidades, comparem estratégias de rotação e simulem diferentes condições ambientais antes de tomar decisões.

O FIELDWISE não pretende substituir o conhecimento dos agricultores ou especialistas agronômicos, mas fornecer evidências para decisões melhores.

---

# 2. Problema que queremos resolver

Agricultores enfrentam dificuldades crescentes para planejar suas safras diante de:

- Mudanças de temperatura.
- Irregularidade das chuvas.
- Escassez hídrica.
- Degradação do solo.
- Erosão.
- Estresse térmico.
- Alterações na disponibilidade de nutrientes.
- Maior imprevisibilidade das condições ambientais.

As informações necessárias para compreender esses fenômenos estão distribuídas em diferentes fontes de dados.

O problema não é apenas obter dados ambientais, mas conectar essas informações às características locais da propriedade e transformá-las em decisões agrícolas compreensíveis.

### Pergunta central

Como um produtor pode preparar seu solo e planejar suas próximas safras considerando as mudanças ambientais que estão acontecendo em seu território?

---

# 3. Oportunidade de inovação

A proposta é combinar três dimensões de inteligência.

### 3.1. Inteligência ambiental

Utilizar observações da NASA para identificar:

- Tendências de temperatura.
- Precipitação.
- Umidade do solo.
- Evapotranspiração.
- Estresse da vegetação.
- Disponibilidade hídrica.
- Eventos climáticos extremos.

### 3.2. Inteligência agronômica

Integrar informações sobre:

- Características do solo.
- Fertilidade.
- Matéria orgânica.
- Necessidade hídrica das culturas.
- Fixação biológica de nitrogênio.
- Profundidade das raízes.
- Cobertura vegetal.
- Potencial de recuperação do solo.

### 3.3. Inteligência de decisão

Transformar as informações anteriores em:

- Comparação de estratégias de rotação.
- Simulações de cenários.
- Identificação de vulnerabilidades.
- Explicações técnicas.
- Benefícios potenciais.
- Riscos e limitações.
- Indicadores de confiança.

---

# 4. Os quatro módulos principais

## 4.1. Earth Intelligence

Módulo de inteligência ambiental.

Responsável por reunir e interpretar observações ambientais.

Indicadores:

- Temperatura histórica.
- Precipitação acumulada.
- Umidade do solo.
- Evapotranspiração.
- Índices de vegetação.
- Estresse térmico.
- Tendências de disponibilidade hídrica.

## 4.2. Soil Intelligence

Módulo de inteligência do solo.

Responsável por caracterizar o solo e identificar possíveis vulnerabilidades.

Indicadores:

- Textura.
- Fertilidade.
- Matéria orgânica.
- Indicadores biológicos.
- Risco de erosão.
- Infiltração.
- Lacunas de informação.

## 4.3. Rotation Engine

Motor de comparação e simulação de rotações agrícolas.

Deve comparar pelo menos três estratégias:

1. Rotação atual.
2. Rotação alternativa com foco em conservação hídrica.
3. Rotação alternativa com foco em recuperação do solo.

Exemplos iniciais de culturas para investigação agronômica:

- Soja.
- Milho.
- Braquiária.
- Aveia.
- Nabo forrageiro.
- Culturas leguminosas de cobertura.

As sequências definitivas devem ser validadas conforme região, solo, calendário agrícola e viabilidade local.

## 4.4. Decision Intelligence

Módulo responsável por transformar resultados analíticos em informações compreensíveis.

Cada estratégia deverá apresentar:

- Por que foi sugerida.
- Evidências utilizadas.
- Benefícios potenciais.
- Riscos.
- Restrições.
- Dados ausentes.
- Nível de confiança.
- Necessidade de validação agronômica.

---

# 5. Principal diferencial: What If?

Funcionalidade de simulação de cenários hipotéticos.

O agricultor poderá modificar condições ambientais e comparar como diferentes estratégias de rotação responderiam.

Exemplos:

- E se a precipitação diminuir 15%?
- E se a temperatura média aumentar 2 °C?
- E se houver um período prolongado de estiagem?
- E se introduzirmos uma cultura de cobertura?
- E se substituirmos uma cultura por outra com menor demanda hídrica?

O sistema deverá recalcular os indicadores dos cenários e demonstrar os trade-offs.

Importante: condições inseridas pelo usuário serão hipóteses de simulação, não previsões oficiais da NASA.

---

# 6. Arquitetura de dados

## 6.1. Fluxo arquitetural

DATA SOURCES

- NASA Earth Observations.
- Bases de dados de solo.
- Dados agrícolas locais.
- Informações fornecidas pelo agricultor.

↓

INGESTION LAYER

- Python.
- APIs.
- Earthaccess.
- Coleta de dados geoespaciais.

↓

BRONZE LAYER

- Dados originais.
- Metadados.
- Proveniência.
- Histórico de ingestão.

↓

SILVER LAYER

- Padronização.
- Harmonização temporal e espacial.
- Validação.
- Tratamento de inconsistências.
- Normalização de coordenadas e unidades.

↓

GOLD LAYER

- Indicadores ambientais.
- Indicadores de solo.
- Features agrícolas.
- Agregações territoriais.

↓

ROTATION ENGINE

- Regras agronômicas.
- Modelagem multicritério.
- Comparação de estratégias.
- Simulação de cenários.

↓

FASTAPI

- Exposição dos resultados.
- Gestão de propriedades.
- Gestão de cenários.
- Integração com frontend.

↓

FIELDWISE FRONTEND

- Mapa interativo.
- Painel ambiental.
- Inteligência do solo.
- Comparação de rotações.
- Simulações.
- Insights explicáveis.

## 6.2. Tecnologias recomendadas

| Camada | Tecnologia |
|---|---|
| Ingestão | Python, Requests, Earthaccess |
| Processamento | Pandas, GeoPandas, Xarray, Rasterio |
| Formatos | GeoParquet, GeoTIFF, NetCDF |
| Banco de dados | PostgreSQL + PostGIS |
| Orquestração | Apache Airflow |
| API | FastAPI + Pydantic |
| Frontend | React |
| Mapas | MapLibre GL |
| Motor de decisão | Python |
| Modelagem | Regras agronômicas e MCDA |

Não utilizar Spark no MVP sem justificativa de volume ou distribuição de processamento. Xarray, Rasterio e processamento espacial por janelas são suficientes para começar.

---

# 7. Fontes de dados

| Dataset | Aplicação |
|---|---|
| NASA POWER | Temperatura, precipitação e radiação |
| SMAP | Umidade do solo |
| GPM | Precipitação |
| ECOSTRESS | Temperatura da superfície e evapotranspiração |
| Landsat | Vegetação e mudanças na superfície |
| MODIS | Índices de vegetação e monitoramento ambiental |
| GRACE / GRACE-FO | Tendências de armazenamento de água |
| SRTM | Elevação e características do terreno |
| Embrapa | Informações e indicadores de solo no Brasil |

Fontes adicionais devem ser investigadas para complementar as observações de satélite.

A resolução espacial e temporal de cada fonte precisa ser documentada.

Harmonizar os dados não significa transformar observações de baixa resolução em medições de precisão de campo.

---

# 8. Princípios científicos

O FIELDWISE deverá distinguir claramente cinco categorias de informação:

1. Observação real de satélite.
2. Indicador derivado de processamento.
3. Informação fornecida pelo agricultor.
4. Estimativa produzida pelo modelo.
5. Informação desconhecida ou não disponível.

Toda recomendação deverá ter rastreabilidade.

O sistema não deverá apresentar estimativas como medições reais.

Também deverá informar:

- Fonte dos dados.
- Período analisado.
- Resolução espacial.
- Resolução temporal.
- Método de processamento.
- Limitações.
- Incertezas.

A validação agronômica será indispensável para recomendações sobre práticas agrícolas.

---

# 9. Experiência do usuário

A interface deverá ser orientada à tomada de decisão.

### Tela 1 — Visão territorial

- Mapa da propriedade.
- Indicadores ambientais.
- Histórico climático.
- Zonas de vulnerabilidade.

### Tela 2 — Earth Intelligence

- Temperatura.
- Precipitação.
- Umidade.
- Evapotranspiração.
- Evolução temporal.

### Tela 3 — Soil Intelligence

- Características do solo.
- Indicadores de saúde.
- Riscos potenciais.
- Informações ausentes.

### Tela 4 — Rotation Simulator

- Rotação atual.
- Alternativa hídrica.
- Alternativa regenerativa.
- Comparação de resultados.

### Tela 5 — What If?

- Ajuste de precipitação.
- Ajuste de temperatura.
- Cenários de estiagem.
- Alteração das culturas.
- Comparação de respostas.

### Tela 6 — Decision Intelligence

- Estratégia recomendada.
- Justificativa.
- Benefícios.
- Riscos.
- Confiança.
- Evidências científicas.

---

# 10. Estratégia de desenvolvimento

## Fase 1 — Definição do caso de uso

Escolher uma propriedade agrícola de referência.

Contexto inicial proposto:

- Região: Paraná, Brasil.
- Culturas: soja e milho.
- Histórico: rotação convencional.
- Objetivo: avaliar alternativas de rotação com foco em conservação hídrica e saúde do solo.

A região e as culturas são hipóteses iniciais, sujeitas à disponibilidade de dados e validação agronômica.

## Fase 2 — Engenharia de dados

- Implementar ingestão NASA POWER.
- Integrar SMAP e GPM.
- Construir armazenamento Bronze.
- Padronizar os dados na Silver.
- Gerar indicadores na Gold.

## Fase 3 — Motor analítico

- Definir características das culturas.
- Criar indicadores comparáveis.
- Implementar regras agronômicas.
- Desenvolver comparação multicritério.
- Implementar simulação What If.

## Fase 4 — Aplicação

- Criar API com FastAPI.
- Criar mapa com MapLibre.
- Desenvolver painéis.
- Integrar cenários.
- Exibir evidências e incertezas.

## Fase 5 — Validação

- Conferir os dados.
- Validar premissas.
- Comparar estratégias.
- Identificar limitações.
- Preparar demonstração.

---

# 11. Critérios de sucesso

O MVP deverá demonstrar:

- Integração de diferentes fontes ambientais.
- Pipeline de dados funcional.
- Indicadores ambientais reproduzíveis.
- Comparação de pelo menos três estratégias de rotação.
- Simulação de cenários hipotéticos.
- Explicabilidade dos resultados.
- Identificação de informações ausentes.
- Visualização geoespacial.
- Transparência científica.

Não prometer aumento de produtividade, redução de custos ou recuperação efetiva do solo sem validação em campo.

---

# 12. Diferenciação competitiva

O FIELDWISE não será apenas:

- Um mapa climático.
- Um dashboard de satélite.
- Um catálogo de culturas.
- Uma ferramenta genérica de IA.
- Um sistema de previsão meteorológica.

Será um ambiente integrado de experimentação de decisões agrícolas.

Seu diferencial será conectar observações ambientais, características do solo, necessidades das culturas e prioridades do agricultor em cenários comparáveis e explicáveis.

---

# 13. Visão de longo prazo

Após o hackathon, o projeto poderá evoluir para:

- Digital Twin de propriedades agrícolas.
- Monitoramento ambiental contínuo.
- Alertas antecipados de vulnerabilidade.
- Integração com sensores de campo.
- Integração com estações meteorológicas.
- Histórico de decisões agrícolas.
- Expansão para diferentes regiões.
- Novas culturas e sistemas produtivos.
- Inteligência territorial em escala regional.

O Digital Twin será uma evolução, não uma dependência do MVP.

---

# 14. Próxima decisão estratégica

Antes de desenvolver, precisamos definir:

1. Qual propriedade ou região será utilizada como referência?
2. Quais culturas serão analisadas?
3. Qual será a rotação atual?
4. Quais dados locais de solo estão disponíveis?
5. Quais prioridades do agricultor serão consideradas?

**Primeira entrega técnica:** construir um pipeline que obtenha dados históricos da NASA POWER para uma região agrícola do Paraná, organize as informações e produza os primeiros indicadores ambientais.

---

# 15. Princípio central do FIELDWISE

Não competir pela quantidade de dados, mas pela qualidade das decisões.

Uma plataforma que cruza três fontes corretamente, explica suas conclusões e demonstra suas limitações pode ser muito mais valiosa do que uma plataforma que cruza dezenas de datasets sem consistência científica.

**FIELDWISE — From Earth Observations to Better Agricultural Decisions.**