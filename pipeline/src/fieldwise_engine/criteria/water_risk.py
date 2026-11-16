from collections.abc import Mapping

import numpy as np

from fieldwise_data.domain.provenance import InfoType
from fieldwise_engine.climate.ensemble import POWER_SOURCE, ClimateEnsemble
from fieldwise_engine.criteria.base import (
    FALLOW_KIND,
    BoolArray,
    Criterion,
    CriterionScore,
    FloatArray,
    OptionContext,
    neutral_score,
    season_windows,
)
from fieldwise_engine.criteria.crop_curves import CropCalendar
from fieldwise_engine.soil.water_capacity import MM_PER_M, WaterRetention

WATER = "water"
NO_DEMAND_MM = 1e-9


class WaterRiskCriterion(Criterion):
    """Balanço hídrico diário FAO-56 (cap. 8, Kc simples) → P(déficit severo na fase crítica)."""

    name = WATER

    def __init__(self, retention: WaterRetention, severe_ratio: float, soil_source: str) -> None:
        self.retention = retention
        self.severe_ratio = severe_ratio
        self.soil_source = soil_source

    def evaluate(
        self,
        context: OptionContext,
        ensemble: ClimateEnsemble,
        previous: Mapping[str, CriterionScore],
    ) -> CriterionScore:
        if context.crop.kind == FALLOW_KIND:
            return neutral_score(self.name, context, ensemble, "Pousio: neutro em água")
        ratio = self.critical_supply_ratio(context, ensemble)
        severe: BoolArray = ratio < self.severe_ratio
        return CriterionScore(
            name=self.name,
            values=1.0 - severe.mean(axis=0),
            years=ensemble.n_years,
            info_type=InfoType.ESTIMATED,
            source=f"{POWER_SOURCE}; ETo Penman-Monteith FAO-56; solo: {self.soil_source}; "
            f"umidade inicial: {ensemble.moisture_source}",
            uncertainty=f"{ensemble.n_years} anos; clima de reanálise ~55 km; "
            "água do solo por pedotransferência (Saxton & Rawls 2006)",
            yearly_events=severe,
            details={"supply_ratio_median": np.median(ratio, axis=0)},
        )

    def critical_supply_ratio(
        self, context: OptionContext, ensemble: ClimateEnsemble
    ) -> FloatArray:
        """ETa/ETc somados na fase crítica, por ano × data. 1 = sem estresse."""
        calendar = CropCalendar(context.crop)
        stage = context.crop.water_critical_stage
        shape = (ensemble.n_years, context.n_dates)
        if stage is None:
            return np.ones(shape)
        sowing, length = context.sowing_offsets, calendar.cycle_days
        eto = season_windows(ensemble.eto, sowing, length)
        rain = season_windows(ensemble.precip, sowing, length)
        kc, roots = calendar.kc(), calendar.root_depth_m()
        critical = calendar.stage_mask((stage,))
        initial_theta = self._initial_theta(ensemble, sowing)
        # Solo novo que a raiz alcança entra com a umidade do dia da semeadura.
        new_soil_deficit = np.maximum(self.retention.field_capacity - initial_theta, 0.0) * MM_PER_M

        p = context.crop.depletion_fraction
        depletion = np.minimum(new_soil_deficit * roots[0], self.retention.taw_mm(roots[0]))
        supplied, demanded = np.zeros(shape), np.zeros(shape)
        for day in range(length):
            taw = self.retention.taw_mm(roots[day])
            if day > 0:
                depletion = depletion + new_soil_deficit * (roots[day] - roots[day - 1])
            # Ks da FAO-56 (eq. 84): cai em linha reta depois que a água fácil (RAW) acaba.
            stress = np.clip((taw - depletion) / ((1 - p) * taw), 0.0, 1.0)
            etc = kc[day] * eto[:, :, day]
            eta = stress * etc
            depletion = np.clip(depletion - rain[:, :, day] + eta, 0.0, taw)
            if critical[day]:
                supplied += eta
                demanded += etc
        return supplied / np.maximum(demanded, NO_DEMAND_MM)

    def _initial_theta(self, ensemble: ClimateEnsemble, sowing: np.ndarray) -> FloatArray:
        """Umidade no dia da semeadura: SMAP se tiver, senão GWETROOT do POWER × saturação."""
        measured = ensemble.measured_moisture[:, sowing]
        # O SMAP (m³/m³) passa pela mesma conversão do export: ÷ saturação, teto 1, × saturação.
        measured_wetness = np.clip(measured / self.retention.saturation, 0.0, 1.0)
        wetness = np.where(np.isfinite(measured), measured_wetness, ensemble.wetness[:, sowing])
        theta = wetness * self.retention.saturation
        return np.clip(theta, self.retention.wilting_point, self.retention.saturation)
