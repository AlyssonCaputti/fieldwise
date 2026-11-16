import type { Band } from "./types";

/** Respostas sobre as faixas de data: qual vale agora, até quando e o que vem depois. */
export class BandTimeline {
  constructor(private readonly bands: Band[]) {}

  // Datas ISO comparam bem como texto, então não preciso de Date aqui.
  indexOf(date: string): number {
    return this.bands.findIndex((b) => date >= b.from && date <= b.to);
  }

  bandAt(date: string): Band | undefined {
    return this.bands[this.indexOf(date)];
  }

  nextBand(date: string): Band | undefined {
    const i = this.indexOf(date);
    return i >= 0 ? this.bands[i + 1] : undefined;
  }

  // Aqui eu pulo faixas seguidas com a mesma opção, pra frase não repetir a escolha.
  private changeIndex(date: string): number {
    const i = this.indexOf(date);
    if (i < 0) return -1;
    const j = this.bands.findIndex((b, k) => k > i && b.best !== this.bands[i].best);
    return j;
  }

  /** A próxima faixa em que a melhor opção realmente muda. */
  nextChange(date: string): Band | undefined {
    return this.bands[this.changeIndex(date)];
  }

  /** O Ponto de Virada: último dia em que a escolha de agora continua a melhor. */
  tippingDate(date: string): string | undefined {
    const j = this.changeIndex(date);
    return j > 0 ? this.bands[j - 1].to : undefined;
  }

  /** Largura (0–100%) de cada faixa na linha do tempo, contando dias. */
  segments(dates: string[]): { band: Band; widthPct: number }[] {
    const total = dates.length;
    return this.bands.map((band) => {
      const start = dates.indexOf(band.from);
      const end = dates.indexOf(band.to);
      return { band, widthPct: ((end - start + 1) / total) * 100 };
    });
  }
}

/** Onde o marcador fica na linha do tempo (centro do dia). */
export function markerPct(dates: string[], date: string): number {
  const i = Math.max(0, dates.indexOf(date));
  return ((i + 0.5) / dates.length) * 100;
}
