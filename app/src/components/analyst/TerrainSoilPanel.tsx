import { translate } from "@/lib/i18n";
import type { FieldData, Lang } from "@/lib/types";
import { Droplets, Mountain } from "lucide-react";
import { Card, SectionTitle } from "../ui";
import { InfoTypeBadge } from "./InfoTypeBadge";

const PERCENT = 100;

function Stat({ label, value }: { label: string; value: string }) {
  return (
    <div className="rounded-sm border border-line bg-canvas p-3">
      <div className="break-words text-xs text-muted">{label}</div>
      <div className="num text-xl font-bold">{value}</div>
    </div>
  );
}

export function TerrainSoilPanel({ data, lang }: { data: FieldData; lang: Lang }) {
  const t = (key: Parameters<typeof translate>[1]) => translate(lang, key);
  const { terrain, soil_now: soil } = data;
  return (
    <div className="grid gap-5 md:grid-cols-2">
      <Card>
        <SectionTitle icon={<Mountain size={16} />} help={t("help_terrain")} label={t("whatIsThis")}>
          {t("terrain")}
        </SectionTitle>
        {terrain ? (
          <div className="grid grid-cols-3 gap-2">
            <Stat label={t("frostProne")} value={`${Math.round(terrain.frost_prone_share * PERCENT)}%`} />
            <Stat label={t("steep")} value={`${Math.round(terrain.steep_share * PERCENT)}%`} />
            <Stat label={t("meanSlope")} value={`${terrain.mean_slope_pct.toFixed(1)}%`} />
          </div>
        ) : (
          <p className="text-muted">{t("notAvailable")}</p>
        )}
      </Card>
      <Card>
        <SectionTitle icon={<Droplets size={16} />} help={t("help_terrain")} label={t("whatIsThis")}>
          {t("soilNow")}
        </SectionTitle>
        {soil ? (
          <div>
            <div className="mb-2 flex items-end gap-3">
              <span className="num text-4xl font-bold">{Math.round(soil.rootzone_wetness * PERCENT)}%</span>
              <span className="pb-1 text-sm text-muted">{soil.date}</span>
            </div>
            <div className="h-3 overflow-hidden rounded-sm bg-canvas">
              <div className="h-full rounded-sm bg-band-2" style={{ width: `${soil.rootzone_wetness * PERCENT}%` }} />
            </div>
            <p className="mt-3 text-sm text-muted">
              <InfoTypeBadge type={soil.info_type} lang={lang} /> {soil.source}
            </p>
          </div>
        ) : (
          <p className="text-muted">{t("notAvailable")}</p>
        )}
      </Card>
    </div>
  );
}
