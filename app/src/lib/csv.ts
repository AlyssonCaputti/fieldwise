import type { FieldData, Lang, PriorityId } from "./types";

// Aqui eu escapo aspas, vírgulas e quebras de linha do jeito que o Excel espera.
export function csvCell(value: unknown): string {
  if (value === null || value === undefined) return "";
  const text = String(value);
  return /[",\n;]/.test(text) ? `"${text.replace(/"/g, '""')}"` : text;
}

export function toCsv(header: string[], rows: unknown[][]): string {
  return [header, ...rows].map((r) => r.map(csvCell).join(",")).join("\n") + "\n";
}

const RESULT_HEADER = [
  "field",
  "scenario",
  "priority",
  "harvest_date",
  "option",
  "score",
  "water_p",
  "water_years",
  "thermal_p",
  "thermal_kind",
  "thermal_years",
  "of_years",
  "soil",
  "pest",
  "income",
];

/** Uma linha por data × opção, pro analista abrir na planilha. */
export function resultsToCsv(data: FieldData, scenarioId: string, priority: PriorityId): string {
  const byDate = data.results[scenarioId]?.[priority]?.by_date ?? {};
  const rows: unknown[][] = [];
  for (const date of data.harvest_dates) {
    for (const option of data.options) {
      const r = byDate[date]?.[option.id];
      if (!r) continue;
      rows.push([
        data.field.id,
        scenarioId,
        priority,
        date,
        option.id,
        r.score,
        r.water_risk.p,
        r.water_risk.years,
        r.thermal_risk.p,
        r.thermal_risk.kind,
        r.thermal_risk.years,
        r.water_risk.of,
        r.soil,
        r.pest,
        r.income,
      ]);
    }
  }
  return toCsv(RESULT_HEADER, rows);
}

/** As estratégias com os 5 campos do desafio; listas viram texto separado por " | ". */
export function strategiesToCsv(data: FieldData, lang: Lang): string {
  const header = ["field", "strategy", "current", "why", "evidence", "benefits", "gaps", "risks"];
  const rows = data.strategies.map((s) => [
    data.field.id,
    s.name[lang],
    s.is_current,
    s.why,
    s.evidence.map((e) => `${e.text} [${e.info_type}; ${e.source}]`).join(" | "),
    s.benefits.join(" | "),
    s.gaps.join(" | "),
    s.risks.join(" | "),
  ]);
  return toCsv(header, rows);
}
