import json
import logging
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

import pandas as pd
import requests
from rasterio.io import MemoryFile

from fieldwise_data.domain.field import Field
from fieldwise_data.domain.period import DateRange
from fieldwise_data.domain.provenance import InfoType, Provenance
from fieldwise_data.sources.base import DataSource, RawAsset

logger = logging.getLogger(__name__)

SOILGRIDS_VERSION = "2.0"
SOILGRIDS_REST_URL = "https://rest.isric.org/soilgrids/v2.0/properties/query"
SOILGRIDS_WCS_URL = "https://maps.isric.org/mapserv"
SOILGRIDS_PROPERTIES = ("clay", "sand", "silt", "soc", "bdod", "phh2o", "cec")
SOILGRIDS_DEPTHS = ("0-5cm", "5-15cm", "15-30cm", "30-60cm", "60-100cm", "100-200cm")
SOILGRIDS_STATS = ("mean", "Q0.05", "Q0.95")
STAT_TO_COLUMN = {"mean": "mean", "Q0.05": "q05", "Q0.95": "q95"}
SOILGRIDS_NODATA = -32768

# A REST anda instável, então eu desisto rápido e vou pro WCS.
REST_TIMEOUT_S = 10.0
WCS_TIMEOUT_S = 30.0
WCS_WORKERS = 8
# Meia caixa em graus em volta do ponto: o WCS devolve 1 pixel de 250 m.
WCS_HALF_BOX_DEG = 0.001
EPSG_4326_URI = "http://www.opengis.net/def/crs/EPSG/0/4326"
TIFF_MAGIC_NUMBERS = (b"II*\x00", b"MM\x00*")
ERROR_PREVIEW_CHARS = 200


@dataclass(frozen=True)
class UnitConversion:
    """Como eu converto a unidade em que o SoilGrids guarda (mapped) para a convencional."""

    mapped_unit: str
    conventional_unit: str
    divisor: float


# Os fatores do SoilGrids ficam aqui, explícitos (ex.: argila em g/kg ÷ 10 = %).
UNIT_CONVERSIONS: dict[str, UnitConversion] = {
    "clay": UnitConversion("g/kg", "%", 10.0),
    "sand": UnitConversion("g/kg", "%", 10.0),
    "silt": UnitConversion("g/kg", "%", 10.0),
    "soc": UnitConversion("dg/kg", "g/kg", 10.0),
    "bdod": UnitConversion("cg/cm³", "g/cm³", 100.0),
    "phh2o": UnitConversion("pH×10", "pH", 10.0),
    "cec": UnitConversion("mmol(c)/kg", "cmol(c)/kg", 10.0),
}


class SoilGridsUnavailableError(RuntimeError):
    """Nem a API REST nem o WCS do SoilGrids responderam direito."""


class SoilGridsRestInvalidError(ValueError):
    """A REST respondeu 200, mas sem as camadas que eu pedi."""


