import argparse
import json
import sys
import time
from collections.abc import Sequence
from dataclasses import asdict
from datetime import date, datetime
from enum import Enum
from pathlib import Path

from fieldwise_data.config import UnknownFieldError
from fieldwise_engine.config import ConfigError
from fieldwise_engine.data.field_data import FieldDataError
from fieldwise_engine.decision.explainer import format_date
from fieldwise_engine.domain.result import DecisionResult
from fieldwise_engine.domain.scenario import Constraints, Priority, Scenario
from fieldwise_engine.engine import DEFAULT_DATA_DIR, DecisionEngine
from fieldwise_engine.export import FIELDS_INDEX, FieldExporter

EXIT_OK = 0
EXIT_BAD_INPUT = 2
PERCENT = 100
DEFAULT_EXPORT_DIR = DEFAULT_DATA_DIR.parent / "app" / "public" / "data"


def main(argv: Sequence[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    _use_utf8_output()
    started = time.perf_counter()
    if args.command == "export":
        return _export(args)
    try:
        engine = DecisionEngine.default(args.data_dir)
        scenario = Scenario(_parse_harvest(args.harvest), args.rain_factor, args.temp_delta)
        constraints = Constraints(frozenset(args.exclude), frozenset(args.without))
        result = engine.decide(args.field, scenario, Priority(args.priority), constraints)
    except (UnknownFieldError, ConfigError, FieldDataError, ValueError) as error:
        print(f"Erro: {error}", file=sys.stderr)
        return EXIT_BAD_INPUT
    elapsed = time.perf_counter() - started
    if args.json:
        print(json.dumps(asdict(result), default=_json_default, ensure_ascii=False, indent=2))
    else:
        print(render_text(result, elapsed))
    return EXIT_OK


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="fieldwise-engine", description="Motor de decisão do FIELDWISE (Ponto de Virada)."
    )
    sub = parser.add_subparsers(dest="command", required=True)
    decide = sub.add_parser("decide", help="Ponto de Virada e estratégias de um talhão")
    decide.add_argument("--field", required=True, help="id do talhão (fields.toml)")
    decide.add_argument("--harvest", required=True, help="data de colheita AAAA-MM-DD")
    decide.add_argument("--priority", choices=[p.value for p in Priority], default="risk")
    decide.add_argument("--rain-factor", type=float, default=1.0, help="What If: chuva × fator")
    decide.add_argument("--temp-delta", type=float, default=0.0, help="What If: temperatura + °C")
    decide.add_argument("--exclude", nargs="*", default=[], help="opções que o produtor não quer")
    decide.add_argument(
        "--without", nargs="*", default=[], help="recursos que faltam (ex.: small_grain_drill)"
    )
    decide.add_argument("--data-dir", type=Path, default=DEFAULT_DATA_DIR)
    decide.add_argument("--json", action="store_true", help="saída em JSON")
    export = sub.add_parser("export", help="JSON do app (contrato docs/sdd/05-app)")
    target = export.add_mutually_exclusive_group(required=True)
    target.add_argument("--field", help="id do talhão (fields.toml)")
    target.add_argument("--all", action="store_true", help="todos os talhões do fields.toml")
    export.add_argument("--out", type=Path, default=DEFAULT_EXPORT_DIR)
    export.add_argument("--data-dir", type=Path, default=DEFAULT_DATA_DIR)
    return parser


def _export(args: argparse.Namespace) -> int:
    try:
        engine = DecisionEngine.default(args.data_dir)
        exporter = FieldExporter(engine, args.data_dir / "processed")
        field_ids = [f.id for f in engine.fields.all()] if args.all else [args.field]
        for field_id in field_ids:
            started = time.perf_counter()
            path = exporter.export(field_id, args.out)
            print(f"{field_id}: {path} ({time.perf_counter() - started:.1f} s)")
        print(f"índice: {exporter.write_index(_indexed_ids(args.out, field_ids), args.out)}")
    except (UnknownFieldError, ConfigError, FieldDataError, ValueError) as error:
        print(f"Erro: {error}", file=sys.stderr)
        return EXIT_BAD_INPUT
    return EXIT_OK


def _indexed_ids(out_dir: Path, exported: list[str]) -> list[str]:
    """O índice lista todo talhão que já tem JSON na pasta, não só o desta rodada."""
    existing = {p.stem for p in out_dir.glob("*.json") if p.name != FIELDS_INDEX}
    return sorted(existing | set(exported))


def _parse_harvest(text: str) -> date:
    try:
        return date.fromisoformat(text)
    except ValueError as error:
        raise ValueError(f"Data de colheita inválida: {text!r} (use AAAA-MM-DD).") from error


def render_text(result: DecisionResult, elapsed_s: float) -> str:
    lines = [
        f"FIELDWISE · {result.field_id} ({result.region_id})"
        f" · colheita {result.scenario.harvest_date}"
        f" · prioridade {result.priority.value} · {result.years} anos",
        "",
        f">> {result.headline.text}",
        "",
        "Ponto de Virada (líder por data de colheita):",
    ]
    for band in result.bands:
        lines.append(
            f"  {format_date(band.start)}–{format_date(band.end)}: {band.leader_name}"
            f" (margem mín. {band.min_margin:.3f})"
        )
    until = result.current_plan_best_until
    lines.append(
        f"Plano atual continua o melhor até: {format_date(until) if until else 'já não é o melhor'}"
    )
    lines += ["", "Estratégias:"]
    for report in result.strategies:
        evidence = {item.key: item.display for item in report.evidence}
        lines.append(
            f"  {report.rank}. {report.name} · nota {report.score:.2f} · semeadura "
            f"{evidence['evidence.sowing_date']} · déficit {evidence['evidence.water_deficit']}"
            f" · térmico {evidence['evidence.thermal_event']}"
            f" · solo {evidence['evidence.soil_index']}"
        )
        lines.append(f"     por quê: {' '.join(m.text for m in report.why_suggested)}")
        lines.append(f"     benefícios: {'; '.join(m.text for m in report.benefits) or '—'}")
        lines.append(
            f"     revisar no local: {'; '.join(m.text for m in report.local_review_risks)}"
        )
    lines += ["", *(f"* {note.text}" for note in result.notes), f"* Tempo: {elapsed_s:.2f} s"]
    return "\n".join(lines)


def _json_default(value: object) -> object:
    if isinstance(value, (date, datetime)):
        return value.isoformat()
    if isinstance(value, Enum):
        return value.value
    if isinstance(value, frozenset):
        return sorted(value)
    raise TypeError(f"Não sei serializar {type(value).__name__}.")


def _use_utf8_output() -> None:
    # No Windows o console vem em cp1252; eu troco pra UTF-8 pra acento e ícone não quebrarem.
    reconfigure = getattr(sys.stdout, "reconfigure", None)
    if reconfigure is not None:
        reconfigure(encoding="utf-8")


if __name__ == "__main__":
    sys.exit(main())
