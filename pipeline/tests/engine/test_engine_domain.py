from datetime import date

import pytest

from fieldwise_engine.domain.crop import GrowthStage, StageLengths
from fieldwise_engine.domain.region import CriterionWeights, MonthDay
from fieldwise_engine.domain.result import Probability
from fieldwise_engine.domain.scenario import Constraints, Scenario


def test_stage_bounds_follow_fao_order() -> None:
    stages = StageLengths(25, 40, 45, 30)
    assert stages.total == 140
    assert stages.bounds(GrowthStage.MID) == (65, 110)


def test_stage_needs_at_least_one_day() -> None:
    with pytest.raises(ValueError, match="1 dia"):
        StageLengths(0, 10, 10, 10)


def test_month_day_finds_next_occurrence() -> None:
    may = MonthDay.parse("05-01")
    assert may.first_on_or_after(date(2026, 9, 15)) == date(2027, 5, 1)
    assert str(may) == "05-01"


def test_scenario_is_hypothesis_only_when_climate_changes() -> None:
    assert not Scenario(date(2027, 3, 1)).is_hypothesis
    assert Scenario(date(2027, 3, 1), rain_factor=0.8).is_hypothesis
    with pytest.raises(ValueError):
        Scenario(date(2027, 3, 1), temp_delta_c=40.0)


def test_constraints_remove_by_id_and_by_missing_resource() -> None:
    constraints = Constraints(frozenset({"wheat"}), frozenset({"small_grain_drill"}))
    assert not constraints.allows("wheat", ())
    assert not constraints.allows("oat_radish", ("small_grain_drill",))
    assert constraints.allows("corn_safrinha", ("corn_planter",))


def test_weights_must_sum_one() -> None:
    with pytest.raises(ValueError, match="somar 1"):
        CriterionWeights(0.5, 0.5, 0.5, 0.0, 0.0)


def test_probability_keeps_the_count_and_an_honest_interval() -> None:
    probability = Probability(4, 30)
    assert probability.count_text == "4 de 30"
    low, high = probability.interval_90()
    assert low < probability.value < high
    assert high - low > 0.15  # 30 anos dão incerteza grande, e eu quero mostrar isso
