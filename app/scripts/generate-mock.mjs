// Aqui eu gero os JSONs de exemplo (MOCK) seguindo o contrato motor → app.
// O motor de verdade vai sobrescrever esses arquivos depois.
// Uso: node scripts/generate-mock.mjs (escreve em scripts/mock/, nunca em public/data/)
import { mkdirSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const OUT_DIR = join(dirname(fileURLToPath(import.meta.url)), "mock");
const YEARS_IN_CLIMATOLOGY = 30;
const MS_PER_DAY = 86_400_000;

const SCENARIOS = [
  { id: "base", label: { pt: "Clima normal", en: "Normal climate", es: "Clima normal" }, rain_factor: 1.0, temp_delta_c: 0 },
  { id: "dry", label: { pt: "15% menos chuva", en: "15% less rain", es: "15% menos lluvia" }, rain_factor: 0.85, temp_delta_c: 0 },
  { id: "hot", label: { pt: "+2 °C", en: "+2 °C", es: "+2 °C" }, rain_factor: 1.0, temp_delta_c: 2 },
];
const PRIORITIES = ["risk", "soil", "income"];
// Pesos (risco, solo, renda esperada) de cada prioridade.
const WEIGHTS = { risk: [0.5, 0.15, 0.35], soil: [0.25, 0.55, 0.2], income: [0.2, 0.1, 0.7] };

const round = (x, d = 2) => Math.round(x * 10 ** d) / 10 ** d;
const clamp01 = (x) => Math.min(1, Math.max(0, x));

function dateRange(from, to) {
  const out = [];
  for (let t = Date.parse(from + "T00:00:00Z"); t <= Date.parse(to + "T00:00:00Z"); t += MS_PER_DAY) {
    out.push(new Date(t).toISOString().slice(0, 10));
  }
  return out;
}

// Aqui eu aplico o cenário: menos chuva pesa na água, calor troca geada por calor.
function applyScenario(raw, scenario) {
  let water = raw.water;
  let thermal = raw.thermal;
  if (scenario.id === "dry") water = water * 1.6 + 0.04;
  if (scenario.id === "hot") {
    water = water * 1.2 + 0.02;
    thermal = raw.thermalKind === "frost" ? thermal * 0.6 : thermal * 1.6 + 0.03;
  }
  return { ...raw, water: clamp01(water), thermal: clamp01(thermal) };
}

function risk(p) {
  const pr = round(p);
  return { p: pr, years: Math.round(pr * YEARS_IN_CLIMATOLOGY), of: YEARS_IN_CLIMATOLOGY };
}

function buildResults(field, dates) {
  const results = {};
  const last = dates.length - 1;
  for (const scenario of SCENARIOS) {
    results[scenario.id] = {};
    for (const priority of PRIORITIES) {
      const [wr, ws, wi] = WEIGHTS[priority];
      const byDate = {};
      const bestPerDate = [];
      dates.forEach((date, i) => {
        const t = i / last;
        let best = null;
        byDate[date] = {};
        for (const option of field.options) {
          const raw = applyScenario(option.model(t), scenario);
          const combinedRisk = 0.6 * raw.water + 0.4 * raw.thermal;
          const expectedIncome = raw.income === null ? 0 : raw.income * (1 - combinedRisk);
          const exactScore = wr * (1 - combinedRisk) + ws * raw.soil + wi * expectedIncome;
          const score = round(exactScore);
          byDate[date][option.id] = {
            score,
            water_risk: risk(raw.water),
            thermal_risk: { ...risk(raw.thermal), kind: raw.thermalKind },
            soil: round(raw.soil),
            pest: raw.pest,
            income: raw.income === null ? null : round(raw.income),
          };
          if (!best || exactScore > best.score) best = { id: option.id, score: exactScore };
        }
        bestPerDate.push(best.id);
      });
      results[scenario.id][priority] = { bands: toBands(dates, bestPerDate), by_date: byDate };
    }
  }
  return results;
}

// Bandas de 1–2 dias só confundem o produtor, então eu junto com a anterior.
const MIN_BAND_DAYS = 3;

function toBands(dates, bestPerDate) {
  const bands = [];
  bestPerDate.forEach((best, i) => {
    const current = bands[bands.length - 1];
    const isBlip = bestPerDate.slice(i, i + MIN_BAND_DAYS).some((b) => b !== best) && i + MIN_BAND_DAYS <= dates.length;
    if (current && (current.best === best || isBlip)) current.to = dates[i];
    else bands.push({ from: dates[i], to: dates[i], best });
  });
  return bands;
}

const POWER_SOURCE = "NASA POWER v2.10 · 0,5° · 1995–2025";

const CASCAVEL = {
  field: {
    id: "cascavel-br",
    name: "Cascavel, PR, Brasil",
    lat: -24.86,
    lon: -53.62,
    region: "br-parana",
    status: "candidato",
    main_crop: "soybean",
  },
  window: ["2026-02-15", "2026-04-15"],
  default_harvest_date: "2026-03-05",
  options: [
    {
      id: "corn_safrinha",
      name: { pt: "Milho safrinha", en: "Second-crop corn", es: "Maíz safrinha" },
      kind: "cash",
      model: (t) => ({
        water: 0.06 + 0.42 * t * t,
        thermal: 0.03 + 0.4 * t * t,
        thermalKind: "frost",
        soil: 0.45,
        pest: "partial",
        income: 0.95,
      }),
    },
    {
      id: "corn_brachiaria",
      name: { pt: "Milho + braquiária", en: "Corn + brachiaria", es: "Maíz + braquiaria" },
      kind: "mixed",
      model: (t) => ({
        water: 0.07 + 0.34 * t * t,
        thermal: 0.03 + 0.32 * t * t,
        thermalKind: "frost",
        soil: 0.78,
        pest: "partial",
        income: 0.8,
      }),
    },
    {
      id: "wheat",
      name: { pt: "Trigo", en: "Wheat", es: "Trigo" },
      kind: "cash",
      model: (t) => ({ water: 0.12 - 0.05 * t, thermal: 0.42 - 0.34 * t, thermalKind: "heat", soil: 0.5, pest: "breaks", income: 0.62 }),
    },
    {
      id: "oat_radish",
      name: { pt: "Aveia + nabo", en: "Oat + radish", es: "Avena + nabo" },
      kind: "cover",
      model: () => ({ water: 0.05, thermal: 0.04, thermalKind: "frost", soil: 0.92, pest: "breaks", income: 0.12 }),
    },
  ],
  strategies: [
    {
      id: "current",
      is_current: true,
      name: { pt: "Atual: soja → milho safrinha", en: "Current: soybean → second-crop corn", es: "Actual: soja → maíz safrinha" },
      sequence: ["soybean", "corn_safrinha"],
      why: "É a rotação mais comum na região e a que dá mais renda quando a soja sai cedo.",
      evidence: [
        {
          text: "4 de 30 anos com déficit hídrico severo no florescimento do milho plantado até 05/mar",
          info_type: "estimated",
          source: POWER_SOURCE,
        },
        { text: "Geada antes da maturação em 9 de 30 anos quando o plantio passa de 25/mar", info_type: "estimated", source: POWER_SOURCE },
      ],
      benefits: ["Maior renda esperada", "Mercado e logística já conhecidos"],
      gaps: ["Sem dado de produtividade do próprio talhão", "Umidade do solo vem de grade de 9 km"],
      risks: ["Geada em plantio tardio", "Seca de abril–maio no florescimento"],
    },
    {
      id: "brachiaria",
      is_current: false,
      name: { pt: "Soja → milho + braquiária", en: "Soybean → corn + brachiaria", es: "Soja → maíz + braquiaria" },
      sequence: ["soybean", "corn_brachiaria"],
      why: "Mantém a renda do milho e deixa palhada e raiz no solo para a próxima soja.",
      evidence: [
        {
          text: "Solo descoberto caiu de 71 para 22 dias/ano em talhões vizinhos com braquiária",
          info_type: "derived",
          source: "MODIS MOD13Q1 · 250 m",
        },
      ],
      benefits: ["Palhada para o plantio direto", "Menos erosão no inverno"],
      gaps: ["Custo da semente de braquiária no talhão"],
      risks: ["Competição com o milho se a braquiária for semeada cedo demais"],
    },
    {
      id: "cover",
      is_current: false,
      name: { pt: "Soja → aveia + nabo", en: "Soybean → oat + radish", es: "Soja → avena + nabo" },
      sequence: ["soybean", "oat_radish"],
      why: "Quando a colheita atrasa, a cobertura protege o solo com risco quase zero.",
      evidence: [
        {
          text: "Risco de déficit hídrico abaixo de 2 em 30 anos em qualquer data da janela",
          info_type: "estimated",
          source: POWER_SOURCE,
        },
      ],
      benefits: ["Solo coberto e estruturado", "Quebra o ciclo de pragas da soja"],
      gaps: ["Valor de mercado da cobertura (pastejo)"],
      risks: ["Quase sem renda direta"],
    },
  ],
  field_memory: { bare: [71, 64, 58, 66, 52, 47, 40, 44, 38, 35], ndviBase: 0.55, southern: true },
  terrain: { frost_prone_share: 0.18, steep_share: 0.07, mean_slope_pct: 4.2 },
  soil_now: { rootzone_wetness: 0.68, date: "2026-11-12", source: "SMAP L4 · 9 km", info_type: "estimated" },
};

const IOWA = {
  field: {
    id: "iowa-us",
    name: "Story County, Iowa, USA",
    lat: 42.03,
    lon: -93.47,
    region: "us-iowa",
    status: "candidato",
    main_crop: "corn",
  },
  window: ["2026-09-20", "2026-11-15"],
  default_harvest_date: "2026-10-10",
  options: [
    {
      id: "cereal_rye",
      name: { pt: "Centeio de cobertura", en: "Cereal rye cover", es: "Centeno de cobertura" },
      kind: "cover",
      model: (t) => ({
        water: 0.05 + 0.04 * t,
        thermal: 0.04 + 0.22 * t * t,
        thermalKind: "frost",
        soil: 0.85,
        pest: "partial",
        income: 0.2,
      }),
    },
    {
      id: "winter_wheat",
      name: { pt: "Trigo de inverno", en: "Winter wheat", es: "Trigo de invierno" },
      kind: "cash",
      model: (t) => ({
        water: 0.08 + 0.05 * t,
        thermal: 0.05 + 0.6 * t * t,
        thermalKind: "frost",
        soil: 0.6,
        pest: "breaks",
        income: 0.75,
      }),
    },
    {
      id: "fallow",
      name: { pt: "Pousio", en: "Fallow", es: "Barbecho" },
      kind: "cover",
      model: () => ({ water: 0.02, thermal: 0.0, thermalKind: "frost", soil: 0.1, pest: "keeps", income: null }),
    },
  ],
  strategies: [
    {
      id: "current",
      is_current: true,
      name: {
        pt: "Atual: milho → soja, pousio no inverno",
        en: "Current: corn → soybean, winter fallow",
        es: "Actual: maíz → soja, barbecho invernal",
      },
      sequence: ["corn", "soybean", "fallow"],
      why: "É o padrão do cinturão do milho: simples e sem custo extra no inverno.",
      evidence: [
        { text: "Solo descoberto em média 160 dias/ano entre colheita e plantio", info_type: "derived", source: "MODIS MOD13Q1 · 250 m" },
      ],
      benefits: ["Nenhum custo de semente no inverno"],
      gaps: ["Perda de solo medida no talhão"],
      risks: ["Erosão e perda de nitrato no degelo"],
    },
    {
      id: "rye",
      is_current: false,
      name: { pt: "Milho → centeio → soja", en: "Corn → cereal rye → soybean", es: "Maíz → centeno → soja" },
      sequence: ["corn", "cereal_rye", "soybean"],
      why: "O centeio é o cobertura mais resistente ao frio e segura o nitrato.",
      evidence: [
        { text: "Estabelece antes do congelamento em 27 de 30 anos se semeado até 15/out", info_type: "estimated", source: POWER_SOURCE },
      ],
      benefits: ["Menos erosão", "Menos perda de nitrato"],
      gaps: ["Efeito na produtividade da soja seguinte no talhão"],
      risks: ["Manejo da dessecação na primavera"],
    },
    {
      id: "wheat",
      is_current: false,
      name: { pt: "Soja → trigo de inverno", en: "Soybean → winter wheat", es: "Soja → trigo de invierno" },
      sequence: ["soybean", "winter_wheat"],
      why: "Gera renda no inverno quando a soja sai cedo.",
      evidence: [{ text: "Morte por frio em 11 de 30 anos quando semeado depois de 25/out", info_type: "estimated", source: POWER_SOURCE }],
      benefits: ["Renda extra", "Quebra o ciclo de pragas do milho e da soja"],
      gaps: ["Contrato de venda local do trigo"],
      risks: ["Morte por frio em plantio tardio"],
    },
  ],
  field_memory: { bare: [172, 168, 175, 160, 158, 164, 150, 146, 152, 141], ndviBase: 0.45, southern: false },
  terrain: null,
  soil_now: null,
};

const DATA_SOURCES = [
  {
    source: "NASA POWER",
    product: "daily AG",
    version: "v2.10.3",
    spatial_res: "0.5° x 0.625°",
    temporal_res: "daily",
    info_type: "estimated",
  },
  { source: "MODIS", product: "MOD13Q1 NDVI", version: "6.1", spatial_res: "250 m", temporal_res: "16-day", info_type: "observed" },
  {
    source: "SMAP",
    product: "L4 root-zone soil moisture",
    version: "v7",
    spatial_res: "9 km",
    temporal_res: "3-hourly",
    info_type: "estimated",
  },
  { source: "NASADEM", product: "elevation / slope", version: "v1", spatial_res: "30 m", temporal_res: "static", info_type: "derived" },
];

function buildFieldMemory({ bare, ndviBase, southern }) {
  const firstYear = 2016;
  const bare_days_by_year = Object.fromEntries(bare.map((d, i) => [String(firstYear + i), d]));
  const ndvi = [];
  for (let t = Date.parse("2024-01-01T00:00:00Z"); t < Date.parse("2026-11-01T00:00:00Z"); t += 16 * MS_PER_DAY) {
    const d = new Date(t);
    const month = d.getUTCMonth() + (southern ? 6 : 0);
    const seasonal = Math.cos(((month - 6) / 12) * 2 * Math.PI);
    ndvi.push({ date: d.toISOString().slice(0, 10), ndvi: round(clamp01(ndviBase + 0.32 * seasonal), 2), source: "MODIS MOD13Q1" });
  }
  return { bare_days_by_year, ndvi };
}

function buildField(def) {
  const dates = dateRange(def.window[0], def.window[1]);
  const doc = {
    field: def.field,
    generated_at: "MOCK",
    harvest_dates: dates,
    default_harvest_date: def.default_harvest_date,
    options: def.options.map(({ id, name, kind }) => ({ id, name, kind })),
    scenarios: SCENARIOS,
    priorities: PRIORITIES,
    results: buildResults(def, dates),
    strategies: def.strategies,
    field_memory: buildFieldMemory(def.field_memory),
    data_sources: def.terrain ? DATA_SOURCES : DATA_SOURCES.filter((s) => s.source !== "NASADEM"),
  };
  if (def.terrain) doc.terrain = def.terrain;
  if (def.soil_now) doc.soil_now = def.soil_now;
  return doc;
}

mkdirSync(OUT_DIR, { recursive: true });
const fields = [CASCAVEL, IOWA];
writeFileSync(
  join(OUT_DIR, "fields.json"),
  JSON.stringify(
    fields.map((f) => ({ id: f.field.id, name: f.field.name, country: f.field.id.endsWith("-br") ? "BR" : "US" })),
    null,
    2,
  ) + "\n",
);
for (const def of fields) {
  const doc = buildField(def);
  writeFileSync(join(OUT_DIR, `${def.field.id}.json`), JSON.stringify(doc) + "\n");
  for (const s of SCENARIOS)
    for (const p of PRIORITIES) {
      const bands = doc.results[s.id][p].bands.map((b) => `${b.best}(${b.from.slice(5)}→${b.to.slice(5)})`).join(" ");
      console.log(`${def.field.id} ${s.id}/${p}: ${bands}`);
    }
}
