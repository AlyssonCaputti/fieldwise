import json
from datetime import date
from pathlib import Path

import pandas as pd
import pytest

from fieldwise_engine.engine import DecisionEngine
from fieldwise_engine.export import FieldExporter
from fieldwise_engine.soil.water_capacity import WaterRetention

TODAY = date(2026, 11, 15)
TOP_LEVEL_KEYS = {
    "field",
    "generated_at",
    "harvest_dates",
    "default_harvest_date",
    "options",
    "scenarios",
    "priorities",
    "results",
    "strategies",
    "data_sources",
}
CELL_KEYS = {"score", "water_risk", "thermal_risk", "soil", "pest", "income"}


def test_export_follows_the_app_contract(engine: DecisionEngine, tmp_path: Path) -> None:
    exporter = FieldExporter(engine, tmp_path / "sem-tabelas", today=TODAY)
    path = exporter.export("south-test", tmp_path)
    document = json.loads(path.read_text(encoding="utf-8"))
    assert set(document) >= TOP_LEVEL_KEYS
    assert "terrain" not in document and "field_memory" not in document
    assert document["default_harvest_date"] == "2027-03-05"
    assert document["harvest_dates"][0] == "2027-02-01"
    assert {s["id"] for s in document["scenarios"]} == {"base", "dry", "hot"}
    for scenario in ("base", "dry", "hot"):
        for priority in ("risk", "soil", "income"):
            result = document["results"][scenario][priority]
            assert result["bands"][0]["from"] == "2027-02-01"
            assert len(result["by_date"]) == len(document["harvest_dates"])
    cell = document["results"]["base"]["risk"]["by_date"]["2027-03-05"]["corn_safrinha"]
    assert set(cell) == CELL_KEYS
    assert cell["pest"] in {"breaks", "partial", "keeps"}
    assert cell["thermal_risk"]["kind"] in {"frost", "heat"}
    assert set(document["options"][0]["name"]) == {"pt", "en", "es"}
    strategy = document["strategies"][0]
    assert {"why", "evidence", "benefits", "gaps", "risks"} <= set(strategy)
    assert strategy["evidence"][0]["info_type"] == "derived"


def test_index_lists_the_fields(engine: DecisionEngine, tmp_path: Path) -> None:
    exporter = FieldExporter(engine, tmp_path, today=TODAY)
    index = json.loads(exporter.write_index(["south-test"], tmp_path).read_text(encoding="utf-8"))
    assert index == [{"id": "south-test", "name": "Sul (teste)", "country": "Sul (teste)"}]


def _write_tables(directory: Path, field_id: str = "south-test") -> None:
    directory.mkdir()
    tables = {
        "relevo_resumo": {
            "mean_slope_pct": [4.2],
            "steep_share": [0.07],
            "frost_prone_share": [0.18],
        },
        "ndvi_talhao": {
            "date": ["2024-01-01", "2024-01-17"],
            "ndvi": [0.81, None],
            "source": ["MOD13Q1", "MOD13Q1"],
        },
        "solo_exposto_ano": {"year": [2023, 2024], "bare_days": [64, 96]},
        "umidade_solo": {
            "date": ["2026-11-10", "2026-11-12"],
            "sm_rootzone": [0.20, 0.30],
        },
    }
    for name, columns in tables.items():
        frame = pd.DataFrame(columns).assign(field_id=field_id)
        frame.to_parquet(directory / f"{name}.parquet")


def test_export_wires_terrain_memory_and_soil_now(engine: DecisionEngine, tmp_path: Path) -> None:
    _write_tables(tmp_path / "tabelas")
    exporter = FieldExporter(engine, tmp_path / "tabelas", today=TODAY)
    document = exporter.build("south-test")
    assert document["terrain"] == {
        "frost_prone_share": 0.18,
        "steep_share": 0.07,
        "mean_slope_pct": 4.2,
    }
    memory = document["field_memory"]
    assert memory["bare_days_by_year"] == {"2023": 64, "2024": 96}
    assert memory["ndvi"] == [{"date": "2024-01-01", "ndvi": 0.81, "source": "MOD13Q1"}]
    soil_now = document["soil_now"]
    assert soil_now["date"] == "2026-11-12"
    assert soil_now["source"] == "SMAP L4 · 9 km"
    assert soil_now["info_type"] == "estimated"


def test_smap_wetness_is_theta_over_saturation_capped(
    engine: DecisionEngine, tmp_path: Path
) -> None:
    _write_tables(tmp_path / "tabelas")
    exporter = FieldExporter(engine, tmp_path / "tabelas", today=TODAY)
    saturation = engine.prepare("south-test").retention.saturation
    wetness = exporter.build("south-test")["soil_now"]["rootzone_wetness"]
    assert wetness == pytest.approx(0.30 / saturation, abs=1e-3)
    assert 0.0 < wetness < 1.0


def test_wetness_is_capped_at_one() -> None:
    retention = WaterRetention(0.1, 0.3, 0.45)
    assert retention.wetness_of(0.60) == 1.0
    assert retention.wetness_of(0.225) == pytest.approx(0.5)
