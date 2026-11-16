# Demo: roteiro e pitch

Confira no site oficial o formato exato da entrega (página do projeto, vídeo curto e/ou slides). Este roteiro cabe em cerca de 2 min e tem uma versão de 30 s.

## Frase de abertura (5 s)
**"Toda colheita abre uma janela de poucas semanas. O FIELDWISE diz ao produtor até que dia o plano dele ainda vale, e o que fazer depois disso."**

## Roteiro de 2 minutos

| Tempo | Tela | Fala |
|---|---|---|
| 0:00 a 0:15 | Foto da lavoura | "Depois da colheita principal, o produtor tem poucas semanas para decidir o que vem a seguir: outra cultura, uma cobertura ou nada. Errar custa safra, ou deixa o solo descoberto." |
| 0:15 a 0:35 | App: escolher Cascavel, Brasil, prioridade "Mais renda" | "O Seu João planta soja no Paraná. A colheita atrasou. Ele abre o FIELDWISE e escolhe a lavoura." |
| 0:35 a 0:55 | Deslizar a data de colheita | "Ele arrasta a data. O app responde na hora: **colhendo até 2 de março, ainda dá milho safrinha; depois disso, aveia com nabo.** Esse é o **Ponto de Virada**." |
| 0:55 a 1:10 | Card "Sua rotação atual" ao lado da recomendação, e cenário "Seco (15% menos chuva)" | "O app compara com o que ele já faz hoje, a rotação atual. Se o ano vier mais seco, a resposta muda, e ele vê o porquê." |
| 1:10 a 1:25 | Trocar para Iowa, EUA, prioridade "Mais renda" | "O mesmo motor responde em Iowa: **centeio de cobertura até 21 de outubro.** Foi desenhado para ser global: cada região é um arquivo de perfil. Hoje temos 2 regiões." |
| 1:25 a 1:45 | Aba Analista | "Para o agrônomo, cada número mostra a origem: 30 anos de clima da NASA POWER, solo do SoilGrids, NDVI do MODIS e relevo do NASADEM. Mostra se é observado ou estimado e quantos anos de 30 tiveram problema." |
| 1:45 a 2:00 | Prévia do WhatsApp | "A ideia é o produtor receber isso no WhatsApp, o canal que ele já usa. Hoje é uma prévia. **Apoio à decisão, não substitui o agrônomo.**" |

Aviso ao apresentador: NÃO demonstrar Iowa com prioridade "solo" depois de 10/11. Problema conhecido: recomenda pousio.

## Versão de 30 s
"Depois de cada colheita existe uma janela curta de decisão. O FIELDWISE junta 30 anos de dados da NASA, o solo e as prioridades do produtor para responder uma coisa simples: **até que dia o plano ainda vale, e o que fazer depois.** Desenhado para ser global, hoje com 2 regiões: Cascavel, no Brasil, e Iowa, nos EUA. Para o produtor, uma frase. Para o agrônomo, a evidência."

## O que os dados fazem de fato

1. Entram na decisão: NASA POWER (30 anos de clima diário, grade de cerca de 55 km), SoilGrids (solo), MODIS NDVI (2000 a 2026).
2. Mostrados, mas fora do cálculo: NASADEM (relevo, em % da área, ainda não entra na conta de geada) e SMAP L4 (umidade do solo agora).
3. No mapa: camadas do GIBS.
4. Cenários: "Normal" e "Seco (15% menos chuva)".

## Como atendemos o desafio

| Pedido do desafio | FIELDWISE | Status |
|---|---|---|
| Ferramenta de apoio à decisão | Ponto de Virada e opções comparadas | ✅ |
| Observações da NASA | POWER, MODIS e SoilGrids na decisão; NASADEM, SMAP e GIBS mostrados | parcial |
| Solo local | SoilGrids (laudo do produtor ainda não) | parcial |
| Características das culturas | Tabela com fonte citada, marcada "a validar" | parcial |
| Prioridades do agricultor | Risco, solo e renda | ✅ |
| Estratégias, incluindo a atual | Opções comparadas com "Sua rotação atual" | ✅ |
| Saúde do solo | Dias de solo coberto, palhada, chuva sobre solo exposto | ✅ |
| Adaptação | Cenário "Seco (15% menos chuva)" | parcial |
| Épocas de solo descoberto | Memória do Talhão: regra transparente sobre o NDVI do MODIS | ✅ |
| Explicar incerteza e limites | Tipo de informação, "x de 30 anos" e aviso de validação local | ✅ |
| HLS, GPM, ECOSTRESS, GRACE | Não construídos | ainda não |

## Perguntas difíceis e respostas honestas

1. **"Isso usa SI?"** Não. A Memória do Talhão é uma regra fixa: NDVI do MODIS abaixo de 0,35 em composições de 16 dias. É transparente e auditável. Comparar com métodos de SI é próximo passo.
2. **"A resolução de 55 km serve?"** É a grade do POWER. Ela não vê a lavoura. Por isso o app mostra incerteza e pede validação local. HLS de 30 m é próximo passo.
3. **"Validaram com o ZARC?"** Só com a portaria de 2019. Nossa virada sai cerca de 10 dias depois, provavelmente pela grade de 55 km. O centeio de Iowa bate com a orientação da Iowa State para a prioridade de renda. Os parâmetros agronômicos estão "a validar".
4. **"Funciona em qualquer lugar?"** Não ainda. Foi desenhado para ser global: cada região é um arquivo de perfil. Hoje são 2 regiões.
5. **"As margens em Cascavel são negativas."** São valores de referência, indicativos. Precisam de preços locais para valer.

## Próximos passos

1. Comparar métodos de SI com a regra do NDVI.
2. Usar SMAP e NASADEM no cálculo.
3. HLS 30 m, GPM, ECOSTRESS e GRACE.
4. Módulo de pluviômetro do produtor.
5. Bot real de WhatsApp.
6. Validar com agrônomos e mapas de culturas (MapBiomas e CDL), com preços locais.
7. Novas regiões.
