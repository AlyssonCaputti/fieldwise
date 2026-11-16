from collections.abc import Sequence
from dataclasses import dataclass

# Fator de van Bemmelen: matéria orgânica ≈ 1,724 × carbono orgânico.
SOC_TO_ORGANIC_MATTER = 1.724
# Saxton & Rawls (2006) foi ajustado até 8 % de MO; acima disso eu limito.
MAX_ORGANIC_MATTER_PCT = 8.0
PERCENT = 100.0
G_PER_KG_TO_PCT = 0.1
MM_PER_M = 1000.0


@dataclass(frozen=True)
class SoilLayer:
    """Uma camada do solo (textura em %, carbono orgânico em g/kg)."""

    top_cm: float
    bottom_cm: float
    sand_pct: float
    clay_pct: float
    soc_g_kg: float

    @property
    def thickness_cm(self) -> float:
        return self.bottom_cm - self.top_cm

    @property
    def organic_matter_pct(self) -> float:
        return min(self.soc_g_kg * G_PER_KG_TO_PCT * SOC_TO_ORGANIC_MATTER, MAX_ORGANIC_MATTER_PCT)


@dataclass(frozen=True)
class WaterRetention:
    """Umidades em m³/m³: ponto de murcha, capacidade de campo e saturação."""

    wilting_point: float
    field_capacity: float
    saturation: float

    @property
    def available_water(self) -> float:
        return self.field_capacity - self.wilting_point

    def wetness_of(self, theta: float) -> float:
        """Umidade volumétrica (m³/m³) → 0–1 da saturação, com teto em 1."""
        return min(max(float(theta) / self.saturation, 0.0), 1.0)

    def taw_mm(self, root_depth_m: float) -> float:
        """Água total disponível na zona das raízes (FAO-56, eq. 82)."""
        return MM_PER_M * self.available_water * root_depth_m


class SoilWaterCapacity:
    """Converte textura e MO em água disponível pelas equações de Saxton & Rawls (2006)."""

    @staticmethod
    def for_texture(sand_pct: float, clay_pct: float, organic_matter_pct: float) -> WaterRetention:
        s, c, om = sand_pct / PERCENT, clay_pct / PERCENT, organic_matter_pct
        # Tabela 1 de Saxton & Rawls (2006): S e C em fração, MO em %.
        wp_first = (
            -0.024 * s
            + 0.487 * c
            + 0.006 * om
            + 0.005 * s * om
            - 0.013 * c * om
            + 0.068 * s * c
            + 0.031
        )
        wilting = wp_first + (0.14 * wp_first - 0.02)
        fc_first = (
            -0.251 * s
            + 0.195 * c
            + 0.011 * om
            + 0.006 * s * om
            - 0.027 * c * om
            + 0.452 * s * c
            + 0.299
        )
        field_capacity = fc_first + (1.283 * fc_first**2 - 0.374 * fc_first - 0.015)
        gap_first = (
            0.278 * s
            + 0.034 * c
            + 0.022 * om
            - 0.018 * s * om
            - 0.027 * c * om
            - 0.584 * s * c
            + 0.078
        )
        sat_minus_fc = gap_first + (0.636 * gap_first - 0.107)
        saturation = field_capacity + sat_minus_fc - 0.097 * s + 0.043
        return WaterRetention(wilting, field_capacity, saturation)

    @classmethod
    def for_profile(cls, layers: Sequence[SoilLayer], max_depth_cm: float) -> WaterRetention:
        """Média das camadas até a profundidade pedida, ponderada pela espessura."""
        weighted = [0.0, 0.0, 0.0]
        total_cm = 0.0
        for layer in layers:
            used_cm = max(0.0, min(layer.bottom_cm, max_depth_cm) - layer.top_cm)
            if used_cm == 0:
                continue
            retention = cls.for_texture(layer.sand_pct, layer.clay_pct, layer.organic_matter_pct)
            for index, value in enumerate(
                (retention.wilting_point, retention.field_capacity, retention.saturation)
            ):
                weighted[index] += value * used_cm
            total_cm += used_cm
        if total_cm == 0:
            raise ValueError(f"Nenhuma camada de solo cobre os primeiros {max_depth_cm} cm.")
        wilting, field_capacity, saturation = (value / total_cm for value in weighted)
        return WaterRetention(wilting, field_capacity, saturation)
