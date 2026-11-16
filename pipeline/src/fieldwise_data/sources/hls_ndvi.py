import json
import logging
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, date, datetime, timedelta
from typing import Any

import numpy as np
import pandas as pd
import rasterio
import requests
from rasterio.errors import RasterioIOError
from rasterio.warp import transform as reproject_points
from rasterio.windows import Window

from fieldwise_data.domain.field import Field
from fieldwise_data.domain.period import DateRange
from fieldwise_data.domain.provenance import InfoType, Provenance
from fieldwise_data.sources.base import DataSource, RawAsset
from fieldwise_data.sources.earthdata import EarthdataAuth, search_granules
from fieldwise_data.sources.modis_ndvi import NDVI_COLUMNS, normalize_ndvi_frame

logger = logging.getLogger(__name__)

HLS_VERSION = "2.0"
HLS_URL = (
    "https://data.lpdaac.earthdatacloud.nasa.gov/lp-prod-protected/"
    "{collection}.020/{granule}/{granule}.{band}.tif"
)
# A banda NIR muda de nome entre Landsat (B05) e Sentinel-2 (B8A).
BANDS_BY_COLLECTION: dict[str, dict[str, str]] = {
    "HLSL30": {"red": "B04", "nir": "B05", "fmask": "Fmask"},
    "HLSS30": {"red": "B04", "nir": "B8A", "fmask": "Fmask"},
}
# Só as últimas 3 safras: o histórico longo fica com o MODIS.
HLS_LOOKBACK_DAYS = 3 * 365
MAX_CLOUD_COVER_PCT = 70
# Janela de 3 × 3 pixels de 30 m (90 m) em volta do ponto.
WINDOW_PIXELS = 3
REFLECTANCE_FILL = -9999
FMASK_FILL = 255
# Bits 0–5 da Fmask: cirro, nuvem, adjacente a nuvem, sombra, neve/gelo, água.
FMASK_NOT_CLEAR_BITS = 0b0011_1111
HLS_WORKERS = 8
HTTP_TIMEOUT_S = 60.0
GDAL_OPTIONS = {"GDAL_DISABLE_READDIR_ON_OPEN": "EMPTY_DIR", "GDAL_HTTP_MAX_RETRY": "3"}


class CogWindowReader:
    """Lê só uma janela pequena de um COG protegido do Earthdata, sem baixar o arquivo."""

    def __init__(self, session: requests.Session | None = None) -> None:
        self._session = session

    def read(self, url: str, lon: float, lat: float, size: int) -> list[int]:
        signed_url = self._signed_url(url)
        with rasterio.Env(**GDAL_OPTIONS), rasterio.open(signed_url) as dataset:
            xs, ys = reproject_points("EPSG:4326", dataset.crs, [lon], [lat])
            row, col = dataset.index(xs[0], ys[0])
            half = size // 2
            window = Window(col - half, row - half, size, size)
            values = dataset.read(1, window=window, boundless=True, fill_value=dataset.nodata)
        return [int(value) for value in values.ravel()]

    def _signed_url(self, url: str) -> str:
        # O GDAL repassa o Bearer pro CloudFront e leva 403. Então eu resolvo o redirecionamento
        # aqui e entrego ao rasterio a URL já assinada, sem token nenhum.
        session = self._session or EarthdataAuth().session()
        response = session.get(url, allow_redirects=False, timeout=HTTP_TIMEOUT_S)
        if response.status_code in (301, 302, 303, 307, 308):
            return response.headers["Location"]
        response.raise_for_status()
        return url


