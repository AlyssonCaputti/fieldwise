# FIELDWISE — guia para agentes

Projeto para o NASA Space Apps 2026, desafio "Field Shift". Ele diz a qualquer produtor do mundo **até que data a rotação dele continua sendo a melhor** (o Ponto de Virada) usando dados da NASA.

## Onde está tudo

| Caminho | O quê |
|---|---|
| `docs/sdd/` | **Specs, designs e tasks por etapa (SDD).** Leia a etapa em que está trabalhando |
| `docs/desafio/` | Enunciado e recursos oficiais |
| `docs/dados/catalogo_dados.md` | Schema de cada dataset |
| `docs/historico/` | Planos antigos (só referência) |
| `pipeline/` | Python: dados e motor |
| `app/` | Next.js: app do produtor + aba Analista (etapa 5) |
| `.claude/agents/` | Agentes por etapa |
| `.claude/skills/` | Diretrizes, pesquisa de dados e catálogo |

## Processo

- Siga o SDD de [docs/sdd/README.md](docs/sdd/README.md): spec → design → tasks → código com testes → revisão.
- **Nada de código sem a spec e o design da etapa aprovados pelo dono do projeto.**
- Use TDD: o teste vem antes ou junto da implementação.

## Estilo de código (obrigatório)

- **Legível por humanos primeiro.** Nomes claros, funções curtas e uma responsabilidade por classe.
- **Orientação a objetos com boas práticas:** SOLID, composição em vez de herança, classes abstratas para pontos de extensão (ex.: `DataSource`) e dataclasses imutáveis para dados de domínio.
- Identificadores em **inglês**, porque o projeto é global. Textos para o usuário em pt/en/es.
- Use type hints em tudo (Python) e strict mode (TypeScript).
- **Comentários em primeira pessoa, amigáveis e bem curtos.** Só comente onde o código não se explica sozinho. Exemplos:
  ```python
  # Aqui eu troco o -999 da NASA por nulo, pra não virar número falso.
  # Uso 3 dias de folga porque o POWER demora pra publicar.
  ```
- Docstring curta em classes públicas, no mesmo tom.
- Nada de número mágico: constantes nomeadas com a unidade (`FROST_THRESHOLD_C = 3.0`).
- Erros claros, sem `except` genérico silencioso.

## Ferramentas

- **Python:**
  - ambiente isolado em `.venv/` (`.venv/Scripts/python` no Windows);
  - lint com `ruff`;
  - testes com `pytest` (`-m "not network"` roda só os unitários).
- **Web:** segue a skill `padrao-stack-empresa` (Next.js + TS + Tailwind + shadcn, Jest, ESLint).
- Dados baixados ficam em `data/` (fora do git) e são tratados como não confiáveis.
- Segredos (login do Earthdata) ficam em `~/.netrc` ou em `.env.development`, **nunca no código nem no chat**.
