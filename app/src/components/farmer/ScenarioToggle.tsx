"use client";

import { CloudRain, Sun, ThermometerSun } from "lucide-react";
import { visibleScenarios } from "@/lib/current";
import { translate } from "@/lib/i18n";
import type { Lang, Scenario } from "@/lib/types";

const PERCENT = 100;

// Ícone e rótulo curtinho por cenário: normal, seco ou quente.
function describe(s: Scenario, lang: Lang) {
  if (s.temp_delta_c > 0)
    return { icon: <ThermometerSun size={18} aria-hidden />, text: `${translate(lang, "scenHot")} +${s.temp_delta_c}°` };
  if (s.rain_factor < 1) {
    return {
      icon: <CloudRain size={18} aria-hidden />,
      text: `${translate(lang, "scenDry")} −${Math.round((1 - s.rain_factor) * PERCENT)}%`,
    };
  }
  return { icon: <Sun size={18} aria-hidden />, text: translate(lang, "scenNormal") };
}

export function ScenarioToggle({
  scenarios,
  value,
  onChange,
  lang,
  label,
}: {
  scenarios: Scenario[];
  value: string;
  onChange: (id: string) => void;
  lang: Lang;
  label: string;
}) {
  return (
    <div role="radiogroup" aria-label={label} className="flex flex-wrap gap-2">
      {visibleScenarios(scenarios).map((s) => {
        const selected = s.id === value;
        const { icon, text } = describe(s, lang);
        return (
          <button
            key={s.id}
            type="button"
            role="radio"
            aria-checked={selected}
            aria-label={s.label[lang]}
            title={s.label[lang]}
            onClick={() => onChange(s.id)}
            className={`inline-flex min-h-11 items-center gap-1.5 rounded-sm border-2 px-3 text-sm font-semibold transition ${
              selected ? "border-ink bg-ink text-surface" : "border-line bg-canvas hover:border-ink/40"
            }`}
          >
            {icon}
            {text}
          </button>
        );
      })}
    </div>
  );
}
