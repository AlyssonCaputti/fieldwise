import io
import zipfile
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import pytest
from http_fakes import FakeResponse, FakeSession

from fieldwise_data.domain.field import Field, FieldStatus
from fieldwise_data.domain.period import DateRange
from fieldwise_data.domain.provenance import InfoType
from fieldwise_data.sources.base import RawAsset
from fieldwise_data.sources.nasadem import (
    NASADEM_VOID,
    RELIEF_COLUMNS,
    NasademSource,
    NasademTileMissingError,
    erosion_class,
    slope_percent,
    tiles_covering,
    topographic_position,
)

# Recorte real (±150 m + margem de 90 m) do tile s25w054 em volta de Cascavel, de 15/11/2026.
CROP_FIXTURE = "nasadem_cascavel_150m.tif"
CASCAVEL = Field("cascavel-br", "Cascavel", -24.86, -53.62, "br-parana", FieldStatus.CANDIDATE)
IOWA = Field("iowa-us", "Iowa", 42.00, -93.75, "us-cornbelt", FieldStatus.CANDIDATE)
PERIOD = DateRange(date(2026, 1, 1), date(2026, 1, 2))
# Tile SRTM de 3″ (1201 × 1201): o menor formato que o GDAL aceita como .hgt.
SMALL_HGT_SIZE = 1201


def make_tile_zip(tile: str, height_m: int) -> bytes:
    """Um zip de tile .hgt de mentira, todo plano na altura que eu pedir."""
    grid = np.full((SMALL_HGT_SIZE, SMALL_HGT_SIZE), height_m, dtype=">i2")
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr(f"{tile}.hgt", grid.tobytes())
    return buffer.getvalue()


def tile_router(tiles: dict[str, bytes]) -> FakeSession:
    def route(url: str, params: dict[str, Any]) -> FakeResponse:
        for tile, content in tiles.items():
            if f"NASADEM_HGT_{tile}.zip" in url:
                return FakeResponse(content, url)
        return FakeResponse(b"not found", url, status_code=404)

    return FakeSession(route)


def test_tile_names_follow_the_lower_left_corner() -> None:
    assert tiles_covering(-53.63, -24.87, -53.61, -24.85) == ["s25w054"]
    assert tiles_covering(-93.76, 41.99, -93.74, 42.01) == ["n41w094", "n42w094"]


def test_slope_of_a_plane_rising_one_meter_per_cell() -> None:
    plane = np.tile(np.arange(5, dtype="float64"), (5, 1))
    assert slope_percent(plane, 10.0, 10.0)[2, 2] == pytest.approx(10.0)


def test_tpi_finds_the_bottom_of_a_bowl() -> None:
    bowl = np.full((7, 7), 100.0)
    bowl[3, 3] = 95.0
    tpi = topographic_position(bowl, 30.0, 30.0, 60.0)
    assert tpi[3, 3] == pytest.approx(-5.0)
    assert tpi[3, 4] > 0


@pytest.mark.parametrize(
    "slope, label", [(0.0, "plano"), (3.0, "suave"), (12.0, "ondulado"), (45.0, "forte")]
)
def test_erosion_classes(slope: float, label: str) -> None:
    assert erosion_class(slope) == label


def test_fetch_crosses_tile_borders_and_skips_missing_tiles() -> None:
    session = tile_router({"n42w094": make_tile_zip("n42w094", 300)})
    source = NasademSource(session, half_size_m=150, tpi_radius_m=90)  # type: ignore[arg-type]
    raw = source.fetch(IOWA, PERIOD)

    assert raw.metadata["tiles"] == "n42w094"
    assert sum("NASADEM_HGT_n41w094" in url for url, _ in session.calls) == 1
    table = source.to_table(raw, IOWA)
    # A metade sul (tile n41 inexistente) vira nula, nunca −32768.
    assert table["elevation_m"].isna().any()
    assert (table["elevation_m"].dropna() == 300).all()
    assert (table["elevation_m"] != NASADEM_VOID).all()


def test_no_tile_at_all_is_a_clear_error() -> None:
    source = NasademSource(tile_router({}))  # type: ignore[arg-type]
    with pytest.raises(NasademTileMissingError):
        source.fetch(CASCAVEL, PERIOD)


def test_table_from_the_real_crop(fixtures_dir: Path) -> None:
    raw = RawAsset(
        "nasadem",
        "k.tif",
        (fixtures_dir / CROP_FIXTURE).read_bytes(),
        "u",
        datetime(2026, 11, 15, tzinfo=UTC),
        {"tiles": "s25w054"},
    )
    source = NasademSource(half_size_m=150, tpi_radius_m=90)
    table = source.to_table(raw, CASCAVEL)

    assert list(table.columns) == list(RELIEF_COLUMNS)
    assert table["is_field_cell"].sum() == 1
    assert table[["offset_east_m", "offset_north_m"]].abs().max().max() <= 150
    assert table["elevation_m"].between(500, 600).all()
    assert table["slope_pct"].notna().all() and table["tpi_m"].notna().all()
    assert set(table["erosion_class"]) <= {"plano", "suave", "ondulado", "forte"}
    assert (table["frost_prone"] == (table["tpi_m"] <= -2.0)).all()
    provenance = source.provenance(raw)
    assert provenance.info_type is InfoType.DERIVED
    assert "s25w054" in provenance.notes
    assert pd.api.types.is_bool_dtype(table["is_field_cell"])
