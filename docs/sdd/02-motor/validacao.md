# Validação do motor (M14), 15/11/2026

Rodei `fieldwise-engine decide` com os dados reais da etapa 1: POWER de 1995 a 2026 e SoilGrids. Em Cascavel entraram 32 temporadas (1995–2026) e em Iowa 31 (1995–2025).

- Não havia SMAP (`umidade_solo`), então a umidade inicial veio do GWETROOT do POWER.
- A água disponível calculada pelo Saxton & Rawls foi de 0,106 m³/m³ em Cascavel (argila ~60 %) e de 0,147 m³/m³ em Iowa.
- Todos os números são **estimados** e estão "a validar".

## Cascavel-BR × ZARC do milho 2ª safra

### O que o motor diz

Fiz a varredura das colheitas de 01/02 a 15/04, com semeadura 2 dias depois. A tabela mostra a chance de evento para o milho safrinha (geada com Tmin ≤ 2 °C na fase "mid", ou déficit severo com ETa/ETc < 0,6 na fase crítica).

| Semeadura | Geada | Déficit | Qualquer evento |
|---|---|---|---|
| 08/02 | 0/32 | 2/32 | 2/32 (6 %) |
| 18/02 | 2/32 | 2/32 | 4/32 (13 %) |
| 23/02 | 5/32 | 1/32 | 6/32 (19 %) |
| 28/02 | 8/32 | 2/32 | 10/32 (31 %) |
| 10/03 | 13/32 | 2/32 | 15/32 (47 %) |
| 20/03 | 18/32 | 1/32 | 19/32 (59 %) |

A chance de evento passa de 20 % em ~25/02, de 30 % em ~28/02 e de 40 % em ~07/03.

O Ponto de Virada muda conforme a prioridade:

| Prioridade | Faixas por data de colheita |
|---|---|
| 🛡️ risco | até 18/02 milho + braquiária · depois aveia + nabo |
| 🌱 solo | até 03/03 milho + braquiária · depois aveia + nabo |
| 💰 renda | até 17/03 milho safrinha · 18/03–03/04 trigo · depois aveia + nabo |

### Comparação com o ZARC

