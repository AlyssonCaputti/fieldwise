# SDD — Spec-Driven Development do FIELDWISE

A gente constrói **etapa por etapa**. Cada etapa passa por 3 documentos e por 2 aprovações do dono do projeto.

```
spec.md  ──►  design.md  ──►  tasks.md  ──►  código + testes  ──►  revisão  ──►  ✅ aprovado
 (o quê e      (como: classes,   (checklist     (TDD)               (agente
  por quê)      dados, decisões)  pequeno)                           revisor)
```

| Documento | Responde | Quem aprova |
|---|---|---|
| `spec.md` | O que a etapa entrega, para quem e com quais critérios de aceite | Dono do projeto |
| `design.md` | Como vamos construir: classes, fluxo, tabelas e decisões | Dono do projeto |
| `tasks.md` | Lista de tarefas pequenas e verificáveis, cada uma com seu teste | Executada pelo agente da etapa |

## Regras

1. Não se escreve código de uma etapa sem a `spec.md` e o `design.md` aprovados.
2. Cada tarefa do `tasks.md` só é marcada `[x]` quando tem teste passando.
3. Se o código precisar fugir do design, primeiro atualiza o `design.md`, depois o código.
4. No fim da etapa, o agente `revisor-qualidade` confere o código contra a spec e o [CLAUDE.md](../../CLAUDE.md).

## Etapas

| # | Etapa | Pasta | Agente | Status |
|---|---|---|---|---|
| 0 | Produto (visão global) | [00-produto](00-produto/spec.md) | — | ✅ aprovada (15/11/2026) |
| 1 | Dados | [01-dados](01-dados/) | `engenheiro-dados` | ✅ POWER, SoilGrids, NASADEM, MODIS, SMAP; talhões validados · ⏳ HLS e GPM pós-hackathon |
| 2 | Motor (Ponto de Virada, score, What If) | [02-motor](02-motor/) | `engenheiro-motor` | ✅ pronto (158 testes) · validação em [validacao.md](02-motor/validacao.md) |
| 3 | SI da Memória do Talhão | — | — | ✂️ simplificada: regra de limiar de NDVI dentro da etapa 1 (prazo de 2 h) |
| 4 | API | — | — | ✂️ trocada por export JSON pré-calculado ([contrato](05-app/contrato-dados.md)) |
| 5 | App do produtor + aba Analista | [05-app](05-app/spec.md) | `designer-app` | ✅ pronto (26 testes, build ok): produtor + Analista + mapas |
| 6 | WhatsApp | — | — | ✂️ prévia simulada dentro do app; bot real é pós-hackathon |
| 7 | Demo (vídeo, slides, página) | [07-demo](07-demo/roteiro.md) | — | 📝 roteiro pronto; gravar vídeo |

> **15/11/2026:** o dono do projeto tem 2 h no total. O escopo foi cortado e ele autorizou seguir sem aprovação a cada etapa, desde que tudo seja verificado (testes, build, conferência) antes de reportar.
