from abc import ABC, abstractmethod
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime
from typing import ClassVar

import pandas as pd

from fieldwise_data.domain.field import Field
from fieldwise_data.domain.period import DateRange
from fieldwise_data.domain.provenance import Provenance


@dataclass(frozen=True)
class RawAsset:
    """A resposta bruta de uma fonte, do jeitinho que chegou, com a origem."""

    source: str
    key: str
    content: bytes
    url: str
    retrieved_at: datetime
    metadata: Mapping[str, str]

    @property
    def dataset_id(self) -> str:
        return f"{self.source}/{self.key}"


class DataSource(ABC):
    """Uma fonte de dados intercambiável (Strategy). Fonte nova = classe nova + registro."""

    name: ClassVar[str]
    table: ClassVar[str]

    @abstractmethod
    def cache_key(self, field: Field, period: DateRange) -> str:
        """Nome do arquivo bruto no cache."""

    @abstractmethod
    def fetch(self, field: Field, period: DateRange) -> RawAsset:
        """Baixa o bruto. Só rede: quem guarda é o pipeline."""

    @abstractmethod
    def to_table(self, raw: RawAsset, field: Field) -> pd.DataFrame:
        """Transforma o bruto na tabela limpa, com unidades padronizadas."""

    @abstractmethod
    def provenance(self, raw: RawAsset) -> Provenance:
        """Monta a ficha de origem do bruto."""
