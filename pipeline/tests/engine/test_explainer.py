from dataclasses import replace
from datetime import date

from engine_helpers import flat_ensemble, option_context

from fieldwise_engine.climate.ensemble import ClimateEnsemble
from fieldwise_engine.config import CropCatalog, RegionCatalog
from fieldwise_engine.criteria.base import CriterionScore
from fieldwise_engine.criteria.income import IncomeCriterion
from fieldwise_engine.criteria.pest_break import PestBreakCriterion
from fieldwise_engine.criteria.soil_health import SoilHealthCriterion
from fieldwise_engine.criteria.thermal_risk import ThermalRiskCriterion
from fieldwise_engine.criteria.water_risk import WaterRiskCriterion
from fieldwise_engine.decision.explainer import ExplanationContext, StrategyExplainer
from fieldwise_engine.domain.result import StrategyReport
from fieldwise_engine.domain.scenario import Priority, Scenario
from fieldwise_engine.soil.water_capacity import SoilWaterCapacity

REGION = "br-parana"


def explain(
    regions: RegionCatalog,
    crops: CropCatalog,
    ensemble: ClimateEnsemble,
    rank: int,
    scenario: Scenario,
) -> StrategyReport:
    profile = regions.get(REGION)
    context = option_context(regions, crops, REGION, "corn_safrinha", [0])
    criteria = (
        WaterRiskCriterion(SoilWaterCapacity.for_texture(40, 20, 2.5), 0.6, "teste"),
        ThermalRiskCriterion(),
        SoilHealthCriterion(12.7),
        PestBreakCriterion(profile.key_pest),
        IncomeCriterion(0.5, "R$"),
    )
    scores: dict[str, CriterionScore] = {}
    for criterion in criteria:
        scores[criterion.name] = criterion.evaluate(context, ensemble, scores)
    explanation = ExplanationContext(
        profile=profile,
        scenario=scenario,
        priority=Priority.INCOME,
        sowing_date=date(2027, 3, 7),
        best_until=date(2027, 3, 15) if rank == 1 else None,
        has_measured_moisture=False,
        soil_source="teste",
    )
    return StrategyExplainer().explain(
        profile.current_strategy, context.option, context.crop, scores, 0, 0.7, rank, explanation
    )


def keys(messages: tuple) -> set[str]:  # type: ignore[type-arg]
    return {message.key for message in messages}


def test_leader_with_low_risk(regions: RegionCatalog, crops: CropCatalog) -> None:
    report = explain(regions, crops, flat_ensemble(), 1, Scenario(date(2027, 3, 5)))
    assert {"why.leader", "why.current", "why.until"} <= keys(report.why_suggested)
    assert {"benefit.low_risk", "benefit.income", "benefit.residue"} <= keys(report.benefits)
    assert "gap.soil_moisture" in keys(report.information_gaps)
    assert "risk.thermal" not in keys(report.local_review_risks)
    assert report.local_review_risks  # sempre traz os avisos do perfil


def test_frosty_years_become_a_local_review_risk(
    regions: RegionCatalog, crops: CropCatalog
) -> None:
    ensemble = flat_ensemble(n_years=4)
    tmin = ensemble.tmin.copy()
    tmin[:3, 2 + 90] = -2.0
    scenario = Scenario(date(2027, 3, 5), temp_delta_c=-1.0)
    report = explain(regions, crops, replace(ensemble, tmin=tmin), 3, scenario)
    assert "why.rank" in keys(report.why_suggested)
    assert "risk.thermal" in keys(report.local_review_risks)
    assert "gap.hypothesis" in keys(report.information_gaps)
    thermal = next(e for e in report.evidence if e.key == "evidence.thermal_event")
    assert thermal.display.startswith("75% (3 de 4 anos)")
    assert "geada 3" in thermal.label
