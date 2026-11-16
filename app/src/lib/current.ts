import type { FieldData } from "./types";

// Acho a opção da janela da rotação atual: o último item da sequência que é uma opção do talhão.
export function currentOptionId(data: FieldData): string | undefined {
  const sequence = data.strategies.find((s) => s.is_current)?.sequence ?? [];
  const optionIds = new Set(data.options.map((o) => o.id));
  return [...sequence].reverse().find((id) => optionIds.has(id));
}

// Escondi o +2 °C até eu corrigir as datas limite de plantio no motor.
export const HIDDEN_SCENARIOS = ["hot"];

export function visibleScenarios<T extends { id: string }>(scenarios: T[]): T[] {
  return scenarios.filter((s) => !HIDDEN_SCENARIOS.includes(s.id));
}

// O cenário padrão é sempre o "base".
export function defaultScenarioId(scenarios: { id: string }[]): string {
  const visible = visibleScenarios(scenarios);
  return visible.find((s) => s.id === "base")?.id ?? visible[0]?.id ?? "base";
}
