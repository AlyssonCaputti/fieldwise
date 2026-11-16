"""Tabelas pequenas calculadas a partir das tabelas das fontes (sem rede)."""

from dataclasses import dataclass
from datetime import UTC, datetime

import pandas as pd

from fieldwise_data.domain.field import Field
from fieldwise_data.domain.provenance import InfoType, Provenance
from fieldwise_data.storage.table_store import TableStore

# Abaixo deste NDVI eu considero o solo exposto (palha/solo nu; lavoura em pé passa de 0,5).
BARE_SOIL_NDVI_MAX = 0.35
# Cada composto do MOD13Q1 representa 16 dias.
MODIS_COMPOSITE_DAYS = 16
# Pixel MODIS confiável: 0 = bom, 1 = marginal.
RELIABLE_PIXEL_CODES = (0, 1)
# Declive a partir do qual a erosão preocupa (classe "ondulado" da Embrapa).
STEEP_SLOPE_PCT = 8.0

BARE_SOIL_TABLE = "solo_exposto_ano"
RELIEF_SUMMARY_TABLE = "relevo_resumo"


@dataclass(frozen=True)
class DerivedReport:
    """O que eu calculei: tabela e número de linhas."""

    table: str
    rows: int


def bare_days_by_year(ndvi: pd.DataFrame, field: Field, dataset_id: str) -> pd.DataFrame:
    """Dias de solo exposto por ano: compostos MODIS confiáveis com NDVI < limiar × 16 dias."""
    modis = ndvi[(ndvi["field_id"] == field.id) & (ndvi["source"] == "MOD13Q1")].copy()
    modis["year"] = pd.to_datetime(modis["composite_start"]).dt.year
    reliable = modis["pixel_reliability"].isin(RELIABLE_PIXEL_CODES) & modis["ndvi"].notna()
    modis["valid"] = reliable
    modis["bare"] = reliable & (modis["ndvi"] < BARE_SOIL_NDVI_MAX)
    yearly = modis.groupby("year").agg(
        composites=("valid", "size"),
        valid_composites=("valid", "sum"),
        bare_composites=("bare", "sum"),
    )
    yearly["bare_days"] = yearly["bare_composites"] * MODIS_COMPOSITE_DAYS
    frame = yearly.reset_index().astype("int64")
    frame.insert(0, "field_id", field.id)
    frame["dataset_id"] = dataset_id
    return frame


def relief_summary(relief: pd.DataFrame, field: Field, dataset_id: str) -> pd.DataFrame:
    """Parcelas da janela: baixada (geada), declive forte e declive médio."""
    cells = relief[relief["field_id"] == field.id]
    center = cells[cells["is_field_cell"]]
    return pd.DataFrame(
        [
            {
                "field_id": field.id,
                "cells": len(cells),
                "mean_slope_pct": round(float(cells["slope_pct"].mean()), 2),
                "steep_share": round(float((cells["slope_pct"] >= STEEP_SLOPE_PCT).mean()), 3),
                "frost_prone_share": round(float(cells["frost_prone"].astype(float).mean()), 3),
                "field_cell_slope_pct": float(center["slope_pct"].iloc[0]) if len(center) else None,
                "field_cell_tpi_m": float(center["tpi_m"].iloc[0]) if len(center) else None,
                "dataset_id": dataset_id,
            }
        ]
    )


def build_derived_tables(field: Field, store: TableStore) -> list[DerivedReport]:
    """Recalculo as tabelas derivadas das fontes que já estão no disco."""
    reports = []
    if store.path("ndvi_talhao").exists():
        ndvi = store.read("ndvi_talhao")
        mine = ndvi[(ndvi["field_id"] == field.id) & (ndvi["source"] == "MOD13Q1")]
        if len(mine):
            origin = str(mine["dataset_id"].iloc[0])
            frame = bare_days_by_year(ndvi, field, _derived_id(BARE_SOIL_TABLE, origin))
            note = (
                f"Compostos MOD13Q1 com pixel_reliability 0–1 e NDVI < {BARE_SOIL_NDVI_MAX}, "
                f"× {MODIS_COMPOSITE_DAYS} dias. Origem: {origin}."
            )
            reports.append(_write(store, BARE_SOIL_TABLE, frame, field, "16 dias → anual", note))
    if store.path("relevo_zonas").exists():
        relief = store.read("relevo_zonas")
        mine = relief[relief["field_id"] == field.id]
        if len(mine):
            origin = str(mine["dataset_id"].iloc[0])
            frame = relief_summary(relief, field, _derived_id(RELIEF_SUMMARY_TABLE, origin))
            note = f"Declive forte = ≥ {STEEP_SLOPE_PCT} %. Origem: {origin}."
            reports.append(_write(store, RELIEF_SUMMARY_TABLE, frame, field, "estática", note))
    return reports


def _derived_id(table: str, origin: str) -> str:
    # Mesmo formato "<fonte>/<chave>": a "fonte" aqui é a própria tabela derivada.
    return f"{table}/{origin.replace('/', '__')}"


def _write(
    store: TableStore, table: str, frame: pd.DataFrame, field: Field, temporal: str, note: str
) -> DerivedReport:
    provenance = Provenance(
        dataset_id=str(frame["dataset_id"].iloc[0]),
        source="FIELDWISE (calculado)",
        product=table,
        version="1",
        url="",
        retrieved_at=datetime.now(UTC),
        spatial_res="talhão",
        temporal_res=temporal,
        info_type=InfoType.DERIVED,
        notes=note,
    )
    return DerivedReport(table, store.write(table, frame, field.id, provenance))
