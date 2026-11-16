import re
from pathlib import Path

import pytest

from fieldwise_engine.config import CropCatalog, RegionCatalog
from fieldwise_engine.domain.crop import PARAMETER_STATUS_TO_VALIDATE
from fieldwise_engine.domain.scenario import Priority

ENGINE_SOURCE = Path(__file__).parents[2] / "src" / "fieldwise_engine"
REQUIRED_CROPS = {
    "soybean",
    "corn_safrinha",
    "corn_brachiaria",
    "wheat",
    "oat_radish",
    "corn_us",
    "soybean_us",
    "cereal_rye",
}


def test_crops_have_source_and_status(crops: CropCatalog) -> None:
    assert set(crops.crops) >= REQUIRED_CROPS
    for crop in crops.crops.values():
        assert crop.source.strip()
        assert crop.status == PARAMETER_STATUS_TO_VALIDATE
        assert 0 < crop.kc_mid <= 1.4


def test_safrinha_uses_fao56_maize_values(crops: CropCatalog) -> None:
    corn = crops.get("corn_safrinha")
    assert (corn.kc_ini, corn.kc_mid) == (0.30, 1.20)
    assert corn.cycle_days == 140
    assert corn.frost_threshold_c == 2.0


def test_both_profiles_load_with_three_strategies(
    regions: RegionCatalog, crops: CropCatalog
) -> None:
    assert {"br-parana", "us-cornbelt"} <= set(regions.profiles)
    for profile in regions.profiles.values():
        assert len(profile.strategies) >= 3
        assert profile.current_strategy.is_current
        assert set(profile.priority_weights) == set(Priority)
        for option in profile.window_options:
            crops.get(option.crop_id)


def test_brazil_profile_matches_the_challenge(regions: RegionCatalog) -> None:
    profile = regions.get("br-parana")
    assert {o.id for o in profile.window_options} == {
        "corn_safrinha",
        "corn_brachiaria",
        "wheat",
        "oat_radish",
    }
    assert profile.current_strategy.sequence == ("soybean", "corn_safrinha")
    assert "cigarrinha" in profile.key_pest.name


def test_us_profile_has_cover_crop_and_fallow(regions: RegionCatalog) -> None:
    profile = regions.get("us-cornbelt")
    assert {"cereal_rye", "fallow"} <= {o.id for o in profile.window_options}
    assert profile.current_strategy.window_option == "fallow"


def test_engine_code_has_no_region_specific_branch() -> None:
    """O motor é global: nenhum id de região, talhão ou cultura pode aparecer no código."""
    forbidden = re.compile(r"br-parana|us-cornbelt|cascavel|iowa|safrinha|soybean|cereal_rye")
    offenders = [
        path.name
        for path in ENGINE_SOURCE.rglob("*.py")
        if forbidden.search(path.read_text(encoding="utf-8").lower())
    ]
    assert offenders == []


def test_tuned_income_realism_parameters_are_in_the_profiles(regions: RegionCatalog) -> None:
    for region_id in ("br-parana", "us-cornbelt"):
        thresholds = regions.get(region_id).thresholds
        assert thresholds.failure_loss_fraction == pytest.approx(0.8)
        assert thresholds.max_event_risk == pytest.approx(0.40)


def test_rye_establishment_threshold_is_150_and_wheat_stays_400(crops: CropCatalog) -> None:
    rye, wheat = crops.get("cereal_rye").establishment, crops.get("winter_wheat").establishment
    assert rye is not None and wheat is not None
    assert rye.min_gdd_c_day == 150.0
    assert wheat.min_gdd_c_day == 400.0