class HlsNdviSource(DataSource):
    """NDVI de 30 m do HLS (Landsat + Sentinel-2) nas últimas safras → ndvi_talhao."""

    name = "hls_ndvi"
    table = "ndvi_talhao"

    def __init__(
        self,
        cmr_session: requests.Session | None = None,
        reader: CogWindowReader | None = None,
        lookback_days: int = HLS_LOOKBACK_DAYS,
    ) -> None:
        self.cmr_session = cmr_session or requests.Session()
        self.reader = reader or CogWindowReader()
        self.lookback_days = lookback_days

    def cache_key(self, field: Field, period: DateRange) -> str:
        return f"{field.id}_{field.lat:.4f}_{field.lon:.4f}_{period.end:%Y%m}.json"

    def fetch(self, field: Field, period: DateRange) -> RawAsset:
        start = period.end - timedelta(days=self.lookback_days)
        granules = self._search(field, start, period.end)
        tile = _main_tile(granules)
        chosen = [granule for granule in granules if granule["tile"] == tile]
        with ThreadPoolExecutor(max_workers=HLS_WORKERS) as pool:
            results = list(pool.map(lambda granule: self._read_granule(field, granule), chosen))
        failed = [
            granule["id"] for granule, values in zip(chosen, results, strict=True) if not values
        ]
        document = {
            "tile": tile,
            "start": start.isoformat(),
            "end": period.end.isoformat(),
            "max_cloud_cover_pct": MAX_CLOUD_COVER_PCT,
            "granules": [
                {**granule, **values}
                for granule, values in zip(chosen, results, strict=True)
                if values
            ],
            "failed": failed,
        }
        return RawAsset(
            source=self.name,
            key=self.cache_key(field, period),
            content=json.dumps(document).encode("utf-8"),
            url=HLS_URL.format(collection="HLS{L30,S30}", granule="<id>", band="<banda>"),
            retrieved_at=datetime.now(UTC),
            metadata={"access": "cog-window", "tile": tile or "", "failed": str(len(failed))},
        )

    def to_table(self, raw: RawAsset, field: Field) -> pd.DataFrame:
        document = json.loads(raw.content)
        rows = [_granule_row(granule, field, raw.dataset_id) for granule in document["granules"]]
        frame = pd.DataFrame(rows, columns=list(NDVI_COLUMNS))
        # O mesmo satélite pode passar duas vezes no dia: fico com a cena de mais pixels limpos.
        frame = frame.sort_values("clear_pixels", ascending=False, kind="stable")
        return normalize_ndvi_frame(frame.drop_duplicates(["date", "source"]))

    def provenance(self, raw: RawAsset) -> Provenance:
        failed = raw.metadata.get("failed", "0")
        return Provenance(
            dataset_id=raw.dataset_id,
            source="NASA LP DAAC (HLS)",
            product="HLSL30 + HLSS30, NDVI médio dos pixels limpos numa janela 3×3",
            version=HLS_VERSION,
            url=raw.url,
            retrieved_at=raw.retrieved_at,
            spatial_res="30 m (janela de 90 m)",
            temporal_res="2–3 dias (sem nuvem: menos)",
            info_type=InfoType.OBSERVED,
            notes=(
                f"Tile MGRS {raw.metadata.get('tile', '')}. "
                f"Nuvem da cena ≤ {MAX_CLOUD_COVER_PCT} %. "
                f"Fmask bits 0–5 = 0. NIR: B05 (L30) / B8A (S30). Grânulos que falharam: {failed}."
            ),
        )

    def _search(self, field: Field, start: date, end: date) -> list[dict[str, Any]]:
        granules = []
        for collection in BANDS_BY_COLLECTION:
            params = {
                "short_name": collection,
                "version": HLS_VERSION,
                "point": f"{field.lon},{field.lat}",
                "temporal": f"{start.isoformat()}T00:00:00Z,{end.isoformat()}T23:59:59Z",
                "cloud_cover": f"0,{MAX_CLOUD_COVER_PCT}",
            }
            for item in search_granules(self.cmr_session, params):
                granules.append(_describe(collection, str(item["umm"]["GranuleUR"])))  # type: ignore[index]
        return granules

    def _read_granule(self, field: Field, granule: dict[str, Any]) -> dict[str, list[int]]:
        bands = BANDS_BY_COLLECTION[granule["collection"]]
        try:
            return {
                role: self.reader.read(
                    HLS_URL.format(
                        collection=granule["collection"], granule=granule["id"], band=band
                    ),
                    field.lon,
                    field.lat,
                    WINDOW_PIXELS,
                )
                for role, band in bands.items()
            }
        # Um grânulo com problema não derruba os outros: eu anoto no bruto como falho.
        except (RasterioIOError, requests.RequestException) as error:
            logger.warning("HLS: não consegui ler %s (%s).", granule["id"], error)
            return {}


def _describe(collection: str, granule_id: str) -> dict[str, Any]:
    # O nome já diz tudo: HLS.S30.T21JZN.2026244T133831.v2.0 → tile e dia do ano.
    parts = granule_id.split(".")
    acquired = datetime.strptime(parts[3][:7], "%Y%j").date()
    return {
        "id": granule_id,
        "collection": collection,
        "tile": parts[2].removeprefix("T"),
        "date": acquired.isoformat(),
    }


def _main_tile(granules: list[dict[str, Any]]) -> str | None:
    # O ponto pode cair em dois tiles MGRS. Fico com o que mais aparece, pra série ser coerente.
    counts = Counter(granule["tile"] for granule in granules)
    if not counts:
        return None
    return min(counts, key=lambda tile: (-counts[tile], tile))


def _granule_row(granule: dict[str, Any], field: Field, dataset_id: str) -> dict[str, Any]:
    red = np.array(granule["red"], dtype="float64")
    nir = np.array(granule["nir"], dtype="float64")
    fmask = np.array(granule["fmask"], dtype="int64")
    clear = (
        (fmask != FMASK_FILL)
        & ((fmask & FMASK_NOT_CLEAR_BITS) == 0)
        & (red != REFLECTANCE_FILL)
        & (nir != REFLECTANCE_FILL)
        & (red + nir > 0)
    )
    ndvi = (nir[clear] - red[clear]) / (nir[clear] + red[clear])
    return {
        "field_id": field.id,
        "date": date.fromisoformat(granule["date"]),
        "source": granule["collection"],
        "ndvi": float(ndvi.mean()) if clear.any() else None,
        "pixel_reliability": None,
        "composite_start": None,
        "clear_pixels": int(clear.sum()),
        "tile": granule["tile"],
        "dataset_id": dataset_id,
    }
