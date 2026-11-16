"use client";

import { CalendarDays } from "lucide-react";
import { formatDayMonth } from "@/lib/dates";
import type { Lang } from "@/lib/types";

export function HarvestSlider({
  dates,
  value,
  onChange,
  lang,
  label,
}: {
  dates: string[];
  value: string;
  onChange: (d: string) => void;
  lang: Lang;
  label: string;
}) {
  const index = Math.max(0, dates.indexOf(value));
  return (
    <div>
      <div className="mb-3 flex items-center justify-center gap-2 text-4xl font-bold text-brand-ink" aria-live="polite">
        <CalendarDays aria-hidden />
        {formatDayMonth(value, lang)}
      </div>
      <input
        type="range"
        className="harvest-slider block w-full max-w-full"
        min={0}
        max={dates.length - 1}
        step={1}
        value={index}
        aria-label={label}
        aria-valuetext={formatDayMonth(value, lang)}
        onChange={(e) => onChange(dates[Number(e.target.value)])}
      />
      <div className="mt-2 flex justify-between text-sm text-muted">
        <span>{formatDayMonth(dates[0], lang)}</span>
        <span>{formatDayMonth(dates[dates.length - 1], lang)}</span>
      </div>
    </div>
  );
}
