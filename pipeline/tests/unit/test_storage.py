from datetime import UTC, date, datetime
from pathlib import Path

import pandas as pd
import pytest

from fieldwise_data.domain.provenance import InfoType, Provenance
from fieldwise_data.sources.base import RawAsset
from fieldwise_data.storage.raw_store import RawStore
from fieldwise_data.storage.table_store import PROVENANCE_TABLE, TableStore
from fieldwise_data.storage.warehouse import Warehouse

RETRIEVED_AT = datetime(2026, 11, 15, 12, 0, tzinfo=UTC)


def make_asset(key: str = "cascavel-br_x.json") -> RawAsset:
    return RawAsset(
        source="nasa_power",
        key=key,
        content=b'{"a": 1}',
        url="https://example.org/a",
        retrieved_at=RETRIEVED_AT,
        metadata={"access": "rest"},
    )


def make_provenance(dataset_id: str, version: str = "v1") -> Provenance:
    return Provenance(
        dataset_id=dataset_id,
        source="S",
        product="P",
        version=version,
        url="u",
        retrieved_at=RETRIEVED_AT,
        spatial_res="1 km",
        temporal_res="diária",
        info_type=InfoType.ESTIMATED,
        notes="",
    )


def make_frame(field_id: str, dataset_id: str, values: list[float]) -> pd.DataFrame:
    return pd.DataFrame(
        {
            "field_id": field_id,
            "date": [date(2026, 1, day + 1) for day in range(len(values))],
            "t2m": values,
            "dataset_id": dataset_id,
        }
    )


def test_raw_store_round_trip_keeps_content_and_origin(tmp_path: Path) -> None:
    store = RawStore(tmp_path)
    asset = make_asset()
    assert not store.has(asset.source, asset.key)
    store.save(asset)
    assert store.has(asset.source, asset.key)
    assert store.load(asset.source, asset.key) == asset
    assert (tmp_path / "nasa_power" / "cascavel-br_x.json").read_bytes() == b'{"a": 1}'


@pytest.mark.parametrize("bad_key", ["../evil.json", "a/b.json", "", "a\b"])
def test_raw_store_rejects_keys_that_escape_the_folder(tmp_path: Path, bad_key: str) -> None:
    with pytest.raises(ValueError):
        RawStore(tmp_path).save(make_asset(bad_key))


def test_table_store_replaces_rows_of_the_same_field(tmp_path: Path) -> None:
    store = TableStore(tmp_path)
    store.write(
        "clima_diario", make_frame("a", "power/a", [1.0, 2.0]), "a", make_provenance("power/a")
    )
    store.write("clima_diario", make_frame("b", "power/b", [5.0]), "b", make_provenance("power/b"))
    store.write(
        "clima_diario",
        make_frame("a", "power/a", [3.0, 4.0]),
        "a",
        make_provenance("power/a", "v2"),
    )

    table = store.read("clima_diario")
    assert sorted(table["t2m"]) == [3.0, 4.0, 5.0]
    provenance = store.read(PROVENANCE_TABLE)
    assert sorted(provenance["dataset_id"]) == ["power/a", "power/b"]
    assert provenance.set_index("dataset_id").loc["power/a", "version"] == "v2"


def test_table_store_rejects_rows_from_another_field(tmp_path: Path) -> None:
    with pytest.raises(ValueError):
        TableStore(tmp_path).write("t", make_frame("b", "d", [1.0]), "a", make_provenance("d"))


def test_warehouse_exposes_each_table_as_a_view(tmp_path: Path) -> None:
    store = TableStore(tmp_path / "processed")
    store.write(
        "clima_diario", make_frame("a", "power/a", [1.0, 2.0]), "a", make_provenance("power/a")
    )
    warehouse = Warehouse(tmp_path / "fieldwise.duckdb", tmp_path / "processed")

    assert warehouse.refresh_views() == ["clima_diario", "proveniencia"]
    result = warehouse.query("SELECT count(*) AS n FROM clima_diario WHERE field_id = ?", ["a"])
    assert result["n"].iloc[0] == 2


def test_table_store_drops_provenance_that_no_table_uses_anymore(tmp_path: Path) -> None:
    store = TableStore(tmp_path)
    store.write(
        "clima_diario", make_frame("a", "power/old", [1.0]), "a", make_provenance("power/old")
    )
    store.write("clima_diario", make_frame("b", "power/b", [1.0]), "b", make_provenance("power/b"))
    store.write(
        "clima_diario", make_frame("a", "power/new", [2.0]), "a", make_provenance("power/new")
    )

    assert sorted(store.read(PROVENANCE_TABLE)["dataset_id"]) == ["power/b", "power/new"]


def test_two_sources_can_share_a_table_without_erasing_each_other(tmp_path: Path) -> None:
    store = TableStore(tmp_path)
    store.write("ndvi", make_frame("a", "modis/x", [0.8]), "a", make_provenance("modis/x"))
    store.write("ndvi", make_frame("a", "hls/y", [0.5, 0.6]), "a", make_provenance("hls/y"))
    store.write("ndvi", make_frame("a", "hls/z", [0.7]), "a", make_provenance("hls/z"))

    table = store.read("ndvi")
    assert sorted(table["dataset_id"]) == ["hls/z", "modis/x"]
    assert sorted(store.read(PROVENANCE_TABLE)["dataset_id"]) == ["hls/z", "modis/x"]
