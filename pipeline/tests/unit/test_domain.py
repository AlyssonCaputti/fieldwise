from datetime import UTC, date, datetime

import pytest

from fieldwise_data.domain.field import Field, FieldStatus
from fieldwise_data.domain.period import DateRange
from fieldwise_data.domain.provenance import InfoType, Provenance


def make_field(**overrides: object) -> Field:
    values: dict[str, object] = {
        "id": "cascavel-br",
        "name": "Cascavel, PR, Brasil",
        "lat": -24.86,
        "lon": -53.62,
        "region": "br-parana",
        "status": FieldStatus.CANDIDATE,
    }
    values.update(overrides)
    return Field(**values)  # type: ignore[arg-type]


def test_field_is_immutable() -> None:
    field = make_field()
    with pytest.raises(AttributeError):
        field.lat = 0.0  # type: ignore[misc]


@pytest.mark.parametrize("lat, lon", [(-91.0, 0.0), (91.0, 0.0), (0.0, -181.0), (0.0, 181.0)])
def test_field_rejects_coordinates_outside_the_globe(lat: float, lon: float) -> None:
    with pytest.raises(ValueError):
        make_field(lat=lat, lon=lon)


@pytest.mark.parametrize("bad_id", ["", "Cascavel BR", "../evil", "a/b"])
def test_field_rejects_ids_that_are_not_slugs(bad_id: str) -> None:
    with pytest.raises(ValueError):
        make_field(id=bad_id)


def test_date_range_rejects_end_before_start() -> None:
    with pytest.raises(ValueError):
        DateRange(date(2020, 1, 2), date(2020, 1, 1))


def test_climate_default_goes_from_1995_to_three_days_ago() -> None:
    period = DateRange.climate_default(today=date(2026, 11, 15))
    assert period == DateRange(date(1995, 1, 1), date(2026, 11, 12))


def test_provenance_record_has_every_field() -> None:
    provenance = Provenance(
        dataset_id="nasa_power/x.json",
        source="NASA POWER",
        product="daily point",
        version="v2.10.3",
        url="https://example.org",
        retrieved_at=datetime(2026, 11, 15, tzinfo=UTC),
        spatial_res="0.5°",
        temporal_res="diária",
        info_type=InfoType.ESTIMATED,
        notes="",
    )
    record = provenance.to_record()
    assert record["info_type"] == "estimated"
    assert set(record) == {
        "dataset_id",
        "source",
        "product",
        "version",
        "url",
        "retrieved_at",
        "spatial_res",
        "temporal_res",
        "info_type",
        "notes",
    }
