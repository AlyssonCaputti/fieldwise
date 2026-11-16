from datetime import date

import pytest

from fieldwise_engine.domain.scenario import Priority, Scenario
from fieldwise_engine.engine import DEFAULT_DATA_DIR, DecisionEngine

CLIMATE_FILE = DEFAULT_DATA_DIR / "processed" / "clima_diario.parquet"

# Só roda se a etapa 1 já gravou os dados reais; sem eles, eu pulo em vez de falhar.
pytestmark = pytest.mark.skipif(not CLIMATE_FILE.exists(), reason="sem data/processed")


@pytest.mark.parametrize(
    ("field_id", "harvest"),
    [("cascavel-br", date(2027, 3, 5)), ("iowa-us", date(2026, 10, 20))],
)
def test_real_fields_run_with_the_same_code(field_id: str, harvest: date) -> None:
    result = DecisionEngine.default().decide(field_id, Scenario(harvest), Priority.INCOME)
    assert result.years >= 30
    assert len(result.strategies) >= 3
