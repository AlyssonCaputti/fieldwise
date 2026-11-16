"use client";

import "maplibre-gl/dist/maplibre-gl.css";
import type { Map as MapLibreMap, StyleSpecification } from "maplibre-gl";
import { useEffect, useRef } from "react";
import { squareAround } from "@/lib/geo";

const AREA_KM = 1;
const ESRI_TILES = "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}";
const OSM_TILES = "https://tile.openstreetmap.org/{z}/{x}/{y}.png";
const GIBS = "https://gibs.earthdata.nasa.gov/wmts/epsg3857/best";
// Quantos erros de tile eu aceito antes de trocar para o mapa de ruas.
const MAX_BASE_ERRORS = 3;

export interface GibsLayer {
  id: string;
  /** Pasta do GIBS + conjunto de matrizes (define o zoom máximo). */
  path: string;
  maxzoom: number;
}

// Ids conferidos no WMTSCapabilities do GIBS; sem data, o GIBS entrega a mais recente.
export const GIBS_LAYERS: GibsLayer[] = [
  { id: "ndvi", path: "MODIS_Terra_NDVI_8Day/default/GoogleMapsCompatible_Level9", maxzoom: 9 },
  { id: "soil", path: "SMAP_L4_Analyzed_Root_Zone_Soil_Moisture/default/GoogleMapsCompatible_Level6", maxzoom: 6 },
];

function baseStyle(): StyleSpecification {
  return {
    version: 8,
    sources: {
      base: {
        type: "raster",
        tiles: [ESRI_TILES],
        tileSize: 256,
        maxzoom: 18,
        attribution: "Tiles © Esri — Esri, Maxar, Earthstar Geographics",
      },
      ...Object.fromEntries(
        GIBS_LAYERS.map((l) => [
          `gibs-${l.id}`,
          { type: "raster", tiles: [`${GIBS}/${l.path}/{z}/{y}/{x}.png`], tileSize: 256, maxzoom: l.maxzoom, attribution: "NASA GIBS" },
        ]),
      ),
    },
    layers: [
      { id: "base", type: "raster", source: "base" },
      ...GIBS_LAYERS.map((l) => ({
        id: `gibs-${l.id}`,
        type: "raster" as const,
        source: `gibs-${l.id}`,
        layout: { visibility: "none" as const },
        paint: { "raster-opacity": 0.7 },
      })),
    ],
  };
}

export interface FieldMapProps {
  lat: number;
  lon: number;
  zoom: number;
  /** Ids das camadas GIBS ligadas. */
  layers?: string[];
  opacity?: number;
  label: string;
}

export default function FieldMap({ lat, lon, zoom, layers = [], opacity = 0.7, label }: FieldMapProps) {
  const container = useRef<HTMLDivElement>(null);
  const mapRef = useRef<MapLibreMap | null>(null);

  // Crio o mapa uma vez só; o maplibre é carregado sob demanda pra não pesar o primeiro desenho.
  useEffect(() => {
    let cancelled = false;
    let cleanup = () => {};
    import("maplibre-gl").then((maplibre) => {
      if (cancelled || !container.current) return;
      const map = new maplibre.Map({
        container: container.current,
        style: baseStyle(),
        center: [lon, lat],
        zoom,
        attributionControl: { compact: true },
        cooperativeGestures: true,
      });
      mapRef.current = map;
      map.addControl(new maplibre.NavigationControl({ showCompass: false }), "top-right");
      const pin = document.createElement("div");
      pin.className = "h-4 w-4 rotate-45 border-2 border-white bg-bad";
      const marker = new maplibre.Marker({ element: pin }).setLngLat([lon, lat]).addTo(map);
      map.on("load", () => {
        map.addSource("area", { type: "geojson", data: squareAround(lat, lon, AREA_KM) });
        map.addLayer({ id: "area-fill", type: "fill", source: "area", paint: { "fill-color": "#d9a93a", "fill-opacity": 0.25 } });
        map.addLayer({ id: "area-line", type: "line", source: "area", paint: { "line-color": "#d9a93a", "line-width": 2 } });
      });
      let baseErrors = 0;
      map.on("error", (e) => {
        if ((e as { sourceId?: string }).sourceId !== "base" || ++baseErrors !== MAX_BASE_ERRORS) return;
        // Se o satélite não carrega, eu troco por OpenStreetMap.
        (map.getSource("base") as unknown as { setTiles: (t: string[]) => void }).setTiles([OSM_TILES]);
      });
      cleanup = () => {
        marker.remove();
        map.remove();
        mapRef.current = null;
      };
    });
    return () => {
      cancelled = true;
      cleanup();
    };
  }, [lat, lon, zoom]);

  // Ligo e desligo as camadas da NASA sem recriar o mapa.
  useEffect(() => {
    const apply = () => {
      const map = mapRef.current;
      // Não uso isStyleLoaded: ele fica falso enquanto os tiles carregam.
      if (!map?.getLayer(`gibs-${GIBS_LAYERS[0].id}`)) return false;
      for (const l of GIBS_LAYERS) {
        map.setLayoutProperty(`gibs-${l.id}`, "visibility", layers.includes(l.id) ? "visible" : "none");
        map.setPaintProperty(`gibs-${l.id}`, "raster-opacity", opacity);
      }
      return true;
    };
    if (apply()) return;
    const timer = setInterval(() => apply() && clearInterval(timer), 300);
    return () => clearInterval(timer);
  }, [layers, opacity, lat, lon, zoom]);

  return <div ref={container} role="region" aria-label={label} className="h-full w-full bg-brand-soft" />;
}
