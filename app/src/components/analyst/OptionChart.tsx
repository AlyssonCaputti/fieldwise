"use client";

import { TrendingUp } from "lucide-react";
import { useState } from "react";
import { CartesianGrid, Legend, Line, LineChart, ReferenceLine, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { formatDayMonth } from "@/lib/dates";
import { translate } from "@/lib/i18n";
import type { FieldData, Lang, OptionResult, PriorityId } from "@/lib/types";
import { Card, SectionTitle, optionColor } from "../ui";

type Metric = "score" | "water" | "thermal";

const PICK: Record<Metric, (r: OptionResult) => number> = {
  score: (r) => r.score,
  water: (r) => r.water_risk.p,
  thermal: (r) => r.thermal_risk.p,
};

const LABEL_KEY = { score: "chartScore", water: "chartWater", thermal: "chartThermal" } as const;

export function OptionChart({
  data,
  lang,
  scenarioId,
  priority,
  date,
}: {
  data: FieldData;
  lang: Lang;
  scenarioId: string;
  priority: PriorityId;
  date: string;
}) {
  const [metric, setMetric] = useState<Metric>("score");
  const byDate = data.results[scenarioId]?.[priority]?.by_date ?? {};
  // Uma linha da tabela por data; cada opção vira uma coluna.
  const rows = data.harvest_dates.map((d) => {
    const row: Record<string, string | number | null> = { date: d };
    for (const o of data.options) {
      const r = byDate[d]?.[o.id];
      row[o.id] = r ? PICK[metric](r) : null;
    }
    return row;
  });

  return (
    <Card>
      <div className="mb-2 flex flex-wrap items-center justify-between gap-x-3">
        <SectionTitle icon={<TrendingUp size={16} />} help={translate(lang, "help_chart")} label={translate(lang, "whatIsThis")}>
          {translate(lang, "chartTitle")}
        </SectionTitle>
        <div role="radiogroup" className="flex gap-1 rounded-sm border border-line bg-canvas p-1">
          {(Object.keys(PICK) as Metric[]).map((m) => (
            <button
              key={m}
              type="button"
              role="radio"
              aria-checked={metric === m}
              onClick={() => setMetric(m)}
              className={`min-h-11 rounded-sm px-3 text-sm font-semibold ${metric === m ? "bg-ink text-surface" : "text-muted"}`}
            >
              {translate(lang, LABEL_KEY[m])}
            </button>
          ))}
        </div>
      </div>
      <div className="h-72">
        <ResponsiveContainer width="100%" height="100%">
          <LineChart data={rows} margin={{ top: 8, right: 8, bottom: 0, left: -16 }}>
            <CartesianGrid stroke="var(--color-line)" vertical={false} />
            <XAxis
              dataKey="date"
              tickFormatter={(d: string) => formatDayMonth(d, lang)}
              tick={{ fontSize: 12, fill: "var(--color-muted)" }}
              minTickGap={24}
            />
            <YAxis
              domain={[0, 1]}
              tick={{ fontSize: 12, fill: "var(--color-muted)" }}
              tickFormatter={(v: number) => (metric === "score" ? v.toFixed(1) : `${Math.round(v * 100)}%`)}
            />
            <Tooltip
              labelFormatter={(d) => formatDayMonth(String(d), lang)}
              formatter={(v) => (typeof v === "number" ? v.toFixed(2) : String(v))}
            />
            <Legend wrapperStyle={{ fontSize: 13 }} />
            <ReferenceLine x={date} stroke="var(--color-ink)" strokeDasharray="4 4" />
            {data.options.map((o, i) => (
              <Line
                isAnimationActive={false}
                key={o.id}
                type="monotone"
                dataKey={o.id}
                name={o.name[lang]}
                stroke={optionColor(i)}
                strokeWidth={2.5}
                dot={false}
              />
            ))}
          </LineChart>
        </ResponsiveContainer>
      </div>
    </Card>
  );
}
