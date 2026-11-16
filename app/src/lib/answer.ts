import { BandTimeline } from "./bands";
import { formatDayMonth } from "./dates";
import { translate } from "./i18n";
import type { Band, FieldData, Lang, OptionResult, PriorityId } from "./types";

export interface Choice {
  scenarioId: string;
  priority: PriorityId;
  date: string;
}

export interface Answer {
  bands: Band[];
  bestOptionId?: string;
  nextOptionId?: string;
  tippingDate?: string;
  /** Resultados do dia, da melhor nota para a pior. */
  ranked: { optionId: string; result: OptionResult }[];
}

/** Junta tudo o que a tela do produtor precisa para uma escolha. */
export function buildAnswer(data: FieldData, choice: Choice): Answer {
  const priorityResult = data.results[choice.scenarioId]?.[choice.priority];
  const bands = priorityResult?.bands ?? [];
  const timeline = new BandTimeline(bands);
  const byOption = priorityResult?.by_date[choice.date] ?? {};
  const ranked = Object.entries(byOption)
    .map(([optionId, result]) => ({ optionId, result }))
    .sort((a, b) => b.result.score - a.result.score);
  return {
    bands,
    bestOptionId: timeline.bandAt(choice.date)?.best ?? ranked[0]?.optionId,
    nextOptionId: timeline.nextChange(choice.date)?.best,
    tippingDate: timeline.tippingDate(choice.date),
    ranked,
  };
}

export function optionName(data: FieldData, optionId: string | undefined, lang: Lang): string {
  if (!optionId) return "—";
  return data.options.find((o) => o.id === optionId)?.name[lang] ?? optionId;
}

export interface Hero {
  /** Título curto e grande: "Até 2/mar" ou "Até o fim". */
  deadline: string;
  /** Último dia valendo; vazio quando a opção vai até o fim da janela. */
  tippingDate?: string;
  optionId?: string;
  nextOptionId?: string;
}

/** O destaque da tela: prazo + escolha, e o que vem depois (se mudar de verdade). */
export function buildHero(answer: Answer, lang: Lang): Hero {
  const hasNext = Boolean(answer.tippingDate && answer.nextOptionId);
  return {
    deadline: hasNext
      ? translate(lang, "untilDate", { date: formatDayMonth(answer.tippingDate as string, lang) })
      : translate(lang, "untilEnd"),
    tippingDate: hasNext ? answer.tippingDate : undefined,
    optionId: answer.bestOptionId,
    nextOptionId: hasNext ? answer.nextOptionId : undefined,
  };
}

/** O boletim de segunda, em texto puro, pronto pro WhatsApp. */
export function buildBulletin(data: FieldData, answer: Answer, date: string, lang: Lang): string {
  const best = optionName(data, answer.bestOptionId, lang);
  const bestResult = answer.ranked.find((r) => r.optionId === answer.bestOptionId)?.result;
  const lines = [
    `🌾 ${translate(lang, "bulletinHello", { field: data.field.name })}`,
    `✅ ${translate(lang, "bulletinNow", { date: formatDayMonth(date, lang), option: best })}`,
  ];
  if (answer.tippingDate && answer.nextOptionId) {
    lines.push(
      `⏳ ${translate(lang, "bulletinTipping", {
        date: formatDayMonth(answer.tippingDate, lang),
        option: optionName(data, answer.nextOptionId, lang),
      })}`,
    );
  }
  if (bestResult) {
    const years = (r: { years: number; of: number }) => translate(lang, "yearsOf", { years: r.years, of: r.of });
    lines.push(
      `💧 ${translate(lang, "bulletinRisk", {
        water: years(bestResult.water_risk),
        thermalLabel: translate(lang, bestResult.thermal_risk.kind),
        thermal: years(bestResult.thermal_risk),
      })}`,
    );
  }
  lines.push(`ℹ️ ${translate(lang, "bulletinFooter")}`);
  return lines.join("\n");
}
