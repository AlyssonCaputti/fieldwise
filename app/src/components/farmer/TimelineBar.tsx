"use client";

import { BandTimeline, markerPct } from "@/lib/bands";
import { cropGlyph } from "@/lib/crops";
import { formatDayMonth } from "@/lib/dates";
import { optionName } from "@/lib/answer";
import type { Band, FieldData, Lang } from "@/lib/types";
import { CropIcon } from "../CropIcon";
import { optionColor } from "../ui";

// Faixas mais estreitas que isso não cabem ícone nem data.
const MIN_LABEL_PCT = 14;

// A linha do tempo parece um canteiro: cada faixa é um trecho de sulcos de uma cultura.
export function TimelineBar({ data, bands, date, lang }: { data: FieldData; bands: Band[]; date: string; lang: Lang }) {
  const segments = new BandTimeline(bands).segments(data.harvest_dates);
  const optionOf = (id: string) => data.options.find((o) => o.id === id);
  const colorOf = (id: string) => optionColor(data.options.findIndex((o) => o.id === id));
  const marker = markerPct(data.harvest_dates, date);
  return (
    <div>
      <div className="relative pt-8">
        <div
          className="num absolute top-0 -translate-x-1/2 whitespace-nowrap rounded-sm bg-ink px-2 py-0.5 text-xs font-semibold text-surface"
          style={{ left: `${Math.min(88, Math.max(12, marker))}%` }}
        >
          {formatDayMonth(date, lang)}
        </div>
        <div
          className="flex h-12 gap-0.5 overflow-hidden rounded-sm border border-ink"
          role="img"
          aria-label={bands
            .map((b) => `${formatDayMonth(b.from, lang)}–${formatDayMonth(b.to, lang)}: ${optionName(data, b.best, lang)}`)
            .join("; ")}
        >
          {segments.map(({ band, widthPct }) => (
            <div
              key={band.from}
              style={{ width: `${widthPct}%`, background: colorOf(band.best) }}
              className="furrows grid min-w-0 place-items-center text-surface"
            >
              {widthPct >= MIN_LABEL_PCT && (
                <span className="rounded-sm bg-black/25 p-1">
                  <CropIcon glyph={cropGlyph(optionOf(band.best))} size={22} />
                </span>
              )}
            </div>
          ))}
        </div>
        <div className="absolute bottom-[-6px] top-7 w-0.5 -translate-x-1/2 bg-ink" style={{ left: `${marker}%` }} aria-hidden />
      </div>
      <div className="num mt-2 flex text-xs text-muted" aria-hidden>
        {segments.map(({ band, widthPct }, i) => (
          <span key={band.from} style={{ width: `${widthPct}%` }} className="relative min-w-0 truncate">
            {widthPct >= MIN_LABEL_PCT || i === 0 ? formatDayMonth(band.from, lang) : ""}
            {i === segments.length - 1 && <span className="absolute right-0 top-0 bg-surface pl-1">{formatDayMonth(band.to, lang)}</span>}
          </span>
        ))}
      </div>
    </div>
  );
}
