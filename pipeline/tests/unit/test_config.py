from pathlib import Path

import pytest

from fieldwise_data.config import FieldCatalog, UnknownFieldError
from fieldwise_data.domain.field import FieldStatus


def test_demo_fields_are_loaded_as_validated(config_path: Path) -> None:
    catalog = FieldCatalog.load(config_path)
    assert [field.id for field in catalog.all()] == ["cascavel-br", "iowa-us"]
    cascavel = catalog.get("cascavel-br")
    assert (cascavel.lat, cascavel.lon, cascavel.region) == (-24.8531, -53.3617, "br-parana")
    assert all(field.status is FieldStatus.VALIDATED for field in catalog.all())


def test_unknown_field_raises_a_clear_error(config_path: Path) -> None:
    with pytest.raises(UnknownFieldError, match="nope"):
        FieldCatalog.load(config_path).get("nope")


def test_new_field_only_needs_a_config_entry(tmp_path: Path) -> None:
    config = tmp_path / "fields.toml"
    config.write_text(
        '[[field]]\nid = "x-1"\nname = "X"\nlat = 1.0\nlon = 2.0\n'
        'region = "r"\nstatus = "validado"\n',
        encoding="utf-8",
    )
    field = FieldCatalog.load(config).get("x-1")
    assert field.status is FieldStatus.VALIDATED


def test_invalid_status_is_rejected(tmp_path: Path) -> None:
    config = tmp_path / "fields.toml"
    config.write_text(
        '[[field]]\nid = "x"\nname = "X"\nlat = 1.0\nlon = 2.0\nregion = "r"\nstatus = "talvez"\n',
        encoding="utf-8",
    )
    with pytest.raises(ValueError):
        FieldCatalog.load(config)


FIELD_ENTRY = (
    '[[field]]\nid = "{id}"\nname = "X"\nlat = 1.0\nlon = 2.0\nregion = "r"\nstatus = "validado"\n'
)


def test_duplicate_field_ids_are_rejected(tmp_path: Path) -> None:
    config = tmp_path / "fields.toml"
    config.write_text(FIELD_ENTRY.format(id="x") * 2, encoding="utf-8")
    with pytest.raises(ValueError, match="repetido.*x"):
        FieldCatalog.load(config)


def test_missing_key_is_a_clear_value_error(tmp_path: Path) -> None:
    config = tmp_path / "fields.toml"
    config.write_text(FIELD_ENTRY.format(id="x").replace("lat = 1.0\n", ""), encoding="utf-8")
    with pytest.raises(ValueError, match="lat"):
        FieldCatalog.load(config)


def test_cli_shows_config_errors_without_traceback(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    from fieldwise_data import cli

    config = tmp_path / "fields.toml"
    config.write_text(FIELD_ENTRY.format(id="x").replace('name = "X"\n', ""), encoding="utf-8")
    assert cli.main(["--config", str(config), "list-fields"]) == cli.EXIT_BAD_INPUT
    assert "name" in capsys.readouterr().err
