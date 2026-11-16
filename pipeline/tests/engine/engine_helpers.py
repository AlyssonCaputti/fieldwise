"""Ajudantes dos testes do motor: ensembles constantes e contextos de opção."""

import numpy as np

from fieldwise_data.domain.provenance import InfoType
from fieldwise_engine.climate.ensemble import ClimateEnsemble
from fieldwise_engine.climate.reference_et import ReferenceET
from fieldwise_engine.config import CropCatalog, RegionCatalog
from fieldwise_engine.criteria.base import CriterionScore, OptionContext
from fieldwise_engine.domain.region import MonthDay


def flat_ensemble(
    n_years: int = 10,
    n_days: int = 300,
    tmax_c: float = 28.0,
    tmin_c: float = 16.0,
    precip_mm: float = 5.0,
    eto_mm: float = 4.0,
    wetness: float = 0.7,
) -> ClimateEnsemble:
    """Um ensemble com valores constantes, pra eu saber a resposta de cabeça."""

    def full(value: float) -> np.ndarray:
        return np.full((n_years, n_days), value, dtype=float)

    return ClimateEnsemble(
        season_start=MonthDay(2, 1),
        years=tuple(range(2000, 2000 + n_years)),
        tmax=full(tmax_c),
        tmin=full(tmin_c),
        tdew=full(tmin_c),
        precip=full(precip_mm),
        radiation=full(18.0),
        wind=full(2.0),
        day_of_year=full(100.0),
        eto=full(eto_mm),
        wetness=full(wetness),
        measured_moisture=full(np.nan),
        reference_et=ReferenceET(-25.0, 700.0),
    )


def option_context(
    regions: RegionCatalog,
    crops: CropCatalog,
    region_id: str,
    option_id: str,
    harvest_offsets: list[int],
    horizon_end_offset: int = 200,
) -> OptionContext:
    option = regions.get(region_id).option(option_id)
    harvest = np.asarray(harvest_offsets, dtype=np.int64)
    return OptionContext(
        option=option,
        crop=crops.get(option.crop_id),
        harvest_offsets=harvest,
        sowing_offsets=harvest + 2,
        horizon_end_offset=horizon_end_offset,
    )


def fake_risk(name: str, yearly_events: list[list[bool]]) -> CriterionScore:
    """Um critério de risco pronto, com os anos de evento que eu escolho."""
    events = np.asarray(yearly_events, dtype=bool)
    return CriterionScore(
        name=name,
        values=1.0 - events.mean(axis=0),
        years=events.shape[0],
        info_type=InfoType.ESTIMATED,
        source="teste",
        uncertainty="teste",
        yearly_events=events,
    )
