"use client";

import { Satellite } from "lucide-react";
import { Bar, BarChart, CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { translate } from "@/lib/i18n";
import type { FieldData, Lang } from "@/lib/types";
import { Card, InfoTip, SectionTitle } from "../ui";

const AXIS = { fontSize: 12, fill: "var(--color-muted)" };

export function FieldMemoryPanel({ data, lang }: { data: FieldData; lang: Lang }) {
  const t = (key: Parameters<typeof translate>[1]) => translate(lang, key);
  const memory = data.field_memory;
  const bare = memory ? Object.entries(memory.bare_days_by_year).map(([year, days]) => ({ year, days })) : [];
  return (
    <Card>
      <SectionTitle icon={<Satellite size={16} />} help={t("help_memory")} label={t("whatIsThis")}>
        {t("fieldMemory")}
      </SectionTitle>
      {!memory ? (
        <p className="text-muted">{t("notAvailable")}</p>
      ) : (
        <div className="grid gap-6 lg:grid-cols-2">
          <figure>
            <figcaption className="mb-2 text-sm font-semibold text-muted">
              {t("bareDays")} <InfoTip text={t("help_bare")} label={t("whatIsThis")} />
            </figcaption>
            <div className="h-56">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={bare} margin={{ top: 4, right: 4, bottom: 0, left: -20 }}>
                  <CartesianGrid stroke="var(--color-line)" vertical={false} />
                  <XAxis dataKey="year" tick={AXIS} />
                  <YAxis tick={AXIS} />
                  <Tooltip />
                  <Bar isAnimationActive={false} dataKey="days" name={t("bareDays")} fill="var(--color-soil)" radius={[2, 2, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </figure>
          <figure>
            <figcaption className="mb-2 text-sm font-semibold text-muted">
              {t("ndviCurve")} <InfoTip text={t("glossary_ndvi")} label={t("whatIsThis")} />
            </figcaption>
            <div className="h-56">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={memory.ndvi} margin={{ top: 4, right: 4, bottom: 0, left: -20 }}>
                  <CartesianGrid stroke="var(--color-line)" vertical={false} />
                  <XAxis dataKey="date" tick={AXIS} tickFormatter={(d: string) => d.slice(0, 7)} minTickGap={32} />
                  <YAxis domain={[0, 1]} tick={AXIS} />
                  <Tooltip />
                  <Line
                    isAnimationActive={false}
                    type="monotone"
                    dataKey="ndvi"
                    stroke="var(--color-brand)"
                    strokeWidth={2.5}
                    dot={false}
                  />
                </LineChart>
              </ResponsiveContainer>
            </div>
          </figure>
        </div>
      )}
    </Card>
  );
}
