from dataclasses import replace

import numpy as np
import pytest
from engine_helpers import flat_ensemble, option_context

from fieldwise_engine.config import CropCatalog, RegionCatalog
from fieldwise_engine.criteria.thermal_risk import ThermalRiskCriterion
from fieldwise_engine.criteria.water_risk import WaterRiskCriterion
from fieldwise_engine.soil.water_capacity import SoilWaterCapacity

SEVERE_RATIO = 0.6
LOAM = SoilWaterCapacity.for_texture(40, 20, 2.5)


def water(regions: RegionCatalog, crops: CropCatalog, **climate: float):  # type: ignore[no-untyped-def]
    context = option_context(regions, crops, "br-parana", "corn_safrinha", [0, 10])
    criterion = WaterRiskCriterion(LOAM, SEVERE_RATIO, "teste")
    return criterion, context, flat_ensemble(**climate)


def test_no_rain_and_high_demand_is_severe_in_every_year(
    regions: RegionCatalog, crops: CropCatalog
) -> None:
    criterion, context, ensemble = water(regions, crops, precip_mm=0.0, eto_mm=6.0)
    score = criterion.evaluate(context, ensemble, {})
    assert score.events is not None
    assert score.events.tolist() == [ensemble.n_years, ensemble.n_years]
    assert score.values.tolist() == [0.0, 0.0]


def test_rain_above_demand_means_no_deficit(regions: RegionCatalog, crops: CropCatalog) -> None:
    criterion, context, ensemble = water(regions, crops, precip_mm=10.0, eto_mm=4.0)
    score = criterion.evaluate(context, ensemble, {})
    assert score.values.tolist() == [1.0, 1.0]
    assert score.details["supply_ratio_median"] == pytest.approx(1.0)
    assert "GWETROOT" in score.source


def test_wetter_start_from_smap_reduces_stress(regions: RegionCatalog, crops: CropCatalog) -> None:
    criterion, context, ensemble = water(regions, crops, precip_mm=1.0, eto_mm=4.0, wetness=0.3)
    dry = criterion.critical_supply_ratio(context, ensemble)
    wet_start = replace(
        ensemble, measured_moisture=np.full_like(ensemble.wetness, LOAM.field_capacity)
    )
    wet = criterion.critical_supply_ratio(context, wet_start)
    assert (wet >= dry).all() and (wet > dry).any()


def test_crop_without_critical_stage_has_no_water_risk(
    regions: RegionCatalog, crops: CropCatalog
) -> None:
    context = option_context(regions, crops, "br-parana", "oat_radish", [0])
    context = replace(context, crop=replace(context.crop, water_critical_stage=None))
    score = WaterRiskCriterion(LOAM, SEVERE_RATIO, "teste").evaluate(
        context, flat_ensemble(precip_mm=0.0), {}
    )
    assert score.values.tolist() == [1.0]


def test_frost_in_the_sensitive_stage_counts_per_year(
    regions: RegionCatalog, crops: CropCatalog
) -> None:
    ensemble = flat_ensemble(n_years=4)
    tmin = ensemble.tmin.copy()
    # Geada no dia 90 depois de semear (fase "mid" do milho) em 1 de 4 anos.
    tmin[0, 2 + 90] = -1.0
    context = option_context(regions, crops, "br-parana", "corn_safrinha", [0])
    score = ThermalRiskCriterion().evaluate(context, replace(ensemble, tmin=tmin), {})
    assert score.events is not None and score.events.tolist() == [1]
    assert score.values.tolist() == [0.75]
    assert score.details["frost_years"].tolist() == [1.0]


def test_frost_outside_the_sensitive_stage_is_ignored(
    regions: RegionCatalog, crops: CropCatalog
) -> None:
    ensemble = flat_ensemble(n_years=4)
    tmin = ensemble.tmin.copy()
    tmin[:, 2 + 10] = -3.0  # fase inicial
    context = option_context(regions, crops, "br-parana", "corn_safrinha", [0])
    score = ThermalRiskCriterion().evaluate(context, replace(ensemble, tmin=tmin), {})
    assert score.values.tolist() == [1.0]


def test_heat_counts_as_thermal_event(regions: RegionCatalog, crops: CropCatalog) -> None:
    context = option_context(regions, crops, "br-parana", "corn_safrinha", [0])
    score = ThermalRiskCriterion().evaluate(context, flat_ensemble(tmax_c=38.0), {})
    assert score.details["heat_years"].tolist() == [10.0]


def test_cover_crop_fails_to_establish_in_the_cold(
    regions: RegionCatalog, crops: CropCatalog
) -> None:
    context = option_context(regions, crops, "us-cornbelt", "cereal_rye", [0])
    warm = ThermalRiskCriterion().evaluate(context, flat_ensemble(tmax_c=15, tmin_c=5), {})
    cold = ThermalRiskCriterion().evaluate(context, flat_ensemble(tmax_c=4, tmin_c=-4), {})
    assert warm.values.tolist() == [1.0]
    assert cold.details["establishment_failure_years"].tolist() == [10.0]
    assert cold.details["establishment_gdd_median"][0] == pytest.approx(0.0)


def test_fallow_is_neutral_on_water_and_thermal_risk(
    regions: RegionCatalog, crops: CropCatalog
) -> None:
    context = option_context(regions, crops, "us-cornbelt", "fallow", [0, 10])
    for ensemble in (flat_ensemble(), flat_ensemble(precip_mm=0.0, tmax_c=4, tmin_c=-8)):
        for criterion in (WaterRiskCriterion(LOAM, SEVERE_RATIO, "teste"), ThermalRiskCriterion()):
            score = criterion.evaluate(context, ensemble, {})
            assert score.values.tolist() == [0.5, 0.5]
            assert score.events.tolist() == [0, 0]
