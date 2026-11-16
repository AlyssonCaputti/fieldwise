import { Layers } from "lucide-react";
import { cropGlyph } from "@/lib/crops";
import { CropIcon } from "../CropIcon";
import { translate } from "@/lib/i18n";
import type { FieldData, Lang, Strategy } from "@/lib/types";
import { Collapsible, InfoTip, SectionTitle } from "../ui";
import { InfoTypeBadge } from "./InfoTypeBadge";

function BulletList({ items }: { items: string[] }) {
  return (
    <ul className="list-disc space-y-1 pl-4">
      {items.map((item) => (
        <li key={item} className="break-words">
          {item}
        </li>
      ))}
    </ul>
  );
}

// Uma linha por evidência: selo do tipo, texto e "?" com a fonte.
function EvidenceRows({ strategy, lang }: { strategy: Strategy; lang: Lang }) {
  return (
    <ul className="space-y-1">
      {strategy.evidence.map((e) => (
        <li key={e.text} className="flex items-start gap-2">
          <span className="mt-0.5 shrink-0">
            <InfoTypeBadge type={e.info_type} lang={lang} />
          </span>
          <span className="min-w-0 flex-1 break-words">{e.text}</span>
          <InfoTip text={e.source} label={translate(lang, "help_source")} />
        </li>
      ))}
    </ul>
  );
}

function StrategyCard({ strategy, data, lang }: { strategy: Strategy; data: FieldData; lang: Lang }) {
  const t = (key: Parameters<typeof translate>[1]) => translate(lang, key);
  const glyphs = strategy.sequence.map((id) => cropGlyph(data.options.find((o) => o.id === id) ?? { id, kind: "cash" }));
  return (
    <article className="min-w-0 rounded-sm border border-line bg-surface p-4">
      <header className="mb-2 flex flex-wrap items-center gap-2">
        <span className="flex gap-1 text-soil">
          {glyphs.map((g, i) => (
            <CropIcon key={`${g}-${i}`} glyph={g} size={24} />
          ))}
        </span>
        <h3 className="font-display min-w-0 flex-1 break-words text-lg font-semibold leading-tight">{strategy.name[lang]}</h3>
        {strategy.is_current && (
          <span className="num rounded-sm bg-ink px-2 py-0.5 text-xs font-semibold text-surface">{t("current")}</span>
        )}
      </header>
      <Collapsible title={t("colWhy")}>
        <p className="break-words">{strategy.why}</p>
      </Collapsible>
      <Collapsible title={t("sec_evidence")} count={strategy.evidence.length}>
        <EvidenceRows strategy={strategy} lang={lang} />
      </Collapsible>
      <Collapsible title={t("colBenefits")} count={strategy.benefits.length}>
        <BulletList items={strategy.benefits} />
      </Collapsible>
      <Collapsible title={t("colGaps")} count={strategy.gaps.length}>
        <BulletList items={strategy.gaps} />
      </Collapsible>
      <Collapsible title={t("colRisks")} count={strategy.risks.length}>
        <BulletList items={strategy.risks} />
      </Collapsible>
    </article>
  );
}

export function StrategiesTable({ data, lang }: { data: FieldData; lang: Lang }) {
  const t = (key: Parameters<typeof translate>[1]) => translate(lang, key);
  return (
    <section>
      <SectionTitle icon={<Layers size={16} />} help={t("help_strategies")} label={t("whatIsThis")}>
        {t("strategies")}
      </SectionTitle>
      <div className="grid items-start gap-3 md:grid-cols-2">
        {data.strategies.map((s) => (
          <StrategyCard key={s.id} strategy={s} data={data} lang={lang} />
        ))}
      </div>
    </section>
  );
}
