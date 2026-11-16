# Spec 05 — App do produtor + aba Analista (modo rápido, 2 h)

> Escopo cortado por prazo em 15/11/2026: sem API (o app lê o JSON do [contrato](contrato-dados.md)), WhatsApp **simulado** dentro do app e sem banco de dados.

## Produtor (tela principal: muito simples)

1. **Escolha a lavoura:** cartões grandes com os talhões demo (🇧🇷 Cascavel, 🇺🇸 Iowa). Na visão futura, aqui fica "toque no mapa".
2. **Quando você vai colher?** Um controle deslizante de data, já posicionado na data padrão.
3. **O que importa mais?** 3 botões grandes: 🛡️ Menos risco · 🌱 Cuidar do solo · 💰 Mais renda.
4. **Resposta (sempre visível e atualizada na hora):**
   - frase grande: "**Colhendo até 10/mar → plante Milho safrinha.** Depois, Milho + braquiária.";
   - uma faixa colorida (linha do tempo) com as bandas de data e um marcador na data escolhida;
   - 3 cartões de opção: semáforo de risco (água e geada/calor), selo de solo, ícone de praga e "por quê?" expansível;
   - botão "e se chover menos / esquentar?", que troca o cenário.
5. **Prévia do WhatsApp:** um balão com o boletim de segunda-feira, que mostra como a mensagem chegaria.

## Aba Analista

- Tabela das estratégias com os 5 campos do desafio: por que, evidências, benefícios, lacunas e riscos.
- Gráfico de probabilidade por data de colheita de cada opção (água, térmico e score).
- Memória do Talhão: dias de solo descoberto por ano + curva de NDVI (se existir no JSON).
- Painel de fontes: cada dado com o tipo de informação, a fonte e a resolução.
- Botão para exportar CSV.

## Regras de UX

- No máximo 3 toques até a resposta.
- Mobile first, letras grandes, alto contraste e poucas cores.
- Idiomas pt/en/es, com seletor no topo.
- Aviso fixo e discreto: "Apoio à decisão. Confirme com seu agrônomo."
- Glossário: termos com ícone ⓘ.

## Aceite

- [ ] Uma pessoa leiga chega à resposta em menos de 1 min.
- [ ] Trocar data, prioridade ou cenário atualiza a resposta na hora.
- [ ] Funciona com o JSON de exemplo e com o JSON real do motor.
- [ ] `npm run build` e os testes passam.
