from abc import ABC, abstractmethod
from collections.abc import Mapping
from dataclasses import dataclass, field

import numpy as np
from numpy.typing import NDArray

from fieldwise_data.domain.provenance import InfoType
from fieldwise_engine.climate.ensemble import ClimateEnsemble
from fieldwise_engine.domain.crop import Crop
from fieldwise_engine.domain.region import WindowOption

IntArray = NDArray[np.int64]
BoolArray = NDArray[np.bool_]
FloatArray = NDArray[np.float64]


@dataclass(frozen=True, eq=False)
class OptionContext:
    """Uma opção da janela e, pra cada data de colheita da varredura, quando ela é semeada."""

    option: WindowOption
    crop: Crop
    harvest_offsets: IntArray
    sowing_offsets: IntArray
    horizon_end_offset: int

    @property
    def n_dates(self) -> int:
        return len(self.harvest_offsets)


@dataclass(frozen=True, eq=False)
class CriterionScore:
    """A nota de um critério por data de colheita (0–1, 1 = melhor) e o que levou a ela."""

    name: str
    values: FloatArray
    years: int
    info_type: InfoType
    source: str
    uncertainty: str
    is_relative: bool = False
    yearly_events: BoolArray | None = None
    details: dict[str, FloatArray] = field(default_factory=dict)

    @property
    def events(self) -> IntArray | None:
        """Quantos anos tiveram o evento, por data (ex.: 4 de 31)."""
        if self.yearly_events is None:
            return None
        return self.yearly_events.sum(axis=0).astype(np.int64)


# Pousio não investe nada: nem ganha nem perde em água e temperatura (valor do meio da escala).
NEUTRAL_RISK_SCORE = 0.5
FALLOW_KIND = "fallow"
# Contagens que o explicador e o export leem do critério térmico.
NEUTRAL_DETAIL_KEYS = ("frost_years", "heat_years", "establishment_failure_years")


def neutral_score(
    name: str, context: OptionContext, ensemble: ClimateEnsemble, source: str
) -> CriterionScore:
    """Nota neutra (sem eventos) para opções que não têm risco a medir, como o pousio."""
    no_events = np.zeros(context.n_dates)
    return CriterionScore(
        name=name,
        values=np.full(context.n_dates, NEUTRAL_RISK_SCORE),
        years=ensemble.n_years,
        info_type=InfoType.ESTIMATED,
        source=source,
        uncertainty="sem cultura, não há risco a medir; uso o valor neutro da escala",
        yearly_events=np.zeros((ensemble.n_years, context.n_dates), dtype=bool),
        details={key: no_events for key in NEUTRAL_DETAIL_KEYS},
    )


class Criterion(ABC):
    """Um critério de decisão. Critério novo = classe nova (padrão Strategy)."""

    name: str

    @abstractmethod
    def evaluate(
        self,
        context: OptionContext,
        ensemble: ClimateEnsemble,
        previous: Mapping[str, CriterionScore],
    ) -> CriterionScore:
        """Avalia todas as datas de uma vez. `previous` traz os critérios já calculados."""


def season_windows(daily: FloatArray, start_offsets: IntArray, length: int) -> FloatArray:
    """Recorta anos × datas × dias a partir de cada data de início (sem loop em Python)."""
    index = start_offsets[:, None] + np.arange(length)[None, :]
    return daily[:, index]
