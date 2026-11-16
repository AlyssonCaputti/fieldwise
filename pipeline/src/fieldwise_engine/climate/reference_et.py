from dataclasses import dataclass

import numpy as np
from numpy.typing import ArrayLike, NDArray

# Constantes da FAO-56 (Allen et al., 1998), com a equação de onde vieram.
SOLAR_CONSTANT_MJ_M2_MIN = 0.0820  # Gsc, eq. 21
STEFAN_BOLTZMANN_MJ_K4_M2_DAY = 4.903e-9  # σ, eq. 39
ALBEDO_GRASS = 0.23  # eq. 38
SEA_LEVEL_PRESSURE_KPA = 101.3  # eq. 7
PSYCHROMETRIC_FACTOR_KPA_C = 0.665e-3  # eq. 8
KELVIN_OFFSET = 273.16
MINUTES_PER_DAY = 24 * 60
DAYS_PER_YEAR = 365
NO_EVAPORATION_MM = 0.0

FloatArray = NDArray[np.float64]


def saturation_vapor_pressure_kpa(temp_c: ArrayLike) -> FloatArray:
    """e°(T), eq. 11."""
    temp = np.asarray(temp_c, dtype=float)
    return 0.6108 * np.exp(17.27 * temp / (temp + 237.3))


def actual_vapor_pressure_from_dew_kpa(dew_c: ArrayLike) -> FloatArray:
    """ea pelo ponto de orvalho, eq. 14. É o que eu uso com o T2MDEW do POWER."""
    return saturation_vapor_pressure_kpa(dew_c)


def extraterrestrial_radiation_mj_m2(lat_deg: float, day_of_year: ArrayLike) -> FloatArray:
    """Ra, eq. 21 a 25."""
    doy = np.asarray(day_of_year, dtype=float)
    lat = np.deg2rad(lat_deg)
    inverse_distance = 1 + 0.033 * np.cos(2 * np.pi * doy / DAYS_PER_YEAR)
    declination = 0.409 * np.sin(2 * np.pi * doy / DAYS_PER_YEAR - 1.39)
    # Eu limito o argumento do arccos pra não quebrar perto dos polos.
    sunset_angle = np.arccos(np.clip(-np.tan(lat) * np.tan(declination), -1.0, 1.0))
    return (
        MINUTES_PER_DAY
        / np.pi
        * SOLAR_CONSTANT_MJ_M2_MIN
        * inverse_distance
        * (
            sunset_angle * np.sin(lat) * np.sin(declination)
            + np.cos(lat) * np.cos(declination) * np.sin(sunset_angle)
        )
    )


@dataclass(frozen=True)
class ReferenceET:
    """ETo de Penman-Monteith FAO-56 (eq. 6), diária e vetorizada com numpy."""

    lat_deg: float
    elevation_m: float

    def compute(
        self,
        tmax_c: ArrayLike,
        tmin_c: ArrayLike,
        radiation_mj_m2: ArrayLike,
        wind_2m_m_s: ArrayLike,
        vapor_pressure_kpa: ArrayLike,
        day_of_year: ArrayLike,
    ) -> FloatArray:
        tmax = np.asarray(tmax_c, dtype=float)
        tmin = np.asarray(tmin_c, dtype=float)
        rs = np.asarray(radiation_mj_m2, dtype=float)
        u2 = np.asarray(wind_2m_m_s, dtype=float)
        ea = np.asarray(vapor_pressure_kpa, dtype=float)

        tmean = (tmax + tmin) / 2
        es = (saturation_vapor_pressure_kpa(tmax) + saturation_vapor_pressure_kpa(tmin)) / 2
        delta = 4098 * saturation_vapor_pressure_kpa(tmean) / (tmean + 237.3) ** 2  # eq. 13
        gamma = PSYCHROMETRIC_FACTOR_KPA_C * self._pressure_kpa()
        net_radiation = self._net_radiation(tmax, tmin, rs, ea, day_of_year)

        numerator = 0.408 * delta * net_radiation + gamma * 900 / (tmean + 273) * u2 * (es - ea)
        denominator = delta + gamma * (1 + 0.34 * u2)
        return np.maximum(numerator / denominator, NO_EVAPORATION_MM)

    def _pressure_kpa(self) -> float:
        """Pressão pela altitude, eq. 7."""
        return SEA_LEVEL_PRESSURE_KPA * ((293 - 0.0065 * self.elevation_m) / 293) ** 5.26

    def _net_radiation(
        self,
        tmax: FloatArray,
        tmin: FloatArray,
        rs: FloatArray,
        ea: FloatArray,
        day_of_year: ArrayLike,
    ) -> FloatArray:
        ra = extraterrestrial_radiation_mj_m2(self.lat_deg, day_of_year)
        clear_sky = (0.75 + 2e-5 * self.elevation_m) * ra  # eq. 37
        net_shortwave = (1 - ALBEDO_GRASS) * rs  # eq. 38
        # Rs/Rso passa de 1 às vezes na reanálise; a FAO-56 manda limitar em 1.
        relative_sw = np.minimum(
            np.divide(rs, clear_sky, where=clear_sky > 0, out=np.ones_like(rs)), 1.0
        )
        net_longwave = (
            STEFAN_BOLTZMANN_MJ_K4_M2_DAY
            * ((tmax + KELVIN_OFFSET) ** 4 + (tmin + KELVIN_OFFSET) ** 4)
            / 2
            * (0.34 - 0.14 * np.sqrt(ea))
            * (1.35 * relative_sw - 0.35)
        )  # eq. 39
        return net_shortwave - net_longwave
