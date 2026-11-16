from dataclasses import replace

import numpy as np
import pytest
from engine_helpers import fake_risk, flat_ensemble, option_context

from fieldwise_engine.config import CropCatalog, RegionCatalog
from fieldwise_engine.criteria.income import IncomeCriterion
from fieldwise_engine.criteria.pest_break import PestBreakCriterion
from fieldwise_engine.criteria.soil_health import SoilHealthCriterion
from fieldwise_engine.criteria.thermal_risk import THERMAL
from fieldwise_engine.criteria.water_risk import WATER

EROSIVE_MM = 12.7


def soil_index(
    regions: RegionCatalog, crops: CropCatalog, region: str, option: str, **climate: float
) -> float:
    context = option_context(regions, crops, region, option, [0])
    score = SoilHealthCriterion(EROSIVE_MM).evaluate(context, flat_ensemble(**climate), {})
    return float(score.values[0])


def test_fallow_scores_zero_and_cover_crop_scores_more(
    regions: RegionCatalog, crops: CropCatalog
) -> None:
    assert soil_index(regions, crops, "us-cornbelt", "fallow") == 0.0
    oat = soil_index(regions, crops, "br-parana", "oat_radish")
    corn = soil_index(regions, crops, "br-parana", "corn_safrinha")
    brachiaria = soil_index(regions, crops, "br-parana", "corn_brachiaria")
    assert 0 < corn < brachiaria <= 1
    assert oat > corn


def test_cover_that_never_establishes_gives_no_soil_benefit(
    regions: RegionCatalog, crops: CropCatalog
) -> None:
    warm = soil_index(regions, crops, "us-cornbelt", "cereal_rye", tmax_c=15, tmin_c=5)
    frozen = soil_index(regions, crops, "us-cornbelt", "cereal_rye", tmax_c=2, tmin_c=-8)
    assert warm > 0.2
    assert frozen == 0.0


def test_late_sowing_leaves_more_bare_days(regions: RegionCatalog, crops: CropCatalog) -> None:
    context = option_context(regions, crops, "br-parana", "oat_radish", [0])
    late = replace(context, sowing_offsets=np.array([60]))
    criterion = SoilHealthCriterion(EROSIVE_MM)
    ensemble = flat_ensemble(precip_mm=20.0)
    early_score = criterion.evaluate(context, ensemble, {})
    late_score = criterion.evaluate(late, ensemble, {})
    assert late_score.details["covered_fraction"][0] < early_score.details["covered_fraction"][0]
    assert (
        late_score.details["erosion_protection"][0] < early_score.details["erosion_protection"][0]
    )


@pytest.mark.parametrize(
    ("option", "expected"), [("wheat", 1.0), ("corn_brachiaria", 0.5), ("corn_safrinha", 0.0)]
)
def test_pest_break_follows_the_profile_rule(
    regions: RegionCatalog, crops: CropCatalog, option: str, expected: float
) -> None:
    context = option_context(regions, crops, "br-parana", option, [0, 5])
    criterion = PestBreakCriterion(regions.get("br-parana").key_pest)
    assert criterion.evaluate(context, flat_ensemble(), {}).values.tolist() == [expected, expected]


def test_income_loses_part_of_revenue_in_bad_years(
    regions: RegionCatalog, crops: CropCatalog
) -> None:
    context = option_context(regions, crops, "br-parana", "corn_safrinha", [0])
    ensemble = flat_ensemble(n_years=4)
    economics = context.option.economics
    revenue = economics.yield_t_ha * economics.price_per_t
    previous = {
        WATER: fake_risk(WATER, [[False], [False], [False], [False]]),
        THERMAL: fake_risk(THERMAL, [[True], [False], [False], [False]]),
    }
    score = IncomeCriterion(0.5, "R$").evaluate(context, ensemble, previous)
    expected = revenue * (1 - 0.5 * 0.25) - economics.cost_per_ha
    assert score.values[0] == pytest.approx(expected)
    assert score.is_relative
