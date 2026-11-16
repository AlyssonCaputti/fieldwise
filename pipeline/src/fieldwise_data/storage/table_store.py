from pathlib import Path

import pandas as pd

from fieldwise_data.domain.provenance import Provenance

PROVENANCE_TABLE = "proveniencia"
FIELD_COLUMN = "field_id"
DATASET_COLUMN = "dataset_id"
PARQUET_SUFFIX = ".parquet"


class TableStore:
    """Grava as tabelas em Parquet, uma por arquivo, e registra a proveniência."""

    def __init__(self, root: Path) -> None:
        self.root = root

    def write(self, table: str, frame: pd.DataFrame, field_id: str, provenance: Provenance) -> int:
        """Troca as linhas do talhão vindas desta fonte. Rodar de novo não duplica nada."""
        if not (frame[FIELD_COLUMN] == field_id).all():
            raise ValueError(f"A tabela {table} tem linhas de outro talhão além de {field_id}.")
        prefix = _source_prefix(provenance.dataset_id)
        old_ids = self._dataset_ids(table, field_id, prefix)
        self._replace_rows(table, frame, field_id, prefix)
        record = pd.DataFrame([provenance.to_record()])
        self._replace(PROVENANCE_TABLE, record, DATASET_COLUMN, provenance.dataset_id)
        # O id do POWER muda todo dia (a data final anda), então eu limpo a ficha que ficou órfã.
        for stale_id in old_ids - {provenance.dataset_id}:
            self._replace(PROVENANCE_TABLE, record.iloc[0:0], DATASET_COLUMN, stale_id)
        return len(frame)

    def read(self, table: str) -> pd.DataFrame:
        return pd.read_parquet(self.path(table))

    def tables(self) -> list[str]:
        return sorted(path.stem for path in self.root.glob(f"*{PARQUET_SUFFIX}"))

    def path(self, table: str) -> Path:
        return self.root / f"{table}{PARQUET_SUFFIX}"

    def _dataset_ids(self, table: str, field_id: str, prefix: str) -> set[str]:
        path = self.path(table)
        if not path.exists():
            return set()
        existing = pd.read_parquet(path, columns=[FIELD_COLUMN, DATASET_COLUMN])
        mine = _rows_of(existing, field_id, prefix)
        return set(existing.loc[mine, DATASET_COLUMN])

    def _replace_rows(self, table: str, new_rows: pd.DataFrame, field_id: str, prefix: str) -> None:
        path = self.path(table)
        kept = pd.read_parquet(path) if path.exists() else new_rows.iloc[0:0]
        self._save(table, kept[~_rows_of(kept, field_id, prefix)], new_rows)

    def _replace(self, table: str, new_rows: pd.DataFrame, column: str, value: str) -> None:
        path = self.path(table)
        kept = pd.read_parquet(path) if path.exists() else new_rows.iloc[0:0]
        self._save(table, kept[kept[column] != value], new_rows)

    def _save(self, table: str, kept: pd.DataFrame, new_rows: pd.DataFrame) -> None:
        path = self.path(table)
        non_empty = [frame for frame in (kept, new_rows) if len(frame)]
        combined = pd.concat(non_empty, ignore_index=True) if non_empty else new_rows
        self.root.mkdir(parents=True, exist_ok=True)
        # Escrevo num arquivo temporário e troco, pra nunca deixar um Parquet pela metade.
        temporary = path.with_suffix(".tmp")
        combined.reset_index(drop=True).to_parquet(temporary, index=False)
        temporary.replace(path)


def _source_prefix(dataset_id: str) -> str:
    # O dataset_id é "<fonte>/<chave>": a fonte é o que vem antes da barra.
    return dataset_id.split("/", 1)[0] + "/"


def _rows_of(frame: pd.DataFrame, field_id: str, prefix: str) -> pd.Series:
    """Linhas deste talhão que vieram desta fonte (duas fontes podem dividir uma tabela)."""
    return (frame[FIELD_COLUMN] == field_id) & frame[DATASET_COLUMN].str.startswith(prefix)
