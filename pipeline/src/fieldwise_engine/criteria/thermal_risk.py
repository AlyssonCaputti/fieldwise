from collections.abc import Mapping

import numpy as np

from fieldwise_data.domain.provenance import InfoType
from fieldwise_engine.climate.ensemble import POWER_SOURCE, ClimateEnsemble
from fieldwise_engine.criteria.base import (
    FALLOW_KIND,
    BoolArray,
    Criterion,
    CriterionScore,
    OptionContext,
    neutral_score,
    season_windows,
)
from fieldwise_engine.criteria.crop_curves import CropCalendar

THERMAL = "thermal"


class ThermalRiskCriterion(Criterion):
    """P(geada ou calor na fase sensível, ou frio demais para a cultura se estabelecer)."""

    name = THERMAL

    def evaluate(
        self,
        context: OptionContext,
        ensemble: ClimateEnsemble,
        previous: Mapping[str, CriterionScore],
    ) -> CriterionScore:
        if context.crop.kind == FALLOW_KIND:
            return neutral_score(self.name, context, ensemble, "Pousio: neutro em temperatura")
        crop, calendar = context.crop, CropCalendar(context.crop)
        shape = (ensemble.n_years, context.n_dates)
        sensitive = calendar.thermal_mask()
        frost: BoolArray = np.zeros(shape, dtype=bool)
        heat: BoolArray = np.zeros(shape, dtype=bool)
        if sensitive.any() and crop.frost_threshold_c is not None:
            tmin = season_windows(ensemble.tmin, context.sowing_offsets, calendar.cycle_days)
            frost = (tmin[:, :, sensitive] <= crop.frost_threshold_c).any(axis=2)
        if sensitive.any() and crop.heat_threshold_c is not None:
            tmax = season_windows(ensemble.tmax, context.sowing_offsets, calendar.cycle_days)
            heat = (tmax[:, :, sensitive] >= crop.heat_threshold_c).any(axis=2)
        not_established = ~calendar.established(ensemble, context.sowing_offsets)
        events = frost | heat | not_established
        details = {
            "frost_years": frost.sum(axis=0).astype(float),
            "heat_years": heat.sum(axis=0).astype(float),
            "establishment_failure_years": not_established.sum(axis=0).astype(float),
        }
        gdd = calendar.establishment_gdd(ensemble, context.sowing_offsets)
        if gdd is not None:
            details["establishment_gdd_median"] = np.median(gdd, axis=0)
        return CriterionScore(
            name=self.name,
            values=1.0 - events.mean(axis=0),
            years=ensemble.n_years,
            info_type=InfoType.ESTIMATED,
            source=f"{POWER_SOURCE} (Tmin/Tmax a 2 m); limiares do crops.toml",
            uncertainty=f"{ensemble.n_years} anos; temperatura a 2 m numa grade de ~55 km "
            "não vê baixadas frias do talhão",
            yearly_events=events,
            details=details,
        )
