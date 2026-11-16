import json
import logging
from dataclasses import dataclass
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from fieldwise_engine.criteria.pest_break import PEST
from fieldwise_engine.criteria.soil_health import SOIL
from fieldwise_engine.criteria.thermal_risk import THERMAL
from fieldwise_engine.criteria.water_risk import WATER
from fieldwise_engine.domain.region import PestBreak, RegionProfile
from fieldwise_engine.domain.result import StrategyReport
from fieldwise_engine.domain.scenario import Priority, Scenario
from fieldwise_engine.engine import DecisionEngine, WindowScan
from fieldwise_engine.soil.water_capacity import WaterRetention

LOGGER = logging.getLogger(__name__)

FIELDS_INDEX = "fields.json"
DECIMALS = 3
PROVENANCE_TABLE = "proveniencia"
SOIL_MOISTURE_TABLE = "umidade_solo"
RELIEF_SUMMARY_TABLE = "relevo_resumo"
BARE_SOIL_TABLE = "solo_exposto_ano"
SMAP_ROOTZONE_COLUMN = "sm_rootzone"
NDVI_TABLE = "ndvi_talhao"
CLIMATE_TABLE = "clima_diario"
TERRAIN_COLUMNS = ("frost_prone_share", "steep_share", "mean_slope_pct")
PEST_LABEL = {PestBreak.FULL: "breaks", PestBreak.PARTIAL: "partial", PestBreak.NONE: "keeps"}
PEST_BY_SCORE = {1.0: PestBreak.FULL, 0.5: PestBreak.PARTIAL, 0.0: PestBreak.NONE}


@dataclass(frozen=True)
class ExportScenario:
    """Um cenário pré-calculado do app (o What If de clima)."""

    id: str
    label: dict[str, str]
    rain_factor: float
    temp_delta_c: float


EXPORT_SCENARIOS = (
    ExportScenario(
        "base", {"pt": "Clima normal", "en": "Normal climate", "es": "Clima normal"}, 1.0, 0.0
    ),
    ExportScenario(
        "dry", {"pt": "15% menos chuva", "en": "15% less rain", "es": "15% menos lluvia"}, 0.85, 0.0
    ),
    ExportScenario("hot", {"pt": "+2 °C", "en": "+2 °C", "es": "+2 °C"}, 1.0, 2.0),
)


