import argparse
import logging
import sys
from collections.abc import Sequence
from datetime import date
from pathlib import Path

from fieldwise_data.config import FieldCatalog, UnknownFieldError
from fieldwise_data.derived import build_derived_tables
from fieldwise_data.domain.field import Field
from fieldwise_data.domain.period import DateRange
from fieldwise_data.pipeline import DataPipeline, RunStatus
from fieldwise_data.sources.registry import default_sources
from fieldwise_data.storage.raw_store import RawStore
from fieldwise_data.storage.table_store import PROVENANCE_TABLE, TableStore
from fieldwise_data.storage.warehouse import Warehouse

PIPELINE_DIR = Path(__file__).resolve().parents[2]
DEFAULT_CONFIG = PIPELINE_DIR / "config" / "fields.toml"
DEFAULT_DATA_DIR = PIPELINE_DIR.parent / "data"
DUCKDB_FILE = "fieldwise.duckdb"
RAW_DIR = "raw"
PROCESSED_DIR = "processed"
SAMPLE_ROWS = 3

EXIT_OK = 0
EXIT_SOURCE_FAILED = 1
EXIT_BAD_INPUT = 2


class DataLayout:
    """Onde cada coisa mora dentro da pasta de dados."""

    def __init__(self, root: Path) -> None:
        self.raw = RawStore(root / RAW_DIR)
        self.tables = TableStore(root / PROCESSED_DIR)
        self.warehouse = Warehouse(root / DUCKDB_FILE, root / PROCESSED_DIR)


def main(argv: Sequence[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
    _use_utf8_output()
    try:
        catalog = FieldCatalog.load(args.config)
        if args.command == "list-fields":
            return _list_fields(catalog)
        field = catalog.get(args.field)
        period = _period(args) if args.command == "run" else None
    except (UnknownFieldError, ValueError, FileNotFoundError) as error:
        print(f"Erro: {error}", file=sys.stderr)
        return EXIT_BAD_INPUT
    layout = DataLayout(args.data_dir)
    if period is not None:
        return _run(field, layout, period, use_cache=not args.no_cache)
    return _show(field, layout)


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="fieldwise-data", description="Baixa e organiza os dados de um talhão."
    )
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG, help="fields.toml")
    parser.add_argument("--data-dir", type=Path, default=DEFAULT_DATA_DIR, help="pasta data/")
    commands = parser.add_subparsers(dest="command", required=True)

    run = commands.add_parser("run", help="recria as tabelas de um talhão")
    run.add_argument("--field", required=True, help="id do talhão (veja list-fields)")
    run.add_argument("--no-cache", action="store_true", help="baixa o bruto de novo")
    run.add_argument("--start", type=date.fromisoformat, help="início do clima (AAAA-MM-DD)")
    run.add_argument("--end", type=date.fromisoformat, help="fim do clima (AAAA-MM-DD)")

    commands.add_parser("list-fields", help="lista os talhões do config")
    show = commands.add_parser("show", help="mostra as tabelas de um talhão")
    show.add_argument("--field", required=True, help="id do talhão")
    return parser


def _period(args: argparse.Namespace) -> DateRange:
    default = DateRange.climate_default()
    return DateRange(args.start or default.start, args.end or default.end)


def _list_fields(catalog: FieldCatalog) -> int:
    for field in catalog.all():
        print(
            f"{field.id:<14} {field.status:<10} {field.lat:>8.4f} {field.lon:>9.4f}  "
            f"{field.region:<12} {field.name}"
        )
    return EXIT_OK


def _run(field: Field, layout: DataLayout, period: DateRange, use_cache: bool) -> int:
    pipeline = DataPipeline(default_sources(), layout.raw, layout.tables)
    reports = pipeline.run(field, period, use_cache=use_cache)
    derived = build_derived_tables(field, layout.tables)
    layout.warehouse.refresh_views()
    for report in reports:
        status = "OK" if report.status is RunStatus.OK else "FALHOU"
        print(
            f"{report.source:<12} → {report.table:<14} {status:<7} "
            f"{report.rows:>6} linhas  ({report.message})"
        )
    for report in derived:
        print(f"{'calculado':<12} → {report.table:<14} OK      {report.rows:>6} linhas")
    failed = any(report.status is RunStatus.FAILED for report in reports)
    return EXIT_SOURCE_FAILED if failed else EXIT_OK


def _show(field: Field, layout: DataLayout) -> int:
    tables = [t for t in layout.warehouse.refresh_views() if t != PROVENANCE_TABLE]
    for table in tables:
        rows = layout.warehouse.query(f'SELECT * FROM "{table}" WHERE field_id = ?', [field.id])
        print(f"\n{table}: {len(rows)} linhas")
        print(rows.head(SAMPLE_ROWS).to_string(index=False))
        if len(rows):
            ids = sorted(set(rows["dataset_id"]))
            placeholders = ", ".join("?" for _ in ids)
            provenance = layout.warehouse.query(
                f"SELECT * FROM {PROVENANCE_TABLE} WHERE dataset_id IN ({placeholders})", ids
            )
            print("proveniência:")
            print(provenance.T.to_string(header=False))
    return EXIT_OK


def _use_utf8_output() -> None:
    # No console do Windows o padrão não é UTF-8, e aí o "°" e o "³" quebram.
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure is not None:
            reconfigure(encoding="utf-8")


if __name__ == "__main__":
    sys.exit(main())
