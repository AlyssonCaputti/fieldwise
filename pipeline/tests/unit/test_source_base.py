from datetime import UTC, datetime

import pytest

from fieldwise_data.sources.base import DataSource, RawAsset


def test_data_source_is_abstract() -> None:
    with pytest.raises(TypeError):
        DataSource()  # type: ignore[abstract]


def test_dataset_id_joins_source_and_cache_key() -> None:
    asset = RawAsset("nasa_power", "k.json", b"", "u", datetime(2026, 1, 1, tzinfo=UTC), {})
    assert asset.dataset_id == "nasa_power/k.json"
