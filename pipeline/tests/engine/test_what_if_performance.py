import time
from datetime import date

from fieldwise_engine.domain.scenario import Priority, Scenario
from fieldwise_engine.engine import DecisionEngine

WHAT_IF_LIMIT_S = 2.0


def elapsed(action) -> float:  # type: ignore[no-untyped-def]
    started = time.perf_counter()
    action()
    return time.perf_counter() - started


def test_what_if_answers_in_under_two_seconds(engine: DecisionEngine) -> None:
    field, harvest = "south-test", date(2027, 3, 5)
    engine.prepare(field)  # pré-processamento: fica em cache, como na demo
    engine.decide(field, Scenario(harvest))

    new_climate = elapsed(
        lambda: engine.decide(field, Scenario(harvest, rain_factor=0.8, temp_delta_c=1.5))
    )
    new_date_and_priority = elapsed(
        lambda: engine.decide(field, Scenario(date(2027, 3, 20)), Priority.SOIL)
    )
    assert new_climate < WHAT_IF_LIMIT_S
    assert new_date_and_priority < WHAT_IF_LIMIT_S


def test_what_if_is_fast_for_the_long_northern_season(engine: DecisionEngine) -> None:
    field, harvest = "north-test", date(2026, 10, 1)
    engine.prepare(field)
    assert elapsed(lambda: engine.decide(field, Scenario(harvest, 1.2, -1.0))) < WHAT_IF_LIMIT_S