class SoilGridsSource(DataSource):
    """Solo do talhão pelo SoilGrids 2.0 → solo_talhao. API REST, com o WCS de plano B."""

    name = "soilgrids"
    table = "solo_talhao"

    def __init__(self, session: requests.Session | None = None) -> None:
        self.session = session or requests.Session()

    def cache_key(self, field: Field, period: DateRange) -> str:
        # O solo não muda com o período, então a chave é só o ponto.
        return f"{field.id}_{field.lat:.4f}_{field.lon:.4f}.json"

    def fetch(self, field: Field, period: DateRange) -> RawAsset:
        try:
            content, url = self._fetch_rest(field)
            metadata = {"access": "rest"}
        except (requests.RequestException, SoilGridsRestInvalidError) as error:
            logger.warning("SoilGrids REST falhou (%s). Vou pelo WCS.", error)
            content, url = self._fetch_wcs(field)
            metadata = {"access": "wcs", "fallback_reason": str(error)}
        return RawAsset(
            source=self.name,
            key=self.cache_key(field, period),
            content=content,
            url=url,
            retrieved_at=datetime.now(UTC),
            metadata=metadata,
        )

    def to_table(self, raw: RawAsset, field: Field) -> pd.DataFrame:
        document = json.loads(raw.content)
        rows = [
            self._row(layer["name"], depth, field, raw.dataset_id)
            for layer in document["properties"]["layers"]
            for depth in layer["depths"]
        ]
        frame = pd.DataFrame(rows)
        for column in STAT_TO_COLUMN.values():
            frame[column] = frame[column].astype("float64")
        return frame

    def provenance(self, raw: RawAsset) -> Provenance:
        notes = "Predição por Quantile Regression Forests. Valores em unidade convencional."
        if raw.metadata.get("access") == "wcs":
            reason = raw.metadata.get("fallback_reason", "")
            notes += f" Via WCS (plano B), porque a REST falhou: {reason}"
        return Provenance(
            dataset_id=raw.dataset_id,
            source="ISRIC SoilGrids",
            product="Propriedades do solo por ponto (média, Q0.05, Q0.95)",
            version=SOILGRIDS_VERSION,
            url=raw.url,
            retrieved_at=raw.retrieved_at,
            spatial_res="250 m",
            temporal_res="estática",
            info_type=InfoType.ESTIMATED,
            notes=notes,
        )

    def _fetch_rest(self, field: Field) -> tuple[bytes, str]:
        params = {
            "lon": field.lon,
            "lat": field.lat,
            "property": list(SOILGRIDS_PROPERTIES),
            "depth": list(SOILGRIDS_DEPTHS),
            "value": list(SOILGRIDS_STATS),
        }
        response = self.session.get(SOILGRIDS_REST_URL, params=params, timeout=REST_TIMEOUT_S)
        response.raise_for_status()
        _check_rest_document(response.content)
        return response.content, response.url

    def _fetch_wcs(self, field: Field) -> tuple[bytes, str]:
        jobs = [
            (prop, depth, stat)
            for prop in SOILGRIDS_PROPERTIES
            for depth in SOILGRIDS_DEPTHS
            for stat in SOILGRIDS_STATS
        ]
        with ThreadPoolExecutor(max_workers=WCS_WORKERS) as pool:
            values = list(pool.map(lambda job: self._read_wcs_pixel(field, *job), jobs))
        by_job = dict(zip(jobs, values, strict=True))
        # Monto o mesmo formato da API REST, pra ter um parser só.
        document = {
            "type": "Feature",
            "geometry": {"type": "Point", "coordinates": [field.lon, field.lat]},
            "properties": {
                "layers": [
                    {
                        "name": prop,
                        "unit_measure": {"mapped_units": UNIT_CONVERSIONS[prop].mapped_unit},
                        "depths": [
                            {
                                "label": depth,
                                "range": _depth_range(depth),
                                "values": {s: by_job[(prop, depth, s)] for s in SOILGRIDS_STATS},
                            }
                            for depth in SOILGRIDS_DEPTHS
                        ],
                    }
                    for prop in SOILGRIDS_PROPERTIES
                ]
            },
            "fieldwise_access": "wcs",
        }
        return json.dumps(document).encode("utf-8"), SOILGRIDS_WCS_URL

    def _read_wcs_pixel(self, field: Field, prop: str, depth: str, stat: str) -> int | None:
        coverage = f"{prop}_{depth}_{stat}"
        params = [
            ("map", f"/map/{prop}.map"),
            ("SERVICE", "WCS"),
            ("VERSION", "2.0.1"),
            ("REQUEST", "GetCoverage"),
            ("COVERAGEID", coverage),
            ("FORMAT", "GEOTIFF_INT16"),
            ("SUBSET", f"long({field.lon - WCS_HALF_BOX_DEG},{field.lon + WCS_HALF_BOX_DEG})"),
            ("SUBSET", f"lat({field.lat - WCS_HALF_BOX_DEG},{field.lat + WCS_HALF_BOX_DEG})"),
            ("SUBSETTINGCRS", EPSG_4326_URI),
            ("OUTPUTCRS", EPSG_4326_URI),
        ]
        try:
            response = self.session.get(SOILGRIDS_WCS_URL, params=params, timeout=WCS_TIMEOUT_S)
            response.raise_for_status()
        except requests.RequestException as error:
            raise SoilGridsUnavailableError(f"WCS falhou em {coverage}: {error}") from error
        return _center_pixel(response.content, field, coverage)

    @staticmethod
    def _row(prop: str, depth: dict[str, Any], field: Field, dataset_id: str) -> dict[str, Any]:
        conversion = UNIT_CONVERSIONS[prop]
        values = depth.get("values", {})
        row: dict[str, Any] = {
            "field_id": field.id,
            "property": prop,
            "depth_top_cm": int(depth["range"]["top_depth"]),
            "depth_bottom_cm": int(depth["range"]["bottom_depth"]),
        }
        for stat, column in STAT_TO_COLUMN.items():
            value = values.get(stat)
            # Aqui o nodata do SoilGrids (−32768) vira nulo, nunca número.
            is_missing = value is None or value == SOILGRIDS_NODATA
            row[column] = None if is_missing else value / conversion.divisor
        row["unit"] = conversion.conventional_unit
        row["dataset_id"] = dataset_id
        return row


def _check_rest_document(content: bytes) -> None:
    # Já vi API devolver 200 com página de manutenção. Sem as camadas certas, vou pro WCS.
    try:
        layers = json.loads(content)["properties"]["layers"]
        names = {layer["name"] for layer in layers if layer.get("depths")}
    except (ValueError, KeyError, TypeError) as error:
        raise SoilGridsRestInvalidError(f"REST mandou um corpo inesperado: {error!r}") from error
    missing = sorted(set(SOILGRIDS_PROPERTIES) - names)
    if missing:
        raise SoilGridsRestInvalidError(f"REST veio sem as propriedades {missing}")


def _depth_range(label: str) -> dict[str, Any]:
    top, bottom = label.removesuffix("cm").split("-")
    return {"top_depth": int(top), "bottom_depth": int(bottom), "unit_depth": "cm"}


def _center_pixel(content: bytes, field: Field, coverage: str) -> int | None:
    if not content.startswith(TIFF_MAGIC_NUMBERS):
        preview = content[:ERROR_PREVIEW_CHARS].decode("utf-8", errors="replace")
        raise SoilGridsUnavailableError(f"WCS não mandou um GeoTIFF em {coverage}: {preview}")
    with MemoryFile(content) as memory, memory.open() as dataset:
        row, col = dataset.index(field.lon, field.lat)
        # Se o ponto cair na borda, eu fico com o pixel mais perto dentro da imagem.
        row = min(max(row, 0), dataset.height - 1)
        col = min(max(col, 0), dataset.width - 1)
        value = int(dataset.read(1)[row, col])
    return None if value == SOILGRIDS_NODATA else value
