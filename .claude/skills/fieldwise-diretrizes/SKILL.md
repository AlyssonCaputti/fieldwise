---
name: fieldwise-diretrizes
description: Regras de trabalho do projeto FIELDWISE (NASA Space Apps 2026, desafio "Field Shift: Adapting Farms with NASA Data"). Use SEMPRE antes de planejar, propor ideias, revisar, arquitetar ou implementar qualquer coisa do FIELDWISE — garante aderência exata ao desafio, inovação verificável, foco no dia a dia do produtor, impacto de curto prazo, pesquisa a fundo com poucos tokens e o portão de aprovação do usuário.
---

# Diretrizes do FIELDWISE

## Onde está o quê

| Arquivo | Conteúdo |
|---|---|
| `docs/desafio/enunciado.md` | Enunciado oficial completo. **Leia antes de propor qualquer coisa.** |
| `docs/desafio/recursos.md` | Aba "Resources" do site oficial. Se não existir, peça ao usuário: o site é bloqueado nesta rede por um erro de certificado. |
| `docs/sdd/` | **Fonte de verdade:** visão do produto (00-produto) e spec/design/tasks de cada etapa. Os planos antigos estão em `docs/historico/`. |
| `CLAUDE.md` | Estilo de código obrigatório (OOP, legível, comentários em 1ª pessoa e curtos). |
| `.claude/agents/` | `engenheiro-dados`, `engenheiro-motor`, `designer-app` e `revisor-qualidade`. |
| `docs/dados/catalogo_dados.md` | Schemas e uso de cada dataset (mantido pela skill `catalogo-dados`). |

## Pedido do dono do projeto (vale para tudo)

> "Algo que ainda não tem disponível na internet, que bata exatamente com o que a atividade pede, que ajude na tarefa e quem ela atende, pensando no dia a dia deles e no que mais impacta no curto prazo."

1. **Aderência:** toda funcionalidade se liga a um item do enunciado (Objectives ou Potential Considerations). O que não se liga vai para "visão de futuro". Mantenha a tabela "exigência → como atendemos" no plano.
2. **Inovação verificável:** antes de dizer "inédito", compare com o ZARC (MAPA/Embrapa), apps de clima e agro e os repositórios do Field Shift 2026 no GitHub. Diga "até onde pesquisamos", nunca "não existe".
3. **Global e dia a dia:**
   - A solução precisa servir ao mundo todo: o núcleo é global e o que é regional vai num Perfil Regional.
   - Demo: Cascavel-BR + Iowa-US.
   - Personas: o **produtor** (app muito simples + WhatsApp) e o **analista** (aba Analista).
   - Prefira mensagens com prazo concreto a dashboards.
4. **Curto prazo:** priorize o que muda uma decisão **nesta safra**.
5. **Rigor:**
   - Classifique toda informação como observado, derivado, informado pelo produtor, estimado ou desconhecido.
   - Mostre fonte, resolução e incerteza.
   - O What If é hipótese, não previsão.
   - Nada de prometer produtividade.

## Como pesquisar: a fundo, mas barato

- Comece pelo que já está nos arquivos do projeto (catálogo, plano, enunciado) antes de ir à web.
- Prefira APIs com resposta estruturada a páginas HTML. A API da NASA POWER e o catálogo CMR funcionam nesta rede. O site spaceappschallenge.org não funciona (erro de certificado).
- Delegue leituras longas de páginas a um subagente e peça só a conclusão.
- Faça buscas em paralelo, numa rodada só. Não repita URLs que já falharam.
- Registre o que aprendeu no arquivo certo (catálogo ou plano) para não pesquisar de novo.

## Como responder ao usuário

- Português.
- Quando pedirem comparação, use **tabela simples no chat**, estilo planilha, e não publique artifact.
- Seja direto e dê uma recomendação.

## Portão de aprovação (obrigatório)

- Não comece arquitetura detalhada nem código sem aprovação explícita.
- Siga uma etapa por vez (dados → motor → API → canais → frontend) e peça aprovação ao fim de cada uma.
- Aprovação de uma etapa não vale para a próxima.

## MVP simples

- Python + Parquet/DuckDB + FastAPI. Sem Airflow, PostGIS ou Spark.
- Pré-processe os dados da demo.
- Tenha um plano B para cada dependência externa (Earthdata, Twilio).
