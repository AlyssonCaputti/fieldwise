from dataclasses import dataclass
from datetime import date, timedelta

CLIMATE_START = date(1995, 1, 1)
# Uso 3 dias de folga porque o POWER demora pra publicar.
POWER_LATENCY_DAYS = 3


@dataclass(frozen=True)
class DateRange:
    """Um intervalo de datas fechado nas duas pontas."""

    start: date
    end: date

    def __post_init__(self) -> None:
        if self.end < self.start:
            raise ValueError(f"O fim ({self.end}) vem antes do início ({self.start}).")

    @classmethod
    def climate_default(cls, today: date | None = None) -> "DateRange":
        """Período padrão do clima: de 1995 até 3 dias atrás."""
        today = today or date.today()
        return cls(CLIMATE_START, today - timedelta(days=POWER_LATENCY_DAYS))
