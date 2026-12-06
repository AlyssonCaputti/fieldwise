from datetime import date
from pathlib import Path

import pandas as pd
import pytest
from test_modis_ndvi import FIELD, PERIOD, ornl_router

from fieldwise_data.derived import (
    BARE_SOIL_TABLE,
    RELIEF_SUMMARY_TABLE,
    bare_days_by_year,
    build_derived_tables,
    relief_summary,
)
from fieldwise_data.sources.modis_ndvi import ModisNdviSource
from fieldwise_data.storage.table_store import PROVENANCE_TABLE, TableStore


def modis_rows(values: list[tuple[date, float | None, int | None]]) -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "field_id": FIELD.id,
                "source": "MOD13Q1",
                "composite_start": start,
                "ndvi": ndvi,
                "pixel_reliability": reliability,
            }
            for start, ndvi, reliability in values
        ]
    )


def test_bare_days_count_only_reliable_low_ndvi_composites() -> None:
    ndvi = modis_rows(
        [
            (date(2020, 1, 1), 0.2, 0),  # exposto
            (date(2020, 1, 17), 0.3, 3),  # nuvem: não conta
            (date(2020, 2, 2), 0.8, 0),
            (date(2021, 1, 1), 0.1, 1),  # exposto (marginal)
        ]
    )
    table = bare_days_by_year(ndvi, FIELD, "d").set_index("year")
    assert table.loc[2020, "bare_days"] == 16
    assert table.loc[2020, "valid_composites"] == 2
    assert table.loc[2021, "bare_days"] == 16


def test_relief_summary_shares() -> None:
    relief = pd.DataFrame(
        {
            "field_id": FIELD.id,
            "slope_pct": [2.0, 10.0, 4.0, 20.0],
            "frost_prone": pd.array([True, False, False, False], dtype="boolean"),
            "tpi_m": [-3.0, 1.0, 0.0, 2.0],
            "is_field_cell": [True, False, False, False],
        }
    )
    row = relief_summary(relief, FIELD, "d").iloc[0]
    assert row["steep_share"] == pytest.approx(0.5)
    assert row["frost_prone_share"] == pytest.approx(0.25)
    assert row["mean_slope_pct"] == pytest.approx(9.0)
    assert row["field_cell_tpi_m"] == pytest.approx(-3.0)


def test_derived_tables_are_written_with_provenance(fixtures_dir: Path, tmp_path: Path) -> None:
    store = TableStore(tmp_path)
    source = ModisNdviSource(ornl_router(fixtures_dir))  # type: ignore[arg-type]
    raw = source.fetch(FIELD, PERIOD)
    store.write(source.table, source.to_table(raw, FIELD), FIELD.id, source.provenance(raw))

    reports = build_derived_tables(FIELD, store)
    assert [r.table for r in reports] == [BARE_SOIL_TABLE]
    table = store.read(BARE_SOIL_TABLE)
    assert set(table["year"]) == {2023, 2024}
    assert table["dataset_id"].iloc[0] in set(store.read(PROVENANCE_TABLE)["dataset_id"])
    # Rodar de novo não duplica.
    build_derived_tables(FIELD, store)
    assert len(store.read(BARE_SOIL_TABLE)) == 2
    assert RELIEF_SUMMARY_TABLE not in store.tables()
