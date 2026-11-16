import { Database, Satellite } from "lucide-react";
import { translate } from "@/lib/i18n";
import type { FieldData, Lang } from "@/lib/types";
import { Card, Collapsible, SectionTitle } from "../ui";
import { InfoTypeBadge } from "./InfoTypeBadge";

export function SourcesPanel({ data, lang }: { data: FieldData; lang: Lang }) {
  return (
    <Card>
      <SectionTitle icon={<Database size={16} />} help={translate(lang, "help_sources")} label={translate(lang, "whatIsThis")}>
        {translate(lang, "sources")}
      </SectionTitle>
      <Collapsible title={`${data.data_sources.length}`}>
        <ul className="grid gap-3 md:grid-cols-2">
          {data.data_sources.map((s) => (
            <li key={`${s.source}-${s.product}`} className="flex gap-3 rounded-sm bg-canvas p-4">
              <Satellite size={20} className="mt-0.5 shrink-0 text-brand" aria-hidden />
              <div className="min-w-0 break-words text-sm">
                <div className="font-semibold">
                  {s.source} <InfoTypeBadge type={s.info_type} lang={lang} />
                </div>
                <div>
                  {s.product} · v{s.version}
                </div>
                <div className="text-muted">
                  {s.spatial_res} · {s.temporal_res}
                </div>
              </div>
            </li>
          ))}
        </ul>
      </Collapsible>
    </Card>
  );
}
