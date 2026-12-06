import json
from datetime import date
from pathlib import Path
from typing import Any

import pandas as pd
import pytest
from http_fakes import FakeResponse, FakeSession

from fieldwise_data.domain.field import Field, FieldStatus
from fieldwise_data.domain.period import DateRange
from fieldwise_data.domain.provenance import InfoType
from fieldwise_data.sources.modis_ndvi import (
    MODIS_BANDS,
    NDVI_COLUMNS,
    ModisNdviSource,
    _observation_date,
)

# Respostas reais da ORNL para Cascavel (dez/2023 a jan/2024), gravadas em 15/11/2026.
FIELD = Field("cascavel-br", "Cascavel", -24.86, -53.62, "br-parana", FieldStatus.CANDIDATE)
PERIOD = DateRange(date(1995, 1, 1), date(2024, 1, 20))


def ornl_router(fixtures_dir: Path, overrides: dict[str, Any] | None = None) -> FakeSession:
    def route(url: str, params: dict[str, Any]) -> FakeResponse:
        if url.endswith("/dates"):
            return FakeResponse((fixtures_dir / "ornl_dates_cascavel.json").read_bytes())
        answer = json.loads((fixtures_dir / f"ornl_{params['band']}.json").read_bytes())
        for item in answer["subset"]:
            key = (item["band"], item["modis_date"])
            if overrides and key in overrides:
                item["data"] = [overrides[key]]
        return FakeResponse(json.dumps(answer).encode())

    return FakeSession(route)


def test_fetch_asks_each_band_only_for_dates_up_to_the_end(fixtures_dir: Path) -> None:
    session = ornl_router(fixtures_dir)
    raw = ModisNdviSource(session).fetch(FIELD, PERIOD)  # type: ignore[arg-type]

    subsets = [params for url, params in session.calls if url.endswith("/subset")]
    assert sorted(p["band"] for p in subsets) == sorted(MODIS_BANDS)
    assert all((p["startDate"], p["endDate"]) == ("A2023337", "A2024017") for p in subsets)
    assert raw.key == "cascavel-br_-24.8600_-53.6200_202401.json"


def test_to_table_uses_the_real_observation_day_and_scale(fixtures_dir: Path) -> None:
    source = ModisNdviSource(ornl_router(fixtures_dir))  # type: ignore[arg-type]
    table = source.to_table(source.fetch(FIELD, PERIOD), FIELD)

    assert list(table.columns) == list(NDVI_COLUMNS)
    assert len(table) == 4
    first = table.iloc[0]
    # Composto que começa em 03/12/2023 com dia 346 → 12/12/2023.
    assert first["date"] == date(2023, 12, 12)
    assert first["composite_start"] == date(2023, 12, 3)
    assert first["ndvi"] == pytest.approx(0.9181)
    assert first["pixel_reliability"] == 0
    assert first["source"] == "MOD13Q1"
    assert first["tile"] == "h13v11"


def test_fill_values_become_null(fixtures_dir: Path) -> None:
    overrides = {
        ("250m_16_days_NDVI", "A2024001"): -3000,
        ("250m_16_days_pixel_reliability", "A2024001"): -1,
    }
    source = ModisNdviSource(ornl_router(fixtures_dir, overrides))  # type: ignore[arg-type]
    table = source.to_table(source.fetch(FIELD, PERIOD), FIELD)
    row = table[table["composite_start"] == date(2024, 1, 1)].iloc[0]
    assert pd.isna(row["ndvi"])
    assert pd.isna(row["pixel_reliability"])


def test_december_composite_can_land_in_january() -> None:
    assert _observation_date(date(2023, 12, 19), 3) == date(2024, 1, 3)
    assert _observation_date(date(2023, 12, 19), 355) == date(2023, 12, 21)
    assert _observation_date(date(2023, 12, 19), None) == date(2023, 12, 19)


def test_provenance_is_observed(fixtures_dir: Path) -> None:
    source = ModisNdviSource(ornl_router(fixtures_dir))  # type: ignore[arg-type]
    provenance = source.provenance(source.fetch(FIELD, PERIOD))
    assert provenance.info_type is InfoType.OBSERVED
    assert provenance.version == "061"


def test_server_hiccup_is_retried(fixtures_dir: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("fieldwise_data.sources.modis_ndvi.ORNL_RETRY_WAIT_S", 0.0)
    healthy = ornl_router(fixtures_dir)
    failures = {"left": 1}

    def route(url: str, params: dict[str, Any]) -> FakeResponse:
        if url.endswith("/subset") and failures["left"]:
            failures["left"] -= 1
            return FakeResponse(b"bad gateway", status_code=502)
        return healthy.router(url, params)

    raw = ModisNdviSource(FakeSession(route)).fetch(FIELD, PERIOD)  # type: ignore[arg-type]
    assert json.loads(raw.content)["bands"]["250m_16_days_NDVI"]["A2024017"] == 8808
