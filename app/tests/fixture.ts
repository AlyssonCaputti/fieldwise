import type { FieldData, OptionResult } from "@/lib/types";

// Um talhão de brinquedo, pequeno o bastante pra ler o teste de cabeça.
const result = (score: number, waterYears = 3, thermalYears = 2): OptionResult => ({
  score,
  water_risk: { p: waterYears / 30, years: waterYears, of: 30 },
  thermal_risk: { p: thermalYears / 30, years: thermalYears, of: 30, kind: "frost" },
  soil: 0.7,
  pest: "partial",
  income: 0.5,
});

export const fixture: FieldData = {
  field: { id: "demo", name: "Demo, PR", lat: 0, lon: 0, region: "x", status: "candidato", main_crop: "soybean" },
  generated_at: "MOCK",
  harvest_dates: ["2027-03-01", "2027-03-02", "2027-03-03", "2027-03-04"],
  default_harvest_date: "2027-03-02",
  options: [
    { id: "corn", name: { pt: "Milho", en: "Corn", es: "Maíz" }, kind: "cash" },
    { id: "oat", name: { pt: "Aveia", en: "Oat", es: "Avena" }, kind: "cover" },
  ],
  scenarios: [{ id: "base", label: { pt: "Normal", en: "Normal", es: "Normal" }, rain_factor: 1, temp_delta_c: 0 }],
  priorities: ["risk", "soil", "income"],
  results: {
    base: {
      risk: {
        bands: [
          { from: "2027-03-01", to: "2027-03-02", best: "corn" },
          { from: "2027-03-03", to: "2027-03-04", best: "oat" },
        ],
        by_date: {
          "2027-03-02": { corn: result(0.8, 4, 3), oat: result(0.6) },
          "2027-03-04": { corn: result(0.5), oat: result(0.7) },
        },
      },
    },
  },
  strategies: [
    {
      id: "current",
      is_current: true,
      name: { pt: "Atual, soja → milho", en: "Current", es: "Actual" },
      sequence: ["soybean", "corn"],
      why: 'Renda "alta"',
      evidence: [{ text: "4 de 30 anos", info_type: "estimated", source: "NASA POWER" }],
      benefits: ["renda"],
      gaps: ["produtividade"],
      risks: ["geada", "seca"],
    },
  ],
  data_sources: [],
};
