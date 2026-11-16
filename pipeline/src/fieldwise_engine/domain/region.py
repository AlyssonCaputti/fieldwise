from dataclasses import dataclass
from datetime import date
from enum import StrEnum

from fieldwise_engine.domain.scenario import Priority

MONTHS_PER_YEAR = 12


@dataclass(frozen=True, order=True)
class MonthDay:
    """Um dia do calendário sem ano (ex.: 02-20), pra janelas que se repetem todo ano."""

    month: int
    day: int

    def __post_init__(self) -> None:
        # Uso um ano não bissexto só pra validar; 29/02 não entra nos perfis.
        date(2001, self.month, self.day)

    @classmethod
    def parse(cls, text: str) -> "MonthDay":
        month, day = (int(part) for part in text.split("-"))
        return cls(month, day)

    def in_year(self, year: int) -> date:
        return date(year, self.month, self.day)

    def first_on_or_after(self, start: date) -> date:
        candidate = self.in_year(start.year)
        return candidate if candidate >= start else self.in_year(start.year + 1)

    def __str__(self) -> str:
        return f"{self.month:02d}-{self.day:02d}"


class PestBreak(StrEnum):
    """Quanto a opção quebra o ciclo da praga-chave."""

    FULL = "sim"
    PARTIAL = "parcial"
    NONE = "não"


PEST_BREAK_SCORE: dict[PestBreak, float] = {
    PestBreak.FULL: 1.0,
    PestBreak.PARTIAL: 0.5,
    PestBreak.NONE: 0.0,
}


@dataclass(frozen=True)
class KeyPest:
    """A praga-chave da região e quais opções quebram o ciclo dela."""

    name: str
    breaks: dict[str, PestBreak]
    note: str
    source: str

    def level_for(self, option_id: str) -> PestBreak:
        return self.breaks.get(option_id, PestBreak.NONE)


@dataclass(frozen=True)
class Economics:
    """Valores de referência pra renda relativa. Não é promessa de produtividade."""

    yield_t_ha: float
    price_per_t: float
    cost_per_ha: float


@dataclass(frozen=True)
class WindowOption:
    """Uma opção para a janela depois da colheita principal (ex.: milho de 2ª safra)."""

    id: str
    crop_id: str
    name: str
    name_en: str
    name_es: str
    kind: str
    earliest_sowing: MonthDay | None
    requires: tuple[str, ...]
    economics: Economics
    local_review: tuple[str, ...]


@dataclass(frozen=True)
class Strategy:
    """Uma rotação inteira. Ela usa uma opção da janela depois da cultura principal."""

    id: str
    name: str
    name_en: str
    name_es: str
    sequence: tuple[str, ...]
    window_option: str
    is_current: bool
    rationale: str


@dataclass(frozen=True)
class RiskThresholds:
    """Limiares de risco do perfil (regionais, por isso não ficam no código)."""

    severe_water_ratio: float
    failure_loss_fraction: float
    erosive_rain_mm: float
    max_event_risk: float


@dataclass(frozen=True)
class CriterionWeights:
    """Pesos de cada critério para uma prioridade. Somam 1."""

    water: float
    thermal: float
    soil: float
    pest: float
    income: float

    def __post_init__(self) -> None:
        total = self.water + self.thermal + self.soil + self.pest + self.income
        if abs(total - 1.0) > 1e-6:
            raise ValueError(f"Os pesos precisam somar 1, mas somam {total:.3f}.")

    def as_dict(self) -> dict[str, float]:
        return {
            "water": self.water,
            "thermal": self.thermal,
            "soil": self.soil,
            "pest": self.pest,
            "income": self.income,
        }


@dataclass(frozen=True)
class RegionProfile:
    """Tudo o que muda de uma região pra outra. É isso que deixa o motor global."""

    id: str
    name: str
    main_crops: tuple[str, ...]
    sowing_lag_days: int
    harvest_window: tuple[MonthDay, MonthDay]
    next_main_sowing: MonthDay
    default_harvest: MonthDay
    default_elevation_m: float
    currency: str
    key_pest: KeyPest
    thresholds: RiskThresholds
    window_options: tuple[WindowOption, ...]
    strategies: tuple[Strategy, ...]
    priority_weights: dict[Priority, CriterionWeights]
    sources: tuple[str, ...]

    def __post_init__(self) -> None:
        option_ids = {option.id for option in self.window_options}
        for strategy in self.strategies:
            if strategy.window_option not in option_ids:
                raise ValueError(
                    f"Estratégia {strategy.id} usa a opção {strategy.window_option!r}, "
                    f"que não existe no perfil {self.id}."
                )
        if sum(strategy.is_current for strategy in self.strategies) != 1:
            raise ValueError(f"O perfil {self.id} precisa de exatamente 1 estratégia atual.")
        missing = set(Priority) - set(self.priority_weights)
        if missing:
            raise ValueError(f"O perfil {self.id} não tem pesos para: {sorted(missing)}.")

    def option(self, option_id: str) -> WindowOption:
        for option in self.window_options:
            if option.id == option_id:
                return option
        raise KeyError(f"Opção {option_id!r} não existe no perfil {self.id}.")

    @property
    def current_strategy(self) -> Strategy:
        return next(strategy for strategy in self.strategies if strategy.is_current)
