from collections.abc import Mapping

import numpy as np

from fieldwise_data.domain.provenance import InfoType
from fieldwise_engine.climate.ensemble import ClimateEnsemble
from fieldwise_engine.criteria.base import Criterion, CriterionScore, OptionContext
from fieldwise_engine.criteria.thermal_risk import THERMAL
from fieldwise_engine.criteria.water_risk import WATER

INCOME = "income"


class IncomeCriterion(Criterion):
    """Margem esperada de referência: receita × (1 − perda nos anos ruins) − custo.

    A nota é relativa: o scorer compara as opções entre si. Não é promessa de produtividade.
    """

    name = INCOME

    def __init__(self, failure_loss_fraction: float, currency: str) -> None:
        self.failure_loss_fraction = failure_loss_fraction
        self.currency = currency

    def evaluate(
        self,
        context: OptionContext,
        ensemble: ClimateEnsemble,
        previous: Mapping[str, CriterionScore],
    ) -> CriterionScore:
        bad_years = np.zeros((ensemble.n_years, context.n_dates), dtype=bool)
        for risk in (WATER, THERMAL):
            events = previous[risk].yearly_events if risk in previous else None
            if events is not None:
                bad_years |= events
        economics = context.option.economics
        revenue = economics.yield_t_ha * economics.price_per_t
        yearly_margin = (
            revenue * (1 - self.failure_loss_fraction * bad_years) - economics.cost_per_ha
        )
        return CriterionScore(
            name=self.name,
            values=yearly_margin.mean(axis=0),
            years=ensemble.n_years,
            info_type=InfoType.ESTIMATED,
            source="Produtividade, preço e custo de referência do Perfil Regional",
            uncertainty=f"margem em {self.currency}/ha com valores de referência; "
            "troque pelos números do produtor quando tiver",
            is_relative=True,
            yearly_events=bad_years,
            details={"margin_per_ha": yearly_margin.mean(axis=0)},
        )
