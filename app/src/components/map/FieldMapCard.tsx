"use client";

import { MapPin } from "lucide-react";
import { translate } from "@/lib/i18n";
import type { FieldData, Lang } from "@/lib/types";
import { Card, SectionTitle } from "../ui";
import { LazyFieldMap } from "./LazyFieldMap";

const COMPACT_ZOOM = 14;

// Mapa pequeno do produtor: satélite, o pino e o quadrado de 1 km.
export function FieldMapCard({ data, lang }: { data: FieldData; lang: Lang }) {
  const t = (key: Parameters<typeof translate>[1]) => translate(lang, key);
  return (
    <Card>
      <SectionTitle icon={<MapPin size={16} />} help={t("help_map")} label={t("whatIsThis")}>
        {t("mapTitle")}
      </SectionTitle>
      <div className="relative h-44 overflow-hidden rounded-sm border border-ink sm:h-56">
        <LazyFieldMap lat={data.field.lat} lon={data.field.lon} zoom={COMPACT_ZOOM} label={t("mapTitle")} />
        <span className="num pointer-events-none absolute left-2 top-2 rounded-sm bg-ink/85 px-2 py-0.5 text-xs text-surface">
          {t("areaLabel")}
        </span>
      </div>
    </Card>
  );
}
