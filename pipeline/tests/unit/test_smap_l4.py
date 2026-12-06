import io
import json
from datetime import date
from typing import Any

import h5py
import numpy as np
import pytest
from http_fakes import FakeResponse, FakeSession

from fieldwise_data.domain.field import Field, FieldStatus
from fieldwise_data.domain.period import DateRange
from fieldwise_data.domain.provenance import InfoType
from fieldwise_data.sources.smap_l4 import (
    MOISTURE_COLUMNS,
    SMAP_FILL,
    SmapL4Source,
    ease2_cell,
    parse_point_nc4,
)

FIELD = Field("cascavel-br", "Cascavel", -24.86, -53.62, "br-parana", FieldStatus.CANDIDATE)
PERIOD = DateRange(date(1995, 1, 1), date(2026, 11, 13))
COLLECTION = "C3480440870-NSIDC_CPRD"
# Nomes reais de grânulos do CMR (o sufixo depois de .h5 também vem do CMR).
GRANULES = [
    "SMAP_L4_SM_gph_20261113T013000_Vv8013_001.h5_aaaa",
    "SMAP_L4_SM_gph_20261113T223000_Vv8013_001.h5_u9loH5HD",
    "SMAP_L4_SM_gph_20261112T223000_Vv8013_001.h5_bbbb",
]


def point_nc4(rootzone: float, surface: float) -> bytes:
    """Imito a resposta DAP4 de 1 célula (mesmos caminhos do arquivo real)."""
    buffer = io.BytesIO()
    with h5py.File(buffer, "w") as document:
        group = document.create_group("Geophysical_Data")
        group["sm_rootzone"] = np.array([[rootzone]], dtype="float32")
        group["sm_surface"] = np.array([[surface]], dtype="float32")
        document["cell_lat"] = np.array([[-24.868015]], dtype="float32")
        document["cell_lon"] = np.array([[-53.635895]], dtype="float32")
    return buffer.getvalue()


def make_session() -> FakeSession:
    answers = {
        GRANULES[0]: point_nc4(0.40, 0.30),
        GRANULES[1]: point_nc4(0.50, SMAP_FILL),
        GRANULES[2]: point_nc4(0.45, 0.35),
    }

    def route(url: str, params: dict[str, Any]) -> FakeResponse:
        if "cmr.earthdata" in url:
            items = [
                {"umm": {"GranuleUR": g}, "meta": {"collection-concept-id": COLLECTION}}
                for g in GRANULES
            ]
            return FakeResponse(json.dumps({"items": items}).encode())
        granule = url.split("/granules/")[1].removesuffix(".dap.nc4")
        assert params["dap4.ce"].startswith("/Geophysical_Data/sm_rootzone[1153][1353]")
        return FakeResponse(answers[granule])

    return FakeSession(route)


def test_ease2_cell_matches_the_real_file() -> None:
    # Conferido no arquivo real: cell_lat −24,868 e cell_lon −53,636 em [1153][1353].
    assert ease2_cell(-24.86, -53.62) == (1153, 1353)


def test_fill_becomes_none() -> None:
    values = parse_point_nc4(point_nc4(0.5, SMAP_FILL))
    assert values["sm_surface"] is None
    assert values["sm_rootzone"] == pytest.approx(0.5)


def test_daily_mean_of_the_3h_steps() -> None:
    session = make_session()
    source = SmapL4Source(session, session, lookback_days=2)  # type: ignore[arg-type]
    raw = source.fetch(FIELD, PERIOD)
    frame = source.to_table(raw, FIELD)
    assert list(frame.columns) == list(MOISTURE_COLUMNS)
    table = frame.set_index("date")
    day = table.loc[date(2026, 11, 13)]
    assert day["sm_rootzone"] == pytest.approx(0.45)
    assert day["sm_surface"] == pytest.approx(0.30)
    assert day["n_steps"] == 2
    assert table.loc[date(2026, 11, 12), "n_steps"] == 1
    assert source.provenance(raw).info_type is InfoType.ESTIMATED
