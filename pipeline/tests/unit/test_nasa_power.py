import json
from datetime import date
from pathlib import Path
from typing import Any

import pandas as pd
import pytest

from fieldwise_data.domain.field import Field, FieldStatus
from fieldwise_data.domain.period import DateRange
from fieldwise_data.domain.provenance import InfoType
from fieldwise_data.sources.nasa_power import CLIMATE_COLUMNS, NasaPowerSource, PowerResponseError

FIXTURE = "power_cascavel_20261108_20261114.json"
FIELD = Field("cascavel-br", "Cascavel", -24.86, -53.62, "br-parana", FieldStatus.CANDIDATE)
PERIOD = DateRange(date(2026, 11, 8), date(2026, 11, 14))


class FakeResponse:
    def __init__(self, content: bytes, status_code: int = 200) -> None:
        self.content = content
        self.status_code = status_code
        self.url = "https://power.larc.nasa.gov/api/temporal/daily/point?fake"

    def raise_for_status(self) -> None:
        if self.status_code >= 400:
            raise RuntimeError(f"HTTP {self.status_code}")


class FakeSession:
    def __init__(self, content: bytes) -> None:
        self.content = content
        self.calls: list[dict[str, Any]] = []

    def get(self, url: str, params: dict[str, str], timeout: float) -> FakeResponse:
        self.calls.append({"url": url, "params": params, "timeout": timeout})
        return FakeResponse(self.content)


@pytest.fixture
def fixture_bytes(fixtures_dir: Path) -> bytes:
    return (fixtures_dir / FIXTURE).read_bytes()


@pytest.fixture
def table(fixture_bytes: bytes) -> pd.DataFrame:
    source = NasaPowerSource(FakeSession(fixture_bytes))  # type: ignore[arg-type]
    return source.to_table(source.fetch(FIELD, PERIOD), FIELD)


def test_fetch_asks_the_ag_community_for_the_whole_period(fixture_bytes: bytes) -> None:
    session = FakeSession(fixture_bytes)
    raw = NasaPowerSource(session).fetch(FIELD, PERIOD)  # type: ignore[arg-type]

    params = session.calls[0]["params"]
    assert params["community"] == "AG"
    assert (params["start"], params["end"]) == ("20261108", "20261114")
    assert (params["latitude"], params["longitude"]) == ("-24.86", "-53.62")
    assert "GWETROOT" in params["parameters"]
    assert raw.content == fixture_bytes
    assert raw.key == "cascavel-br_20261108_20261114.json"


def test_table_has_one_row_per_day_with_the_design_columns(table: pd.DataFrame) -> None:
    assert list(table.columns) == ["field_id", "date", *CLIMATE_COLUMNS, "dataset_id"]
    assert len(table) == 7
    assert table["date"].iloc[0] == date(2026, 11, 8)
    assert (table["field_id"] == "cascavel-br").all()
    assert (table["dataset_id"] == "nasa_power/cascavel-br_20261108_20261114.json").all()


def test_values_keep_their_units(table: pd.DataFrame) -> None:
    first = table.iloc[0]
    assert first["t2m"] == pytest.approx(18.6)
    assert first["t2m_min"] == pytest.approx(13.62)
    assert first["precip"] == pytest.approx(0.01)
    assert first["radiation"] == pytest.approx(27.8)
    assert first["soil_wetness_root"] == pytest.approx(0.76)


def test_fill_value_becomes_null_never_a_number(table: pd.DataFrame) -> None:
    numbers = table[list(CLIMATE_COLUMNS)]
    assert (numbers.fillna(0) > -999).all().all()
    assert pd.isna(table.set_index("date").loc[date(2026, 11, 11), "radiation"])
    assert table.iloc[-1][list(CLIMATE_COLUMNS)].isna().all()


def test_provenance_comes_from_the_response_header(fixture_bytes: bytes) -> None:
    source = NasaPowerSource(FakeSession(fixture_bytes))  # type: ignore[arg-type]
    provenance = source.provenance(source.fetch(FIELD, PERIOD))
    assert provenance.version == "v2.10.3"
    assert provenance.info_type is InfoType.ESTIMATED
    assert provenance.dataset_id == "nasa_power/cascavel-br_20261108_20261114.json"


def test_response_without_data_raises_a_clear_error() -> None:
    body = json.dumps({"messages": ["Invalid date"], "header": {}}).encode()
    source = NasaPowerSource(FakeSession(body))  # type: ignore[arg-type]
    with pytest.raises(PowerResponseError, match="Invalid date"):
        source.to_table(source.fetch(FIELD, PERIOD), FIELD)
