from dataclasses import dataclass, field
from datetime import date
from enum import StrEnum

NEUTRAL_RAIN_FACTOR = 1.0
NEUTRAL_TEMP_DELTA_C = 0.0
MAX_RAIN_FACTOR = 3.0
MAX_ABS_TEMP_DELTA_C = 10.0


class Priority(StrEnum):
    """O que mais importa pro produtor: 🛡️ risco, 🌱 solo ou 💰 renda."""

    RISK = "risk"
    SOIL = "soil"
    INCOME = "income"


@dataclass(frozen=True)
class Scenario:
    """A pergunta do produtor: quando colhe e, no What If, como fica o clima."""

    harvest_date: date
    rain_factor: float = NEUTRAL_RAIN_FACTOR
    temp_delta_c: float = NEUTRAL_TEMP_DELTA_C

    def __post_init__(self) -> None:
        if not 0.0 <= self.rain_factor <= MAX_RAIN_FACTOR:
            raise ValueError(f"Fator de chuva fora do razoável: {self.rain_factor}")
        if abs(self.temp_delta_c) > MAX_ABS_TEMP_DELTA_C:
            raise ValueError(f"Delta de temperatura fora do razoável: {self.temp_delta_c}")

    @property
    def climate_key(self) -> tuple[float, float]:
        return (round(self.rain_factor, 4), round(self.temp_delta_c, 4))

    @property
    def is_hypothesis(self) -> bool:
        """Clima mexido no What If vira hipótese, não histórico."""
        return self.climate_key != (NEUTRAL_RAIN_FACTOR, NEUTRAL_TEMP_DELTA_C)


@dataclass(frozen=True)
class Constraints:
    """O que o produtor não pode fazer. Tiro essas opções antes de calcular."""

    excluded_options: frozenset[str] = field(default_factory=frozenset)
    unavailable_resources: frozenset[str] = field(default_factory=frozenset)

    def allows(self, option_id: str, requires: tuple[str, ...]) -> bool:
        if option_id in self.excluded_options:
            return False
        return not set(requires) & self.unavailable_resources
