import pytest

from fieldwise_engine.soil.water_capacity import SoilLayer, SoilWaterCapacity

# Tabela de Saxton & Rawls (2006) com MO = 2,5 %: (areia %, argila %) → (PM, CC, saturação) em %vol.
PUBLISHED_TEXTURES = [
    ("sand", 88, 5, 5, 10, 46),
    ("loam", 40, 20, 14, 28, 46),
    ("silt loam", 20, 15, 11, 31, 48),
    ("clay loam", 30, 35, 22, 36, 48),
    ("clay", 25, 50, 30, 42, 50),
]
TABLE_ROUNDING = 0.011


@pytest.mark.parametrize(("name", "sand", "clay", "wp", "fc", "sat"), PUBLISHED_TEXTURES)
def test_matches_saxton_rawls_table(
    name: str, sand: float, clay: float, wp: float, fc: float, sat: float
) -> None:
    retention = SoilWaterCapacity.for_texture(sand, clay, organic_matter_pct=2.5)
    assert retention.wilting_point == pytest.approx(wp / 100, abs=TABLE_ROUNDING), name
    assert retention.field_capacity == pytest.approx(fc / 100, abs=TABLE_ROUNDING), name
    assert retention.saturation == pytest.approx(sat / 100, abs=TABLE_ROUNDING), name


def test_profile_average_weights_by_thickness_and_caps_depth() -> None:
    layers = [SoilLayer(0, 50, 88, 5, 5), SoilLayer(50, 200, 25, 50, 5)]
    shallow = SoilWaterCapacity.for_profile(layers, max_depth_cm=50)
    deep = SoilWaterCapacity.for_profile(layers, max_depth_cm=100)
    assert shallow.field_capacity < deep.field_capacity
    assert deep.taw_mm(1.0) == pytest.approx(1000 * deep.available_water)


def test_organic_matter_is_capped_at_the_method_limit() -> None:
    assert SoilLayer(0, 5, 17, 54, soc_g_kg=48.4).organic_matter_pct == 8.0
