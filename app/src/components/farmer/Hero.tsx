import { optionName, type Hero as HeroData } from "@/lib/answer";
import { cropGlyph } from "@/lib/crops";
import { dayOfMonth, monthLabel } from "@/lib/dates";
import { translate } from "@/lib/i18n";
import type { FieldData, Lang } from "@/lib/types";
import { CropIcon } from "../CropIcon";
import { InfoTip } from "../ui";

// A data vira uma folha de calendário de parede, daquelas de destacar.
function CalendarPage({ hero, lang, windowEnd }: { hero: HeroData; lang: Lang; windowEnd?: string }) {
  // Se não tem virada, eu mostro o fim da janela em vez de um símbolo abstrato.
  const date = hero.tippingDate ?? windowEnd;
  return (
    <div className="w-20 shrink-0 overflow-hidden rounded-sm border-2 border-ink bg-surface text-center sm:w-28" aria-hidden>
      <div className="num relative bg-soil py-1 text-xs font-bold uppercase tracking-widest text-surface">
        {translate(lang, "untilWord")}
        <span className="absolute left-2 top-1/2 h-1.5 w-1.5 -translate-y-1/2 rounded-full bg-canvas" />
        <span className="absolute right-2 top-1/2 h-1.5 w-1.5 -translate-y-1/2 rounded-full bg-canvas" />
      </div>
      {date && (
        <div className="px-1 pb-2 pt-1">
          <div className="font-display text-5xl font-bold leading-none sm:text-6xl">{dayOfMonth(date)}</div>
          <div className="num text-sm font-bold uppercase tracking-wider text-soil">{monthLabel(date, lang)}</div>
        </div>
      )}
    </div>
  );
}

// O destaque da tela: prazo, cultura e (só se mudar) o que vem depois.
export function Hero({ data, hero, lang }: { data: FieldData; hero: HeroData; lang: Lang }) {
  const glyph = (id?: string) => cropGlyph(data.options.find((o) => o.id === id));
  return (
    <section
      aria-live="polite"
      aria-label={hero.deadline}
      className="contours relative rounded-sm border-2 border-ink bg-surface p-4 sm:p-6"
    >
      <div className="flex items-center gap-4">
        <CalendarPage hero={hero} lang={lang} windowEnd={data.harvest_dates.at(-1)} />
        <div className="min-w-0 flex-1 pt-3 sm:pt-0">
          <p className="sr-only">{hero.deadline}</p>
          <CropIcon glyph={glyph(hero.optionId)} size={32} className="text-brand" />
          <p className="font-display mt-1 break-words text-2xl font-semibold leading-tight sm:text-4xl">
            {optionName(data, hero.optionId, lang)}
          </p>
        </div>
        <span className="absolute right-0 top-0">
          <InfoTip text={translate(lang, "help_hero")} label={translate(lang, "whatIsThis")} />
        </span>
      </div>
      {hero.nextOptionId && (
        <p className="mt-4 flex items-center gap-2 break-words border-t border-line pt-3 text-sm text-muted">
          <span className="num uppercase tracking-wide">{translate(lang, "thenLabel")}</span>
          <CropIcon glyph={glyph(hero.nextOptionId)} size={20} className="text-soil" />
          <span className="min-w-0 font-semibold text-ink">{optionName(data, hero.nextOptionId, lang)}</span>
        </p>
      )}
    </section>
  );
}
