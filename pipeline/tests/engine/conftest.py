from datetime import date

import numpy as np
import pandas as pd
import pytest

from fieldwise_data.config import FieldCatalog
from fieldwise_data.domain.field import Field, FieldStatus
from fieldwise_engine.config import CropCatalog, RegionCatalog
from fieldwise_engine.data.field_data import FieldData
from fieldwise_engine.engine import DecisionEngine
from fieldwise_engine.soil.water_capacity import SoilLayer

FIRST_DAY = date(1995, 1, 1)
LAST_DAY = date(2026, 11, 12)
DAYS_PER_YEAR = 365.25
RANDOM_SEED = 42


def synthetic_climate(mean_c: float, amplitude_c: float, warmest_doy: int) -> pd.DataFrame:
    """Clima de mentira, mas com estações: senoide de temperatura e chuva aleatória fixa."""
    days = pd.date_range(FIRST_DAY, LAST_DAY, freq="D")
    rng = np.random.default_rng(RANDOM_SEED)
    season = np.cos(2 * np.pi * (days.day_of_year.to_numpy() - warmest_doy) / DAYS_PER_YEAR)
    tmean = mean_c + amplitude_c * season + rng.normal(0, 2, len(days))
    return pd.DataFrame(
        {
            "date": days,
            "t2m_max": tmean + 5,
            "t2m_min": tmean - 5,
            "t2m_dew": tmean - 6,
            "precip": rng.gamma(0.4, 9.0, len(days)),
            "ws2m": np.full(len(days), 2.0),
            "radiation": 16 + 6 * season,
            "soil_wetness_root": np.full(len(days), 0.6),
        }
    )


LOAM_LAYERS = [
    SoilLayer(0, 30, sand_pct=40, clay_pct=20, soc_g_kg=15),
    SoilLayer(30, 100, sand_pct=40, clay_pct=22, soc_g_kg=8),
    SoilLayer(100, 200, sand_pct=42, clay_pct=22, soc_g_kg=4),
]


class InMemoryFieldData(FieldData):
    """Dados do talhão em memória, pros testes não dependerem do data/."""

    def __init__(
        self, climates: dict[str, pd.DataFrame], moisture: pd.Series | None = None
    ) -> None:
        self.climates = climates
        self.moisture = moisture

    def climate(self, field_id: str) -> pd.DataFrame:
        return self.climates[field_id]

    def soil_layers(self, field_id: str) -> list[SoilLayer]:
        return LOAM_LAYERS

    def soil_moisture(self, field_id: str) -> pd.Series | None:
        return self.moisture


@pytest.fixture(scope="session")
def crops() -> CropCatalog:
    return CropCatalog.load()


@pytest.fixture(scope="session")
def regions() -> RegionCatalog:
    return RegionCatalog.load()


@pytest.fixture(scope="session")
def south_climate() -> pd.DataFrame:
    return synthetic_climate(mean_c=20.0, amplitude_c=6.0, warmest_doy=15)


@pytest.fixture(scope="session")
def north_climate() -> pd.DataFrame:
    return synthetic_climate(mean_c=9.0, amplitude_c=14.0, warmest_doy=200)


@pytest.fixture(scope="session")
def test_fields() -> FieldCatalog:
    return FieldCatalog(
        (
            Field("south-test", "Sul (teste)", -25.0, -53.6, "br-parana", FieldStatus.CANDIDATE),
            Field("north-test", "Norte (teste)", 42.0, -93.7, "us-cornbelt", FieldStatus.CANDIDATE),
        )
    )


@pytest.fixture(scope="session")
def engine(
    test_fields: FieldCatalog,
    crops: CropCatalog,
    regions: RegionCatalog,
    south_climate: pd.DataFrame,
    north_climate: pd.DataFrame,
) -> DecisionEngine:
    data = InMemoryFieldData({"south-test": south_climate, "north-test": north_climate})
    return DecisionEngine(test_fields, crops, regions, data)
