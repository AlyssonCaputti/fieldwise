import json
from datetime import date

import pytest

from fieldwise_data.domain.provenance import InfoType
from fieldwise_engine import cli
from fieldwise_engine.domain.result import DecisionResult
from fieldwise_engine.domain.scenario import Constraints, Priority, Scenario
from fieldwise_engine.engine import DecisionEngine

SOUTH_HARVEST = date(2027, 3, 5)
NORTH_HARVEST = date(2026, 10, 20)
CHALLENGE_FIELDS = (
    "why_suggested",
    "evidence",
    "benefits",
    "information_gaps",
    "local_review_risks",
)


@pytest.fixture(scope="module")
def south(engine: DecisionEngine) -> DecisionResult:
    return engine.decide("south-test", Scenario(SOUTH_HARVEST), Priority.INCOME)


def test_result_has_bands_covering_the_whole_window(south: DecisionResult) -> None:
    assert south.bands[0].start == date(2027, 2, 1)
    assert south.bands[-1].end == date(2027, 4, 15)
    assert any(band.start <= SOUTH_HARVEST <= band.end for band in south.bands)
    assert south.headline.text.startswith("Colhendo")
    assert south.info_type is InfoType.ESTIMATED


def test_every_strategy_has_the_five_challenge_fields(south: DecisionResult) -> None:
    assert len(south.strategies) >= 3
    assert sum(report.is_current for report in south.strategies) == 1
    for report in south.strategies:
        for field_name in CHALLENGE_FIELDS:
            assert getattr(report, field_name), (report.strategy_id, field_name)


def test_every_evidence_is_traceable(south: DecisionResult) -> None:
    for report in south.strategies:
        for evidence in report.evidence:
            assert isinstance(evidence.info_type, InfoType)
            assert evidence.source and evidence.uncertainty and evidence.display
        probability = next(e for e in report.evidence if e.key == "evidence.water_deficit")
        assert f"de {south.years} anos" in probability.display
        assert "IC 90%" in probability.uncertainty


def test_same_engine_works_for_the_other_hemisphere(engine: DecisionEngine) -> None:
    result = engine.decide("north-test", Scenario(NORTH_HARVEST), Priority.SOIL)
    assert result.region_id == "us-cornbelt"
    assert {s.option_id for s in result.strategies} == {"fallow", "cereal_rye", "winter_wheat"}


def test_constraints_remove_options_before_scoring(engine: DecisionEngine) -> None:
    constraints = Constraints(unavailable_resources=frozenset({"small_grain_drill"}))
    result = engine.decide("south-test", Scenario(SOUTH_HARVEST), Priority.RISK, constraints)
    assert {score.option_id for score in result.option_scores} == {
        "corn_safrinha",
        "corn_brachiaria",
    }


def test_harvest_outside_the_window_is_a_clear_error(engine: DecisionEngine) -> None:
    with pytest.raises(ValueError, match="fora da janela"):
        engine.decide("south-test", Scenario(date(2027, 7, 1)))


def test_hypothesis_is_flagged(engine: DecisionEngine) -> None:
    result = engine.decide("south-test", Scenario(SOUTH_HARVEST, rain_factor=0.7))
    assert any(note.key == "note.hypothesis" for note in result.notes)
    gaps = {gap.key for report in result.strategies for gap in report.information_gaps}
    assert "gap.hypothesis" in gaps


def test_drier_and_warmer_never_lowers_water_risk(engine: DecisionEngine) -> None:
    def deficit(result: DecisionResult) -> float:
        report = next(r for r in result.strategies if r.is_current)
        return next(e.value for e in report.evidence if e.key == "evidence.water_deficit")

    base = engine.decide("south-test", Scenario(SOUTH_HARVEST))
    dry = engine.decide("south-test", Scenario(SOUTH_HARVEST, rain_factor=0.5, temp_delta_c=2))
    assert deficit(dry) >= deficit(base)


def test_cli_prints_tipping_point_and_json(
    engine: DecisionEngine, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(DecisionEngine, "default", classmethod(lambda cls, data_dir: engine))
    args = ["decide", "--field", "south-test", "--harvest", "2027-03-05"]
    assert cli.main([*args, "--priority", "income"]) == cli.EXIT_OK
    text = capsys.readouterr().out
    assert "Ponto de Virada" in text and "Estratégias" in text
    assert cli.main([*args, "--json"]) == cli.EXIT_OK
    payload = json.loads(capsys.readouterr().out)
    assert payload["bands"] and payload["strategies"][0]["why_suggested"]


def test_cli_rejects_bad_input(
    engine: DecisionEngine, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(DecisionEngine, "default", classmethod(lambda cls, data_dir: engine))
    code = cli.main(["decide", "--field", "south-test", "--harvest", "05/03/2027"])
    assert code == cli.EXIT_BAD_INPUT
    assert "AAAA-MM-DD" in capsys.readouterr().err
