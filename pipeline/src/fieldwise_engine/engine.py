from collections.abc import Mapping
from dataclasses import dataclass
from datetime import date
from pathlib import Path

import numpy as np

from fieldwise_data.config import FieldCatalog
from fieldwise_data.domain.field import Field
from fieldwise_data.domain.provenance import InfoType
from fieldwise_engine.climate.ensemble import ClimateEnsemble
from fieldwise_engine.climate.reference_et import ReferenceET
from fieldwise_engine.config import CONFIG_DIR, CropCatalog, RegionCatalog
from fieldwise_engine.criteria.base import Criterion, CriterionScore, IntArray, OptionContext
from fieldwise_engine.criteria.income import IncomeCriterion
from fieldwise_engine.criteria.pest_break import PestBreakCriterion
from fieldwise_engine.criteria.soil_health import SoilHealthCriterion
from fieldwise_engine.criteria.thermal_risk import ThermalRiskCriterion
from fieldwise_engine.criteria.water_risk import WaterRiskCriterion
from fieldwise_engine.data.field_data import FieldData, ParquetFieldData
from fieldwise_engine.decision.explainer import ExplanationContext, StrategyExplainer, format_date
from fieldwise_engine.decision.scorer import ScoreTable, WeightedScorer
from fieldwise_engine.decision.tipping_point import TippingPointFinder
from fieldwise_engine.domain.region import MonthDay, RegionProfile
from fieldwise_engine.domain.result import (
    DecisionResult,
    Message,
    OptionScore,
    StrategyReport,
    TippingBand,
)
from fieldwise_engine.domain.scenario import Constraints, Priority, Scenario
from fieldwise_engine.soil.water_capacity import SoilWaterCapacity, WaterRetention

FIELDS_FILE = CONFIG_DIR / "fields.toml"
DEFAULT_DATA_DIR = CONFIG_DIR.parents[1] / "data"
# Um ano não bissexto de referência só pra contar dias entre datas do perfil.
OFFSET_REFERENCE_YEAR = 2001
CM_PER_M = 100.0
NO_CONSTRAINTS = Constraints()
SOIL_SOURCE = "SoilGrids 2.0 (250 m) + Saxton & Rawls (2006)"

ClimateKey = tuple[float, float]
Evaluation = dict[str, dict[str, CriterionScore]]


@dataclass(frozen=True, eq=False)
class PreparedField:
    """O que eu pré-calculo uma vez por talhão: ensemble com ETo, solo e a grade de datas."""

    field: Field
    profile: RegionProfile
    ensemble: ClimateEnsemble
    retention: WaterRetention
    harvest_offsets: IntArray
    horizon_end_offset: int

    def season_year(self, harvest: date) -> int:
        start = self.profile.harvest_window[0].in_year(harvest.year)
        return harvest.year if harvest >= start else harvest.year - 1


@dataclass(frozen=True, eq=False)
class WindowScan:
    """O resultado bruto da varredura da janela (o export usa direto)."""

    prepared: PreparedField
    evaluation: Evaluation
    table: ScoreTable
    harvest_dates: tuple[date, ...]
    bands: tuple[TippingBand, ...]


