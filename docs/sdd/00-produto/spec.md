# Spec 00 — Produto FIELDWISE (visão global)

> Substitui o plano_v3, que está em [historico/](../../historico/).
> Desafio: [enunciado](../../desafio/enunciado.md) · [recursos](../../desafio/recursos.md) · Dados: [catálogo](../../dados/catalogo_dados.md)

## 1. O problema global

Em quase toda região agrícola do mundo existe **uma janela curta de decisão logo depois da colheita principal**: plantar outra cultura comercial, plantar uma cobertura para o solo ou deixar a área parada (pousio). A melhor escolha muda **conforme a data em que a colheita termina**, a água que está no solo agora e o risco de frio ou calor que vem pela frente. Quando a decisão é ruim, o resultado é safra perdida ou solo descoberto, com erosão e perda de matéria orgânica.

| Região | Colheita principal | Decisão da janela |
|---|---|---|
| Brasil (PR, MT, GO) | Soja | Milho safrinha, milho + braquiária, trigo ou cobertura (aveia + nabo)? |
| EUA (Corn Belt) | Milho / soja | Centeio de cobertura ainda se estabelece antes do inverno, ou não compensa? |
| Índia (Punjab) | Arroz | Trigo tardio (calor no enchimento de grãos), lentilha ou mostarda? |
| África Oriental | Safra das chuvas longas | Feijão-caupi, sorgo ou cobertura nas chuvas curtas? |
| Europa | Trigo | Cultura intercalar ou adubo verde antes do inverno? |

**O FIELDWISE responde, para qualquer coordenada do planeta:** "até que data o seu plano continua sendo o melhor, o que fazer depois dessa data e por quê". A esse prazo damos o nome de **Ponto de Virada**.

## 2. Usuários

| Persona | Onde está | O que precisa | Canal |
|---|---|---|---|
| **Produtor** (consumidor final) | No campo, com celular simples | Uma resposta clara: "faça X até o dia Y" | **App próprio, muito simples** + WhatsApp |
| **Analista** (agrônomo, técnico de extensão, cooperativa, pesquisador) | Escritório ou campo | Ver evidências, dados, incertezas e comparar estratégias | **Aba Analista** |

## 3. Experiência do produtor (ultra simples)

Uma tela principal e uma pergunta por vez:

1. **Onde fica sua lavoura?** O produtor toca no mapa ou usa o GPS.
2. **O que você plantou e quando pretende colher?** Escolhe a cultura e uma data.
3. **O que importa mais para você?** Toca num de 3 ícones: 🛡️ menos risco · 🌱 cuidar do solo · 💰 mais renda.
4. **Resultado:** uma frase grande, um prazo e 3 cartões.
   > **"Colhendo até 10/mar, plante milho safrinha. Depois disso, milho com braquiária."**
   - Cada cartão mostra uma estratégia, com semáforo de risco e um selo de solo.
   - Um controle deslizante responde "e se eu colher no dia ___?".

Regras de experiência:
- No máximo 3 toques até o resultado.
- Texto curto, com ícones e sem jargão. Termos técnicos têm um botão "o que é isso?".
- Funciona no celular com internet fraca.
- Interface em português, inglês e espanhol para começar.

## 4. Aba Analista

Para quem precisa saber **o que está por trás** da recomendação:
- Mapa do talhão com camadas: NDVI, zonas de geada e erosão (relevo) e umidade do SMAP.
- Linha do tempo da **Memória do Talhão**: dias de solo descoberto em cada ano.
- Tabela das estratégias com os 5 campos que o desafio pede: por que foi sugerida, evidências, benefícios, lacunas de informação e riscos para revisão local.
- Cada número mostra o tipo de informação (observado, derivado, informado, estimado ou desconhecido), a fonte, a resolução e a incerteza.
- Controles do What If: chuva ±%, temperatura ±°C, data de colheita e pesos.
- Exportar CSV.

## 5. Como fica global

- **Núcleo global:** dados NASA globais (POWER, SMAP, HLS, GPM, NASADEM e ECOSTRESS), SoilGrids e os coeficientes de cultura da FAO-56.
- **Perfil Regional:** um arquivo de configuração por região define as culturas, as opções da janela, os limiares de risco e os adaptadores locais opcionais (mapa de culturas, solo e preços). Adicionar uma região nova = adicionar um perfil, sem mexer no código.
- **Adaptadores de mapa de culturas:**
  - **ESA WorldCereal** (global);
  - **MapBiomas** (Brasil);
  - **USDA CDL** (EUA, recurso oficial do desafio).
- **Demo:**
  1. Cascavel, Brasil (soja → safrinha);
  2. Iowa, EUA (milho/soja → centeio de cobertura). Usa os recursos oficiais dos EUA: CDL, SSURGO e CoCoRaHS;
  3. Punjab, Índia, se houver tempo.

## 6. Requisitos

**Funcionais:**
- RF1 — Calcular o Ponto de Virada para qualquer coordenada que tenha Perfil Regional.
- RF2 — Comparar pelo menos 3 estratégias, incluindo a atual, com os 5 campos explicativos.
- RF3 — What If de data de colheita, chuva, temperatura e prioridade.
- RF4 — Memória do Talhão: dias de solo descoberto por ano, calculados por SI sobre o NDVI.
- RF5 — Mapa de vulnerabilidades: geada e calor, erosão, estresse hídrico.
- RF6 — Comparar o pluviômetro do produtor com a chuva do satélite.

**Não funcionais:**
- RNF1 — Rastreabilidade total: cada valor sabe de onde veio.
- RNF2 — Os dados da demo são pré-processados, e o What If responde em menos de 2 s.
- RNF3 — Código legível, orientado a objetos e testado, seguindo o [CLAUDE.md](../../../CLAUDE.md).
- RNF4 — Nada de prometer produtividade. Sempre mostrar que é apoio à decisão.

## 7. Critérios de aceite do produto

- [ ] Um produtor real (ou alguém leigo) chega ao resultado em menos de 1 minuto, sem ajuda.
- [ ] O Ponto de Virada de Cascavel é coerente com o ZARC, e o de Iowa com as recomendações de cobertura do Midwest.
- [ ] Todo item do enunciado está ligado a uma funcionalidade (ver a tabela no catálogo e no plano v3).

## 8. Stack (decisão)

| Parte | Tecnologia | Observação |
|---|---|---|
| Dados e motor | Python 3 (OOP, pytest), Parquet + DuckDB | **Fora do padrão da empresa**: o ecossistema geoespacial é Python. Validar com a TI se for para produção |
| API | A decidir na etapa 4 (FastAPI × rotas do Next.js) | — |
| App do produtor + aba Analista | **Next.js + React + TypeScript + Tailwind + shadcn** | Segue a skill `padrao-stack-empresa` |
| Banco do app | PostgreSQL (padrão da empresa) | Entra na etapa 4/5 |
