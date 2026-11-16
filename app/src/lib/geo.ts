const KM_PER_DEGREE = 111.32;

/** Quadrado de `sideKm` km em volta do ponto, como polígono GeoJSON (lon, lat). */
export function squareAround(lat: number, lon: number, sideKm: number): GeoJSON.Feature<GeoJSON.Polygon> {
  const halfLat = sideKm / 2 / KM_PER_DEGREE;
  // Em latitudes altas um grau de longitude é mais curto, então eu corrijo.
  const halfLon = halfLat / Math.cos((lat * Math.PI) / 180);
  const ring = [
    [lon - halfLon, lat - halfLat],
    [lon + halfLon, lat - halfLat],
    [lon + halfLon, lat + halfLat],
    [lon - halfLon, lat + halfLat],
    [lon - halfLon, lat - halfLat],
  ];
  return { type: "Feature", properties: {}, geometry: { type: "Polygon", coordinates: [ring] } };
}
