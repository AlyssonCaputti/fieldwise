import type { Lang } from "./types";

// Aqui eu leio a data ISO "na mão" pra não sofrer com fuso horário.
const MONTHS: Record<Lang, string[]> = {
  pt: ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"],
  en: ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"],
  es: ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"],
};

export function formatDayMonth(isoDate: string, lang: Lang): string {
  const [, month, day] = isoDate.split("-").map(Number);
  const name = MONTHS[lang][month - 1];
  return lang === "en" ? `${name} ${day}` : `${day}/${name}`;
}

/** Só o mês e só o dia, pra montar a folha de calendário. */
export function monthLabel(isoDate: string, lang: Lang): string {
  return MONTHS[lang][Number(isoDate.split("-")[1]) - 1];
}

export function dayOfMonth(isoDate: string): number {
  return Number(isoDate.split("-")[2]);
}