- **Portaria SPA/MAPA nº 393/2025** (milho 2ª safra no PR, safra 2025/26) [link](https://www.gov.br/agricultura/pt-br/assuntos/riscos-seguro/programa-nacional-de-zoneamento-agricola-de-risco-climatico/portarias/2025-2026/parana-pr/port-no-393-milho-2a-safra-pr-ret3.pdf):
  - usa geada com Tmin ≤ 2 °C (o mesmo limiar que eu usei) e ISNA de 0,5–0,6;
  - **não traz a tabela por município**, que fica no SISZARC e no Painel. Não consegui consultar os dois.
- **Portaria nº 354/2019** (última com tabela por município) [link](https://www.gov.br/agricultura/pt-br/assuntos/riscos-seguro/programa-nacional-de-zoneamento-agricola-de-risco-climatico/portarias/safra-2019-2020/parana-pr/port-no-354-milho-2a-safra-pr.pdf):
  - a leitura é **incerta**, porque o PDF veio quebrado;
  - pelo que li, em Cascavel nos solos Tipo 2 e 3, 20 % de risco vai até **10/02** e 30 % até **20/02**. Nada abre depois de 20/02.
- **CNA, 2023** [link](https://cnabrasil.org.br/noticias/mapa-mantem-zarc-do-milho-safrinha-no-parana): no PR, o ZARC do milho safrinha fecha entre 28/02 e 31/03, dependendo do município.

### Leitura

- **🛡️ risco:** a virada fica em ~18/02, coerente com o fim da faixa de 30 % do ZARC (20/02).
- **Risco bruto:** o motor fica **~10–15 dias mais tarde** que o ZARC de 2019 (20 % em 25/02 contra 10/02). Possíveis causas:
  1. A Tmin do POWER é a média de uma célula de ~55 km. Ela suaviza as noites frias que uma estação vê.
  2. As fases têm duração fixa em dias. No frio, o ciclo do milho se alonga e o enchimento de grãos cai mais tarde, no frio. Por isso o motor subestima a geada nas semeaduras tardias.
  3. O ZARC também pune chuva na colheita e usa outro modelo hídrico.
  4. A janela de 2019 pode ter mudado.
- **💰 renda:** a virada sai tarde (17/03), já com ~55 % de chance de evento. A perda assumida de 50 % da receita nos anos ruins é branda demais para uma geada no enchimento. **É uma divergência.** Proposta: aumentar `failure_loss_fraction` ou cortar opções acima de 40 % de risco, como faz o ZARC.

## Iowa-US × recomendações de centeio no Midwest

### O que o motor diz

Fiz a varredura das colheitas de 15/09 a 20/11.

| Prioridade | Faixas |
|---|---|
| 🛡️ risco | até 28/09 trigo de inverno · depois pousio |
| 🌱 solo | até 04/10 trigo de inverno · 05–13/10 centeio · depois pousio |
| 💰 renda | até 30/09 trigo de inverno · depois pousio |

Chance de o centeio se estabelecer (≥ 250 °C·dia, base 0 °C, em 60 dias) por data de semeadura:

| P(estabelecer) | Semeadura (limiar 250) | Limiar 150 | Limiar 350 |
|---|---|---|---|
| ≥ 80 % até | 13/10 | 25/10 | 06/10 |
| 50 % em | 21/10 | 04/11 | 10/10 |
| 20 % em | 28/10 | 09/11 | 19/10 |

O trigo de inverno (≥ 400 °C·dia) se estabelece com ≥ 80 % de chance até 03/10.

### Comparação com as recomendações

- **ISU (CROP 3158)**, num trecho de busca que **não consegui abrir** [link](https://store.extension.iastate.edu/product/15548.pdf): semear o centeio "before two weeks after the average hard frost date… For central Iowa, before October 28".
- **NRCS Iowa**, por resumo de busca, **não verificado**: janela de "mid August to late October".
- **Prazos de programas de incentivo**:
  - [Iowa Farm Bureau, 2017](https://www.iowafarmbureau.com/Article/Deadline-to-CostShare-Cereal-Rye-Cover-Crops-Extended-2-Weeks): prorrogação de emergência para 11–25/11 no centro de Iowa;
  - [IDALS, 2019](https://iowaagriculture.gov/news/cereal-rye-cover-crop-seeding-date-extended-dec-1-statewide): prorrogação até 01/12.

  São prazos administrativos, não agronômicos.
- **Trigo de inverno**:
  - [PFI, 2025](http://practicalfarmers.org/2025/10/best-management-strategies-for-winter-wheat/): a data livre da mosca-de-hesse vai de 16/09 (norte) a 28/09 (sul), e plantar depois do início de outubro custa ~20 % da produção;
  - o centro de Iowa fica em ~20–24/09. Esse valor é interpolação minha.

### Leitura

- **Trigo de inverno: coerente.** O motor dá 03–04/10 como fim, contra fly-free + 10–14 dias e "depois do início de outubro perde".
- **Centeio: o motor é ~1–2 semanas mais conservador** que a ISU. Com o limiar de 250 °C·dia, a chance de estabelecer cai a 50 % em 21/10, e a ISU fala em "antes de 28/10". Com 150 °C·dia (só emergência + 1 folha), o motor bate com o fim de outubro. **O limiar é a principal dúvida.**
- **Com prioridade risco ou renda, o centeio nunca lidera.**
  - O pousio "não tem risco" (não investe nada) e leva de graça os pesos de água e temperatura.
  - O critério hídrico também marca 20–35 % de déficit na fase inicial do centeio no outono. Isso me parece alto. A provável causa é o GWETROOT × saturação, que põe o solo abaixo da capacidade de campo.
  - É uma escolha de metodologia que o dono do projeto precisa validar.

## Desempenho

| Operação | Tempo |
|---|---|
| Preparar o talhão (Parquet + ETo de 32 × 232 dias) | 0,25–1,5 s |
| What If de clima (recalcula tudo) | ~0,3–0,4 s |
| What If de data ou prioridade (só repondera) | 5–20 ms |
| CLI de ponta a ponta | ~2,5 s, com ~1,5 s de import de Python |
| `export --all` | ~1–2 s por talhão |

## Após ajuste (15/11)

Apliquei o ajuste combinado com o dono do projeto (detalhes no `design.md`, item 14): `failure_loss_fraction` 0,5 → 0,8 e corte `max_event_risk` = 0,40 na prioridade renda; pousio neutro em água e temperatura; limiar do centeio 250 → 150 °C·dia. Tudo continua "a validar". Rodei de novo o `decide` (cenário base) e o `export --all`.

### Novas faixas (cenário base)

| Talhão | Prioridade | Antes | Depois |
|---|---|---|---|
| Cascavel | 🛡️ risco | milho + braquiária até 18/02, depois aveia + nabo | milho + braquiária até **16/02**, depois aveia + nabo |
| Cascavel | 🌱 solo | milho + braquiária até 03/03, depois aveia + nabo | milho + braquiária até **23/02**, depois aveia + nabo |
| Cascavel | 💰 renda | milho safrinha até 17/03 · trigo 18/03–03/04 · depois aveia + nabo | milho safrinha até **02/03**, depois aveia + nabo (o trigo saiu da liderança) |
| Iowa | 🛡️ risco | trigo de inverno até 28/09, depois pousio | trigo de inverno até 01/10 · centeio 02/10–08/11 · depois pousio |
| Iowa | 🌱 solo | trigo de inverno até 04/10 · centeio 05–13/10 · depois pousio | trigo de inverno até 02/10 · centeio 03/10–09/11 · depois pousio |
| Iowa | 💰 renda | trigo de inverno até 30/09, depois pousio | trigo de inverno até 01/10 · centeio 02/10–21/10 · depois pousio |

### O que mudou na comparação

- **Cascavel × ZARC:** a virada de renda caiu de 17/03 para 02/03, com ~30–40 % de chance de evento (antes ~55 %). Ficou bem mais perto do ZARC de 2019 (30 % até ~20/02) e do corte de 40 % que ele usa, mas ainda ~10 dias depois. As faixas de risco e solo também recuaram. A diferença que sobra vem da Tmin do POWER suavizada e das fases em dias fixos (veja a leitura acima).
- **Iowa × centeio:** com 150 °C·dia o centeio passa a liderar em risco, solo e renda, o que antes nunca acontecia em risco e renda. Em renda ele lidera até 21/10, perto do "antes de 28/10" da ISU. Em risco e solo o fim vai a 08–09/11, ~10 dias além da ISU. O centeio ainda se estabelece com ≥ 80 % de chance até 25/10 e 50 % em 04/11, e esse número é o que precisa de validação local.
- **Pousio:** deixou de ganhar água e temperatura de graça (vale 0,5 nos dois, e sem eventos). Ele só lidera no fim da janela, depois que o centeio perde a chance de se estabelecer.
- O trigo de inverno quase não mudou (fim em 01–02/10, coerente com o fly-free + 10–14 dias).

## Após mover Cascavel para a lavoura validada (15/11)

O ponto de Cascavel saiu de (−24,86; −53,62) para **(−24,8531; −53,3617)**, ~14 km a NE da cidade. O clima do POWER (0,5°) é praticamente o mesmo; muda o solo (SoilGrids) e o relevo. Rodei o `export --all` (cenário base, colheita padrão).

| Prioridade | Antes (ponto antigo) | Depois (ponto novo) |
|---|---|---|
| 🛡️ risco | milho + braquiária até 16/02, depois aveia + nabo | aveia + nabo até 09/02 · milho + braquiária 10–14/02 · aveia + nabo depois |
| 🌱 solo | milho + braquiária até 23/02, depois aveia + nabo | milho + braquiária até **23/02**, depois aveia + nabo (igual) |
| 💰 renda | milho safrinha até 02/03, depois aveia + nabo | milho safrinha até **02/03**, depois aveia + nabo (igual) |

- Solo e renda não mudaram. Em risco, o fim do milho + braquiária recuou 2 dias (16/02 → 14/02) e apareceu uma faixa curta de aveia + nabo em 01–09/02 (o solo do pixel novo é outro; não investiguei a causa). Isso ainda é "a validar".

## Ajuste 2 (15/11)

Cascavel, prioridade risco, cenário base, mostrava aveia+nabo → milho+braquiária → aveia+nabo. Fiz dois ajustes, todos "a validar":

- `oat_radish` em `br-parana` ganhou `earliest_sowing = "03-01"` (Embrapa Trigo / IAPAR: aveia-preta de março em diante). Quando a colheita é antes disso, a semeadura só é adiada, a opção continua candidata.
- Faixa mínima do `TippingPointFinder` passou de 5 para 7 dias (`MIN_BAND_DAYS`).

Novas faixas (base):

| Talhão | Prioridade | Faixas |
|---|---|---|
| cascavel-br | risco | 01/02–18/02 milho+braquiária → 19/02–15/04 aveia+nabo |
| cascavel-br | solo | 01/02–24/02 milho+braquiária → 25/02–15/04 aveia+nabo |
| cascavel-br | renda | 01/02–02/03 milho safrinha → 03/03–15/04 aveia+nabo |
| iowa-us | risco | 15/09–01/10 trigo de inverno → 02/10–08/11 centeio → 09/11–20/11 pousio |
| iowa-us | solo | 15/09–02/10 trigo de inverno → 03/10–09/11 centeio → 10/11–20/11 pousio |
| iowa-us | renda | 15/09–01/10 trigo de inverno → 02/10–21/10 centeio → 22/10–20/11 pousio |

Sem sanduíche A-B-A em nenhum caso. Iowa não depende dos dois ajustes (faixas longas, sem data mínima nova).