class DecisionEngine:
    """A porta única do motor (Facade): talhão + cenário + prioridade → DecisionResult."""

    def __init__(
        self,
        fields: FieldCatalog,
        crops: CropCatalog,
        regions: RegionCatalog,
        field_data: FieldData,
    ) -> None:
        self.fields = fields
        self.crops = crops
        self.regions = regions
        self.field_data = field_data
        self.scorer = WeightedScorer()
        self.finder = TippingPointFinder()
        self.explainer = StrategyExplainer()
        self._prepared: dict[str, PreparedField] = {}
        self._evaluations: dict[tuple[str, ClimateKey, tuple[str, ...]], Evaluation] = {}

    @classmethod
    def default(cls, data_dir: Path = DEFAULT_DATA_DIR) -> "DecisionEngine":
        return cls(
            FieldCatalog.load(FIELDS_FILE),
            CropCatalog.load(),
            RegionCatalog.load(),
            ParquetFieldData(data_dir / "processed"),
        )

    def decide(
        self,
        field_id: str,
        scenario: Scenario,
        priority: Priority = Priority.RISK,
        constraints: Constraints = NO_CONSTRAINTS,
    ) -> DecisionResult:
        scan = self.scan(field_id, scenario, priority, constraints)
        prepared, evaluation, table, bands = scan.prepared, scan.evaluation, scan.table, scan.bands
        profile = prepared.profile
        index = self._date_index(prepared, scenario.harvest_date)
        leader_id = table.option_ids[int(np.argmax(table.totals[:, index]))]
        current_option = profile.current_strategy.window_option
        current_until = self.finder.best_until(bands, current_option, scenario.harvest_date)
        return DecisionResult(
            field_id=field_id,
            region_id=profile.id,
            scenario=scenario,
            priority=priority,
            info_type=InfoType.ESTIMATED,
            years=prepared.ensemble.n_years,
            leader_id=leader_id,
            headline=self._headline(bands, scenario.harvest_date),
            bands=bands,
            current_plan_best_until=current_until,
            option_scores=self._option_scores(prepared, table, index, scenario),
            strategies=self._strategies(
                prepared, evaluation, table, index, scenario, priority, bands
            ),
            notes=self._notes(prepared, scenario),
        )

    def scan(
        self,
        field_id: str,
        scenario: Scenario,
        priority: Priority = Priority.RISK,
        constraints: Constraints = NO_CONSTRAINTS,
    ) -> "WindowScan":
        """A janela inteira de uma vez: critérios, scores e faixas para todas as datas."""
        prepared = self.prepare(field_id)
        profile = prepared.profile
        self._date_index(prepared, scenario.harvest_date)
        options = self._allowed_options(profile, constraints)
        evaluation = self._evaluate(prepared, scenario, options)
        # O corte de risco vale só para a prioridade renda (nas outras o risco já pesa).
        cap = profile.thresholds.max_event_risk if priority is Priority.INCOME else None
        table = self.scorer.score(evaluation, profile.priority_weights[priority], cap)
        harvest_dates = self._harvest_dates(prepared, scenario.harvest_date)
        bands = self.finder.find(table, harvest_dates, lambda oid: profile.option(oid).name)
        return WindowScan(prepared, evaluation, table, tuple(harvest_dates), bands)

    def prepare(self, field_id: str) -> PreparedField:
        """Carrego o talhão uma vez e guardo: o What If só reaproveita."""
        if field_id not in self._prepared:
            self._prepared[field_id] = self._build_prepared(field_id)
        return self._prepared[field_id]

    def _build_prepared(self, field_id: str) -> PreparedField:
        field = self.fields.get(field_id)
        profile = self.regions.get(field.region)
        start = profile.harvest_window[0]
        harvest_end = _offset(start, profile.harvest_window[1])
        harvest_offsets = np.arange(harvest_end + 1, dtype=np.int64)
        horizon_end = _offset(start, profile.next_main_sowing)
        longest = max(
            int(self._sowing_offsets(profile, option.id, harvest_offsets).max())
            + self.crops.get(option.crop_id).cycle_days
            for option in profile.window_options
        )
        layers = self.field_data.soil_layers(field_id)
        max_root_m = max(self.crops.get(o.crop_id).root_depth_max_m for o in profile.window_options)
        retention = SoilWaterCapacity.for_profile(layers, max_root_m * CM_PER_M)
        ensemble = ClimateEnsemble.from_daily(
            self.field_data.climate(field_id),
            start,
            max(longest, horizon_end) + 1,
            ReferenceET(field.lat, profile.default_elevation_m),
            self.field_data.soil_moisture(field_id),
        )
        return PreparedField(field, profile, ensemble, retention, harvest_offsets, horizon_end)

    def _evaluate(
        self, prepared: PreparedField, scenario: Scenario, options: tuple[str, ...]
    ) -> Evaluation:
        """Critérios de todas as opções em todas as datas. Fica em cache por cenário de clima."""
        key = (prepared.field.id, scenario.climate_key, options)
        if key not in self._evaluations:
            ensemble = prepared.ensemble.apply(scenario)
            criteria = self._criteria(prepared)
            evaluation: Evaluation = {}
            for option_id in options:
                context = self._context(prepared, option_id)
                scores: dict[str, CriterionScore] = {}
                for criterion in criteria:
                    scores[criterion.name] = criterion.evaluate(context, ensemble, scores)
                evaluation[option_id] = scores
            self._evaluations[key] = evaluation
        return self._evaluations[key]

    def _criteria(self, prepared: PreparedField) -> tuple[Criterion, ...]:
        profile = prepared.profile
        thresholds = profile.thresholds
        return (
            WaterRiskCriterion(prepared.retention, thresholds.severe_water_ratio, SOIL_SOURCE),
            ThermalRiskCriterion(),
            SoilHealthCriterion(thresholds.erosive_rain_mm),
            PestBreakCriterion(profile.key_pest),
            IncomeCriterion(thresholds.failure_loss_fraction, profile.currency),
        )

    def _context(self, prepared: PreparedField, option_id: str) -> OptionContext:
        option = prepared.profile.option(option_id)
        return OptionContext(
            option=option,
            crop=self.crops.get(option.crop_id),
            harvest_offsets=prepared.harvest_offsets,
            sowing_offsets=self._sowing_offsets(
                prepared.profile, option_id, prepared.harvest_offsets
            ),
            horizon_end_offset=prepared.horizon_end_offset,
        )

    @staticmethod
    def _sowing_offsets(profile: RegionProfile, option_id: str, harvest: IntArray) -> IntArray:
        """Semeio N dias depois da colheita, mas nunca antes da data mínima da opção."""
        sowing = harvest + profile.sowing_lag_days
        earliest = profile.option(option_id).earliest_sowing
        if earliest is not None:
            sowing = np.maximum(sowing, _offset(profile.harvest_window[0], earliest))
        return sowing

    @staticmethod
    def _allowed_options(profile: RegionProfile, constraints: Constraints) -> tuple[str, ...]:
        allowed = tuple(
            option.id
            for option in profile.window_options
            if constraints.allows(option.id, option.requires)
        )
        if not allowed:
            raise ValueError("As restrições tiraram todas as opções da janela.")
        return allowed

    @staticmethod
    def _date_index(prepared: PreparedField, harvest: date) -> int:
        offset = prepared.ensemble.offset_of(harvest)
        window = prepared.profile.harvest_window
        if not 0 <= offset < len(prepared.harvest_offsets):
            raise ValueError(
                f"A colheita {harvest:%d/%m} está fora da janela do perfil "
                f"{prepared.profile.id} ({window[0]} a {window[1]})."
            )
        return offset

    @staticmethod
    def _harvest_dates(prepared: PreparedField, harvest: date) -> list[date]:
        year = prepared.season_year(harvest)
        return [prepared.ensemble.date_for(year, int(o)) for o in prepared.harvest_offsets]

    def _option_scores(
        self, prepared: PreparedField, table: ScoreTable, index: int, scenario: Scenario
    ) -> tuple[OptionScore, ...]:
        year = prepared.season_year(scenario.harvest_date)
        rows = []
        for option_id in table.option_ids:
            row = table.row(option_id)
            sowing = self._sowing_offsets(prepared.profile, option_id, prepared.harvest_offsets)
            rows.append(
                OptionScore(
                    option_id=option_id,
                    name=prepared.profile.option(option_id).name,
                    sowing_date=prepared.ensemble.date_for(year, int(sowing[index])),
                    total=round(float(table.totals[row, index]), 3),
                    criteria={k: round(float(v[row, index]), 3) for k, v in table.criteria.items()},
                )
            )
        return tuple(sorted(rows, key=lambda score: -score.total))

    def _strategies(
        self,
        prepared: PreparedField,
        evaluation: Mapping[str, Mapping[str, CriterionScore]],
        table: ScoreTable,
        index: int,
        scenario: Scenario,
        priority: Priority,
        bands: tuple,
    ) -> tuple[StrategyReport, ...]:
        profile = prepared.profile
        totals = {oid: float(table.totals[table.row(oid), index]) for oid in table.option_ids}
        ranking = sorted(totals, key=lambda oid: -totals[oid])
        year = prepared.season_year(scenario.harvest_date)
        reports = []
        for strategy in profile.strategies:
            option_id = strategy.window_option
            if option_id not in totals:
                continue
            sowing = self._sowing_offsets(profile, option_id, prepared.harvest_offsets)[index]
            context = ExplanationContext(
                profile=profile,
                scenario=scenario,
                priority=priority,
                sowing_date=prepared.ensemble.date_for(year, int(sowing)),
                best_until=self.finder.best_until(bands, option_id, scenario.harvest_date),
                has_measured_moisture=bool(np.isfinite(prepared.ensemble.measured_moisture).any()),
                soil_source=SOIL_SOURCE,
            )
            reports.append(
                self.explainer.explain(
                    strategy,
                    profile.option(option_id),
                    self.crops.get(profile.option(option_id).crop_id),
                    evaluation[option_id],
                    index,
                    totals[option_id],
                    ranking.index(option_id) + 1,
                    context,
                )
            )
        return tuple(sorted(reports, key=lambda report: report.rank))

    @staticmethod
    def _headline(bands: tuple, harvest: date) -> Message:
        position = next(i for i, band in enumerate(bands) if band.start <= harvest <= band.end)
        band = bands[position]
        if position + 1 < len(bands):
            following = bands[position + 1]
            return Message(
                "headline.until",
                f"Colhendo até {format_date(band.end)}, plante {band.leader_name}. "
                f"Depois disso, {following.leader_name}.",
            )
        return Message(
            "headline.whole_window",
            f"Colhendo em {format_date(harvest)}, a melhor opção é {band.leader_name} "
            f"até o fim da janela ({format_date(band.end)}).",
        )

    @staticmethod
    def _notes(prepared: PreparedField, scenario: Scenario) -> tuple[Message, ...]:
        ensemble = prepared.ensemble
        notes = [
            Message(
                "note.years",
                f"Probabilidades = fração de {ensemble.n_years} anos históricos "
                f"({ensemble.years[0]}–{ensemble.years[-1]}).",
            ),
            Message("note.moisture", f"Umidade inicial: {ensemble.moisture_source}."),
            Message(
                "note.elevation",
                f"Altitude para a ETo: {prepared.profile.default_elevation_m:.0f} m "
                "(padrão do perfil).",
            ),
            Message("note.decision_support", "É apoio à decisão, não promessa de produtividade."),
        ]
        if scenario.is_hypothesis:
            notes.append(Message("note.hypothesis", "Cenário What If: resultado é hipótese."))
        return tuple(notes)


def _offset(start: MonthDay, day: MonthDay) -> int:
    """Dias entre duas datas do perfil, contando a partir de `start`."""
    begin = start.in_year(OFFSET_REFERENCE_YEAR)
    return (day.first_on_or_after(begin) - begin).days
