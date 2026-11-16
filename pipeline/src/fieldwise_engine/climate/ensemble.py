from dataclasses import dataclass, replace
from datetime import date, timedelta

import numpy as np
import pandas as pd

from fieldwise_engine.climate.reference_et import (
    FloatArray,
    ReferenceET,
    actual_vapor_pressure_from_dew_kpa,
)
from fieldwise_engine.domain.region import MonthDay
from fieldwise_engine.domain.scenario import Scenario

# Buracos curtos (o POWER atrasa a radiação uns dias) eu preencho por interpolação.
MAX_GAP_FILL_DAYS = 7
POWER_SOURCE = "NASA POWER (MERRA-2/CERES), ~55 km"
SMAP_SOURCE = "SMAP L4 sm_rootzone, 9 km"


@dataclass(frozen=True, eq=False)
class ClimateEnsemble:
    """Os anos históricos alinhados pela mesma data de início: matrizes anos × dias."""

    season_start: MonthDay
    years: tuple[int, ...]
    tmax: FloatArray
    tmin: FloatArray
    tdew: FloatArray
    precip: FloatArray
    radiation: FloatArray
    wind: FloatArray
    day_of_year: FloatArray
    eto: FloatArray
    wetness: FloatArray
    measured_moisture: FloatArray
    reference_et: ReferenceET
    is_hypothesis: bool = False

    @property
    def n_years(self) -> int:
        return len(self.years)

    @property
    def n_days(self) -> int:
        return self.tmax.shape[1]

    @property
    def tmean(self) -> FloatArray:
        return (self.tmax + self.tmin) / 2

    @property
    def moisture_source(self) -> str:
        if np.isfinite(self.measured_moisture).any():
            return f"{SMAP_SOURCE} (anos com SMAP) + {POWER_SOURCE} GWETROOT (demais)"
        return f"{POWER_SOURCE} GWETROOT (plano B: sem SMAP)"

    def date_for(self, season_year: int, offset_days: int) -> date:
        return self.season_start.in_year(season_year) + timedelta(days=offset_days)

    def offset_of(self, day: date) -> int:
        """Quantos dias depois do início da temporada fica uma data."""
        start = self.season_start.in_year(day.year)
        if start > day:
            start = self.season_start.in_year(day.year - 1)
        return (day - start).days

    def apply(self, scenario: Scenario) -> "ClimateEnsemble":
        """O What If de clima: chuva × fator e temperatura + delta no ensemble inteiro."""
        if not scenario.is_hypothesis:
            return self
        delta = scenario.temp_delta_c
        # Somo o delta no orvalho também, pra umidade relativa ficar parecida.
        warmer = replace(
            self,
            tmax=self.tmax + delta,
            tmin=self.tmin + delta,
            tdew=self.tdew + delta,
            precip=self.precip * scenario.rain_factor,
            is_hypothesis=True,
        )
        eto = warmer.eto if delta == 0 else _eto(warmer.reference_et, warmer)
        return replace(warmer, eto=eto)

    @classmethod
    def from_daily(
        cls,
        daily: pd.DataFrame,
        season_start: MonthDay,
        n_days: int,
        reference_et: ReferenceET,
        measured_moisture: pd.Series | None = None,
    ) -> "ClimateEnsemble":
        """Corta o clima diário em temporadas de n_days dias, uma por ano completo."""
        frame = daily.set_index(pd.to_datetime(daily["date"])).sort_index()
        frame = frame.drop(columns="date").interpolate(limit=MAX_GAP_FILL_DAYS)
        if measured_moisture is not None:
            frame["measured"] = measured_moisture.reindex(frame.index)
        else:
            frame["measured"] = np.nan
        first, last = frame.index[0].date(), frame.index[-1].date()
        seasons: list[pd.DataFrame] = []
        years: list[int] = []
        for year in range(first.year, last.year + 1):
            start = season_start.in_year(year)
            window = frame.loc[pd.Timestamp(start) : pd.Timestamp(start + timedelta(n_days - 1))]
            complete = len(window) == n_days and start >= first
            if complete and not window.drop(columns="measured").isna().any().any():
                seasons.append(window)
                years.append(year)
        if not seasons:
            raise ValueError(f"Nenhum ano tem {n_days} dias completos a partir de {season_start}.")
        stack = {column: np.stack([s[column].to_numpy(float) for s in seasons]) for column in frame}
        doy = np.stack([s.index.day_of_year.to_numpy(float) for s in seasons])
        ensemble = cls(
            season_start=season_start,
            years=tuple(years),
            tmax=stack["t2m_max"],
            tmin=stack["t2m_min"],
            tdew=stack["t2m_dew"],
            precip=stack["precip"],
            radiation=stack["radiation"],
            wind=stack["ws2m"],
            day_of_year=doy,
            eto=np.empty(0),
            wetness=stack["soil_wetness_root"],
            measured_moisture=stack["measured"],
            reference_et=reference_et,
        )
        return replace(ensemble, eto=_eto(reference_et, ensemble))


def _eto(reference_et: ReferenceET, ensemble: ClimateEnsemble) -> FloatArray:
    return reference_et.compute(
        ensemble.tmax,
        ensemble.tmin,
        ensemble.radiation,
        ensemble.wind,
        actual_vapor_pressure_from_dew_kpa(ensemble.tdew),
        ensemble.day_of_year,
    )
