import io
import json
import logging
import math
import re
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, date, datetime, timedelta
from typing import Any

import h5py
import pandas as pd
import requests
from rasterio.warp import transform as reproject_points

from fieldwise_data.domain.field import Field
from fieldwise_data.domain.period import DateRange
from fieldwise_data.domain.provenance import InfoType, Provenance
from fieldwise_data.sources.base import DataSource, RawAsset
from fieldwise_data.sources.earthdata import EarthdataAuth, search_granules

logger = logging.getLogger(__name__)

SMAP_PRODUCT = "SPL4SMGP"
SMAP_VERSION = "008"
OPENDAP_URL = "https://opendap.earthdata.nasa.gov/collections/{collection}/granules/{granule}"
SMAP_VARIABLES = ("sm_rootzone", "sm_surface")
SMAP_GROUP = "Geophysical_Data"
SMAP_FILL = -9999.0
# Os últimos 30 dias bastam pro boletim (valor recente). O histórico longo é o GWETROOT do POWER.
SMAP_LOOKBACK_DAYS = 30
SMAP_WORKERS = 8
OPENDAP_TIMEOUT_S = 120.0
GRANULE_TIME_PATTERN = re.compile(r"_(\d{8}T\d{6})_")

# Grade EASE-Grid 2.0 global de 9 km (EPSG:6933): canto noroeste e tamanho da célula em metros.
EASE2_CRS = "EPSG:6933"
EASE2_CELL_M = 9008.055210146
EASE2_X_MIN_M = -17367530.44516138
EASE2_Y_MAX_M = 7314540.79258105
EASE2_COLUMNS = 3856
EASE2_ROWS = 1624

MOISTURE_COLUMNS = (
    "field_id",
    "date",
    "sm_rootzone",
    "sm_surface",
    "n_steps",
    "cell_lat",
    "cell_lon",
    "dataset_id",
)


class SmapResponseError(RuntimeError):
    """O OPeNDAP respondeu, mas sem as variáveis que eu pedi."""


def ease2_cell(lat: float, lon: float) -> tuple[int, int]:
    """Linha e coluna da célula de 9 km que contém o ponto."""
    xs, ys = reproject_points("EPSG:4326", EASE2_CRS, [lon], [lat])
    col = math.floor((xs[0] - EASE2_X_MIN_M) / EASE2_CELL_M)
    row = math.floor((EASE2_Y_MAX_M - ys[0]) / EASE2_CELL_M)
    if not (0 <= row < EASE2_ROWS and 0 <= col < EASE2_COLUMNS):
        raise ValueError(f"Ponto fora da grade do SMAP: lat {lat}, lon {lon}")
    return row, col


def parse_point_nc4(content: bytes) -> dict[str, float | None]:
    """Lê a resposta NetCDF-4 de 1 célula do OPeNDAP. Fill vira None."""
    values: dict[str, float | None] = {}
    with h5py.File(io.BytesIO(content), "r") as document:
        paths = {name: f"{SMAP_GROUP}/{name}" for name in SMAP_VARIABLES}
        paths |= {"cell_lat": "cell_lat", "cell_lon": "cell_lon"}
        for name, path in paths.items():
            if path not in document:
                raise SmapResponseError(f"O OPeNDAP não mandou {path}.")
            value = float(document[path][()].ravel()[0])
            values[name] = None if value == SMAP_FILL else value
    return values


