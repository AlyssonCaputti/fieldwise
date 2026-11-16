import json
import logging
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, date, datetime, timedelta
from typing import Any

import pandas as pd
import requests

from fieldwise_data.domain.field import Field
from fieldwise_data.domain.period import DateRange
from fieldwise_data.domain.provenance import InfoType, Provenance
from fieldwise_data.sources.base import DataSource, RawAsset

logger = logging.getLogger(__name__)

MODIS_PRODUCT = "MOD13Q1"
MODIS_VERSION = "061"
ORNL_URL = "https://modis.ornl.gov/rst/api/v1"
NDVI_BAND = "250m_16_days_NDVI"
RELIABILITY_BAND = "250m_16_days_pixel_reliability"
DOY_BAND = "250m_16_days_composite_day_of_the_year"
MODIS_BANDS = (NDVI_BAND, RELIABILITY_BAND, DOY_BAND)
# Fill de cada banda, tirado de /MOD13Q1/bands da ORNL.
BAND_FILL = {NDVI_BAND: -3000, RELIABILITY_BAND: -1, DOY_BAND: -1}
NDVI_SCALE = 0.0001

# A ORNL aceita no máximo 10 datas por pedido e devolve 502 com mais de ~8 em paralelo.
DATES_PER_REQUEST = 10
ORNL_WORKERS = 6
ORNL_TIMEOUT_S = 180.0
ORNL_ATTEMPTS = 4
ORNL_RETRY_WAIT_S = 10.0
SERVER_ERROR_STATUS = 500


class OrnlResponseError(RuntimeError):
    """A ORNL respondeu, mas não com o recorte que eu pedi."""


class ModisNdviSource(DataSource):
    """NDVI MODIS de 250 m desde 2000 no ponto do talhão (ORNL, sem login) → ndvi_talhao."""

    name = "modis_ndvi"
    table = "ndvi_talhao"

    def __init__(self, session: requests.Session | None = None) -> None:
        self.session = session or requests.Session()

    def cache_key(self, field: Field, period: DateRange) -> str:
        # Chave por mês: o histórico longo é baixado de novo no máximo 1 vez por mês.
        return f"{field.id}_{field.lat:.4f}_{field.lon:.4f}_{period.end:%Y%m}.json"

    def fetch(self, field: Field, period: DateRange) -> RawAsset:
        dates = self._available_dates(field, period.end)
        chunks = [dates[i : i + DATES_PER_REQUEST] for i in range(0, len(dates), DATES_PER_REQUEST)]
        jobs = [(band, chunk) for band in MODIS_BANDS for chunk in chunks]
        with ThreadPoolExecutor(max_workers=ORNL_WORKERS) as pool:
            answers = list(pool.map(lambda job: self._subset(field, *job), jobs))
        document = _merge_answers(field, answers)
        return RawAsset(
            source=self.name,
            key=self.cache_key(field, period),
            content=json.dumps(document).encode("utf-8"),
            url=f"{ORNL_URL}/{MODIS_PRODUCT}/subset",
            retrieved_at=datetime.now(UTC),
            metadata={"access": "ornl-rest", "requests": str(len(jobs))},
        )

    def to_table(self, raw: RawAsset, field: Field) -> pd.DataFrame:
        document = json.loads(raw.content)
        bands = document["bands"]
        rows = []
        for modis_date, calendar_date in sorted(document["calendar"].items()):
            start = date.fromisoformat(calendar_date)
            ndvi = _valid(bands[NDVI_BAND].get(modis_date), NDVI_BAND)
            reliability = _valid(bands[RELIABILITY_BAND].get(modis_date), RELIABILITY_BAND)
            doy = _valid(bands[DOY_BAND].get(modis_date), DOY_BAND)
            rows.append(
                {
                    "field_id": field.id,
                    "date": _observation_date(start, doy),
                    "source": MODIS_PRODUCT,
                    "ndvi": None if ndvi is None else ndvi * NDVI_SCALE,
                    "pixel_reliability": reliability,
                    "composite_start": start,
                    "clear_pixels": None,
                    "tile": document["tile"],
                    "dataset_id": raw.dataset_id,
                }
            )
        return normalize_ndvi_frame(pd.DataFrame(rows))

    def provenance(self, raw: RawAsset) -> Provenance:
        return Provenance(
            dataset_id=raw.dataset_id,
            source="NASA LP DAAC via ORNL DAAC MODIS Web Service",
            product=f"{MODIS_PRODUCT} (NDVI 16 dias, pixel do ponto)",
            version=MODIS_VERSION,
            url=raw.url,
            retrieved_at=raw.retrieved_at,
            spatial_res="250 m",
            temporal_res="16 dias",
            info_type=InfoType.OBSERVED,
            notes="NDVI × 0,0001. Fill (−3000/−1) virou nulo. date = dia real do composto.",
        )

    def _available_dates(self, field: Field, end: date) -> list[str]:
        response = self.session.get(
            f"{ORNL_URL}/{MODIS_PRODUCT}/dates",
            params={"latitude": field.lat, "longitude": field.lon},
            timeout=ORNL_TIMEOUT_S,
        )
        response.raise_for_status()
        return [
            item["modis_date"]
            for item in response.json()["dates"]
            if date.fromisoformat(item["calendar_date"]) <= end
        ]

    def _subset(self, field: Field, band: str, chunk: list[str]) -> dict[str, Any]:
        params = {
            "latitude": field.lat,
            "longitude": field.lon,
            "band": band,
            "startDate": chunk[0],
            "endDate": chunk[-1],
            "kmAboveBelow": 0,
            "kmLeftRight": 0,
        }
        url = f"{ORNL_URL}/{MODIS_PRODUCT}/subset"
        for attempt in range(1, ORNL_ATTEMPTS + 1):
            response = self.session.get(url, params=params, timeout=ORNL_TIMEOUT_S)
            # O servidor da ORNL engasga às vezes (502). Espero um pouco e tento de novo.
            if response.status_code < SERVER_ERROR_STATUS or attempt == ORNL_ATTEMPTS:
                break
            logger.warning("ORNL deu %s em %s; tentativa %s.", response.status_code, band, attempt)
            time.sleep(ORNL_RETRY_WAIT_S * attempt)
        response.raise_for_status()
        answer = response.json()
        if not isinstance(answer, dict) or "subset" not in answer:
            raise OrnlResponseError(f"A ORNL não mandou o recorte de {band}: {str(answer)[:200]}")
        return answer


