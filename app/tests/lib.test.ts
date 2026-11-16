import { currentOptionId, defaultScenarioId, visibleScenarios } from "@/lib/current";
import { buildAnswer, buildBulletin, buildHero } from "@/lib/answer";
import { BandTimeline, markerPct } from "@/lib/bands";
import { csvCell, resultsToCsv, strategiesToCsv } from "@/lib/csv";
import { formatDayMonth } from "@/lib/dates";
import { translate } from "@/lib/i18n";
import { soilBadge, trafficLight } from "@/lib/risk";
import { fixture } from "./fixture";

const bands = fixture.results.base.risk!.bands;

describe("BandTimeline", () => {
  const timeline = new BandTimeline(bands);

  it("acha a faixa da data e a próxima", () => {
    expect(timeline.bandAt("2027-03-02")?.best).toBe("corn");
    expect(timeline.nextBand("2027-03-02")?.best).toBe("oat");
  });

  it("dá o Ponto de Virada só quando existe uma faixa depois", () => {
    expect(timeline.tippingDate("2027-03-01")).toBe("2027-03-02");
    expect(timeline.tippingDate("2027-03-04")).toBeUndefined();
  });

  it("divide a linha do tempo pelos dias", () => {
    expect(timeline.segments(fixture.harvest_dates).map((s) => s.widthPct)).toEqual([50, 50]);
    expect(markerPct(fixture.harvest_dates, "2027-03-01")).toBe(12.5);
  });
});

describe("datas e traduções", () => {
  it("formata dia/mês por idioma", () => {
    expect(formatDayMonth("2027-03-10", "pt")).toBe("10/mar");
    expect(formatDayMonth("2027-03-10", "en")).toBe("Mar 10");
    expect(formatDayMonth("2027-01-05", "es")).toBe("5/ene");
  });

  it("troca os marcadores", () => {
    expect(translate("pt", "yearsOf", { years: 4, of: 30 })).toBe("4 de 30 anos");
  });
});

describe("semáforo e selo de solo", () => {
  it("classifica a chance", () => {
    expect(trafficLight(0.05)).toBe("green");
    expect(trafficLight(0.1)).toBe("yellow");
    expect(trafficLight(0.4)).toBe("red");
  });

  it("classifica o solo", () => {
    expect(soilBadge(0.8)).toBe("good");
    expect(soilBadge(0.4)).toBe("fair");
    expect(soilBadge(0.1)).toBe("poor");
  });
});

describe("resposta do produtor", () => {
  const choice = { scenarioId: "base", priority: "risk" as const, date: "2027-03-02" };

  it("monta o destaque com o prazo", () => {
    const answer = buildAnswer(fixture, choice);
    expect(answer.ranked[0].optionId).toBe("corn");
    expect(buildHero(answer, "pt")).toEqual({ deadline: "Até 2/mar", tippingDate: "2027-03-02", optionId: "corn", nextOptionId: "oat" });
  });

  it("diz que continua a melhor na última faixa", () => {
    const answer = buildAnswer(fixture, { ...choice, date: "2027-03-04" });
    expect(buildHero(answer, "en")).toEqual({
      deadline: "Until the end",
      tippingDate: undefined,
      optionId: "oat",
      nextOptionId: undefined,
    });
  });

  it("ignora a faixa seguinte quando a opção é a mesma", () => {
    const band = (best: string, from: string, to: string) => ({ ...bands[0], best, from, to });
    const twin = new BandTimeline([
      band("corn", "2027-03-01", "2027-03-02"),
      band("corn", "2027-03-03", "2027-03-03"),
      band("oat", "2027-03-04", "2027-03-04"),
    ]);
    expect(twin.nextChange("2027-03-01")?.best).toBe("oat");
    expect(twin.tippingDate("2027-03-01")).toBe("2027-03-03");
    expect(twin.tippingDate("2027-03-04")).toBeUndefined();
  });

  it("não quebra com prioridade sem resultado", () => {
    const answer = buildAnswer(fixture, { ...choice, priority: "soil" });
    expect(answer.ranked).toEqual([]);
    expect(answer.bestOptionId).toBeUndefined();
  });

  it("gera o boletim do WhatsApp", () => {
    const text = buildBulletin(fixture, buildAnswer(fixture, choice), choice.date, "pt");
    expect(text).toContain("Demo, PR");
    expect(text).toContain("Prazo: até 2/mar. Depois, Aveia.");
    expect(text).toContain("Geada: 3 de 30 anos");
  });
});

describe("CSV", () => {
  it("escapa aspas e vírgulas", () => {
    expect(csvCell('a "b", c')).toBe('"a ""b"", c"');
    expect(csvCell(null)).toBe("");
  });

  it("exporta resultados por data", () => {
    const lines = resultsToCsv(fixture, "base", "risk").trim().split("\n");
    expect(lines).toHaveLength(5);
    expect(lines[1]).toBe("demo,base,risk,2027-03-02,corn,0.8,0.13333333333333333,4,0.1,frost,3,30,0.7,partial,0.5");
  });

  it("exporta estratégias com os 5 campos", () => {
    const lines = strategiesToCsv(fixture, "pt").trim().split("\n");
    expect(lines[0]).toBe("field,strategy,current,why,evidence,benefits,gaps,risks");
    expect(lines[1]).toContain('"Renda ""alta"""');
    expect(lines[1]).toContain("geada | seca");
  });
});

describe("cropGlyph", () => {
  it("usa o id e cai no tipo", async () => {
    const { cropGlyph } = await import("@/lib/crops");
    expect(cropGlyph({ id: "corn_safrinha", kind: "cash" })).toBe("corn");
    expect(cropGlyph({ id: "fallow", kind: "fallow" })).toBe("soil");
    expect(cropGlyph({ id: "x", kind: "cover" })).toBe("grass");
    expect(cropGlyph(undefined)).toBe("seed");
  });
});

describe("squareAround", () => {
  it("fecha o anel e centra no ponto", async () => {
    const { squareAround } = await import("@/lib/geo");
    const ring = squareAround(-24.85, -53.36, 1).geometry.coordinates[0];
    expect(ring).toHaveLength(5);
    expect(ring[0]).toEqual(ring[4]);
    expect((ring[0][1] + ring[2][1]) / 2).toBeCloseTo(-24.85, 6);
    expect(ring[2][1] - ring[0][1]).toBeCloseTo(1 / 111.32, 4);
  });
});

describe("rotação atual e cenários escondidos", () => {
  it("acha a opção da janela da rotação atual", () => {
    expect(currentOptionId(fixture)).toBe("corn");
    expect(currentOptionId({ ...fixture, strategies: [] })).toBeUndefined();
  });

  it("esconde o hot e mantém o base como padrão", () => {
    const list = [{ id: "hot" }, { id: "base" }, { id: "dry" }];
    expect(visibleScenarios(list).map((s) => s.id)).toEqual(["base", "dry"]);
    expect(defaultScenarioId(list)).toBe("base");
  });
});
