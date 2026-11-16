"use client";

import { Bug, ChevronDown, Droplets, Snowflake, Sprout, Sun } from "lucide-react";
import { useState } from "react";
import { translate } from "@/lib/i18n";
import { soilBadge, trafficLight } from "@/lib/risk";
import type { Lang, OptionResult, RiskChance } from "@/lib/types";
import type { CropGlyph } from "@/lib/crops";
import { CropIcon } from "../CropIcon";
import { Dot, LIGHT_COLOR } from "../ui";

const TEN = 10;

// Um risco vira ícone + semáforo + "5/32", sem frase.
function RiskChip({ icon, label, risk }: { icon: React.ReactNode; label: string; risk: RiskChance }) {
  return (
    <div className="flex min-w-0 items-center gap-2 rounded-sm border border-line bg-canvas px-3 py-2" title={label}>
      <span className="text-muted" role="img" aria-label={label}>
        {icon}
      </span>
      <Dot color={LIGHT_COLOR[trafficLight(risk.p)]} size={14} />
      <span className="num text-sm font-semibold">
        {risk.years}/{risk.of}
      </span>
    </div>
  );
}

export function OptionCard({
  name,
  glyph,
  color,
  result,
  isBest,
  isCurrent = false,
  lang,
}: {
  name: string;
  glyph: CropGlyph;
  color: string;
  result: OptionResult;
  isBest: boolean;
  isCurrent?: boolean;
  lang: Lang;
}) {
  const [open, setOpen] = useState(false);
  const thermalKind = result.thermal_risk.kind;
  const badge = soilBadge(result.soil);
  const pestTone = result.pest === "breaks" ? "text-ok" : result.pest === "partial" ? "text-warn" : "text-muted";
  return (
    <article
      className={`min-w-0 rounded-sm border p-4 ${isBest ? "border-2 border-ink bg-surface" : "border-line bg-surface/60 opacity-85"}`}
    >
      <header className="mb-3 flex flex-wrap items-center gap-x-2 gap-y-1">
        <CropIcon glyph={glyph} size={28} className={isBest ? "text-brand" : "text-soil"} />
        <h3 className="font-display min-w-0 flex-1 break-words text-xl font-semibold leading-tight">{name}</h3>
        <Dot color={color} size={12} />
        {isBest && (
          <span className="num shrink-0 rounded-sm bg-ink px-2 py-0.5 text-xs font-bold uppercase tracking-wide text-surface">
            {translate(lang, "best")}
          </span>
        )}
        {isCurrent && (
          <span className="num shrink-0 rounded-sm border border-ink px-2 py-0.5 text-xs font-bold uppercase tracking-wide text-ink">
            {translate(lang, "currentRotation")}
          </span>
        )}
      </header>
      <div className="grid grid-cols-2 gap-2">
        <RiskChip icon={<Droplets size={18} />} label={translate(lang, "water")} risk={result.water_risk} />
        <RiskChip
          icon={thermalKind === "frost" ? <Snowflake size={18} /> : <Sun size={18} />}
          label={translate(lang, thermalKind)}
          risk={result.thermal_risk}
        />
      </div>
      <div className="mt-3 flex flex-wrap gap-1.5 text-xs font-medium">
        <span
          className={`inline-flex items-center gap-1 rounded-sm px-2.5 py-1 ${badge === "good" ? "bg-brand-soft text-brand-ink" : "bg-canvas text-ink"}`}
        >
          <Sprout size={14} aria-hidden /> {translate(lang, `soil_${badge}`)}
        </span>
        <span className="inline-flex items-center gap-1 rounded-sm bg-canvas px-2.5 py-1">
          <Bug size={14} aria-hidden className={pestTone} /> {translate(lang, `pest_${result.pest}`)}
        </span>
      </div>
      <button
        type="button"
        aria-expanded={open}
        onClick={() => setOpen((v) => !v)}
        className="mt-1 flex min-h-11 items-center gap-1 text-sm font-semibold text-brand-ink"
      >
        {translate(lang, "why")}
        <ChevronDown size={18} className={`transition ${open ? "rotate-180" : ""}`} aria-hidden />
      </button>
      {open && (
        <ul className="mt-1 space-y-1 text-sm leading-relaxed text-muted">
          <li>{translate(lang, "whyWater", { years: result.water_risk.years, of: result.water_risk.of })}</li>
          <li>
            {translate(lang, "whyThermal", {
              years: result.thermal_risk.years,
              of: result.thermal_risk.of,
              kind: translate(lang, thermalKind).toLowerCase(),
            })}
          </li>
          <li>{translate(lang, "whySoil", { value: (result.soil * TEN).toFixed(1) })}</li>
          <li>
            {result.income === null
              ? translate(lang, "whyNoIncome")
              : translate(lang, "whyIncome", { value: (result.income * TEN).toFixed(1) })}
          </li>
        </ul>
      )}
    </article>
  );
}
