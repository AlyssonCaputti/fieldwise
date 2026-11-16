import { translate } from "@/lib/i18n";
import type { InfoType, Lang } from "@/lib/types";

const STYLES: Record<InfoType, string> = {
  observed: "bg-brand-soft text-brand-ink",
  derived: "bg-[#e3eef5] text-[#25546b]",
  farmer: "bg-[#f3e9d6] text-[#6b4d12]",
  estimated: "bg-[#efe9f5] text-[#4f3a6b]",
  unknown: "bg-canvas text-muted",
};

export function InfoTypeBadge({ type, lang }: { type: InfoType; lang: Lang }) {
  const safeType: InfoType = type in STYLES ? type : "unknown";
  return (
    <span className={`num inline-block rounded-sm px-1.5 py-0.5 text-[11px] font-semibold uppercase ${STYLES[safeType]}`}>
      {translate(lang, `info_${safeType}`)}
    </span>
  );
}
