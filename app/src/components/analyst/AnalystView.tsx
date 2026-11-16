"use client";

import { Download } from "lucide-react";
import { resultsToCsv, strategiesToCsv } from "@/lib/csv";
import { translate } from "@/lib/i18n";
import type { FieldData, Lang } from "@/lib/types";
import type { FarmerChoice } from "../farmer/FarmerView";
import { AnalystMap } from "../map/AnalystMap";
import { FieldMemoryPanel } from "./FieldMemoryPanel";
import { OptionChart } from "./OptionChart";
import { SourcesPanel } from "./SourcesPanel";
import { StrategiesTable } from "./StrategiesTable";
import { TerrainSoilPanel } from "./TerrainSoilPanel";

// Baixo o CSV direto do navegador, sem servidor.
function download(filename: string, content: string) {
  const url = URL.createObjectURL(new Blob(["﻿" + content], { type: "text/csv;charset=utf-8" }));
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  link.click();
  URL.revokeObjectURL(url);
}

export function AnalystView({ data, lang, choice }: { data: FieldData; lang: Lang; choice: FarmerChoice }) {
  const t = (key: Parameters<typeof translate>[1]) => translate(lang, key);
  const id = data.field.id;
  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h1 className="font-display text-3xl font-semibold">{t("analystTitle")}</h1>
        <div className="flex flex-wrap gap-2">
          <button
            type="button"
            onClick={() => download(`${id}-strategies.csv`, strategiesToCsv(data, lang))}
            className="inline-flex min-h-11 items-center gap-2 rounded-sm bg-ink px-3 text-sm font-semibold text-surface"
          >
            <Download size={16} aria-hidden /> {t("exportStrategies")}
          </button>
          <button
            type="button"
            onClick={() =>
              download(`${id}-${choice.scenarioId}-${choice.priority}.csv`, resultsToCsv(data, choice.scenarioId, choice.priority))
            }
            className="inline-flex min-h-11 items-center gap-2 rounded-sm border-2 border-ink px-3 text-sm font-semibold"
          >
            <Download size={16} aria-hidden /> {t("exportResults")}
          </button>
        </div>
      </div>
      <AnalystMap key={data.field.id} data={data} lang={lang} />
      <OptionChart data={data} lang={lang} scenarioId={choice.scenarioId} priority={choice.priority} date={choice.date} />
      <FieldMemoryPanel data={data} lang={lang} />
      <TerrainSoilPanel data={data} lang={lang} />
      <StrategiesTable data={data} lang={lang} />
      <SourcesPanel data={data} lang={lang} />
    </div>
  );
}
