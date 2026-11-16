from dataclasses import dataclass

import numpy as np

from fieldwise_engine.climate.ensemble import ClimateEnsemble
from fieldwise_engine.criteria.base import BoolArray, FloatArray, IntArray, season_windows
from fieldwise_engine.domain.crop import Crop, GrowthStage


@dataclass(frozen=True)
class CropCalendar:
    """As curvas diárias da cultura desde a semeadura: Kc, raiz e cobertura do solo."""

    crop: Crop

    @property
    def cycle_days(self) -> int:
        return self.crop.cycle_days

    def kc(self) -> FloatArray:
        """Kc simples da FAO-56 (fig. 25): plano, sobe, plano, desce."""
        crop, stages = self.crop, self.crop.stages
        return np.concatenate(
            [
                np.full(stages.initial, crop.kc_ini),
                np.linspace(crop.kc_ini, crop.kc_mid, stages.development, endpoint=False),
                np.full(stages.mid, crop.kc_mid),
                np.linspace(crop.kc_mid, crop.kc_end, stages.late),
            ]
        )

    def root_depth_m(self) -> FloatArray:
        """A raiz cresce em linha reta até o fim do desenvolvimento (FAO-56, cap. 8)."""
        growth_days = self.crop.stages.initial + self.crop.stages.development
        days = np.arange(self.cycle_days)
        fraction = np.minimum(days / growth_days, 1.0)
        return self.crop.root_depth_min_m + fraction * (
            self.crop.root_depth_max_m - self.crop.root_depth_min_m
        )

    def canopy_cover(self) -> FloatArray:
        """Fração do solo coberta: cresce até o fim do desenvolvimento e fica no máximo."""
        growth_days = self.crop.stages.initial + self.crop.stages.development
        fraction = np.minimum(np.arange(self.cycle_days) / growth_days, 1.0)
        return fraction * self.crop.max_canopy_cover

    def stage_mask(self, stages: tuple[GrowthStage, ...]) -> BoolArray:
        mask = np.zeros(self.cycle_days, dtype=bool)
        for stage in stages:
            start, end = self.crop.stages.bounds(stage)
            mask[start:end] = True
        return mask

    def thermal_mask(self) -> BoolArray:
        """Dias em que geada ou calor contam. Uma janela em dias, se houver, vence as fases."""
        window = self.crop.thermal_window_days
        if window is None:
            return self.stage_mask(self.crop.thermal_sensitive_stages)
        mask = np.zeros(self.cycle_days, dtype=bool)
        mask[window[0] : window[1]] = True
        return mask

    def established(self, ensemble: ClimateEnsemble, sowing: IntArray) -> BoolArray:
        """Anos × datas: a cultura juntou os graus-dia que precisa logo após a semeadura?"""
        rule = self.crop.establishment
        if rule is None:
            return np.ones((ensemble.n_years, len(sowing)), dtype=bool)
        tmean = season_windows(ensemble.tmean, sowing, rule.deadline_days)
        gdd = np.maximum(tmean - rule.base_temp_c, 0.0).sum(axis=2)
        return gdd >= rule.min_gdd_c_day

    def establishment_gdd(self, ensemble: ClimateEnsemble, sowing: IntArray) -> FloatArray | None:
        rule = self.crop.establishment
        if rule is None:
            return None
        tmean = season_windows(ensemble.tmean, sowing, rule.deadline_days)
        return np.maximum(tmean - rule.base_temp_c, 0.0).sum(axis=2)
