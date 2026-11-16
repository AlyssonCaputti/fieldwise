"use client";

import { Check } from "lucide-react";
import type { FieldSummary } from "@/lib/types";

// Pego o código do país pelo sufixo do id (cascavel-br → BR).
function countryCode(fieldId: string): string {
  return (fieldId.split("-").pop() ?? "").toUpperCase();
}

export function FieldPicker({
  fields,
  selectedId,
  onSelect,
}: {
  fields: FieldSummary[];
  selectedId?: string;
  onSelect: (id: string) => void;
}) {
  return (
    <div role="radiogroup" className="grid grid-cols-2 gap-2 sm:gap-3">
      {fields.map((f) => {
        const selected = f.id === selectedId;
        return (
          <button
            key={f.id}
            type="button"
            role="radio"
            aria-checked={selected}
            onClick={() => onSelect(f.id)}
            className={`relative flex min-h-20 min-w-0 flex-col items-start justify-center gap-1 rounded-sm border-2 p-3 text-left transition ${
              selected ? "border-ink bg-brand-soft" : "border-line bg-canvas hover:border-ink/50"
            }`}
          >
            <span className="num rounded-sm border border-current px-1.5 text-xs font-bold tracking-widest text-soil" aria-hidden>
              {countryCode(f.id)}
            </span>
            <span className="min-w-0 max-w-full">
              <span className="font-display block break-words text-lg font-semibold leading-tight">{f.name.split(",")[0]}</span>
              <span className="block break-words text-xs text-muted">{f.name.split(",").slice(1).join(",").trim() || f.country}</span>
            </span>
            {selected && <Check size={18} className="absolute right-2 top-2 text-ink" aria-hidden />}
          </button>
        );
      })}
    </div>
  );
}
