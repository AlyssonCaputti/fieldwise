from pathlib import Path

import pytest

from fieldwise_data import cli
from fieldwise_data.storage.table_store import PROVENANCE_TABLE, TableStore

DEMO_FIELDS = ("cascavel-br", "iowa-us")
MIN_CLIMATE_DAYS = 30 * 365
SOIL_LAYERS = 7 * 6

pytestmark = pytest.mark.network


@pytest.fixture(scope="module")
def data_dir(tmp_path_factory: pytest.TempPathFactory) -> Path:
    return tmp_path_factory.mktemp("data")


@pytest.mark.parametrize("field_id", DEMO_FIELDS)
def test_real_run_builds_every_table(config_path: Path, data_dir: Path, field_id: str) -> None:
    args = ["--config", str(config_path), "--data-dir", str(data_dir)]
    assert cli.main([*args, "run", "--field", field_id]) == cli.EXIT_OK

    store = TableStore(data_dir / "processed")
    climate = store.read("clima_diario").query("field_id == @field_id")
    soil = store.read("solo_talhao").query("field_id == @field_id")
    assert len(climate) > MIN_CLIMATE_DAYS
    assert climate["date"].is_unique
    assert (climate.drop(columns=["field_id", "date", "dataset_id"]).fillna(0) > -999).all().all()
    assert len(soil) == SOIL_LAYERS
    assert soil["mean"].notna().any()
    used_ids = set(climate["dataset_id"]) | set(soil["dataset_id"])
    assert used_ids <= set(store.read(PROVENANCE_TABLE)["dataset_id"])

    # Rodo de novo: tem que vir do cache e não duplicar nada.
    assert cli.main([*args, "run", "--field", field_id]) == cli.EXIT_OK
    assert len(store.read("clima_diario").query("field_id == @field_id")) == len(climate)
    assert len(store.read("solo_talhao").query("field_id == @field_id")) == SOIL_LAYERS
