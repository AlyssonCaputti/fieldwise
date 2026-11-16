import tomllib
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

from fieldwise_data.domain.field import Field, FieldStatus

REQUIRED_KEYS = ("id", "name", "lat", "lon", "region", "status")


class UnknownFieldError(KeyError):
    """O talhão pedido não está no fields.toml."""


@dataclass(frozen=True)
class FieldCatalog:
    """Os talhões do arquivo de config. Talhão novo = entrada nova no TOML."""

    fields: tuple[Field, ...]

    @classmethod
    def load(cls, path: Path) -> "FieldCatalog":
        with path.open("rb") as handle:
            document = tomllib.load(handle)
        fields = tuple(cls._parse(entry) for entry in document.get("field", []))
        ids = [field.id for field in fields]
        repeated = sorted({field_id for field_id in ids if ids.count(field_id) > 1})
        if repeated:
            raise ValueError(f"Id de talhão repetido no {path.name}: {', '.join(repeated)}")
        return cls(fields)

    @staticmethod
    def _parse(entry: dict[str, object]) -> Field:
        missing = [key for key in REQUIRED_KEYS if key not in entry]
        if missing:
            where = entry.get("id", "sem id")
            raise ValueError(f"Talhão {where!r} sem a(s) chave(s) obrigatória(s): {missing}")
        return Field(
            id=str(entry["id"]),
            name=str(entry["name"]),
            lat=float(entry["lat"]),  # type: ignore[arg-type]
            lon=float(entry["lon"]),  # type: ignore[arg-type]
            region=str(entry["region"]),
            status=FieldStatus(entry["status"]),
        )

    def all(self) -> Iterable[Field]:
        return self.fields

    def get(self, field_id: str) -> Field:
        for field in self.fields:
            if field.id == field_id:
                return field
        known = ", ".join(field.id for field in self.fields)
        raise UnknownFieldError(f"Talhão '{field_id}' não existe no config. Conheço: {known}.")
