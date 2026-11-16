import type { CropOption } from "./types";

export type CropGlyph = "corn" | "oat" | "wheat" | "radish" | "grass" | "rye" | "soil" | "seed";

// Aqui eu escolho o desenho pelo id da cultura; se não conheço, uso o tipo da opção.
const BY_ID: [RegExp, CropGlyph][] = [
  [/corn|milho|maize/, "corn"],
  [/oat|aveia/, "oat"],
  [/radish|nabo/, "radish"],
  [/wheat|trigo/, "wheat"],
  [/rye|centeio/, "rye"],
  [/brachiaria|braqui/, "grass"],
];
const BY_KIND: Record<CropOption["kind"], CropGlyph> = { cash: "wheat", cover: "grass", mixed: "corn", fallow: "soil" };

export function cropGlyph(option: Pick<CropOption, "id" | "kind"> | undefined): CropGlyph {
  if (!option) return "seed";
  return BY_ID.find(([re]) => re.test(option.id))?.[1] ?? BY_KIND[option.kind];
}
