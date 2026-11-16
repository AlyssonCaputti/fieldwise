from collections.abc import Callable, Sequence
from datetime import date

import numpy as np

from fieldwise_engine.criteria.base import FloatArray, IntArray
from fieldwise_engine.decision.scorer import ScoreTable
from fieldwise_engine.domain.result import TippingBand

# Faixa com menos de 7 dias é ruído de empate e confunde o produtor; eu junto com a vizinha.
MIN_BAND_DAYS = 7


class TippingPointFinder:
    """Varre as datas de colheita e marca onde a opção líder muda."""

    def __init__(self, min_band_days: int = MIN_BAND_DAYS) -> None:
        self.min_band_days = min_band_days

    def find(
        self,
        table: ScoreTable,
        harvest_dates: Sequence[date],
        name_of: Callable[[str], str],
    ) -> tuple[TippingBand, ...]:
        totals = table.totals
        leaders = self._merge_short_runs(np.argmax(totals, axis=0))
        bands: list[TippingBand] = []
        for start, end in _runs(leaders):
            leader = int(leaders[start])
            margins = self._margins(totals[:, start:end], leader)
            leader_id = table.option_ids[leader]
            bands.append(
                TippingBand(
                    start=harvest_dates[start],
                    end=harvest_dates[end - 1],
                    leader_id=leader_id,
                    leader_name=name_of(leader_id),
                    min_margin=float(margins.min()),
                )
            )
        return tuple(bands)

    @staticmethod
    def best_until(bands: Sequence[TippingBand], option_id: str, harvest: date) -> date | None:
        """Até que dia a opção segue líder a partir da colheita pedida (None = já não lidera)."""
        for band in bands:
            if band.start <= harvest <= band.end:
                return band.end if band.leader_id == option_id else None
        return None

    def _merge_short_runs(self, leaders: IntArray) -> IntArray:
        """Faixas curtas no meio herdam o líder da faixa anterior (a primeira, da seguinte)."""
        merged = leaders.copy()
        changed = True
        while changed:
            changed = False
            runs = _runs(merged)
            if len(runs) == 1:
                break
            for position, (start, end) in enumerate(runs):
                if end - start >= self.min_band_days:
                    continue
                neighbour = runs[position - 1] if position > 0 else runs[position + 1]
                merged[start:end] = merged[neighbour[0]]
                changed = True
                break
        return merged

    @staticmethod
    def _margins(totals: FloatArray, leader: int) -> FloatArray:
        """Quanto o líder está acima do melhor dos outros (negativo = empate técnico)."""
        if totals.shape[0] < 2:
            return np.full(totals.shape[1], np.inf)
        others = np.delete(totals, leader, axis=0)
        return totals[leader] - others.max(axis=0)


def _runs(leaders: IntArray) -> list[tuple[int, int]]:
    """Trechos seguidos com o mesmo líder, como (início, fim exclusivo)."""
    breaks = np.flatnonzero(np.diff(leaders)) + 1
    edges = [0, *breaks.tolist(), len(leaders)]
    return list(zip(edges[:-1], edges[1:], strict=True))
