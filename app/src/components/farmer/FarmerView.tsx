"use client";

import { Calendar, CloudSun, ListChecks, MapPin, Target } from "lucide-react";
import { buildAnswer, buildBulletin, buildHero, optionName } from "@/lib/answer";
import { currentOptionId } from "@/lib/current";
import { translate } from "@/lib/i18n";
import type { FieldData, Lang, PriorityId } from "@/lib/types";
import { cropGlyph } from "@/lib/crops";
import { Card, SectionTitle, optionColor } from "../ui";
import { HarvestSlider } from "./HarvestSlider";
import { Hero } from "./Hero";
import { OptionCard } from "./OptionCard";
import { PriorityButtons } from "./PriorityButtons";
import { ScenarioToggle } from "./ScenarioToggle";
import { TimelineBar } from "./TimelineBar";
import { WhatsAppPreview } from "./WhatsAppPreview";

// Mostro só as 3 opções de nota mais alta, como pede a spec.
const MAX_CARDS = 3;

export interface FarmerChoice {
  date: string;
  priority: PriorityId;
  scenarioId: string;
}

export function FarmerView({
  data,
  lang,
  choice,
  onChange,
}: {
  data: FieldData;
  lang: Lang;
  choice: FarmerChoice;
  onChange: (c: FarmerChoice) => void;
}) {
  const t = (key: Parameters<typeof translate>[1], vars?: Record<string, string | number>) => translate(lang, key, vars);
  const answer = buildAnswer(data, choice);
  const hero = buildHero(answer, lang);
  const colorOf = (id: string) => optionColor(data.options.findIndex((o) => o.id === id));
  const what = t("whatIsThis");
  // Mostro a rotação atual mesmo fora do top 3, para o produtor se comparar.
  const currentId = currentOptionId(data);
  const cards = answer.ranked.slice(0, MAX_CARDS);
  const extra = answer.ranked.find((r) => r.optionId === currentId);
  if (extra && !cards.includes(extra)) cards.push(extra);

  return (
    <div className="space-y-4">
      <Card>
        <SectionTitle icon={<Calendar size={16} />} help={t("help_harvest")} label={what}>
          {t("stepHarvest")}
        </SectionTitle>
        <HarvestSlider
          dates={data.harvest_dates}
          value={choice.date}
          onChange={(date) => onChange({ ...choice, date })}
          lang={lang}
          label={t("stepHarvest")}
        />
      </Card>

      <Card>
        <SectionTitle icon={<Target size={16} />} help={t("help_priority")} label={what}>
          {t("stepPriority")}
        </SectionTitle>
        <PriorityButtons
          priorities={data.priorities}
          value={choice.priority}
          onChange={(priority) => onChange({ ...choice, priority })}
          lang={lang}
        />
      </Card>

      <Hero data={data} hero={hero} lang={lang} />

      <Card>
        <SectionTitle icon={<MapPin size={16} />} help={t("help_timeline")} label={what}>
          {t("timelineTitle")}
        </SectionTitle>
        <TimelineBar data={data} bands={answer.bands} date={choice.date} lang={lang} />
      </Card>

      <Card>
        <SectionTitle icon={<CloudSun size={16} />} help={t("glossary_scenario")} label={what}>
          {t("scenarioTitle")}
        </SectionTitle>
        <ScenarioToggle
          scenarios={data.scenarios}
          value={choice.scenarioId}
          onChange={(scenarioId) => onChange({ ...choice, scenarioId })}
          lang={lang}
          label={t("scenarioTitle")}
        />
      </Card>

      <SectionTitle icon={<ListChecks size={16} />} help={t("help_options")} label={what}>
        {t("best")}
      </SectionTitle>
      <div className="-mt-1 grid gap-3 md:grid-cols-3">
        {cards.map(({ optionId, result }) => (
          <OptionCard
            key={optionId}
            name={optionName(data, optionId, lang)}
            glyph={cropGlyph(data.options.find((o) => o.id === optionId))}
            color={colorOf(optionId)}
            result={result}
            isBest={optionId === answer.bestOptionId}
            isCurrent={optionId === currentId}
            lang={lang}
          />
        ))}
      </div>

      <WhatsAppPreview
        title={t("whatsappTitle")}
        text={buildBulletin(data, answer, choice.date, lang)}
        help={t("help_whatsapp")}
        helpLabel={what}
        showLabel={t("showMessage")}
        hideLabel={t("hideMessage")}
      />
    </div>
  );
}
