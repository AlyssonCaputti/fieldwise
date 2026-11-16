from dataclasses import asdict, dataclass
from datetime import datetime
from enum import StrEnum


class InfoType(StrEnum):
    """De onde vem a informação: medida, calculada, do produtor ou estimada por modelo."""

    OBSERVED = "observed"
    DERIVED = "derived"
    FARMER = "farmer"
    ESTIMATED = "estimated"
    UNKNOWN = "unknown"


@dataclass(frozen=True)
class Provenance:
    """A ficha de origem de um dataset: quem, qual versão, quando e com que resolução."""

    dataset_id: str
    source: str
    product: str
    version: str
    url: str
    retrieved_at: datetime
    spatial_res: str
    temporal_res: str
    info_type: InfoType
    notes: str

    def to_record(self) -> dict[str, object]:
        record = asdict(self)
        record["info_type"] = self.info_type.value
        return record
