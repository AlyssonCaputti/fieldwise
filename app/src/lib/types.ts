// Aqui eu espelho o contrato motor → app (docs/sdd/05-app/contrato-dados.md).

export type Lang = "pt" | "en" | "es";
export type Localized = Record<Lang, string>;
export type PriorityId = "risk" | "soil" | "income";
export type InfoType = "observed" | "derived" | "farmer" | "estimated" | "unknown";
export type PestEffect = "breaks" | "partial" | "keeps";
export type OptionKind = "cash" | "cover" | "mixed" | "fallow";

export interface FieldSummary {
  id: string;
  name: string;
  country: string;
}

export interface FieldInfo {
  id: string;
  name: string;
  lat: number;
  lon: number;
  region: string;
  status: string;
  main_crop: string;
}

export interface CropOption {
  id: string;
  name: Localized;
  kind: OptionKind;
}

export interface Scenario {
  id: string;
  label: Localized;
  rain_factor: number;
  temp_delta_c: number;
}

export interface Band {
  from: string;
  to: string;
  best: string;
}

export interface RiskChance {
  p: number;
  years: number;
  of: number;
}

export interface OptionResult {
  score: number;
  water_risk: RiskChance;
  thermal_risk: RiskChance & { kind: "frost" | "heat" };
  soil: number;
  pest: PestEffect;
  income: number | null;
}

export interface PriorityResult {
  bands: Band[];
  by_date: Record<string, Record<string, OptionResult>>;
}

export interface Evidence {
  text: string;
  info_type: InfoType;
  source: string;
}

export interface Strategy {
  id: string;
  is_current: boolean;
  name: Localized;
  sequence: string[];
  why: string;
  evidence: Evidence[];
  benefits: string[];
  gaps: string[];
  risks: string[];
}

export interface FieldMemory {
  bare_days_by_year: Record<string, number>;
  ndvi: { date: string; ndvi: number; source: string }[];
}

export interface Terrain {
  frost_prone_share: number;
  steep_share: number;
  mean_slope_pct: number;
}

export interface SoilNow {
  rootzone_wetness: number;
  date: string;
  source: string;
  info_type: InfoType;
}

export interface DataSource {
  source: string;
  product: string;
  version: string;
  spatial_res: string;
  temporal_res: string;
  info_type: InfoType;
}

export interface FieldData {
  field: FieldInfo;
  generated_at: string;
  harvest_dates: string[];
  default_harvest_date: string;
  options: CropOption[];
  scenarios: Scenario[];
  priorities: PriorityId[];
  results: Record<string, Partial<Record<PriorityId, PriorityResult>>>;
  strategies: Strategy[];
  field_memory?: FieldMemory;
  terrain?: Terrain;
  soil_now?: SoilNow;
  data_sources: DataSource[];
}