class SmapL4Source(DataSource):
    """Umidade do solo do SMAP L4 (modelo + satélite, 9 km) nos últimos 30 dias → umidade_solo."""

    name = "smap_l4"
    table = "umidade_solo"

    def __init__(
        self,
        session: requests.Session | None = None,
        cmr_session: requests.Session | None = None,
        lookback_days: int = SMAP_LOOKBACK_DAYS,
    ) -> None:
        self._session = session
        self.cmr_session = cmr_session or requests.Session()
        self.lookback_days = lookback_days

    def cache_key(self, field: Field, period: DateRange) -> str:
        return f"{field.id}_{field.lat:.4f}_{field.lon:.4f}_{period.end:%Y%m%d}.json"

    def fetch(self, field: Field, period: DateRange) -> RawAsset:
        row, col = ease2_cell(field.lat, field.lon)
        granules = self._search(period.end - timedelta(days=self.lookback_days), period.end)
        session = self._session or EarthdataAuth().session()
        with ThreadPoolExecutor(max_workers=SMAP_WORKERS) as pool:
            steps = list(pool.map(lambda g: self._read_step(session, g, row, col), granules))
        document = {
            "product": SMAP_PRODUCT,
            "version": SMAP_VERSION,
            "row": row,
            "col": col,
            "steps": steps,
        }
        return RawAsset(
            source=self.name,
            key=self.cache_key(field, period),
            content=json.dumps(document).encode("utf-8"),
            url=OPENDAP_URL.format(collection=self._collection(granules), granule="<granule>"),
            retrieved_at=datetime.now(UTC),
            metadata={"access": "opendap-dap4", "granules": str(len(granules))},
        )

    def to_table(self, raw: RawAsset, field: Field) -> pd.DataFrame:
        steps = pd.DataFrame(json.loads(raw.content)["steps"])
        if steps.empty:
            raise SmapResponseError("Nenhum grânulo do SMAP L4 no período.")
        steps["date"] = pd.to_datetime(steps["time"]).dt.date
        # Os 8 passos de 3 h viram uma média diária; n_steps conta quantos tinham valor.
        daily = steps.groupby("date").agg(
            sm_rootzone=("sm_rootzone", "mean"),
            sm_surface=("sm_surface", "mean"),
            n_steps=("sm_rootzone", "count"),
            cell_lat=("cell_lat", "first"),
            cell_lon=("cell_lon", "first"),
        )
        frame = daily.reset_index()
        frame.insert(0, "field_id", field.id)
        frame["dataset_id"] = raw.dataset_id
        frame["n_steps"] = frame["n_steps"].astype("int64")
        return frame[list(MOISTURE_COLUMNS)]

    def provenance(self, raw: RawAsset) -> Provenance:
        document = json.loads(raw.content)
        return Provenance(
            dataset_id=raw.dataset_id,
            source="NASA NSIDC DAAC via OPeNDAP (Earthdata Cloud)",
            product=f"{SMAP_PRODUCT} sm_rootzone e sm_surface (média diária)",
            version=SMAP_VERSION,
            url=raw.url,
            retrieved_at=raw.retrieved_at,
            spatial_res="9 km (EASE-Grid 2.0)",
            temporal_res="3 h → diária",
            info_type=InfoType.ESTIMATED,
            notes=(
                f"Célula linha {document['row']}, coluna {document['col']}. "
                "Modelo com assimilação do SMAP: é a umidade da região, não do talhão. "
                "Fill −9999 virou nulo."
            ),
        )

    def _search(self, start: date, end: date) -> list[dict[str, str]]:
        params = {
            "short_name": SMAP_PRODUCT,
            "version": SMAP_VERSION,
            "temporal": f"{start.isoformat()}T00:00:00Z,{end.isoformat()}T23:59:59Z",
            "sort_key": "start_date",
        }
        granules = []
        for item in search_granules(self.cmr_session, params):
            granule_id = str(item["umm"]["GranuleUR"])  # type: ignore[index]
            collection = str(item["meta"]["collection-concept-id"])  # type: ignore[index]
            granules.append({"id": granule_id, "collection": collection})
        return granules

    def _read_step(
        self, session: requests.Session, granule: dict[str, str], row: int, col: int
    ) -> dict[str, Any]:
        cell = f"[{row}][{col}]"
        constraint = ";".join(
            [f"/{SMAP_GROUP}/{name}{cell}" for name in SMAP_VARIABLES]
            + [f"/cell_lat{cell}", f"/cell_lon{cell}"]
        )
        url = OPENDAP_URL.format(collection=granule["collection"], granule=granule["id"])
        url += ".dap.nc4"
        response = session.get(url, params={"dap4.ce": constraint}, timeout=OPENDAP_TIMEOUT_S)
        response.raise_for_status()
        return {"time": _granule_time(granule["id"]), **parse_point_nc4(response.content)}

    @staticmethod
    def _collection(granules: list[dict[str, str]]) -> str:
        return granules[0]["collection"] if granules else "<collection>"


def _granule_time(granule_id: str) -> str:
    # O nome traz o horário central do passo de 3 h (ex.: _20261113T223000_).
    match = GRANULE_TIME_PATTERN.search(granule_id)
    if not match:
        raise SmapResponseError(f"Não achei o horário no nome do grânulo {granule_id}.")
    return datetime.strptime(match.group(1), "%Y%m%dT%H%M%S").replace(tzinfo=UTC).isoformat()
