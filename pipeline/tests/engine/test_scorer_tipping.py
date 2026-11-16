from dataclasses import replace
from datetime import date, timedelta

import numpy as np
import pytest

from fieldwise_data.domain.provenance import InfoType
from fieldwise_engine.criteria.base import CriterionScore
from fieldwise_engine.decision.scorer import ScoreTable, WeightedScorer
from fieldwise_engine.decision.tipping_point import TippingPointFinder
from fieldwise_engine.domain.region import CriterionWeights

N_DATES = 40
TRUE_TIPPING_INDEX = 20
ONLY_WATER = CriterionWeights(water=1.0, thermal=0.0, soil=0.0, pest=0.0, income=0.0)


def score(name: str, values: np.ndarray, relative: bool = False) -> CriterionScore:
    return CriterionScore(
        name=name,
        values=values,
        years=30,
        info_type=InfoType.ESTIMATED,
        source="teste",
        uncertainty="teste",
        is_relative=relative,
    )


def results(cash_water: np.ndarray) -> dict[str, dict[str, CriterionScore]]:
    flat = np.full(N_DATES, 0.5)
    constant = {n: score(n, flat) for n in ("thermal", "soil", "pest")}
    return {
        "cash": {
            "water": score("water", cash_water),
            **constant,
            "income": score("income", flat, True),
        },
        "cover": {"water": score("water", flat), **constant, "income": score("income", flat, True)},
    }


def test_known_tipping_point_is_found() -> None:
    # A opção de renda cai em linha reta e cruza a cobertura (0,5) entre os índices 19 e 20.
    cash = 0.5 + 0.02 * (TRUE_TIPPING_INDEX - 0.5 - np.arange(N_DATES))
    table = WeightedScorer(smoothing_days=1).score(results(cash), ONLY_WATER)
    dates = [date(2027, 2, 1) + timedelta(days=i) for i in range(N_DATES)]
    bands = TippingPointFinder().find(table, dates, str.upper)
    assert [band.leader_id for band in bands] == ["cash", "cover"]
    assert bands[0].end == dates[TRUE_TIPPING_INDEX - 1]
    assert bands[1].start == dates[TRUE_TIPPING_INDEX]
    assert bands[0].leader_name == "CASH"
    assert TippingPointFinder.best_until(bands, "cash", dates[3]) == dates[TRUE_TIPPING_INDEX - 1]
    assert TippingPointFinder.best_until(bands, "cash", dates[30]) is None


def test_short_flicker_bands_are_merged() -> None:
    totals = np.array([[1.0] * 10 + [0.0] * 2 + [1.0] * 10, [0.5] * 22])
    table = ScoreTable(("a", "b"), totals, {})
    dates = [date(2026, 9, 15) + timedelta(days=i) for i in range(22)]
    bands = TippingPointFinder(min_band_days=5).find(table, dates, str)
    assert [band.leader_id for band in bands] == ["a"]
    assert bands[0].min_margin < 0  # o empate técnico aparece como margem negativa


def test_short_middle_band_between_equal_neighbours_is_absorbed() -> None:
    # Sanduíche A-B-A de 5 dias: com o mínimo padrão de 7 dias ele some.
    totals = np.array([[1.0] * 10 + [0.0] * 5 + [1.0] * 10, [0.5] * 25])
    table = ScoreTable(("a", "b"), totals, {})
    dates = [date(2026, 9, 15) + timedelta(days=i) for i in range(25)]
    bands = TippingPointFinder().find(table, dates, str)
    assert [band.leader_id for band in bands] == ["a"]
    assert (bands[0].start, bands[0].end) == (dates[0], dates[-1])


def test_relative_criterion_goes_to_zero_one() -> None:
    flat = np.full(N_DATES, 0.5)
    data = results(flat)
    data["cash"]["income"] = score("income", np.full(N_DATES, 2000.0), True)
    data["cover"]["income"] = score("income", np.full(N_DATES, -400.0), True)
    only_income = CriterionWeights(0.0, 0.0, 0.0, 0.0, 1.0)
    table = WeightedScorer().score(data, only_income)
    assert table.criteria["income"][table.row("cash")] == pytest.approx(1.0)
    assert table.criteria["income"][table.row("cover")] == pytest.approx(0.0)


def test_smoothing_keeps_a_constant_series_constant() -> None:
    flat = np.full(N_DATES, 0.5)
    table = WeightedScorer(smoothing_days=7).score(results(flat), ONLY_WATER)
    assert table.totals == pytest.approx(np.full((2, N_DATES), 0.5))


def test_option_above_max_event_risk_cannot_lead_on_that_date() -> None:
    flat = np.full(N_DATES, 0.5)
    risky = np.zeros((10, N_DATES), dtype=bool)
    risky[:5] = True  # 50 % de eventos, acima do corte de 40 %
    data = results(flat)
    data["cash"]["income"] = score("income", np.full(N_DATES, 2000.0), True)
    data["cash"]["income"] = replace(data["cash"]["income"], yearly_events=risky)
    water_and_income = CriterionWeights(0.5, 0.0, 0.0, 0.0, 0.5)
    free = WeightedScorer(smoothing_days=1).score(data, water_and_income)
    capped = WeightedScorer(smoothing_days=1).score(data, water_and_income, max_event_risk=0.40)
    assert free.totals[free.row("cash")].min() > free.totals[free.row("cover")].max()
    assert (capped.totals[capped.row("cash")] < capped.totals[capped.row("cover")]).all()


def test_max_event_risk_is_ignored_when_every_option_is_above_it() -> None:
    flat = np.full(N_DATES, 0.5)
    risky = np.ones((10, N_DATES), dtype=bool)
    data = results(flat)
    for option in data.values():
        option["income"] = replace(option["income"], yearly_events=risky)
    only_water = ONLY_WATER
    capped = WeightedScorer(smoothing_days=1).score(data, only_water, max_event_risk=0.40)
    assert capped.totals == pytest.approx(np.full((2, N_DATES), 0.5))
