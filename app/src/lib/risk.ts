// Limiares do semáforo, em chance por ano (0–1).
export const YELLOW_FROM_P = 0.1;
export const RED_FROM_P = 0.25;

export type Light = "green" | "yellow" | "red";

export function trafficLight(p: number): Light {
  if (p >= RED_FROM_P) return "red";
  if (p >= YELLOW_FROM_P) return "yellow";
  return "green";
}

// Selo de solo: o índice vai de 0 a 1, maior é melhor.
export const SOIL_GOOD_FROM = 0.6;
export const SOIL_FAIR_FROM = 0.3;

export type SoilBadge = "good" | "fair" | "poor";

export function soilBadge(soil: number): SoilBadge {
  if (soil >= SOIL_GOOD_FROM) return "good";
  if (soil >= SOIL_FAIR_FROM) return "fair";
  return "poor";
}