class FieldExporter:
    """Gera o JSON do contrato motor → app (docs/sdd/05-app/contrato-dados.md)."""

    def __init__(
        self, engine: DecisionEngine, processed_dir: Path, today: date | None = None
    ) -> None:
        self.engine = engine
        self.processed_dir = processed_dir
        self.today = today or date.today()

    def export(self, field_id: str, out_dir: Path) -> Path:
        document = self.build(field_id)
        out_dir.mkdir(parents=True, exist_ok=True)
        path = out_dir / f"{field_id}.json"
        path.write_text(
            json.dumps(document, ensure_ascii=False, separators=(",", ":")), encoding="utf-8"
        )
        return path

    def write_index(self, field_ids: list[str], out_dir: Path) -> Path:
        index = []
        for field_id in field_ids:
            field = self.engine.fields.get(field_id)
            # O país é o último pedaço do nome no fields.toml ("Cidade, Estado, País").
            index.append(
                {"id": field.id, "name": field.name, "country": field.name.split(",")[-1].strip()}
            )
        out_dir.mkdir(parents=True, exist_ok=True)
        path = out_dir / FIELDS_INDEX
        path.write_text(json.dumps(index, ensure_ascii=False, indent=1), encoding="utf-8")
        return path

    def build(self, field_id: str) -> dict[str, Any]:
        prepared = self.engine.prepare(field_id)
        profile, field = prepared.profile, prepared.field
        default_harvest = self._default_harvest(profile)
        results: dict[str, Any] = {}
        harvest_dates: tuple[date, ...] = ()
        for spec in EXPORT_SCENARIOS:
            scenario = Scenario(default_harvest, spec.rain_factor, spec.temp_delta_c)
            results[spec.id] = {}
            for priority in Priority:
                scan = self.engine.scan(field_id, scenario, priority)
                harvest_dates = scan.harvest_dates
                results[spec.id][priority.value] = self._result(scan)
        decision = self.engine.decide(field_id, Scenario(default_harvest), Priority.RISK)
        document: dict[str, Any] = {
            "field": {
                "id": field.id,
                "name": field.name,
                "lat": field.lat,
                "lon": field.lon,
                "region": field.region,
                "status": field.status.value,
                "main_crop": profile.main_crops[0],
            },
            "generated_at": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "harvest_dates": [day.isoformat() for day in harvest_dates],
            "default_harvest_date": default_harvest.isoformat(),
            "options": [
                {
                    "id": option.id,
                    "name": {"pt": option.name, "en": option.name_en, "es": option.name_es},
                    "kind": option.kind,
                }
                for option in profile.window_options
            ],
            "scenarios": [
                {
                    "id": spec.id,
                    "label": spec.label,
                    "rain_factor": spec.rain_factor,
                    "temp_delta_c": spec.temp_delta_c,
                }
                for spec in EXPORT_SCENARIOS
            ],
            "priorities": [priority.value for priority in Priority],
            "results": results,
            "strategies": [self._strategy(profile, report) for report in decision.strategies],
            "data_sources": self._data_sources(field_id),
        }
        document.update(self._optional_sections(field_id, prepared.retention))
        return document

    def _default_harvest(self, profile: RegionProfile) -> date:
        """Uso a próxima safra cuja data padrão ainda não passou."""
        start_md = profile.harvest_window[0]
        year = self.today.year
        if profile.default_harvest.first_on_or_after(start_md.in_year(year)) < self.today:
            year += 1
        return profile.default_harvest.first_on_or_after(start_md.in_year(year))

    def _result(self, scan: WindowScan) -> dict[str, Any]:
        table = scan.table
        by_date: dict[str, Any] = {}
        for index, day in enumerate(scan.harvest_dates):
            by_date[day.isoformat()] = {
                option_id: self._option_cell(scan, option_id, index)
                for option_id in table.option_ids
            }
        bands = [
            {"from": band.start.isoformat(), "to": band.end.isoformat(), "best": band.leader_id}
            for band in scan.bands
        ]
        return {"bands": bands, "by_date": by_date}

    @staticmethod
    def _option_cell(scan: WindowScan, option_id: str, index: int) -> dict[str, Any]:
        table, scores = scan.table, scan.evaluation[option_id]
        row = table.row(option_id)
        years = scores[WATER].years
        water_events = scores[WATER].events
        thermal_events = scores[THERMAL].events
        details = scores[THERMAL].details
        frost_like = details["frost_years"][index] + details["establishment_failure_years"][index]
        kind = "heat" if details["heat_years"][index] > frost_like else "frost"
        water_years = int(water_events[index]) if water_events is not None else 0
        thermal_years = int(thermal_events[index]) if thermal_events is not None else 0
        pest = PEST_BY_SCORE[float(scores[PEST].values[index])]
        return {
            "score": _round(table.totals[row, index]),
            "water_risk": {"p": _round(water_years / years), "years": water_years, "of": years},
            "thermal_risk": {
                "p": _round(thermal_years / years),
                "years": thermal_years,
                "of": years,
                "kind": kind,
            },
            "soil": _round(scores[SOIL].values[index]),
            "pest": PEST_LABEL[pest],
            "income": _round(table.criteria["income"][row, index]),
        }

    @staticmethod
    def _strategy(profile: RegionProfile, report: StrategyReport) -> dict[str, Any]:
        strategy = next(s for s in profile.strategies if s.id == report.strategy_id)
        return {
            "id": strategy.id,
            "is_current": strategy.is_current,
            "name": {"pt": strategy.name, "en": strategy.name_en, "es": strategy.name_es},
            "sequence": list(strategy.sequence),
            "why": " ".join(message.text for message in report.why_suggested),
            "evidence": [
                {
                    "text": f"{item.label}: {item.display}",
                    "info_type": item.info_type.value,
                    "source": item.source,
                }
                for item in report.evidence
            ],
            "benefits": [message.text for message in report.benefits],
            "gaps": [message.text for message in report.information_gaps],
            "risks": [message.text for message in report.local_review_risks],
        }

    def _data_sources(self, field_id: str) -> list[dict[str, Any]]:
        table = self._read(PROVENANCE_TABLE)
        if table is None:
            return []
        rows = table[table["dataset_id"].str.contains(field_id, regex=False)]
        columns = ["source", "product", "version", "spatial_res", "temporal_res", "info_type"]
        return [{c: str(row[c]) for c in columns} for _, row in rows.iterrows()]

    def _optional_sections(self, field_id: str, retention: WaterRetention) -> dict[str, Any]:
        """Só entra o que tem tabela de verdade no data/processed."""
        sections: dict[str, Any] = {}
        for name, section in (
            ("soil_now", self._soil_now(field_id, retention)),
            ("terrain", self._terrain(field_id)),
            ("field_memory", self._field_memory(field_id)),
        ):
            if section:
                sections[name] = section
        return sections

    def _terrain(self, field_id: str) -> dict[str, Any] | None:
        summary = self._field_rows(RELIEF_SUMMARY_TABLE, field_id)
        if summary is None or not set(TERRAIN_COLUMNS) <= set(summary.columns):
            return None
        first = summary.iloc[0]
        return {column: _round(first[column]) for column in TERRAIN_COLUMNS}

    def _field_memory(self, field_id: str) -> dict[str, Any] | None:
        ndvi = self._field_rows(NDVI_TABLE, field_id)
        if ndvi is None or not {"date", "ndvi"} <= set(ndvi.columns):
            return None
        source = ndvi["source"] if "source" in ndvi.columns else pd.Series("NDVI", index=ndvi.index)
        return {
            "bare_days_by_year": self._bare_days_by_year(field_id),
            "ndvi": [
                {"date": str(pd.Timestamp(d).date()), "ndvi": _round(v), "source": str(s)}
                for d, v, s in zip(ndvi["date"], ndvi["ndvi"], source, strict=True)
                if pd.notna(v)
            ],
        }

    def _bare_days_by_year(self, field_id: str) -> dict[str, int]:
        bare = self._field_rows(BARE_SOIL_TABLE, field_id)
        if bare is None or not {"year", "bare_days"} <= set(bare.columns):
            return {}
        return {
            str(int(row.year)): int(row.bare_days) for row in bare.sort_values("year").itertuples()
        }

    def _soil_now(self, field_id: str, retention: WaterRetention) -> dict[str, Any] | None:
        smap = self._field_rows(SOIL_MOISTURE_TABLE, field_id)
        if smap is not None and SMAP_ROOTZONE_COLUMN in smap.columns:
            valid = smap.dropna(subset=[SMAP_ROOTZONE_COLUMN])
            if len(valid):
                last = valid.sort_values("date").iloc[-1]
                return {
                    # O SMAP vem em m³/m³; aqui eu divido pela saturação do solo pra virar 0–1.
                    "rootzone_wetness": _round(retention.wetness_of(last[SMAP_ROOTZONE_COLUMN])),
                    "date": str(pd.Timestamp(last["date"]).date()),
                    "source": "SMAP L4 · 9 km",
                    "info_type": "estimated",
                }
        climate = self._field_rows(CLIMATE_TABLE, field_id)
        if climate is None:
            return None
        last = climate.dropna(subset=["soil_wetness_root"]).sort_values("date").iloc[-1]
        return {
            "rootzone_wetness": _round(last["soil_wetness_root"]),
            "date": str(pd.Timestamp(last["date"]).date()),
            "source": "NASA POWER GWETROOT · ~55 km (plano B do SMAP)",
            "info_type": "estimated",
        }

    def _field_rows(self, table: str, field_id: str) -> pd.DataFrame | None:
        frame = self._read(table)
        if frame is None or "field_id" not in frame.columns:
            return None
        rows = frame[frame["field_id"] == field_id]
        return None if rows.empty else rows

    def _read(self, table: str) -> pd.DataFrame | None:
        path = self.processed_dir / f"{table}.parquet"
        if not path.exists():
            return None
        return pd.read_parquet(path)


def _round(value: object) -> float:
    return round(float(np.asarray(value)), DECIMALS)
