import logging
from abc import ABC, abstractmethod
from pathlib import Path

import pandas as pd

from fieldwise_engine.soil.water_capacity import SoilLayer

LOGGER = logging.getLogger(__name__)

CLIMATE_TABLE = "clima_diario"
SOIL_TABLE = "solo_talhao"
SOIL_MOISTURE_TABLE = "umidade_solo"
FIELD_COLUMN = "field_id"
DATE_COLUMN = "date"
CLIMATE_COLUMNS = (
    "t2m_max",
    "t2m_min",
    "t2m_dew",
    "precip",
    "ws2m",
    "radiation",
    "soil_wetness_root",
)
# Coluna de umidade volumétrica da zona radicular (SMAP L4 sm_rootzone, m³/m³).
SOIL_MOISTURE_COLUMN = "sm_rootzone"
TEXTURE_PROPERTIES = ("sand", "clay", "soc")


class FieldDataError(LookupError):
    """Falta um dado obrigatório do talhão (rode o fieldwise-data antes)."""


class FieldData(ABC):
    """Onde o motor lê os dados do talhão. Assim os testes podem usar dados em memória."""

    @abstractmethod
    def climate(self, field_id: str) -> pd.DataFrame:
        """Clima diário com a coluna date + CLIMATE_COLUMNS."""

    @abstractmethod
    def soil_layers(self, field_id: str) -> list[SoilLayer]:
        """Camadas de solo com textura e carbono."""

    @abstractmethod
    def soil_moisture(self, field_id: str) -> pd.Series | None:
        """Umidade volumétrica diária (m³/m³) por data, ou None se não houver."""


class ParquetFieldData(FieldData):
    """Lê as tabelas que a etapa 1 grava em data/processed."""

    def __init__(self, processed_dir: Path) -> None:
        self.processed_dir = processed_dir

    def climate(self, field_id: str) -> pd.DataFrame:
        frame = self._rows(CLIMATE_TABLE, field_id)
        frame = frame.assign(date=pd.to_datetime(frame[DATE_COLUMN]))
        return frame[[DATE_COLUMN, *CLIMATE_COLUMNS]].sort_values(DATE_COLUMN)

    def soil_layers(self, field_id: str) -> list[SoilLayer]:
        frame = self._rows(SOIL_TABLE, field_id)
        wide = frame.pivot_table(
            index=["depth_top_cm", "depth_bottom_cm"], columns="property", values="mean"
        ).reset_index()
        missing = set(TEXTURE_PROPERTIES) - set(wide.columns)
        if missing:
            raise FieldDataError(f"O solo de {field_id} não tem {sorted(missing)}.")
        return [
            SoilLayer(
                top_cm=float(row.depth_top_cm),
                bottom_cm=float(row.depth_bottom_cm),
                sand_pct=float(row.sand),
                clay_pct=float(row.clay),
                soc_g_kg=float(row.soc),
            )
            for row in wide.sort_values("depth_top_cm").itertuples()
        ]

    def soil_moisture(self, field_id: str) -> pd.Series | None:
        path = self._path(SOIL_MOISTURE_TABLE)
        if not path.exists():
            return None
        frame = pd.read_parquet(path)
        if SOIL_MOISTURE_COLUMN not in frame.columns or DATE_COLUMN not in frame.columns:
            # Se a etapa 1 mudar o schema, eu aviso e uso o plano B em vez de chutar a coluna.
            LOGGER.warning(
                "A tabela %s não tem as colunas %s/%s; uso o soil_wetness_root do POWER.",
                SOIL_MOISTURE_TABLE,
                DATE_COLUMN,
                SOIL_MOISTURE_COLUMN,
            )
            return None
        rows = frame[frame[FIELD_COLUMN] == field_id]
        if rows.empty:
            return None
        daily = rows.assign(day=pd.to_datetime(rows[DATE_COLUMN]).dt.normalize())
        return daily.groupby("day")[SOIL_MOISTURE_COLUMN].mean().dropna()

    def _rows(self, table: str, field_id: str) -> pd.DataFrame:
        path = self._path(table)
        if not path.exists():
            raise FieldDataError(f"Não achei {path}. Rode `fieldwise-data run --field {field_id}`.")
        frame = pd.read_parquet(path)
        rows = frame[frame[FIELD_COLUMN] == field_id]
        if rows.empty:
            raise FieldDataError(f"A tabela {table} não tem linhas de {field_id}.")
        return rows

    def _path(self, table: str) -> Path:
        return self.processed_dir / f"{table}.parquet"
