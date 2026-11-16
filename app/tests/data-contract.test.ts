import { readFileSync } from "node:fs";
import { join } from "node:path";
import { buildAnswer, buildHero } from "@/lib/answer";
import type { FieldData, FieldSummary } from "@/lib/types";

// Aqui eu confiro que os JSONs de public/data (reais ou mock) batem com o contrato.
const DATA_DIR = join(__dirname, "..", "public", "data");
const read = <T>(name: string): T => JSON.parse(readFileSync(join(DATA_DIR, name), "utf8")) as T;
const OPTION_KINDS = ["cash", "cover", "mixed", "fallow"];

const fields = read<FieldSummary[]>("fields.json");

describe("índice de talhões", () => {
  it("lista pelo menos um talhão", () => {
    expect(fields.length).toBeGreaterThan(0);
  });
});

describe.each(fields.map((f) => f.id))("talhão %s", (id) => {
  const data = read<FieldData>(`${id}.json`);

  it("tem a data padrão dentro da janela", () => {
    expect(data.harvest_dates).toContain(data.default_harvest_date);
  });

  it("usa só tipos de opção conhecidos", () => {
    for (const o of data.options) expect(OPTION_KINDS).toContain(o.kind);
  });

  it("tem resultado e bandas contínuas para cada cenário × prioridade", () => {
    for (const s of data.scenarios) {
      for (const p of data.priorities) {
        const result = data.results[s.id]?.[p];
        expect(result).toBeDefined();
        expect(result!.bands[0].from).toBe(data.harvest_dates[0]);
        expect(result!.bands[result!.bands.length - 1].to).toBe(data.harvest_dates[data.harvest_dates.length - 1]);
        expect(Object.keys(result!.by_date[data.default_harvest_date] ?? {})).toHaveLength(data.options.length);
      }
    }
  });

  it("monta o destaque em todas as datas", () => {
    for (const date of data.harvest_dates) {
      const answer = buildAnswer(data, { scenarioId: "base", priority: "risk", date });
      expect(answer.bestOptionId).toBeDefined();
      expect(buildHero(answer, "pt").optionId).toBeDefined();
    }
  });
});
