from fieldwise_data.sources.base import DataSource
from fieldwise_data.sources.modis_ndvi import ModisNdviSource
from fieldwise_data.sources.nasa_power import NasaPowerSource
from fieldwise_data.sources.nasadem import NasademSource
from fieldwise_data.sources.smap_l4 import SmapL4Source
from fieldwise_data.sources.soilgrids import SoilGridsSource


def default_sources() -> list[DataSource]:
    """As fontes prontas. Fonte nova entra aqui, sem mexer no pipeline."""
    # O HlsNdviSource já tem testes, mas fica fora até eu rodar o histórico real dele.
    return [
        NasaPowerSource(),
        SoilGridsSource(),
        NasademSource(),
        ModisNdviSource(),
        SmapL4Source(),
    ]
