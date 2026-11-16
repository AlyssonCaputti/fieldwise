import math
from datetime import UTC, datetime
from io import BytesIO

import numpy as np
import pandas as pd
import requests
from rasterio.io import MemoryFile, ZipMemoryFile
from rasterio.merge import merge
from rasterio.transform import Affine

from fieldwise_data.domain.field import Field
from fieldwise_data.domain.period import DateRange
from fieldwise_data.domain.provenance import InfoType, Provenance
from fieldwise_data.sources.base import DataSource, RawAsset
from fieldwise_data.sources.earthdata import EarthdataAuth

NASADEM_VERSION = "001"
NASADEM_URL = (
    "https://data.lpdaac.earthdatacloud.nasa.gov/lp-prod-protected/NASADEM_HGT.001/"
    "NASADEM_HGT_{tile}/NASADEM_HGT_{tile}.zip"
)
NASADEM_VOID = -32768
NASADEM_TIMEOUT_S = 300.0
NOT_FOUND_STATUS = 404
METERS_PER_DEGREE = 111_320.0

# Janela de análise: um quadrado de 2 km em volta do ponto.
ANALYSIS_HALF_SIZE_M = 1000.0
# Raio do TPI: a cota de cada célula comparada com a média num círculo de 300 m.
TPI_RADIUS_M = 300.0
# Baixada onde o ar frio acumula: pelo menos 2 m abaixo da vizinhança.
FROST_TPI_THRESHOLD_M = -2.0
# Classes de declive da Embrapa (%), do limite de cima de cada classe.
EROSION_CLASSES: tuple[tuple[float, str], ...] = (
    (3.0, "plano"),
    (8.0, "suave"),
    (20.0, "ondulado"),
    (math.inf, "forte"),
)

RELIEF_COLUMNS = (
    "field_id",
    "lat",
    "lon",
    "offset_east_m",
    "offset_north_m",
    "is_field_cell",
    "elevation_m",
    "slope_pct",
    "tpi_m",
    "frost_prone",
    "erosion_class",
    "dataset_id",
)


class NasademTileMissingError(RuntimeError):
    """Nenhum tile do NASADEM cobre o ponto (mar, ou fora de 60° S–60° N)."""


class NasademSource(DataSource):
    """Relevo de 30 m em volta do talhão (NASADEM) → relevo_zonas: declive, TPI e classes."""

    name = "nasadem"
    table = "relevo_zonas"

    def __init__(
        self,
        session: requests.Session | None = None,
        half_size_m: float = ANALYSIS_HALF_SIZE_M,
        tpi_radius_m: float = TPI_RADIUS_M,
    ) -> None:
        self._session = session
        self.half_size_m = half_size_m
        self.tpi_radius_m = tpi_radius_m

    def cache_key(self, field: Field, period: DateRange) -> str:
        # O relevo é estático (2000): a chave é só o ponto e a janela.
        return f"{field.id}_{field.lat:.4f}_{field.lon:.4f}_{self.half_size_m:.0f}m.tif"

    def fetch(self, field: Field, period: DateRange) -> RawAsset:
        bounds = self._read_bounds(field)
        tiles = tiles_covering(*bounds)
        archives = {tile: self._download(tile) for tile in tiles}
        found = {tile: data for tile, data in archives.items() if data is not None}
        if not found:
            raise NasademTileMissingError(f"Nenhum tile NASADEM em {tiles} para {field.id}.")
        return RawAsset(
            source=self.name,
            key=self.cache_key(field, period),
            content=_crop_mosaic(found, bounds),
            url=NASADEM_URL.format(tile=sorted(found)[0]),
            retrieved_at=datetime.now(UTC),
            metadata={"access": "lpdaac-tile", "tiles": ",".join(sorted(found))},
        )

    def to_table(self, raw: RawAsset, field: Field) -> pd.DataFrame:
        with MemoryFile(raw.content) as memory, memory.open() as dataset:
            elevation = dataset.read(1).astype("float64")
            transform = dataset.transform
        # Aqui o void do NASADEM (−32768) vira NaN, nunca cota.
        elevation[elevation == NASADEM_VOID] = np.nan
        cell_y_m = abs(transform.e) * METERS_PER_DEGREE
        cell_x_m = transform.a * METERS_PER_DEGREE * math.cos(math.radians(field.lat))
        slope = slope_percent(elevation, cell_x_m, cell_y_m)
        tpi = topographic_position(elevation, cell_x_m, cell_y_m, self.tpi_radius_m)
        return self._cells(field, raw, transform, elevation, slope, tpi, cell_x_m, cell_y_m)

    def provenance(self, raw: RawAsset) -> Provenance:
        return Provenance(
            dataset_id=raw.dataset_id,
            source="NASA LP DAAC",
            product="NASADEM_HGT → declive (%) e TPI (m)",
            version=NASADEM_VERSION,
            url=raw.url,
            retrieved_at=raw.retrieved_at,
            spatial_res="1″ (~30 m)",
            temporal_res="estática (ano 2000)",
            info_type=InfoType.DERIVED,
            notes=(
                f"Tiles {raw.metadata.get('tiles', '')}. Janela de ±{self.half_size_m:.0f} m. "
                f"TPI com raio de {self.tpi_radius_m:.0f} m; baixada = TPI ≤ "
                f"{FROST_TPI_THRESHOLD_M} m. Void −32768 virou nulo."
            ),
        )

    def _read_bounds(self, field: Field) -> tuple[float, float, float, float]:
        # Leio uma margem extra do tamanho do raio do TPI pra não perder as bordas.
        half_m = self.half_size_m + self.tpi_radius_m
        half_lat = half_m / METERS_PER_DEGREE
        half_lon = half_m / (METERS_PER_DEGREE * math.cos(math.radians(field.lat)))
        return (
            field.lon - half_lon,
            field.lat - half_lat,
            field.lon + half_lon,
            field.lat + half_lat,
        )

    def _download(self, tile: str) -> bytes | None:
        session = self._session or EarthdataAuth().session()
        response = session.get(NASADEM_URL.format(tile=tile), timeout=NASADEM_TIMEOUT_S)
        if response.status_code == NOT_FOUND_STATUS:
            return None
        response.raise_for_status()
        return response.content

    def _cells(
        self,
        field: Field,
        raw: RawAsset,
        transform: Affine,
        elevation: np.ndarray,
        slope: np.ndarray,
        tpi: np.ndarray,
        cell_x_m: float,
        cell_y_m: float,
    ) -> pd.DataFrame:
        rows, cols = np.indices(elevation.shape)
        lon = transform.c + (cols + 0.5) * transform.a
        lat = transform.f + (rows + 0.5) * transform.e
        east_m = (lon - field.lon) / transform.a * cell_x_m
        north_m = (lat - field.lat) / abs(transform.e) * cell_y_m
        inside = (np.abs(east_m) <= self.half_size_m) & (np.abs(north_m) <= self.half_size_m)
        center = np.unravel_index(np.argmin(np.hypot(east_m, north_m)), elevation.shape)
        is_center = np.zeros(elevation.shape, dtype=bool)
        is_center[center] = True
        frame = pd.DataFrame(
            {
                "field_id": field.id,
                "lat": lat[inside],
                "lon": lon[inside],
                "offset_east_m": east_m[inside].round(1),
                "offset_north_m": north_m[inside].round(1),
                "is_field_cell": is_center[inside],
                "elevation_m": elevation[inside],
                "slope_pct": slope[inside].round(2),
                "tpi_m": tpi[inside].round(2),
            }
        )
        frame["frost_prone"] = (frame["tpi_m"] <= FROST_TPI_THRESHOLD_M).astype("boolean")
        frame.loc[frame["tpi_m"].isna(), "frost_prone"] = pd.NA
        frame["erosion_class"] = frame["slope_pct"].map(erosion_class)
        frame["dataset_id"] = raw.dataset_id
        return frame[list(RELIEF_COLUMNS)]


