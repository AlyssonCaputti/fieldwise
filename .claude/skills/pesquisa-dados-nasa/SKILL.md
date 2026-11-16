---
name: pesquisa-dados-nasa
description: Pesquisa e escolhe qual dataset da NASA (ou complementar) é o melhor para uma necessidade do FIELDWISE — ex. "qual dado usar para umidade do solo / geada / solo descoberto / erosão", "esse dataset serve para o talhão?", "tem versão mais nova?", ou quando a aba Resources do desafio trouxer um recurso novo. Compara resolução, período, latência, login e utilidade para o produtor, e registra a decisão no catálogo.
---

# Pesquisa de dados da NASA

Objetivo: para cada necessidade do produto, escolher **o dado que melhor serve ao produtor**, gastando poucos tokens.

## Passo a passo

1. **Comece pelo que já existe.** Leia `docs/dados/catalogo_dados.md`. Se a necessidade já está lá, responda com base nele.
2. **Considere as fontes do desafio.**
   - Os datasets citados em `docs/desafio/enunciado.md`: SMAP, ECOSTRESS, GPM, Landsat, MODIS, NASA POWER, GRACE/GRACE-FO, SRTM/NASADEM e GEDI.
   - A aba Resources, em `docs/desafio/recursos.md`, se existir.
3. **Confirme no catálogo oficial (CMR).** É rápido, estruturado e funciona nesta rede:
   ```bash
   curl -s "https://cmr.earthdata.nasa.gov/search/collections.json?short_name=<SHORT_NAME>" \
     | python -c "import sys,json;[print(e['short_name'],e['version_id'],e['title'],e.get('time_start')) for e in json.load(sys.stdin)['feed']['entry']]"
   ```
   - Para descobrir datasets por tema, troque o filtro por `?keyword=<termo>&page_size=10`.
   - Para listar arquivos de uma área e período, use `granules.json?short_name=..&bounding_box=W,S,E,N&temporal=AAAA-MM-DDT00:00:00Z,AAAA-MM-DDT00:00:00Z`.
4. **NASA POWER:** teste direto, sem login.
   ```
   https://power.larc.nasa.gov/api/temporal/daily/point?parameters=...&community=AG&longitude=..&latitude=..&start=AAAAMMDD&end=AAAAMMDD&format=JSON
   ```
5. **Avalie com a matriz abaixo.** Dê uma nota de 1 a 5 em cada critério:

   | Critério | Pergunta |
   |---|---|
   | Escala | A resolução espacial distingue o talhão (30 m–250 m) ou só a região (9–50 km)? |
   | Histórico | Tem anos suficientes para probabilidades? 20 anos ou mais é o ideal. |
   | Atualidade | Qual é a latência? Serve para o boletim semanal? |
   | Acesso | Exige login no Earthdata? Qual o volume? Tem API simples? |
   | Valor para o produtor | Muda uma decisão desta safra? |
   | Aderência ao desafio | O enunciado cita esse dado ou o fenômeno que ele mede? |

6. **Registre a decisão no catálogo:** a linha da tabela "Escolha para o FIELDWISE" + o plano B. Uma linha por necessidade.

## Regras

- Leituras longas de documentação vão para um subagente, que devolve só a conclusão.
- Faça todas as buscas independentes numa só rodada.
- Nunca troque um dado por outro sem registrar o motivo no catálogo.
- O site spaceappschallenge.org não abre nesta rede (erro de certificado). Peça ao usuário para colar o conteúdo.
