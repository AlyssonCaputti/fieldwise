import json
from datetime import UTC, datetime
from typing import Any

import pandas as pd
import requests

from fieldwise_data.domain.field import Field
from fieldwise_data.domain.period import DateRange
from fieldwise_data.domain.provenance import InfoType, Provenance
from fieldwise_data.sources.base import DataSource, RawAsset

POWER_URL = "https://power.larc.nasa.gov/api/temporal/daily/point"
POWER_COMMUNITY = "AG"
POWER_DATE_FORMAT = "%Y%m%d"
# O POWER manda 30 anos numa resposta só (~2 MB), então dou folga.
POWER_TIMEOUT_S = 120.0
# Valores de "sem dado" que eu já vi na NASA.
FILL_VALUES = (-999.0, -9999.0)

# Parâmetro do POWER → coluna do clima_diario. Na comunidade AG as unidades já são as nossas.
PARAMETER_TO_COLUMN: dict[str, str] = {
    "T2M": "t2m",  # °C
    "T2M_MAX": "t2m_max",  # °C
    "T2M_MIN": "t2m_min",  # °C
    "T2MDEW": "t2m_dew",  # °C
    "PRECTOTCORR": "precip",  # mm/dia
    "RH2M": "rh2m",  # %
    "WS2M": "ws2m",  # m/s
    "ALLSKY_SFC_SW_DWN": "radiation",  # MJ/m²/dia
    "GWETROOT": "soil_wetness_root",  # fração 0–1
}
CLIMATE_COLUMNS: tuple[str, ...] = tuple(PARAMETER_TO_COLUMN.values())


class PowerResponseError(ValueError):
    """O POWER respondeu, mas sem os dados que eu esperava."""


class NasaPowerSource(DataSource):
    """Clima diário por ponto da NASA POWER → clima_diario."""

    name = "nasa_power"
    table = "clima_diario"

    def __init__(self, session: requests.Session | None = None) -> None:
        self.session = session or requests.Session()

    def cache_key(self, field: Field, period: DateRange) -> str:
        start = period.start.strftime(POWER_DATE_FORMAT)
        end = period.end.strftime(POWER_DATE_FORMAT)
        return f"{field.id}_{start}_{end}.json"

    def fetch(self, field: Field, period: DateRange) -> RawAsset:
        params = {
            "parameters": ",".join(PARAMETER_TO_COLUMN),
            "community": POWER_COMMUNITY,
            "longitude": str(field.lon),
            "latitude": str(field.lat),
            "start": period.start.strftime(POWER_DATE_FORMAT),
            "end": period.end.strftime(POWER_DATE_FORMAT),
            "format": "JSON",
        }
        response = self.session.get(POWER_URL, params=params, timeout=POWER_TIMEOUT_S)
        response.raise_for_status()
        return RawAsset(
            source=self.name,
            key=self.cache_key(field, period),
            content=response.content,
            url=response.url,
            retrieved_at=datetime.now(UTC),
            metadata={"access": "rest"},
        )

    def to_table(self, raw: RawAsset, field: Field) -> pd.DataFrame:
        parameters = self._parameters(self._parse(raw))
        frame = pd.DataFrame(
            {
                column: pd.Series(parameters[name], dtype="float64")
                for name, column in PARAMETER_TO_COLUMN.items()
            }
        )
        # Aqui eu troco o -999 da NASA por nulo, pra não virar número falso.
        frame = frame.mask(frame.isin(FILL_VALUES))
        frame.index = pd.to_datetime(frame.index, format=POWER_DATE_FORMAT).date
        frame = frame.sort_index().rename_axis("date").reset_index()
        frame.insert(0, "field_id", field.id)
        frame["dataset_id"] = raw.dataset_id
        return frame

    def provenance(self, raw: RawAsset) -> Provenance:
        header = self._parse(raw).get("header", {})
        sources = ", ".join(header.get("sources", []))
        return Provenance(
            dataset_id=raw.dataset_id,
            source="NASA POWER",
            product=f"Daily API por ponto, comunidade {POWER_COMMUNITY}",
            version=str(header.get("api", {}).get("version", "desconhecida")),
            url=raw.url,
            retrieved_at=raw.retrieved_at,
            spatial_res="0,5° × 0,625° (meteorologia); 1° (radiação)",
            temporal_res="diária",
            info_type=InfoType.ESTIMATED,
            notes=f"Reanálise ({sources}). Fill -999 virou nulo.",
        )

    @staticmethod
    def _parse(raw: RawAsset) -> dict[str, Any]:
        document = json.loads(raw.content)
        if not isinstance(document, dict):
            raise PowerResponseError("A resposta do POWER não é um objeto JSON.")
        return document

    @staticmethod
    def _parameters(document: dict[str, Any]) -> dict[str, dict[str, float]]:
        parameters = document.get("properties", {}).get("parameter")
        if not parameters:
            messages = "; ".join(map(str, document.get("messages", []))) or "sem mensagem"
            raise PowerResponseError(f"O POWER não mandou dados: {messages}")
        missing = [name for name in PARAMETER_TO_COLUMN if name not in parameters]
        if missing:
            raise PowerResponseError(f"Faltaram parâmetros na resposta do POWER: {missing}")
        return {name: parameters[name] for name in PARAMETER_TO_COLUMN}
