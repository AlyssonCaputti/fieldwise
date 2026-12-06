import json
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any

import pandas as pd
import pytest
import requests

from fieldwise_data.domain.field import Field, FieldStatus
from fieldwise_data.domain.period import DateRange
from fieldwise_data.domain.provenance import InfoType
from fieldwise_data.sources.base import RawAsset
from fieldwise_data.sources.soilgrids import (
    SOILGRIDS_DEPTHS,
    SOILGRIDS_NODATA,
    SOILGRIDS_PROPERTIES,
    SOILGRIDS_REST_URL,
    SoilGridsSource,
    SoilGridsUnavailableError,
)

# Bruto real de Cascavel, gerado pelo plano B (WCS) em 15/11/2026, no mesmo formato da API REST.
RAW_FIXTURE = "soilgrids_cascavel_wcs.json"
# GeoTIFF real de 1 pixel do WCS (argila 0–5 cm, média = 542 g/kg).
TIF_FIXTURE = "soilgrids_wcs_clay_0-5cm_mean_cascavel.tif"
FIELD = Field("cascavel-br", "Cascavel", -24.86, -53.62, "br-parana", FieldStatus.CANDIDATE)
PERIOD = DateRange(date(2026, 1, 1), date(2026, 1, 2))
RETRIEVED_AT = datetime(2026, 11, 15, tzinfo=UTC)
LAYER_COUNT = len(SOILGRIDS_PROPERTIES) * len(SOILGRIDS_DEPTHS)


class FakeResponse:
    def __init__(self, content: bytes, url: str, status_code: int = 200) -> None:
        self.content = content
        self.url = url
        self.status_code = status_code

    def raise_for_status(self) -> None:
        if self.status_code >= 400:
            raise requests.HTTPError(f"HTTP {self.status_code}")


class FakeSession:
    """Responde a REST com o que eu mandar e o WCS com o GeoTIFF gravado."""

    def __init__(self, rest: bytes | Exception, tif: bytes, rest_status: int = 200) -> None:
        self.rest = rest
        self.tif = tif
        self.rest_status = rest_status
        self.wcs_calls = 0

    def get(self, url: str, params: Any, timeout: Any) -> FakeResponse:
        if url == SOILGRIDS_REST_URL:
            if isinstance(self.rest, Exception):
                raise self.rest
            return FakeResponse(self.rest, url, self.rest_status)
        self.wcs_calls += 1
        return FakeResponse(self.tif, url)


@pytest.fixture
def raw_bytes(fixtures_dir: Path) -> bytes:
    return (fixtures_dir / RAW_FIXTURE).read_bytes()


@pytest.fixture
def tif_bytes(fixtures_dir: Path) -> bytes:
    return (fixtures_dir / TIF_FIXTURE).read_bytes()


def test_rest_answer_is_kept_as_is(raw_bytes: bytes, tif_bytes: bytes) -> None:
    session = FakeSession(raw_bytes, tif_bytes)
    raw = SoilGridsSource(session).fetch(FIELD, PERIOD)  # type: ignore[arg-type]
    assert raw.content == raw_bytes
    assert raw.metadata["access"] == "rest"
    assert session.wcs_calls == 0
    assert raw.key == "cascavel-br_-24.8600_-53.6200.json"


@pytest.mark.parametrize(
    "rest, status",
    [(requests.Timeout("lento"), 200), (requests.ConnectionError("fora"), 200), (b"", 503)],
)
def test_rest_failure_falls_back_to_wcs(
    tif_bytes: bytes, rest: bytes | Exception, status: int
) -> None:
    session = FakeSession(rest, tif_bytes, rest_status=status)
    raw = SoilGridsSource(session).fetch(FIELD, PERIOD)  # type: ignore[arg-type]

    assert raw.metadata["access"] == "wcs"
    assert session.wcs_calls == LAYER_COUNT * 3
    layers = json.loads(raw.content)["properties"]["layers"]
    assert [layer["name"] for layer in layers] == list(SOILGRIDS_PROPERTIES)
    assert layers[0]["depths"][0]["values"]["mean"] == 542


def test_wcs_answer_that_is_not_a_tiff_raises(tif_bytes: bytes) -> None:
    session = FakeSession(requests.Timeout("lento"), b"<ServiceExceptionReport/>")
    with pytest.raises(SoilGridsUnavailableError):
        SoilGridsSource(session).fetch(FIELD, PERIOD)  # type: ignore[arg-type]


def test_table_converts_to_conventional_units(raw_bytes: bytes, tif_bytes: bytes) -> None:
    source = SoilGridsSource(FakeSession(raw_bytes, tif_bytes))  # type: ignore[arg-type]
    table = source.to_table(source.fetch(FIELD, PERIOD), FIELD)

    assert list(table.columns) == [
        "field_id",
        "property",
        "depth_top_cm",
        "depth_bottom_cm",
        "mean",
        "q05",
        "q95",
        "unit",
        "dataset_id",
    ]
    assert len(table) == LAYER_COUNT
    rows = table.set_index(["property", "depth_top_cm"])
    assert rows.loc[("clay", 0), "mean"] == pytest.approx(54.2)
    assert rows.loc[("clay", 0), "q05"] == pytest.approx(2.2)
    assert rows.loc[("clay", 0), "unit"] == "%"
    assert rows.loc[("soc", 0), "mean"] == pytest.approx(48.4)
    assert rows.loc[("soc", 0), "unit"] == "g/kg"
    assert rows.loc[("phh2o", 100), "q95"] == pytest.approx(7.3)
    assert rows.loc[("phh2o", 100), "depth_bottom_cm"] == 200


def test_missing_and_nodata_values_become_null(tif_bytes: bytes) -> None:
    document = {
        "properties": {
            "layers": [
                {
                    "name": "clay",
                    "depths": [
                        {
                            "label": "0-5cm",
                            "range": {"top_depth": 0, "bottom_depth": 5, "unit_depth": "cm"},
                            "values": {"mean": None, "Q0.05": SOILGRIDS_NODATA, "Q0.95": 400},
                        }
                    ],
                }
            ]
        }
    }
    raw = RawAsset("soilgrids", "k.json", json.dumps(document).encode(), "u", RETRIEVED_AT, {})
    row = SoilGridsSource().to_table(raw, FIELD).iloc[0]
    assert pd.isna(row["mean"]) and pd.isna(row["q05"])
    assert row["q95"] == pytest.approx(40.0)


def test_provenance_says_which_access_was_used(tif_bytes: bytes) -> None:
    source = SoilGridsSource(FakeSession(requests.Timeout("lento"), tif_bytes))  # type: ignore[arg-type]
    provenance = source.provenance(source.fetch(FIELD, PERIOD))
    assert provenance.info_type is InfoType.ESTIMATED
    assert provenance.version == "2.0"
    assert "WCS" in provenance.notes


@pytest.mark.parametrize(
    "body",
    [
        b"<html>manutencao</html>",
        b'{"type": "Feature", "properties": {}}',
        json.dumps({"properties": {"layers": [{"name": "clay", "depths": []}]}}).encode(),
    ],
)
def test_rest_200_with_unexpected_body_falls_back_to_wcs(tif_bytes: bytes, body: bytes) -> None:
    session = FakeSession(body, tif_bytes)
    raw = SoilGridsSource(session).fetch(FIELD, PERIOD)  # type: ignore[arg-type]

    assert raw.metadata["access"] == "wcs"
    assert "REST" in raw.metadata["fallback_reason"]