def _merge_answers(field: Field, answers: list[dict[str, Any]]) -> dict[str, Any]:
    bands: dict[str, dict[str, int]] = {band: {} for band in MODIS_BANDS}
    calendar: dict[str, str] = {}
    tiles: set[str] = set()
    for answer in answers:
        for item in answer["subset"]:
            bands[item["band"]][item["modis_date"]] = int(item["data"][0])
            calendar[item["modis_date"]] = item["calendar_date"]
            tiles.add(item["tile"])
    return {
        "product": MODIS_PRODUCT,
        "latitude": field.lat,
        "longitude": field.lon,
        "tile": ",".join(sorted(tiles)),
        "calendar": calendar,
        "bands": bands,
    }


def _valid(value: int | None, band: str) -> int | None:
    # Aqui o fill da banda vira nulo, nunca número.
    return None if value is None or value == BAND_FILL[band] else int(value)


def _observation_date(start: date, doy: int | None) -> date:
    if doy is None:
        return start
    observed = date(start.year, 1, 1) + timedelta(days=doy - 1)
    # O composto de dezembro pode ter o dia escolhido já em janeiro do ano seguinte.
    if observed < start:
        observed = date(start.year + 1, 1, 1) + timedelta(days=doy - 1)
    return observed


NDVI_COLUMNS = (
    "field_id",
    "date",
    "source",
    "ndvi",
    "pixel_reliability",
    "composite_start",
    "clear_pixels",
    "tile",
    "dataset_id",
)


def normalize_ndvi_frame(frame: pd.DataFrame) -> pd.DataFrame:
    """Deixa o ndvi_talhao com as mesmas colunas e tipos, venha do MODIS ou do HLS."""
    frame = frame.reindex(columns=list(NDVI_COLUMNS))
    frame["ndvi"] = frame["ndvi"].astype("float64")
    frame["pixel_reliability"] = frame["pixel_reliability"].astype("Int64")
    frame["clear_pixels"] = frame["clear_pixels"].astype("Int64")
    frame["composite_start"] = pd.to_datetime(frame["composite_start"]).dt.date
    return frame.sort_values("date").reset_index(drop=True)
