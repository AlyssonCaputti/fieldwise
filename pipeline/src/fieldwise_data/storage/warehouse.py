from collections.abc import Sequence
from pathlib import Path

import duckdb
import pandas as pd

PARQUET_GLOB = "*.parquet"


class Warehouse:
    """Um DuckDB com uma view por Parquet, só pra consultar com SQL."""

    def __init__(self, db_path: Path, processed_dir: Path) -> None:
        self.db_path = db_path
        self.processed_dir = processed_dir

    def refresh_views(self) -> list[str]:
        tables = sorted(path.stem for path in self.processed_dir.glob(PARQUET_GLOB))
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        with duckdb.connect(str(self.db_path)) as connection:
            for table in tables:
                parquet = (self.processed_dir / f"{table}.parquet").resolve().as_posix()
                quoted = parquet.replace("'", "''")
                connection.execute(
                    f"CREATE OR REPLACE VIEW \"{table}\" AS SELECT * FROM read_parquet('{quoted}')"
                )
        return tables

    def query(self, sql: str, params: Sequence[object] = ()) -> pd.DataFrame:
        with duckdb.connect(str(self.db_path), read_only=True) as connection:
            return connection.sql(sql, params=list(params)).to_arrow_table().to_pandas()
