"use client";

import { Coins, Shield, Sprout } from "lucide-react";
import { translate } from "@/lib/i18n";
import type { Lang, PriorityId } from "@/lib/types";

const ICONS: Record<PriorityId, React.ReactNode> = {
  risk: <Shield size={26} strokeWidth={1.6} />,
  soil: <Sprout size={26} strokeWidth={1.6} />,
  income: <Coins size={26} strokeWidth={1.6} />,
};

export function PriorityButtons({
  priorities,
  value,
  onChange,
  lang,
}: {
  priorities: PriorityId[];
  value: PriorityId;
  onChange: (p: PriorityId) => void;
  lang: Lang;
}) {
  return (
    <div role="radiogroup" className="grid grid-cols-3 gap-2 sm:gap-3">
      {priorities.map((p) => {
        const selected = p === value;
        return (
          <button
            key={p}
            type="button"
            role="radio"
            aria-checked={selected}
            onClick={() => onChange(p)}
            className={`flex min-h-20 min-w-0 flex-col items-center justify-center gap-1 rounded-sm border-2 p-2 text-center sm:min-h-24 transition ${
              selected ? "border-ink bg-ink text-surface" : "border-line bg-canvas hover:border-ink/50"
            }`}
          >
            <span aria-hidden>{ICONS[p]}</span>
            <span className="max-w-full break-words text-xs font-semibold leading-tight sm:text-base">
              {translate(lang, `priority_${p}`)}
            </span>
          </button>
        );
      })}
    </div>
  );
}
