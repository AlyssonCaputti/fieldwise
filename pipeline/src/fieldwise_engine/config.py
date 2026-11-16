import tomllib
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from fieldwise_engine.domain.crop import (
    Crop,
    Establishment,
    GrowthStage,
    StageLengths,
    ThermalCanopy,
)
from fieldwise_engine.domain.region import (
    CriterionWeights,
    Economics,
    KeyPest,
    MonthDay,
    PestBreak,
    RegionProfile,
    RiskThresholds,
    Strategy,
    WindowOption,
)
from fieldwise_engine.domain.scenario import Priority

CONFIG_DIR = Path(__file__).resolve().parents[2] / "config"
CROPS_FILE = CONFIG_DIR / "crops.toml"
REGIONS_DIR = CONFIG_DIR / "regions"


class ConfigError(ValueError):
    """Algo no TOML está faltando ou errado. A mensagem diz onde."""


def _read_toml(path: Path) -> dict[str, Any]:
    with path.open("rb") as handle:
        return tomllib.load(handle)


@dataclass(frozen=True)
class CropCatalog:
    """As culturas do crops.toml, por id."""

    crops: dict[str, Crop]

    @classmethod
    def load(cls, path: Path = CROPS_FILE) -> "CropCatalog":
        document = _read_toml(path)
        crops: dict[str, Crop] = {}
        for entry in document.get("crop", []):
            try:
                crop = _parse_crop(entry)
            except (KeyError, TypeError, ValueError) as error:
                raise ConfigError(
                    f"Cultura inválida em {path.name}: {entry.get('id')}: {error}"
                ) from error
            crops[crop.id] = crop
        return cls(crops)

    def get(self, crop_id: str) -> Crop:
        if crop_id not in self.crops:
            raise ConfigError(f"Cultura {crop_id!r} não está no crops.toml.")
        return self.crops[crop_id]


def _parse_crop(entry: dict[str, Any]) -> Crop:
    root_min, root_max = (float(value) for value in entry["root_depth_m"])
    critical = str(entry["water_critical_stage"])
    raw_establishment = entry.get("establishment")
    establishment = (
        Establishment(
            min_gdd_c_day=float(raw_establishment["min_gdd_c_day"]),
            base_temp_c=float(raw_establishment["base_temp_c"]),
            deadline_days=int(raw_establishment["deadline_days"]),
        )
        if raw_establishment
        else None
    )
    return Crop(
        id=str(entry["id"]),
        name=str(entry["name"]),
        kind=str(entry["kind"]),
        kc_ini=float(entry["kc_ini"]),
        kc_mid=float(entry["kc_mid"]),
        kc_end=float(entry["kc_end"]),
        stages=StageLengths(*(int(days) for days in entry["stages_days"])),
        root_depth_min_m=root_min,
        root_depth_max_m=root_max,
        depletion_fraction=float(entry["depletion_fraction"]),
        water_critical_stage=GrowthStage(critical) if critical else None,
        thermal_sensitive_stages=tuple(GrowthStage(s) for s in entry["thermal_sensitive_stages"]),
        thermal_window_days=_optional_window(entry.get("thermal_window_days")),
        frost_threshold_c=_optional_float(entry.get("frost_threshold_c")),
        heat_threshold_c=_optional_float(entry.get("heat_threshold_c")),
        establishment=establishment,
        max_canopy_cover=float(entry["max_canopy_cover"]),
        canopy_thermal=_optional_canopy(entry.get("canopy_thermal")),
        residue_t_ha=float(entry["residue_t_ha"]),
        n_fixation_kg_ha=float(entry["n_fixation_kg_ha"]),
        cover_persists_after_cycle=bool(entry["cover_persists_after_cycle"]),
        source=str(entry["source"]),
        status=str(entry["status"]),
    )


def _optional_canopy(value: dict[str, Any] | None) -> ThermalCanopy | None:
    if value is None:
        return None
    return ThermalCanopy(float(value["full_cover_gdd_c_day"]), float(value["base_temp_c"]))


