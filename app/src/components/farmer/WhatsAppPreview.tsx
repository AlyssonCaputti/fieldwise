"use client";

import { CheckCheck, ChevronDown, MessageCircle } from "lucide-react";
import { useState } from "react";
import { InfoTip } from "../ui";

// Imita um balão do WhatsApp; o texto vem pronto do buildBulletin. Começa fechado.
export function WhatsAppPreview({
  title,
  text,
  help,
  helpLabel,
  showLabel,
  hideLabel,
}: {
  title: string;
  text: string;
  help: string;
  helpLabel: string;
  showLabel: string;
  hideLabel: string;
}) {
  const [open, setOpen] = useState(false);
  return (
    <section aria-label={title} className="overflow-hidden rounded-sm border border-line bg-surface">
      <div className="flex items-center gap-2 px-4 py-2">
        <span className="grid h-8 w-8 shrink-0 place-items-center rounded-sm bg-brand text-white">
          <MessageCircle size={16} aria-hidden />
        </span>
        <h2 className="font-display min-w-0 flex-1 text-base font-semibold leading-tight">{title}</h2>
        <InfoTip text={help} label={helpLabel} />
        <button
          type="button"
          aria-expanded={open}
          onClick={() => setOpen((v) => !v)}
          className="inline-flex min-h-11 shrink-0 items-center gap-1 rounded-sm px-2 text-sm font-semibold text-brand-ink"
        >
          {open ? hideLabel : showLabel}
          <ChevronDown size={16} className={`transition ${open ? "rotate-180" : ""}`} aria-hidden />
        </button>
      </div>
      {open && (
        <div className="bg-[#efe7dc] p-4">
          <div className="max-w-md rounded-sm rounded-tl-sm bg-white px-4 py-3 text-[15px] leading-relaxed">
            <p className="whitespace-pre-line break-words">{text}</p>
            <div className="mt-1 flex items-center justify-end gap-1 text-xs text-muted">
              07:00 <CheckCheck size={14} className="text-[#34b7f1]" aria-hidden />
            </div>
          </div>
        </div>
      )}
    </section>
  );
}
