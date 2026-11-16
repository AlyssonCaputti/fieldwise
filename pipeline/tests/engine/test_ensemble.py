from datetime import date

import numpy as np
import pandas as pd
import pytest

from fieldwise_engine.climate.ensemble import ClimateEnsemble
from fieldwise_engine.climate.reference_et import ReferenceET
from fieldwise_engine.domain.region import MonthDay
from fieldwise_engine.domain.scenario import Scenario

SEASON_DAYS = 200


@pytest.fixture(scope="module")
def ensemble(south_climate: pd.DataFrame) -> ClimateEnsemble:
    return ClimateEnsemble.from_daily(
        south_climate, MonthDay(2, 1), SEASON_DAYS, ReferenceET(-25.0, 700.0)
    )


def test_only_complete_seasons_enter(ensemble: ClimateEnsemble) -> None:
    # Dados de 1995-01-01 a 2026-11-12: a temporada de 2026 (fev → ago) ainda cabe.
    assert ensemble.years == tuple(range(1995, 2027))
    assert ensemble.tmax.shape == (32, SEASON_DAYS)
    assert np.isfinite(ensemble.eto).all()


def test_offsets_round_trip(ensemble: ClimateEnsemble) -> None:
    assert ensemble.offset_of(date(2027, 3, 5)) == 32
    assert ensemble.date_for(2027, 32) == date(2027, 3, 5)


def test_scenario_scales_rain_and_shifts_temperature(ensemble: ClimateEnsemble) -> None:
    warmer = ensemble.apply(Scenario(date(2027, 3, 1), rain_factor=0.5, temp_delta_c=2.0))
    assert warmer.is_hypothesis
    assert np.allclose(warmer.precip, ensemble.precip * 0.5)
    assert np.allclose(warmer.tmin, ensemble.tmin + 2.0)
    assert (warmer.eto > ensemble.eto).mean() > 0.9


def test_neutral_scenario_returns_the_same_ensemble(ensemble: ClimateEnsemble) -> None:
    assert ensemble.apply(Scenario(date(2027, 3, 1))) is ensemble


def test_short_gaps_are_filled_and_measured_moisture_is_aligned(
    south_climate: pd.DataFrame,
) -> None:
    gappy = south_climate.copy()
    gappy.loc[100:103, "radiation"] = np.nan
    smap = pd.Series([0.33], index=[pd.Timestamp("2020-02-01")])
    ensemble = ClimateEnsemble.from_daily(
        gappy, MonthDay(2, 1), SEASON_DAYS, ReferenceET(-25.0, 700.0), smap
    )
    row = ensemble.years.index(2020)
    assert ensemble.measured_moisture[row, 0] == pytest.approx(0.33)
    assert np.isnan(ensemble.measured_moisture[row, 1])
    assert "SMAP" in ensemble.moisture_source
