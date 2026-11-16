"use client";

import { BarChart3, Leaf, MapPin, Sprout } from "lucide-react";
import { useState } from "react";
import { useFieldData, useFields } from "@/hooks/useFieldData";
import { defaultScenarioId } from "@/lib/current";
import { LANGS, translate } from "@/lib/i18n";
import type { FieldData, Lang } from "@/lib/types";
import { AnalystView } from "./analyst/AnalystView";
import { FarmerView, type FarmerChoice } from "./farmer/FarmerView";
import { FieldPicker } from "./farmer/FieldPicker";
import { FieldMapCard } from "./map/FieldMapCard";
import { Card, SectionTitle } from "./ui";

export type Tab = "farmer" | "analyst";

function defaultChoice(data: FieldData): FarmerChoice {
  return { date: data.default_harvest_date, priority: data.priorities[0] ?? "risk", scenarioId: defaultScenarioId(data.scenarios) };
}

function LanguageSwitcher({ lang, onChange }: { lang: Lang; onChange: (l: Lang) => void }) {
  return (
    <div role="radiogroup" aria-label={translate(lang, "language")} className="flex shrink-0 rounded-sm border border-ink">
      {LANGS.map((l) => (
        <button
          key={l}
          type="button"
          role="radio"
          aria-checked={l === lang}
          onClick={() => onChange(l)}
          className={`num h-11 min-w-10 px-2 text-sm font-bold uppercase ${l === lang ? "bg-ink text-surface" : "text-muted"}`}
        >
          {l}
        </button>
      ))}
    </div>
  );
}

export function AppShell({ initialTab = "farmer" }: { initialTab?: Tab }) {
  const [lang, setLang] = useState<Lang>("pt");
  const [tab, setTab] = useState<Tab>(initialTab);
  const [pickedId, setPickedId] = useState<string>();
  // Guardo a escolha de cada talhão: trocar de lavoura e voltar não perde nada.
  const [choices, setChoices] = useState<Record<string, FarmerChoice>>({});
  const fields = useFields();
  const fieldId = pickedId ?? (fields.status === "ready" ? fields.value[0]?.id : undefined);
  const field = useFieldData(fieldId);
  const t = (key: Parameters<typeof translate>[1]) => translate(lang, key);

  const data = field.status === "ready" ? field.value : undefined;
  const choice = data ? (choices[data.field.id] ?? defaultChoice(data)) : undefined;

  const tabs: { id: Tab; label: string; icon: React.ReactNode }[] = [
    { id: "farmer", label: t("tabFarmer"), icon: <Sprout size={18} aria-hidden /> },
    { id: "analyst", label: t("tabAnalyst"), icon: <BarChart3 size={18} aria-hidden /> },
  ];

  return (
    <div lang={lang} className="mx-auto flex min-h-screen w-full min-w-0 max-w-5xl flex-col overflow-x-clip px-4 pb-24 pt-4 sm:px-6">
      <header className="contours -mx-4 mb-4 flex items-center justify-between gap-3 border-b border-ink px-4 pb-4 sm:-mx-6 sm:px-6">
        <div className="flex min-w-0 items-center gap-2">
          <span className="grid h-10 w-10 place-items-center rounded-sm bg-ink text-surface">
            <Leaf size={22} aria-hidden />
          </span>
          <div>
            <div className="font-display truncate text-2xl font-bold tracking-tight">Fieldwise</div>
            <div className="hidden text-xs text-muted sm:block">{t("appTagline")}</div>
          </div>
        </div>
        <LanguageSwitcher lang={lang} onChange={setLang} />
      </header>

      <nav role="tablist" className="mb-4 grid grid-cols-2 border-b border-line">
        {tabs.map((x) => (
          <button
            key={x.id}
            type="button"
            role="tab"
            aria-selected={tab === x.id}
            onClick={() => setTab(x.id)}
            className={`-mb-px inline-flex min-h-12 items-center justify-center gap-2 border-b-2 font-semibold transition ${tab === x.id ? "border-ink text-ink" : "border-transparent text-muted hover:text-ink"}`}
          >
            {x.icon}
            {x.label}
          </button>
        ))}
      </nav>

      <main className="min-w-0 space-y-4">
        <Card>
          <SectionTitle icon={<MapPin size={16} />} help={t("help_field")} label={t("whatIsThis")}>
            {t("stepField")}
          </SectionTitle>
          {fields.status === "ready" && <FieldPicker fields={fields.value} selectedId={fieldId} onSelect={setPickedId} />}
          {fields.status === "loading" && <p className="text-muted">{t("loading")}</p>}
          {fields.status === "error" && <p className="text-bad">{t("loadError")}</p>}
          {data?.generated_at === "MOCK" && <p className="mt-3 text-sm text-warn">⚠ {t("mockData")}</p>}
        </Card>

        {field.status === "loading" && fieldId && <p className="text-center text-muted">{t("loading")}</p>}
        {field.status === "error" && <p className="text-center text-bad">{t("loadError")}</p>}
        {data && tab === "farmer" && <FieldMapCard key={data.field.id} data={data} lang={lang} />}
        {data && choice && tab === "farmer" && (
          <FarmerView data={data} lang={lang} choice={choice} onChange={(c) => setChoices((all) => ({ ...all, [data.field.id]: c }))} />
        )}
        {data && choice && tab === "analyst" && <AnalystView data={data} lang={lang} choice={choice} />}
      </main>

      <footer className="fixed inset-x-0 bottom-0 border-t border-ink bg-canvas/95 px-4 py-2 text-center text-xs text-muted backdrop-blur">
        {t("disclaimer")}
      </footer>
    </div>
  );
}