def tiles_covering(west: float, south: float, east: float, north: float) -> list[str]:
    """Nomes dos tiles de 1° (ex.: s25w054) que tocam a caixa."""
    return [
        _tile_name(lat, lon)
        for lat in range(math.floor(south), math.floor(north) + 1)
        for lon in range(math.floor(west), math.floor(east) + 1)
    ]


def _tile_name(lat: int, lon: int) -> str:
    lat_part = f"{'n' if lat >= 0 else 's'}{abs(lat):02d}"
    lon_part = f"{'e' if lon >= 0 else 'w'}{abs(lon):03d}"
    return lat_part + lon_part


def slope_percent(elevation: np.ndarray, cell_x_m: float, cell_y_m: float) -> np.ndarray:
    """Declive em % por diferenças centrais."""
    d_north, d_east = np.gradient(elevation, cell_y_m, cell_x_m)
    return np.hypot(d_east, d_north) * 100.0


def topographic_position(
    elevation: np.ndarray, cell_x_m: float, cell_y_m: float, radius_m: float
) -> np.ndarray:
    """TPI: cota menos a média da vizinhança circular (sem contar a própria célula)."""
    reach_y = int(radius_m // cell_y_m)
    reach_x = int(radius_m // cell_x_m)
    padded = np.pad(elevation, ((reach_y, reach_y), (reach_x, reach_x)), constant_values=np.nan)
    total = np.zeros_like(elevation)
    count = np.zeros_like(elevation)
    height, width = elevation.shape
    for dy in range(-reach_y, reach_y + 1):
        for dx in range(-reach_x, reach_x + 1):
            if (dy, dx) == (0, 0) or math.hypot(dy * cell_y_m, dx * cell_x_m) > radius_m:
                continue
            window = padded[
                reach_y + dy : reach_y + dy + height, reach_x + dx : reach_x + dx + width
            ]
            valid = ~np.isnan(window)
            total += np.where(valid, window, 0.0)
            count += valid
    with np.errstate(invalid="ignore", divide="ignore"):
        return elevation - total / count


def erosion_class(slope_pct: float) -> str | None:
    if pd.isna(slope_pct):
        return None
    return next(label for limit, label in EROSION_CLASSES if slope_pct < limit)


def _crop_mosaic(archives: dict[str, bytes], bounds: tuple[float, float, float, float]) -> bytes:
    # Abro cada .hgt de dentro do zip em memória e recorto só a janela (o tile não vai pro bruto).
    files = [ZipMemoryFile(BytesIO(data)) for data in archives.values()]
    try:
        datasets = [
            memory.open(f"{tile}.hgt") for memory, tile in zip(files, archives, strict=True)
        ]
        mosaic, transform = merge(datasets, bounds=bounds, nodata=NASADEM_VOID)
        for dataset in datasets:
            dataset.close()
    finally:
        for memory in files:
            memory.close()
    profile = {
        "driver": "GTiff",
        "height": mosaic.shape[1],
        "width": mosaic.shape[2],
        "count": 1,
        "dtype": "int16",
        "crs": "EPSG:4326",
        "transform": transform,
        "nodata": NASADEM_VOID,
        "compress": "deflate",
    }
    with MemoryFile() as memory:
        with memory.open(**profile) as output:
            output.write(mosaic.astype("int16"))
        return memory.read()
