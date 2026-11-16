"use client";

import { ChevronDown } from "lucide-react";
import { useCallback, useEffect, useId, useRef, useState } from "react";
import type { Light } from "@/lib/risk";

// Cores das opções na linha do tempo, na ordem em que vêm no JSON.
const OPTION_COLORS = ["var(--color-band-1)", "var(--color-band-2)", "var(--color-band-3)", "var(--color-band-4)"];

export function optionColor(index: number): string {
  return OPTION_COLORS[Math.max(0, index) % OPTION_COLORS.length];
}

export const LIGHT_COLOR: Record<Light, string> = {
  green: "var(--color-ok)",
  yellow: "var(--color-warn)",
  red: "var(--color-bad)",
};

export function Card({ children, className = "" }: { children: React.ReactNode; className?: string }) {
  return <section className={`rounded-sm border border-line bg-surface p-4 sm:p-6 ${className}`}>{children}</section>;
}

/** Título curto de seção: ícone, 1–3 palavras e o botão "?". */
export function SectionTitle({
  icon,
  children,
  help,
  label,
}: {
  icon: React.ReactNode;
  children: React.ReactNode;
  help?: string;
  label?: string;
}) {
  return (
    <h2 className="font-display mb-3 flex items-center gap-2 text-xl font-semibold leading-tight">
      <span className="grid h-8 w-8 shrink-0 place-items-center rounded-sm border border-line bg-canvas text-soil" aria-hidden>
        {icon}
      </span>
      <span className="min-w-0 break-words">{children}</span>
      {help && label && <InfoTip text={help} label={label} />}
    </h2>
  );
}

/** Botão "?": abre uma folhinha curta embaixo da tela. Esc ou toque fora fecha. */
export function InfoTip({ text, label }: { text: string; label: string }) {
  const [open, setOpen] = useState(false);
  const id = useId();
  const trigger = useRef<HTMLButtonElement>(null);
  const closeBtn = useRef<HTMLButtonElement>(null);

  const close = useCallback(() => {
    setOpen(false);
    trigger.current?.focus();
  }, []);

  useEffect(() => {
    if (!open) return;
    closeBtn.current?.focus();
    const onKey = (e: KeyboardEvent) => e.key === "Escape" && close();
    document.addEventListener("keydown", onKey);
    return () => document.removeEventListener("keydown", onKey);
  }, [open, close]);

  return (
    <>
      <button
        ref={trigger}
        type="button"
        aria-label={label}
        aria-expanded={open}
        aria-controls={id}
        onClick={() => setOpen((v) => !v)}
        className="group -my-2 inline-grid h-11 w-9 shrink-0 place-items-center align-middle"
      >
        <span
          className="grid h-6 w-6 place-items-center rounded-full border border-line bg-canvas text-xs font-bold text-muted group-hover:border-brand group-hover:text-brand"
          aria-hidden
        >
          ?
        </span>
      </button>
      {open && (
        <>
          <button type="button" aria-hidden tabIndex={-1} onClick={close} className="fixed inset-0 z-40 cursor-default bg-ink/20" />
          <div
            id={id}
            role="dialog"
            aria-label={label}
            className="fixed inset-x-4 bottom-16 z-50 mx-auto flex max-w-md items-start gap-3 rounded-sm border border-ink bg-ink p-4 text-left text-base font-normal leading-snug text-white"
          >
            <p className="min-w-0 flex-1 break-words">{text}</p>
            <button
              ref={closeBtn}
              type="button"
              aria-label={label}
              onClick={close}
              className="-m-2 grid h-11 w-11 shrink-0 place-items-center rounded-full text-xl text-white/80 hover:text-white"
            >
              ×
            </button>
          </div>
        </>
      )}
    </>
  );
}

export function Dot({ color, size = 12 }: { color: string; size?: number }) {
  return <span aria-hidden className="inline-block shrink-0 rounded-full" style={{ background: color, width: size, height: size }} />;
}

/** Seção que abre e fecha; o título fica sempre visível. */
export function Collapsible({
  title,
  count,
  defaultOpen = false,
  children,
}: {
  title: string;
  count?: number;
  defaultOpen?: boolean;
  children: React.ReactNode;
}) {
  const [open, setOpen] = useState(defaultOpen);
  const id = useId();
  return (
    <div className="border-t border-line">
      <button
        type="button"
        aria-expanded={open}
        aria-controls={id}
        onClick={() => setOpen((v) => !v)}
        className="flex min-h-11 w-full items-center justify-between gap-2 text-left text-sm font-semibold"
      >
        <span>
          {title}
          {count !== undefined && <span className="ml-2 rounded-sm bg-canvas px-2 py-0.5 text-xs text-muted">{count}</span>}
        </span>
        <ChevronDown size={18} className={`shrink-0 text-muted transition ${open ? "rotate-180" : ""}`} aria-hidden />
      </button>
      {open && (
        <div id={id} className="pb-3 text-sm leading-relaxed">
          {children}
        </div>
      )}
    </div>
  );
}
