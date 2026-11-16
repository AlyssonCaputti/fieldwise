from collections.abc import Mapping
from dataclasses import dataclass

import numpy as np

from fieldwise_engine.criteria.base import CriterionScore, FloatArray
from fieldwise_engine.domain.region import CriterionWeights

# Média móvel de 7 dias nas datas: com ~30 anos, a probabilidade pula de um dia pro outro.
SMOOTHING_DAYS = 7
NEUTRAL_RELATIVE_SCORE = 0.5
# O critério de renda guarda os anos com evento de água ou temperatura.
INCOME_CRITERION = "income"


@dataclass(frozen=True, eq=False)
class ScoreTable:
    """Score total (opções × datas, já suavizado) e a nota 0–1 de cada critério."""

    option_ids: tuple[str, ...]
    totals: FloatArray
    criteria: dict[str, FloatArray]

    def row(self, option_id: str) -> int:
        return self.option_ids.index(option_id)


class WeightedScorer:
    """Soma ponderada dos critérios normalizados. Os pesos vêm da prioridade do produtor."""

    def __init__(self, smoothing_days: int = SMOOTHING_DAYS) -> None:
        self.smoothing_days = smoothing_days

    def score(
        self,
        results: Mapping[str, Mapping[str, CriterionScore]],
        weights: CriterionWeights,
        max_event_risk: float | None = None,
    ) -> ScoreTable:
        option_ids = tuple(results)
        criteria: dict[str, FloatArray] = {}
        for name in weights.as_dict():
            rows = [results[option][name] for option in option_ids]
            matrix = np.vstack([row.values for row in rows])
            criteria[name] = _relative(matrix) if rows[0].is_relative else matrix
            criteria[name] = np.clip(criteria[name], 0.0, 1.0)
        totals = sum(weight * criteria[name] for name, weight in weights.as_dict().items())
        smoothed = self._smooth(np.asarray(totals))
        if max_event_risk is not None:
            smoothed = self._cap_risky_options(smoothed, results, option_ids, max_event_risk)
        return ScoreTable(option_ids, smoothed, criteria)

    def _cap_risky_options(
        self,
        totals: FloatArray,
        results: Mapping[str, Mapping[str, CriterionScore]],
        option_ids: tuple[str, ...],
        max_event_risk: float,
    ) -> FloatArray:
        """Opção com chance de evento acima do corte não lidera (nota zerada naquela data).

        A chance entra suavizada como o score. Se todas passam do corte, não corto ninguém.
        """
        probabilities = np.vstack([self._event_probability(results[o]) for o in option_ids])
        too_risky = self._smooth(probabilities) > max_event_risk
        too_risky &= ~too_risky.all(axis=0)
        return np.where(too_risky, 0.0, totals)

    @staticmethod
    def _event_probability(scores: Mapping[str, CriterionScore]) -> FloatArray:
        events = scores[INCOME_CRITERION].yearly_events
        n_dates = len(scores[INCOME_CRITERION].values)
        return np.zeros(n_dates) if events is None else events.mean(axis=0)

    def _smooth(self, totals: FloatArray) -> FloatArray:
        """Média móvel centrada; nas pontas eu uso só os dias que existem."""
        kernel = np.ones(self.smoothing_days)
        counts = np.convolve(np.ones(totals.shape[1]), kernel, mode="same")
        return np.vstack([np.convolve(row, kernel, mode="same") / counts for row in totals])


def _relative(matrix: FloatArray) -> FloatArray:
    """Leva para 0–1 comparando todas as opções e datas entre si."""
    low, high = float(matrix.min()), float(matrix.max())
    if high - low <= 0:
        return np.full_like(matrix, NEUTRAL_RELATIVE_SCORE)
    return (matrix - low) / (high - low)
