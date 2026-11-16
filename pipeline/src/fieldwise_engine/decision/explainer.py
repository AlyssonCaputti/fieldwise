from collections.abc import Mapping
from dataclasses import dataclass
from datetime import date

from fieldwise_data.domain.provenance import InfoType
from fieldwise_engine.criteria.base import CriterionScore
from fieldwise_engine.criteria.income import INCOME
from fieldwise_engine.criteria.pest_break import PEST
from fieldwise_engine.criteria.soil_health import SOIL
from fieldwise_engine.criteria.thermal_risk import THERMAL
from fieldwise_engine.criteria.water_risk import WATER
from fieldwise_engine.domain.crop import Crop
from fieldwise_engine.domain.region import (
    PEST_BREAK_SCORE,
    PestBreak,
    RegionProfile,
    Strategy,
    WindowOption,
)
from fieldwise_engine.domain.result import Evidence, Message, Probability, StrategyReport
from fieldwise_engine.domain.scenario import Priority, Scenario

PRIORITY_LABEL_PT: dict[Priority, str] = {
    Priority.RISK: "menos risco",
    Priority.SOIL: "cuidar do solo",
    Priority.INCOME: "mais renda",
}
LOW_RISK_PROBABILITY = 0.2
GOOD_COVER_FRACTION = 0.5
GOOD_RESIDUE_T_HA = 4.0
PERCENT = 100


def format_date(day: date) -> str:
    return day.strftime("%d/%m")


@dataclass(frozen=True)
class ExplanationContext:
    """O que o explicador precisa saber sobre a rodada inteira."""

    profile: RegionProfile
    scenario: Scenario
    priority: Priority
    sowing_date: date
    best_until: date | None
    has_measured_moisture: bool
    soil_source: str


