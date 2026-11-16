from dataclasses import dataclass
from enum import StrEnum

PARAMETER_STATUS_TO_VALIDATE = "a validar"


class GrowthStage(StrEnum):
    """As 4 fases da curva de Kc da FAO-56."""

    INITIAL = "initial"
    DEVELOPMENT = "development"
    MID = "mid"
    LATE = "late"


STAGE_ORDER: tuple[GrowthStage, ...] = (
    GrowthStage.INITIAL,
    GrowthStage.DEVELOPMENT,
    GrowthStage.MID,
    GrowthStage.LATE,
)


@dataclass(frozen=True)
class StageLengths:
    """Duração de cada fase em dias (Tabela 11 da FAO-56)."""

    initial: int
    development: int
    mid: int
    late: int

    def __post_init__(self) -> None:
        if min(self.as_tuple()) <= 0:
            raise ValueError(f"Toda fase precisa ter pelo menos 1 dia: {self.as_tuple()}")

    def as_tuple(self) -> tuple[int, int, int, int]:
        return (self.initial, self.development, self.mid, self.late)

    @property
    def total(self) -> int:
        return sum(self.as_tuple())

    def bounds(self, stage: GrowthStage) -> tuple[int, int]:
        """Dia de início (inclusivo) e de fim (exclusivo) da fase, contando da semeadura."""
        index = STAGE_ORDER.index(stage)
        lengths = self.as_tuple()
        start = sum(lengths[:index])
        return start, start + lengths[index]


@dataclass(frozen=True)
class Establishment:
    """Quanto calor (graus-dia) a cultura precisa logo após semear para se estabelecer."""

    min_gdd_c_day: float
    base_temp_c: float
    deadline_days: int


@dataclass(frozen=True)
class ThermalCanopy:
    """Cobertura que cresce por graus-dia (serve pra cultura que dorme no inverno)."""

    full_cover_gdd_c_day: float
    base_temp_c: float


@dataclass(frozen=True)
class Crop:
    """Uma cultura com os parâmetros agronômicos que o motor usa. Tudo vem do crops.toml."""

    id: str
    name: str
    kind: str
    kc_ini: float
    kc_mid: float
    kc_end: float
    stages: StageLengths
    root_depth_min_m: float
    root_depth_max_m: float
    depletion_fraction: float
    water_critical_stage: GrowthStage | None
    thermal_sensitive_stages: tuple[GrowthStage, ...]
    thermal_window_days: tuple[int, int] | None
    frost_threshold_c: float | None
    heat_threshold_c: float | None
    establishment: Establishment | None
    max_canopy_cover: float
    canopy_thermal: ThermalCanopy | None
    residue_t_ha: float
    n_fixation_kg_ha: float
    cover_persists_after_cycle: bool
    source: str
    status: str

    def __post_init__(self) -> None:
        if not 0.0 < self.depletion_fraction < 1.0:
            raise ValueError(f"{self.id}: fração p deve ficar entre 0 e 1.")
        if self.root_depth_min_m > self.root_depth_max_m:
            raise ValueError(f"{self.id}: raiz mínima maior que a máxima.")
        if not self.source.strip():
            raise ValueError(f"{self.id}: todo parâmetro precisa de fonte citada.")

    @property
    def cycle_days(self) -> int:
        return self.stages.total
