import type { CropGlyph } from "@/lib/crops";

// Desenhos de traço único (24×24), todos no mesmo peso de linha.
const PATHS: Record<CropGlyph, string> = {
  corn: "M12 3c3 2 4 6 4 10s-1 6-4 8c-3-2-4-4-4-8s1-8 4-10z M12 5v14 M9 9h6 M9 13h6 M12 21c-3-1-5-3-5-6 M12 21c3-1 5-3 5-6",
  oat: "M12 21V8 M12 8c-3 0-5 2-5 5 M12 8c3 0 5 2 5 5 M12 11c-2 0-3.5 1.5-3.5 4 M12 11c2 0 3.5 1.5 3.5 4 M12 8V3",
  wheat:
    "M12 21V4 M12 9c-2-1-3-3-3-5 2 1 3 3 3 5z M12 9c2-1 3-3 3-5-2 1-3 3-3 5z M12 14c-2-1-3-3-3-5 M12 14c2-1 3-3 3-5 M12 19c-2-1-3-3-3-5 M12 19c2-1 3-3 3-5",
  radish: "M8 11c0 6 3 9 4 10 1-1 4-4 4-10z M8 11h8 M12 11c-2-4-4-5-5-6 M12 11V4 M12 11c2-4 4-5 5-6",
  grass: "M3 21h18 M5 21c0-6 1-11 3-15 M9 21c0-5 0-9 3-13 M13 21c0-6 1-10 4-14 M17 21c0-4 0-6 2-9",
  rye: "M12 21V5 M12 5l-1-3 M12 5l1-3 M12 9L9 6 M12 9l3-3 M12 13L9 10 M12 13l3-3 M12 17L9 14 M12 17l3-3",
  soil: "M3 8c3-2 6 2 9 0s6-2 9 0 M3 13c3-2 6 2 9 0s6-2 9 0 M3 18c3-2 6 2 9 0s6-2 9 0",
  seed: "M12 21c-4-3-6-6-6-9 0-4 3-7 6-9 3 2 6 5 6 9 0 3-2 6-6 9z M12 21V9",
};

export function CropIcon({ glyph, size = 24, className = "" }: { glyph: CropGlyph; size?: number; className?: string }) {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth={1.6}
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden
      className={`shrink-0 ${className}`}
    >
      <path d={PATHS[glyph]} />
    </svg>
  );
}
