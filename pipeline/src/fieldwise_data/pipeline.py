import logging
from collections.abc import Sequence
from dataclasses import dataclass
from enum import StrEnum

from fieldwise_data.domain.field import Field
from fieldwise_data.domain.period import DateRange
from fieldwise_data.sources.base import DataSource, RawAsset
from fieldwise_data.storage.raw_store import RawStore
from fieldwise_data.storage.table_store import TableStore

logger = logging.getLogger(__name__)


class RunStatus(StrEnum):
    """Como terminou uma fonte na rodada."""

    OK = "ok"
    FAILED = "falhou"


@dataclass(frozen=True)
class Report:
    """O que aconteceu com uma fonte numa rodada."""

    source: str
    table: str
    status: RunStatus
    rows: int
    from_cache: bool
    dataset_id: str | None
    message: str


class DataPipeline:
    """Roda cada fonte de um talhão: bruto (com cache) → tabela → proveniência."""

    def __init__(
        self, sources: Sequence[DataSource], raw_store: RawStore, table_store: TableStore
    ) -> None:
        self.sources = list(sources)
        self.raw_store = raw_store
        self.table_store = table_store

    def run(self, field: Field, period: DateRange, use_cache: bool = True) -> list[Report]:
        return [self._run_source(source, field, period, use_cache) for source in self.sources]

    def _run_source(
        self, source: DataSource, field: Field, period: DateRange, use_cache: bool
    ) -> Report:
        try:
            raw, from_cache = self._raw(source, field, period, use_cache)
            frame = source.to_table(raw, field)
            # Só guardo o bruto depois que ele virou tabela: 200 inválido não fica no cache.
            if not from_cache:
                self.raw_store.save(raw)
            rows = self.table_store.write(source.table, frame, field.id, source.provenance(raw))
        # Uma fonte com problema não pode derrubar as outras: eu registro o erro e sigo.
        except Exception as error:  # noqa: BLE001
            logger.exception("A fonte %s falhou no talhão %s.", source.name, field.id)
            message = f"{type(error).__name__}: {error}"
            return Report(source.name, source.table, RunStatus.FAILED, 0, False, None, message)
        message = "do cache" if from_cache else "baixado agora"
        return Report(
            source.name, source.table, RunStatus.OK, rows, from_cache, raw.dataset_id, message
        )

    def _raw(
        self, source: DataSource, field: Field, period: DateRange, use_cache: bool
    ) -> tuple[RawAsset, bool]:
        key = source.cache_key(field, period)
        if use_cache and self.raw_store.has(source.name, key):
            return self.raw_store.load(source.name, key), True
        return source.fetch(field, period), False
