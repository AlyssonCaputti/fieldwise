import json
from datetime import date
from pathlib import Path
from typing import Any

import pandas as pd
import pytest
from http_fakes import FakeResponse, FakeSession
from rasterio.errors import RasterioIOError

from fieldwise_data.domain.field import Field, FieldStatus
from fieldwise_data.domain.period import DateRange
from fieldwise_data.domain.provenance import InfoType
from fieldwise_data.sources.hls_ndvi import CogWindowReader, HlsNdviSource
from fieldwise_data.sources.modis_ndvi import NDVI_COLUMNS

# CMR (só os GranuleUR) e janelas 3×3 reais de Cascavel, set/2026, gravados em 15/11/2026.
CMR_FIXTURE = "cmr_hls_cascavel.json"
WINDOWS_FIXTURE = "hls_cascavel_windows.json"
FIELD = Field("cascavel-br", "Cascavel", -24.86, -53.62, "br-parana", FieldStatus.CANDIDATE)
PERIOD = DateRange(date(1995, 1, 1), date(2026, 10, 15))
LOOKBACK_DAYS = 40


class RecordedReader(CogWindowReader):
    """Devolve as janelas gravadas, sem rede. Quebra nos grânulos que eu mandar."""

    def __init__(self, windows: dict[str, dict[str, list[int]]], broken: set[str]) -> None:
        self.windows = windows
        self.broken = broken
        self.urls: list[str] = []

    def read(self, url: str, lon: float, lat: float, size: int) -> list[int]:
        self.urls.append(url)
        granule = url.rsplit("/", 2)[1]
        if granule in self.broken:
            raise RasterioIOError("HTTP 500")
        band = url.rsplit(".", 2)[1]
        role = "fmask" if band == "Fmask" else ("red" if band == "B04" else "nir")
        return self.windows[granule][role]


def make_source(
    fixtures_dir: Path, broken: set[str] | None = None
) -> tuple[HlsNdviSource, RecordedReader]:
    cmr = json.loads((fixtures_dir / CMR_FIXTURE).read_text())
    windows = {
        g["id"]: g for g in json.loads((fixtures_dir / WINDOWS_FIXTURE).read_text())["granules"]
    }

    def route(url: str, params: dict[str, Any]) -> FakeResponse:
        return FakeResponse(json.dumps({"items": cmr[params["short_name"]]["items"]}).encode())

    reader = RecordedReader(windows, broken or set())
    source = HlsNdviSource(FakeSession(route), reader, lookback_days=LOOKBACK_DAYS)  # type: ignore[arg-type]
    return source, reader


def test_fetch_keeps_one_mgrs_tile_and_the_right_nir_band(fixtures_dir: Path) -> None:
    source, reader = make_source(fixtures_dir)
    document = json.loads(source.fetch(FIELD, PERIOD).content)

    assert document["tile"] == "21JZN"
    assert len(document["granules"]) == 6
    assert all("T22JBT" not in url for url in reader.urls)
    assert any(url.endswith("HLS.L30.T21JZN.2026260T132923.v2.0.B05.tif") for url in reader.urls)
    assert any(url.endswith("HLS.S30.T21JZN.2026254T133831.v2.0.B8A.tif") for url in reader.urls)
    assert not any("L30" in url and url.endswith("B8A.tif") for url in reader.urls)


def test_ndvi_uses_only_clear_pixels(fixtures_dir: Path) -> None:
    source, _ = make_source(fixtures_dir)
    table = source.to_table(source.fetch(FIELD, PERIOD), FIELD)

    assert list(table.columns) == list(NDVI_COLUMNS)
    assert list(table["source"].unique()) == ["HLSS30", "HLSL30"]
    first = table.iloc[0]
    assert first["date"] == date(2026, 9, 11)
    assert first["clear_pixels"] == 9
    assert 0.5 < first["ndvi"] < 0.7
    assert table["pixel_reliability"].isna().all()


def test_cloudy_and_fill_pixels_are_dropped(fixtures_dir: Path) -> None:
    source, _ = make_source(fixtures_dir)
    raw = source.fetch(FIELD, PERIOD)
    document = json.loads(raw.content)
    granule = document["granules"][0]
    granule["fmask"] = [2] * 8 + [64]  # 8 com nuvem (bit 1), 1 limpo
    document["granules"][1]["fmask"] = [255] * 9  # tudo fill
    patched = type(raw)(
        raw.source, raw.key, json.dumps(document).encode(), raw.url, raw.retrieved_at, raw.metadata
    )
    table = source.to_table(patched, FIELD).set_index("date")

    red, nir = granule["red"][8], granule["nir"][8]
    assert table.loc[date.fromisoformat(granule["date"]), "ndvi"] == pytest.approx(
        (nir - red) / (nir + red)
    )
    empty = table.loc[date.fromisoformat(document["granules"][1]["date"])]
    assert empty["clear_pixels"] == 0 and pd.isna(empty["ndvi"])


def test_a_broken_granule_is_recorded_not_fatal(fixtures_dir: Path) -> None:
    broken = "HLS.S30.T21JZN.2026259T134209.v2.0"
    source, _ = make_source(fixtures_dir, broken={broken})
    raw = source.fetch(FIELD, PERIOD)

    assert json.loads(raw.content)["failed"] == [broken]
    assert len(source.to_table(raw, FIELD)) == 5
    provenance = source.provenance(raw)
    assert provenance.info_type is InfoType.OBSERVED
    assert "falharam: 1" in provenance.notes


def test_reader_resolves_the_redirect_without_sending_the_token_to_gdal() -> None:
    signed = "https://d1.cloudfront.net/x.tif?sig=abc"
    session = FakeSession(lambda url, params: FakeResponse(b"", url, 303, {"Location": signed}))
    assert CogWindowReader(session)._signed_url("https://data.lpdaac/x.tif") == signed  # type: ignore[arg-type]


def test_modis_and_hls_live_together_in_ndvi_talhao(fixtures_dir: Path, tmp_path: Path) -> None:
    from test_modis_ndvi import ornl_router

    from fieldwise_data.sources.modis_ndvi import ModisNdviSource
    from fieldwise_data.storage.table_store import TableStore

    store = TableStore(tmp_path)
    hls, _ = make_source(fixtures_dir)
    modis = ModisNdviSource(ornl_router(fixtures_dir))  # type: ignore[arg-type]
    for source in (modis, hls):
        raw = source.fetch(
            FIELD, DateRange(date(1995, 1, 1), date(2024, 1, 20)) if source is modis else PERIOD
        )
        store.write(source.table, source.to_table(raw, FIELD), FIELD.id, source.provenance(raw))

    table = store.read("ndvi_talhao")
    assert set(table["source"]) == {"MOD13Q1", "HLSL30", "HLSS30"}
    assert table.loc[table["source"] == "MOD13Q1", "composite_start"].notna().all()
    assert table.loc[table["source"] != "MOD13Q1", "composite_start"].isna().all()