def _optional_window(value: object) -> tuple[int, int] | None:
    if value is None:
        return None
    start, end = (int(day) for day in value)  # type: ignore[attr-defined]
    return start, end


def _optional_float(value: object) -> float | None:
    return None if value is None else float(value)  # type: ignore[arg-type]


@dataclass(frozen=True)
class RegionCatalog:
    """Os Perfis Regionais da pasta config/regions, um TOML por região."""

    profiles: dict[str, RegionProfile]

    @classmethod
    def load(cls, directory: Path = REGIONS_DIR) -> "RegionCatalog":
        profiles: dict[str, RegionProfile] = {}
        for path in sorted(directory.glob("*.toml")):
            try:
                profile = _parse_region(_read_toml(path))
            except (KeyError, TypeError, ValueError) as error:
                raise ConfigError(f"Perfil inválido em {path.name}: {error}") from error
            profiles[profile.id] = profile
        return cls(profiles)

    def get(self, region_id: str) -> RegionProfile:
        if region_id not in self.profiles:
            known = ", ".join(sorted(self.profiles))
            raise ConfigError(f"Perfil Regional {region_id!r} não existe. Conheço: {known}.")
        return self.profiles[region_id]


def _parse_region(document: dict[str, Any]) -> RegionProfile:
    start, end = (MonthDay.parse(text) for text in document["harvest_window"])
    pest = document["key_pest"]
    thresholds = document["thresholds"]
    return RegionProfile(
        id=str(document["id"]),
        name=str(document["name"]),
        main_crops=tuple(document["main_crops"]),
        sowing_lag_days=int(document["sowing_lag_days"]),
        harvest_window=(start, end),
        next_main_sowing=MonthDay.parse(document["next_main_sowing"]),
        default_harvest=MonthDay.parse(document["default_harvest"]),
        default_elevation_m=float(document["default_elevation_m"]),
        currency=str(document["currency"]),
        key_pest=KeyPest(
            name=str(pest["name"]),
            breaks={key: PestBreak(value) for key, value in pest["breaks"].items()},
            note=str(pest["note"]),
            source=str(pest["source"]),
        ),
        thresholds=RiskThresholds(
            severe_water_ratio=float(thresholds["severe_water_ratio"]),
            failure_loss_fraction=float(thresholds["failure_loss_fraction"]),
            erosive_rain_mm=float(thresholds["erosive_rain_mm"]),
            max_event_risk=float(thresholds["max_event_risk"]),
        ),
        window_options=tuple(_parse_option(entry) for entry in document["window_options"]),
        strategies=tuple(_parse_strategy(entry) for entry in document["strategies"]),
        priority_weights={
            Priority(name): CriterionWeights(**{k: float(v) for k, v in weights.items()})
            for name, weights in document["priority_weights"].items()
        },
        sources=tuple(document.get("sources", [])),
    )


def _parse_option(entry: dict[str, Any]) -> WindowOption:
    earliest = entry.get("earliest_sowing")
    economics = entry["economics"]
    return WindowOption(
        id=str(entry["id"]),
        crop_id=str(entry["crop"]),
        name=str(entry["name"]),
        name_en=str(entry.get("name_en", entry["name"])),
        name_es=str(entry.get("name_es", entry["name"])),
        kind=str(entry["kind"]),
        earliest_sowing=MonthDay.parse(earliest) if earliest else None,
        requires=tuple(entry.get("requires", [])),
        economics=Economics(
            yield_t_ha=float(economics["yield_t_ha"]),
            price_per_t=float(economics["price_per_t"]),
            cost_per_ha=float(economics["cost_per_ha"]),
        ),
        local_review=tuple(entry.get("local_review", [])),
    )


def _parse_strategy(entry: dict[str, Any]) -> Strategy:
    return Strategy(
        id=str(entry["id"]),
        name=str(entry["name"]),
        name_en=str(entry.get("name_en", entry["name"])),
        name_es=str(entry.get("name_es", entry["name"])),
        sequence=tuple(entry["sequence"]),
        window_option=str(entry["window_option"]),
        is_current=bool(entry["is_current"]),
        rationale=str(entry["rationale"]),
    )
