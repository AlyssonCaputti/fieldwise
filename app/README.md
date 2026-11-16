# FIELDWISE — app do produtor + aba Analista

App web (Next.js) do FIELDWISE, NASA Space Apps 2026, desafio "Field Shift".
Ele responde ao produtor, em uma tela: **até que data de colheita a próxima cultura continua sendo a melhor escolha** (o Ponto de Virada), usando dados da NASA já processados pelo motor (`pipeline/`).

- **Para quem:** produtores (tela simples, mobile first) e agrônomos/analistas (aba Analista).
- **Sem backend:** o app só lê JSON estático de `public/data/` (contrato em `docs/sdd/05-app/contrato-dados.md`).

## Funcionalidades

**Produtor** (`/`)

1. Cartões grandes para escolher a lavoura (Cascavel 🇧🇷, Iowa 🇺🇸).
2. Controle deslizante da data de colheita.
3. Três botões de prioridade: 🛡️ menos risco · 🌱 cuidar do solo · 💰 mais renda.
4. Resposta ao vivo: frase grande com o prazo, linha do tempo colorida com marcador, 3 cartões com semáforo (água, geada/calor em "x de N anos"), selo de solo, pragas e "por quê?".
5. Cenários What If: clima normal, menos chuva, +2 °C.
6. Prévia do boletim de segunda no WhatsApp, gerado dos mesmos dados.
7. Idiomas pt/en/es, glossário ⓘ e aviso "Apoio à decisão — confirme com seu agrônomo".

**Analista** (aba no topo ou `/analista`)

- Tabela das estratégias com os 5 campos (por que, evidências com tipo de informação e fonte, benefícios, lacunas, riscos). As estratégias são calculadas uma vez, na data padrão.
- Gráfico de nota / chance de falta de água / chance térmica por data de colheita, para cada opção.
- Memória do Talhão (dias de solo descoberto por ano + NDVI), relevo e umidade do solo atual, com "ainda não disponível" quando o JSON não traz.
- Painel de fontes de dados.
- Exportação CSV (estratégias e resultados por data).

## Estrutura

```text
src/app/            rotas (/ e /analista)
src/components/     componentes pequenos (farmer/, analyst/, ui.tsx, AppShell.tsx)
src/hooks/          busca dos JSONs
src/lib/            lógica de domínio testável (faixas, frase, boletim, semáforo, CSV, i18n)
tests/              testes Jest (lib + validação dos JSONs de public/data)
public/data/        saída do motor (fields.json + <talhão>.json)
scripts/            gerador de dados de exemplo (MOCK)
```

## Rodar localmente

Requer Node 24 e npm 11.

```bash
npm install
npm run dev        # http://localhost:3000
```

Não há variáveis de ambiente: o app não usa banco nem segredos.

### Dados

Os arquivos reais vêm do motor (na raiz do repositório):

```bash
.venv/Scripts/python -m fieldwise_engine.cli export --all --out app/public/data/
```

Para gerar dados de exemplo sem o motor, `node scripts/generate-mock.mjs` escreve em `scripts/mock/` (nunca sobrescreve `public/data/`). Copie de lá se precisar. Arquivos MOCK têm `"generated_at": "MOCK"` e o app mostra um aviso.

## Testes e qualidade

```bash
npm test           # Jest: lógica de domínio + validação dos JSONs de public/data
npm run lint       # Prettier (check) + ESLint
npm run typecheck  # tsc --noEmit
npm run build      # build de produção
```

## Pendências (cortadas pelo prazo de 2 h)

Itens do padrão da empresa (`padrao-stack-empresa`) que ainda faltam:

- Husky + commitlint + commitizen (hook `commit-msg`).
- CI no GitHub Actions (`.github/workflows/ci.yml`).
- Docker / `infra/compose.yaml`, PostgreSQL, migrations e seed (o app hoje não tem banco).
- Testes e2e (`jest.e2e.config.js`) e testes de componentes React.
- Plugins de ESLint para JSON, Markdown e CSS do config padrão.
- shadcn/ui (usei Tailwind puro para ganhar tempo).
- Deploy.

Do produto:

- Mapa com camadas (NDVI, geada, SMAP) e escolha de lavoura pelo mapa/GPS.
- Bot de WhatsApp real (hoje é só a prévia).
- Controles finos do What If (chuva ±%, °C, pesos) na aba Analista.
- Modo escuro e funcionamento offline (PWA).
