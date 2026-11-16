import math
from dataclasses import dataclass
from datetime import date

from fieldwise_data.domain.provenance import InfoType
from fieldwise_engine.domain.scenario import Priority, Scenario

# 90 % de confiança no intervalo de Wilson (z da normal).
WILSON_Z_90 = 1.645


@dataclass(frozen=True)
class Probability:
    """Fração dos anos históricos com o evento. Sempre carrega a contagem ("4 de 30")."""

    events: int
    years: int

    def __post_init__(self) -> None:
        if self.years <= 0 or not 0 <= self.events <= self.years:
            raise ValueError(f"Contagem inválida: {self.events} de {self.years}.")

    @property
    def value(self) -> float:
        return self.events / self.years

    @property
    def count_text(self) -> str:
        return f"{self.events} de {self.years}"

    def interval_90(self) -> tuple[float, float]:
        """Intervalo de Wilson: com 30 anos a incerteza é grande, e eu mostro isso."""
        n, p, z = self.years, self.value, WILSON_Z_90
        center = (p + z * z / (2 * n)) / (1 + z * z / n)
        half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
        return max(0.0, center - half), min(1.0, center + half)


@dataclass(frozen=True)
class Message:
    """Um texto para o usuário com chave estável, pronto pra traduzir depois."""

    key: str
    text: str


@dataclass(frozen=True)
class Evidence:
    """Um número com rastreabilidade: tipo de informação, fonte e incerteza."""

    key: str
    label: str
    value: float
    unit: str
    display: str
    info_type: InfoType
    source: str
    uncertainty: str


@dataclass(frozen=True)
class OptionScore:
    """O score de uma opção na data pedida, com a nota de cada critério (0–1)."""

    option_id: str
    name: str
    sowing_date: date
    total: float
    criteria: dict[str, float]


@dataclass(frozen=True)
class TippingBand:
    """Uma faixa de datas de colheita em que a mesma opção lidera."""

    start: date
    end: date
    leader_id: str
    leader_name: str
    min_margin: float


@dataclass(frozen=True)
class StrategyReport:
    """Uma estratégia com os 5 campos do desafio."""

    strategy_id: str
    name: str
    option_id: str
    is_current: bool
    rank: int
    score: float
    why_suggested: tuple[Message, ...]
    evidence: tuple[Evidence, ...]
    benefits: tuple[Message, ...]
    information_gaps: tuple[Message, ...]
    local_review_risks: tuple[Message, ...]


@dataclass(frozen=True)
class DecisionResult:
    """A resposta inteira do motor para um talhão e um cenário."""

    field_id: str
    region_id: str
    scenario: Scenario
    priority: Priority
    info_type: InfoType
    years: int
    leader_id: str
    headline: Message
    bands: tuple[TippingBand, ...]
    current_plan_best_until: date | None
    option_scores: tuple[OptionScore, ...]
    strategies: tuple[StrategyReport, ...]
    notes: tuple[Message, ...]
