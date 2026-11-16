"use client";

import { useEffect, useState } from "react";
import type { FieldData, FieldSummary } from "@/lib/types";

type Loadable<T> = { status: "loading" } | { status: "error" } | { status: "ready"; value: T };

async function getJson<T>(url: string): Promise<T> {
  const response = await fetch(url);
  if (!response.ok) throw new Error(`Falha ao buscar ${url}: ${response.status}`);
  return (await response.json()) as T;
}

/** Busca o índice de talhões uma vez. */
export function useFields(): Loadable<FieldSummary[]> {
  const [state, setState] = useState<Loadable<FieldSummary[]>>({ status: "loading" });
  useEffect(() => {
    getJson<FieldSummary[]>("/data/fields.json")
      .then((value) => setState({ status: "ready", value }))
      .catch(() => setState({ status: "error" }));
  }, []);
  return state;
}

// Guardo cada talhão já baixado: trocar e voltar fica instantâneo.
const cache = new Map<string, FieldData>();

/** Busca o JSON do talhão escolhido. */
export function useFieldData(fieldId: string | undefined): Loadable<FieldData> {
  const [state, setState] = useState<{ id?: string; value: Loadable<FieldData> }>({ value: { status: "loading" } });
  useEffect(() => {
    if (!fieldId || cache.has(fieldId)) return;
    let alive = true;
    getJson<FieldData>(`/data/${fieldId}.json`)
      .then((value) => {
        cache.set(fieldId, value);
        if (alive) setState({ id: fieldId, value: { status: "ready", value } });
      })
      .catch(() => alive && setState({ id: fieldId, value: { status: "error" } }));
    return () => {
      alive = false;
    };
  }, [fieldId]);
  if (!fieldId) return { status: "loading" };
  const cached = cache.get(fieldId);
  if (cached) return { status: "ready", value: cached };
  return state.id === fieldId ? state.value : { status: "loading" };
}
