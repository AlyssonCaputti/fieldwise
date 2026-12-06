from datetime import UTC, date, datetime
from pathlib import Path

import pandas as pd
import pytest

from fieldwise_data import cli
from fieldwise_data.domain.field import Field, FieldStatus
from fieldwise_data.domain.period import DateRange
from fieldwise_data.domain.provenance import InfoType, Provenance
from fieldwise_data.pipeline import DataPipeline, RunStatus
from fieldwise_data.sources.base import DataSource, RawAsset
from fieldwise_data.storage.raw_store import RawStore
from fieldwise_data.storage.table_store import PROVENANCE_TABLE, TableStore

FIELD = Field("cascavel-br", "Cascavel", -24.86, -53.62, "br-parana", FieldStatus.CANDIDATE)
PERIOD = DateRange(date(2026, 1, 1), date(2026, 1, 3))


class FakeSource(DataSource):
    """Fonte de mentira: devolve 3 dias de dados, ou explode se eu mandar."""

    table = "fake_table"

    def __init__(self, name: str, broken: bool = False) -> None:
        self.name = name  # type: ignore[misc]
        self.broken = broken
        self.fetch_calls = 0

    def cache_key(self, field: Field, period: DateRange) -> str:
        return f"{field.id}.json"

    def fetch(self, field: Field, period: DateRange) -> RawAsset:
        self.fetch_calls += 1
        if self.broken:
            raise ConnectionError("servidor fora do ar")
        return RawAsset(
            self.name,
            self.cache_key(field, period),
            b"[1, 2, 3]",
            "u",
            datetime(2026, 11, 15, tzinfo=UTC),
            {},
        )

    def to_table(self, raw: RawAsset, field: Field) -> pd.DataFrame:
        return pd.DataFrame(
            {"field_id": field.id, "value": [1.0, 2.0, 3.0], "dataset_id": raw.dataset_id}
        )

    def provenance(self, raw: RawAsset) -> Provenance:
        return Provenance(
            raw.dataset_id,
            "fake",
            "p",
            "1",
            raw.url,
            raw.retrieved_at,
            "1 km",
            "diária",
            InfoType.UNKNOWN,
            "",
        )


def make_pipeline(tmp_path: Path, *sources: DataSource) -> DataPipeline:
    return DataPipeline(list(sources), RawStore(tmp_path / "raw"), TableStore(tmp_path / "proc"))


def test_a_broken_source_does_not_take_down_the_others(tmp_path: Path) -> None:
    broken, healthy = FakeSource("broken", broken=True), FakeSource("healthy")
    reports = make_pipeline(tmp_path, broken, healthy).run(FIELD, PERIOD)

    assert [r.status for r in reports] == [RunStatus.FAILED, RunStatus.OK]
    assert "servidor fora do ar" in reports[0].message
    assert reports[1].rows == 3
    assert len(TableStore(tmp_path / "proc").read("fake_table")) == 3


def test_second_run_uses_the_raw_cache_and_does_not_duplicate(tmp_path: Path) -> None:
    source = FakeSource("healthy")
    pipeline = make_pipeline(tmp_path, source)
    first = pipeline.run(FIELD, PERIOD)
    second = pipeline.run(FIELD, PERIOD)

    assert source.fetch_calls == 1
    assert (first[0].from_cache, second[0].from_cache) == (False, True)
    store = TableStore(tmp_path / "proc")
    assert len(store.read("fake_table")) == 3
    assert list(store.read(PROVENANCE_TABLE)["dataset_id"]) == ["healthy/cascavel-br.json"]


def test_without_cache_it_downloads_again(tmp_path: Path) -> None:
    source = FakeSource("healthy")
    pipeline = make_pipeline(tmp_path, source)
    pipeline.run(FIELD, PERIOD)
    pipeline.run(FIELD, PERIOD, use_cache=False)
    assert source.fetch_calls == 2


@pytest.fixture
def fake_sources(monkeypatch: pytest.MonkeyPatch) -> list[FakeSource]:
    sources = [FakeSource("broken", broken=True), FakeSource("healthy")]
    monkeypatch.setattr(cli, "default_sources", lambda: sources)
    return sources


def test_cli_list_fields(config_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert cli.main(["--config", str(config_path), "list-fields"]) == 0
    output = capsys.readouterr().out
    assert "cascavel-br" in output and "iowa-us" in output and "validado" in output


def test_cli_run_reports_failure_but_keeps_healthy_tables(
    config_path: Path,
    tmp_path: Path,
    fake_sources: list[FakeSource],
    capsys: pytest.CaptureFixture[str],
) -> None:
    args = ["--config", str(config_path), "--data-dir", str(tmp_path)]
    exit_code = cli.main([*args, "run", "--field", "cascavel-br"])

    assert exit_code == cli.EXIT_SOURCE_FAILED
    output = capsys.readouterr().out
    assert "broken" in output and "FALHOU" in output
    assert (tmp_path / "processed" / "fake_table.parquet").exists()
    assert (tmp_path / "fieldwise.duckdb").exists()

    assert cli.main([*args, "show", "--field", "cascavel-br"]) == 0
    assert "fake_table: 3 linhas" in capsys.readouterr().out


def test_cli_unknown_field_is_a_clear_error(
    config_path: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    args = ["--config", str(config_path), "--data-dir", str(tmp_path)]
    assert cli.main([*args, "run", "--field", "nope"]) == cli.EXIT_BAD_INPUT
    assert "nope" in capsys.readouterr().err


class InvalidBodySource(FakeSource):
    """Responde HTTP 200 com um corpo que não dá pra transformar em tabela."""

    def to_table(self, raw: RawAsset, field: Field) -> pd.DataFrame:
        raise ValueError("corpo inválido")


def test_invalid_answer_is_not_cached(tmp_path: Path) -> None:
    source = InvalidBodySource("flaky")
    pipeline = make_pipeline(tmp_path, source)
    first = pipeline.run(FIELD, PERIOD)
    second = pipeline.run(FIELD, PERIOD)

    assert first[0].status is RunStatus.FAILED
    assert source.fetch_calls == 2
    assert not RawStore(tmp_path / "raw").has("flaky", "cascavel-br.json")
    assert second[0].from_cache is False
