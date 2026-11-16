from collections.abc import Mapping

import numpy as np

from fieldwise_data.domain.provenance import InfoType
from fieldwise_engine.climate.ensemble import ClimateEnsemble
from fieldwise_engine.criteria.base import Criterion, CriterionScore, OptionContext
from fieldwise_engine.domain.region import PEST_BREAK_SCORE, KeyPest

PEST = "pest"


class PestBreakCriterion(Criterion):
    """A opção quebra o ciclo da praga-chave? Regra do Perfil Regional: sim, parcial ou não."""

    name = PEST

    def __init__(self, key_pest: KeyPest) -> None:
        self.key_pest = key_pest

    def evaluate(
        self,
        context: OptionContext,
        ensemble: ClimateEnsemble,
        previous: Mapping[str, CriterionScore],
    ) -> CriterionScore:
        level = self.key_pest.level_for(context.option.id)
        return CriterionScore(
            name=self.name,
            values=np.full(context.n_dates, PEST_BREAK_SCORE[level]),
            years=ensemble.n_years,
            info_type=InfoType.ESTIMATED,
            source=self.key_pest.source,
            uncertainty="regra qualitativa da literatura; não mede a população da praga",
            details={"level": np.full(context.n_dates, PEST_BREAK_SCORE[level])},
        )
