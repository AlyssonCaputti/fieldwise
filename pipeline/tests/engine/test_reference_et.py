import numpy as np
import pytest

from fieldwise_engine.climate.reference_et import (
    ReferenceET,
    actual_vapor_pressure_from_dew_kpa,
    extraterrestrial_radiation_mj_m2,
)

# FAO-56, Exemplo 18 (Bruxelas, 6 de julho): lat 50°48'N, 100 m, ETo publicada = 3,9 mm/dia.
BRUSSELS_LAT_DEG = 50 + 48 / 60
BRUSSELS_ELEVATION_M = 100.0
JULY_6_DOY = 187


def test_extraterrestrial_radiation_matches_fao56_example() -> None:
    assert extraterrestrial_radiation_mj_m2(BRUSSELS_LAT_DEG, JULY_6_DOY) == pytest.approx(
        41.09, abs=0.05
    )


def test_penman_monteith_matches_fao56_example_18() -> None:
    eto = ReferenceET(BRUSSELS_LAT_DEG, BRUSSELS_ELEVATION_M).compute(
        tmax_c=21.5,
        tmin_c=12.3,
        radiation_mj_m2=22.07,
        wind_2m_m_s=2.078,
        vapor_pressure_kpa=1.409,
        day_of_year=JULY_6_DOY,
    )
    assert float(eto) == pytest.approx(3.9, abs=0.05)


def test_vapor_pressure_from_dew_point_fao56_example_5() -> None:
    assert float(actual_vapor_pressure_from_dew_kpa(17.0)) == pytest.approx(1.938, abs=0.002)


def test_compute_is_vectorized_and_never_negative() -> None:
    reference = ReferenceET(-24.86, 780.0)
    shape = (3, 4)
    eto = reference.compute(
        np.full(shape, 30.0),
        np.full(shape, 18.0),
        np.full(shape, 20.0),
        np.full(shape, 2.0),
        np.full(shape, 1.8),
        np.full(shape, 30.0),
    )
    assert eto.shape == shape
    assert (eto > 0).all()
    cold = reference.compute(-5.0, -15.0, 1.0, 0.5, 0.25, 180)
    assert float(cold) >= 0.0
