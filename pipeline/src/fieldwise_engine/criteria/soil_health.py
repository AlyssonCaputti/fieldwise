from collections.abc import Mapping

import numpy as np

from fieldwise_data.domain.provenance import InfoType
from fieldwise_engine.climate.ensemble import POWER_SOURCE, ClimateEnsemble
from fieldwise_engine.criteria.base import Criterion, CriterionScore, FloatArray, OptionContext
from fieldwise_engine.criteria.crop_curves import CropCalendar

SOIL = "soil"
# Referências pra levar cada parte do índice a 0–1 (valores altos de sistemas de plantio direto).
REFERENCE_RESIDUE_T_HA = 10.0
REFERENCE_N_FIXATION_KG_HA = 100.0
# Peso de cada parte no índice de solo (metodologia minha, a validar).
COVER_WEIGHT = 0.4
RESIDUE_WEIGHT = 0.3
EROSION_WEIGHT = 0.2
NITROGEN_WEIGHT = 0.1
NO_RAIN_MM = 1e-9


class SoilHealthCriterion(Criterion):
    """Índice 0–1: dias de solo coberto, palhada, N fixado e chuva erosiva sobre solo coberto."""

    name = SOIL

    def __init__(self, erosive_rain_mm: float) -> None:
        self.erosive_rain_mm = erosive_rain_mm

    def evaluate(
        self,
        context: OptionContext,
        ensemble: ClimateEnsemble,
        previous: Mapping[str, CriterionScore],
    ) -> CriterionScore:
        calendar = CropCalendar(context.crop)
        established = calendar.established(ensemble, context.sowing_offsets).astype(float)
        canopy = established[:, :, None] * self._canopy_by_day(context, calendar, ensemble)
        horizon_days = np.maximum(context.horizon_end_offset - context.harvest_offsets, 1)
        cover = canopy.sum(axis=2) / horizon_days

        rain = ensemble.precip[:, : context.horizon_end_offset]
        erosive = np.where(rain >= self.erosive_rain_mm, rain, 0.0)
        protected = np.einsum("yt,yst->ys", erosive, canopy)
        total = np.maximum(erosive @ self._horizon_mask(context).T, NO_RAIN_MM)
        erosion_protection = protected / total

        crop = context.crop
        residue = established * min(crop.residue_t_ha / REFERENCE_RESIDUE_T_HA, 1.0)
        nitrogen = established * min(crop.n_fixation_kg_ha / REFERENCE_N_FIXATION_KG_HA, 1.0)
        index = (
            COVER_WEIGHT * cover
            + RESIDUE_WEIGHT * residue
            + EROSION_WEIGHT * erosion_protection
            + NITROGEN_WEIGHT * nitrogen
        )
        return CriterionScore(
            name=self.name,
            values=index.mean(axis=0),
            years=ensemble.n_years,
            info_type=InfoType.ESTIMATED,
            source=f"Parâmetros de cobertura e palhada do crops.toml; chuva: {POWER_SOURCE}",
            uncertainty="índice de referência, sem observação do talhão (a Memória do Talhão "
            "da etapa 3 vai trazer os dias de solo descoberto observados)",
            details={
                "covered_fraction": cover.mean(axis=0),
                "erosion_protection": erosion_protection.mean(axis=0),
                "residue_t_ha": residue.mean(axis=0) * REFERENCE_RESIDUE_T_HA,
            },
        )

    def _horizon_mask(self, context: OptionContext) -> FloatArray:
        days = np.arange(context.horizon_end_offset)[None, :]
        return (days >= context.harvest_offsets[:, None]).astype(float)

    def _canopy_by_day(
        self, context: OptionContext, calendar: CropCalendar, ensemble: ClimateEnsemble
    ) -> FloatArray:
        """Cobertura viva em cada dia da janela (anos × datas × dias), zerada antes de semear."""
        crop, cycle = context.crop, calendar.cycle_days
        days = np.arange(context.horizon_end_offset)[None, :]
        since_sowing = days - context.sowing_offsets[:, None]
        if crop.canopy_thermal is None:
            growing = calendar.canopy_cover()[np.clip(since_sowing, 0, cycle - 1)][None, :, :]
        else:
            growing = self._thermal_canopy(context, ensemble)
        after_cycle = crop.max_canopy_cover if crop.cover_persists_after_cycle else 0.0
        inside = (since_sowing >= 0) & (since_sowing < cycle)
        canopy = np.where(inside, growing, np.where(since_sowing >= cycle, after_cycle, 0.0))
        return canopy * self._horizon_mask(context)[None, :, :]

    @staticmethod
    def _thermal_canopy(context: OptionContext, ensemble: ClimateEnsemble) -> FloatArray:
        """Cobertura pelos graus-dia acumulados desde a semeadura (anos × datas × dias)."""
        rule = context.crop.canopy_thermal
        assert rule is not None
        warmth = np.maximum(ensemble.tmean[:, : context.horizon_end_offset] - rule.base_temp_c, 0.0)
        cumulative = np.concatenate(
            [np.zeros((ensemble.n_years, 1)), warmth.cumsum(axis=1)], axis=1
        )
        since = cumulative[:, None, 1:] - cumulative[:, context.sowing_offsets][:, :, None]
        return np.clip(since / rule.full_cover_gdd_c_day, 0.0, 1.0) * context.crop.max_canopy_cover
