"use client";

import { Layers, Map as MapIcon } from "lucide-react";
import { useState } from "react";
import { translate } from "@/lib/i18n";
import type { FieldData, Lang } from "@/lib/types";
import { Card, InfoTip, SectionTitle } from "../ui";
import { LazyFieldMap } from "./LazyFieldMap";

const ANALYST_ZOOM = 9;
const PERCENT = 100;
const DEFAULT_OPACITY = 0.55;

// Faixa de cor aproximada de cada camada, só pra servir de legenda.
const LEGENDS: Record<string, { label: "layerNdvi" | "layerSoil"; gradient: string }> = {
  ndvi: { label: "layerNdvi", gradient: "linear-gradient(90deg,#a8793e,#e6d36a,#4f9a3a,#1b5e20)" },
  soil: { label: "layerSoil", gradient: "linear-gradient(90deg,#f1d36b,#9ccfd8,#2f6fb5)" },
};

// Mapa grande do analista, com as camadas da NASA GIBS e o resumo do relevo.
export function AnalystMap({ data, lang }: { data: FieldData; lang: Lang }) {
  const t = (key: Parameters<typeof translate>[1]) => translate(lang, key);
  const [layers, setLayers] = useState<string[]>(["ndvi"]);
  const [opacity, setOpacity] = useState(DEFAULT_OPACITY);
  const toggle = (id: string) => setLayers((all) => (all.includes(id) ? all.filter((x) => x !== id) : [...all, id]));
  const { terrain } = data;
  return (
    <Card>
      <SectionTitle icon={<MapIcon size={16} />} help={t("help_map")} label={t("whatIsThis")}>
        {t("mapTitle")}
      </SectionTitle>
      <div className="mb-3 flex flex-wrap items-center gap-2">
        <Layers size={16} className="text-muted" aria-hidden />
        {Object.entries(LEGENDS).map(([id, l]) => (
          <button
            key={id}
            type="button"
            aria-pressed={layers.includes(id)}
            onClick={() => toggle(id)}
            className={`inline-flex min-h-11 items-center gap-2 rounded-sm border-2 px-3 text-sm font-semibold ${
              layers.includes(id) ? "border-ink bg-ink text-surface" : "border-line bg-canvas"
            }`}
          >
            <span className="h-3 w-6 rounded-sm border border-line" style={{ background: l.gradient }} aria-hidden />
            {t(l.label)}
          </button>
        ))}
        <InfoTip text={t("help_layers")} label={t("whatIsThis")} />
        <label className="num flex min-w-0 items-center gap-2 text-xs text-muted sm:ml-auto">
          {t("opacity")}
          <input
            type="range"
            min={0.1}
            max={1}
            step={0.05}
            value={opacity}
            onChange={(e) => setOpacity(Number(e.target.value))}
            className="h-11 w-28 accent-brand"
          />
        </label>
      </div>
      <div className="relative h-80 overflow-hidden rounded-sm border border-ink sm:h-[28rem]">
        <LazyFieldMap
          lat={data.field.lat}
          lon={data.field.lon}
          zoom={ANALYST_ZOOM}
          layers={layers}
          opacity={opacity}
          label={t("mapTitle")}
        />
        {terrain && (
          <div className="num absolute left-2 top-2 flex gap-3 rounded-sm border border-ink bg-surface/95 px-3 py-1.5 text-xs">
            <span>
              {t("frost")} <b>{Math.round(terrain.frost_prone_share * PERCENT)}%</b>
            </span>
            <span>
              {t("mapSteep")} <b>{Math.round(terrain.steep_share * PERCENT)}%</b>
            </span>
          </div>
        )}
        {layers.length > 0 && (
          <div className="num absolute bottom-6 left-2 flex max-w-[calc(100%-1rem)] flex-col gap-1 rounded-sm border border-ink bg-surface/95 px-2 py-1 text-xs">
            {layers.map((id) => (
              <div key={id} className="flex items-center gap-2">
                <span className="w-14 shrink-0">{t(LEGENDS[id].label)}</span>
                <span className="h-2 w-16 border border-line" style={{ background: LEGENDS[id].gradient }} aria-hidden />
                <span className="text-muted">
                  {t("legendLow")}→{t("legendHigh")}
                </span>
              </div>
            ))}
          </div>
        )}
      </div>
    </Card>
  );
}