class StrategyExplainer:
    """Monta os 5 campos do desafio para cada estratégia, com rastreabilidade em cada número."""

    def explain(
        self,
        strategy: Strategy,
        option: WindowOption,
        crop: Crop,
        scores: Mapping[str, CriterionScore],
        index: int,
        total: float,
        rank: int,
        context: ExplanationContext,
    ) -> StrategyReport:
        water = self._probability(scores[WATER], index)
        thermal = self._probability(scores[THERMAL], index)
        return StrategyReport(
            strategy_id=strategy.id,
            name=strategy.name,
            option_id=option.id,
            is_current=strategy.is_current,
            rank=rank,
            score=round(total, 3),
            why_suggested=self._why(strategy, total, rank, context),
            evidence=self._evidence(option, scores, index, water, thermal, context),
            benefits=self._benefits(option, crop, scores, index, water, thermal, context),
            information_gaps=self._gaps(crop, context),
            local_review_risks=self._risks(option, thermal, water, context),
        )

    @staticmethod
    def _probability(score: CriterionScore, index: int) -> Probability:
        events = score.events
        return Probability(int(events[index]) if events is not None else 0, score.years)

    def _why(
        self, strategy: Strategy, total: float, rank: int, context: ExplanationContext
    ) -> tuple[Message, ...]:
        harvest = format_date(context.scenario.harvest_date)
        priority = PRIORITY_LABEL_PT[context.priority]
        messages = [Message("why.rationale", strategy.rationale)]
        if rank == 1:
            messages.append(
                Message(
                    "why.leader",
                    f"É a opção com maior nota ({total:.2f}) colhendo em {harvest}, "
                    f"com a prioridade '{priority}'.",
                )
            )
        else:
            messages.append(
                Message(
                    "why.rank", f"Fica em {rank}º lugar (nota {total:.2f}) colhendo em {harvest}."
                )
            )
        if strategy.is_current:
            messages.append(
                Message("why.current", "É a sua rotação atual: sempre entra na comparação.")
            )
        if context.best_until is not None:
            messages.append(
                Message(
                    "why.until",
                    f"Continua a melhor até colher em {format_date(context.best_until)}.",
                )
            )
        return tuple(messages)

    def _evidence(
        self,
        option: WindowOption,
        scores: Mapping[str, CriterionScore],
        index: int,
        water: Probability,
        thermal: Probability,
        context: ExplanationContext,
    ) -> tuple[Evidence, ...]:
        thermal_details = scores[THERMAL].details
        breakdown = ", ".join(
            f"{label} {int(thermal_details[key][index])}"
            for key, label in (
                ("frost_years", "geada"),
                ("heat_years", "calor"),
                ("establishment_failure_years", "sem estabelecer"),
            )
        )
        items = [
            Evidence(
                "evidence.sowing_date",
                "Semeadura considerada",
                float(context.sowing_date.toordinal()),
                "data",
                format_date(context.sowing_date),
                InfoType.DERIVED,
                f"colheita + {context.profile.sowing_lag_days} dias (perfil {context.profile.id})",
                "a data real depende do clima da semana",
            ),
            self._probability_evidence(
                "evidence.water_deficit",
                "Chance de déficit hídrico severo na fase crítica",
                water,
                scores[WATER],
            ),
            self._probability_evidence(
                "evidence.thermal_event",
                f"Chance de evento térmico ({breakdown})",
                thermal,
                scores[THERMAL],
            ),
        ]
        if "establishment_gdd_median" in thermal_details:
            gdd = float(thermal_details["establishment_gdd_median"][index])
            items.append(
                Evidence(
                    "evidence.establishment_gdd",
                    "Graus-dia nos primeiros dias após semear (mediana)",
                    gdd,
                    "°C·dia",
                    f"{gdd:.0f} °C·dia",
                    InfoType.ESTIMATED,
                    scores[THERMAL].source,
                    scores[THERMAL].uncertainty,
                )
            )
        soil = scores[SOIL]
        cover = float(soil.details["covered_fraction"][index])
        items.append(
            Evidence(
                "evidence.soil_index",
                "Índice de saúde do solo (0–1)",
                float(soil.values[index]),
                "índice",
                f"{soil.values[index]:.2f} (solo coberto em {cover * PERCENT:.0f}% dos dias)",
                soil.info_type,
                soil.source,
                soil.uncertainty,
            )
        )
        pest = scores[PEST]
        level = _pest_level(float(pest.values[index]))
        items.append(
            Evidence(
                "evidence.pest_break",
                f"Quebra o ciclo de {context.profile.key_pest.name}?",
                float(pest.values[index]),
                "nível",
                level.value,
                pest.info_type,
                pest.source,
                pest.uncertainty,
            )
        )
        income = scores[INCOME]
        margin = float(income.details["margin_per_ha"][index])
        currency = context.profile.currency
        items.append(
            Evidence(
                "evidence.margin",
                "Margem de referência esperada",
                margin,
                f"{currency}/ha",
                f"{currency} {margin:,.0f}/ha",
                income.info_type,
                income.source,
                income.uncertainty,
            )
        )
        return tuple(items)

    @staticmethod
    def _probability_evidence(
        key: str, label: str, probability: Probability, score: CriterionScore
    ) -> Evidence:
        low, high = probability.interval_90()
        return Evidence(
            key,
            label,
            probability.value,
            "probabilidade",
            f"{probability.value * PERCENT:.0f}% ({probability.count_text} anos)",
            score.info_type,
            score.source,
            f"IC 90%: {low * PERCENT:.0f}–{high * PERCENT:.0f}%; {score.uncertainty}",
        )

    def _benefits(
        self,
        option: WindowOption,
        crop: Crop,
        scores: Mapping[str, CriterionScore],
        index: int,
        water: Probability,
        thermal: Probability,
        context: ExplanationContext,
    ) -> tuple[Message, ...]:
        messages: list[Message] = []
        pest_level = _pest_level(float(scores[PEST].values[index]))
        pest_name = context.profile.key_pest.name
        if pest_level is PestBreak.FULL:
            messages.append(Message("benefit.pest_break", f"Quebra o ciclo de {pest_name}."))
        elif pest_level is PestBreak.PARTIAL:
            messages.append(
                Message("benefit.pest_partial", f"Ajuda a quebrar o ciclo de {pest_name}.")
            )
        cover = float(scores[SOIL].details["covered_fraction"][index])
        if cover >= GOOD_COVER_FRACTION:
            messages.append(
                Message(
                    "benefit.cover",
                    f"Solo coberto em ~{cover * PERCENT:.0f}% dos dias até a próxima safra.",
                )
            )
        if crop.residue_t_ha >= GOOD_RESIDUE_T_HA:
            messages.append(
                Message(
                    "benefit.residue",
                    f"Deixa ~{crop.residue_t_ha:.0f} t/ha de palhada (referência).",
                )
            )
        margin = float(scores[INCOME].details["margin_per_ha"][index])
        if margin > 0:
            messages.append(
                Message(
                    "benefit.income",
                    f"Gera renda: margem de referência de "
                    f"{context.profile.currency} {margin:,.0f}/ha.",
                )
            )
        if option.economics.cost_per_ha == 0:
            messages.append(Message("benefit.no_cost", "Não tem custo de semente nem de operação."))
        climate_risk = max(water.value, thermal.value)
        if climate_risk <= LOW_RISK_PROBABILITY:
            messages.append(
                Message(
                    "benefit.low_risk",
                    f"Risco climático baixo: déficit em {water.count_text} anos e evento térmico "
                    f"em {thermal.count_text}.",
                )
            )
        return tuple(messages)

    def _gaps(self, crop: Crop, context: ExplanationContext) -> tuple[Message, ...]:
        messages = [
            Message(
                "gap.climate_resolution",
                "O clima vem do NASA POWER (~55 km): ele não vê o microclima "
                "nem as baixadas do talhão.",
            ),
            Message(
                "gap.soil",
                f"A água do solo vem de {context.soil_source}; "
                "um laudo do talhão deixa isso mais certo.",
            ),
            Message(
                "gap.parameters",
                f"Os parâmetros de {crop.name} estão com status '{crop.status}' ({crop.source}).",
            ),
            Message(
                "gap.economics",
                "Produtividade, preço e custo são de referência do perfil, não do produtor.",
            ),
        ]
        if not context.has_measured_moisture:
            messages.append(
                Message(
                    "gap.soil_moisture",
                    "Sem SMAP: a umidade inicial vem do modelo do POWER (GWETROOT, plano B).",
                )
            )
        if context.scenario.is_hypothesis:
            messages.append(
                Message(
                    "gap.hypothesis",
                    f"Cenário What If (hipótese): chuva × {context.scenario.rain_factor:.2f}, "
                    f"temperatura {context.scenario.temp_delta_c:+.1f} °C.",
                )
            )
        return tuple(messages)

    def _risks(
        self,
        option: WindowOption,
        thermal: Probability,
        water: Probability,
        context: ExplanationContext,
    ) -> tuple[Message, ...]:
        messages = [Message("risk.local_review", text) for text in option.local_review]
        if thermal.value > LOW_RISK_PROBABILITY:
            messages.append(
                Message(
                    "risk.thermal",
                    f"Evento térmico em {thermal.count_text} anos: conferir com o histórico local "
                    "(baixadas podem gear mais que a grade do satélite).",
                )
            )
        if water.value > LOW_RISK_PROBABILITY:
            messages.append(
                Message(
                    "risk.water",
                    f"Déficit hídrico severo em {water.count_text} anos: conferir o solo e a "
                    "capacidade de água do talhão.",
                )
            )
        return tuple(messages)


def _pest_level(score: float) -> PestBreak:
    return next(level for level, value in PEST_BREAK_SCORE.items() if value == score)
