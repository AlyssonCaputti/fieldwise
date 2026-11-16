"use client";

import dynamic from "next/dynamic";
import type { FieldMapProps } from "./FieldMap";

// O mapa só carrega no navegador e só quando aparece, assim o primeiro desenho fica leve.
const FieldMap = dynamic(() => import("./FieldMap"), {
  ssr: false,
  loading: () => <div className="contours h-full w-full bg-brand-soft" aria-hidden />,
});

export function LazyFieldMap(props: FieldMapProps) {
  return <FieldMap {...props} />;
}
