import re
from dataclasses import dataclass
from enum import StrEnum

MIN_LAT_DEG = -90.0
MAX_LAT_DEG = 90.0
MIN_LON_DEG = -180.0
MAX_LON_DEG = 180.0

# O id vira nome de arquivo, então eu só aceito letras minúsculas, números e hífen.
FIELD_ID_PATTERN = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")


class FieldStatus(StrEnum):
    """Quão confiável é a coordenada do talhão."""

    CANDIDATE = "candidato"
    VALIDATED = "validado"


@dataclass(frozen=True)
class Field:
    """Um talhão: um ponto no mapa com nome e região."""

    id: str
    name: str
    lat: float
    lon: float
    region: str
    status: FieldStatus

    def __post_init__(self) -> None:
        if not FIELD_ID_PATTERN.match(self.id):
            raise ValueError(f"Id de talhão inválido: {self.id!r} (use algo como 'cascavel-br').")
        if not MIN_LAT_DEG <= self.lat <= MAX_LAT_DEG:
            raise ValueError(f"Latitude fora do globo: {self.lat}")
        if not MIN_LON_DEG <= self.lon <= MAX_LON_DEG:
            raise ValueError(f"Longitude fora do globo: {self.lon}")
