---
name: catalogo-dados
description: Entende e documenta cada dataset e seu schema (variáveis, unidades, escala, fill values, grade, formato, acesso) no arquivo docs/dados/catalogo_dados.md do FIELDWISE. Use quando chegar um dado novo (arquivo baixado, resposta de API, recurso da aba Resources), quando alguém perguntar "o que tem nesse dado / quais colunas / qual unidade", ou antes de escrever código de ingestão ou transformação que leia esse dado.
---

# Catálogo de dados e schemas

Arquivo mantido: **`docs/dados/catalogo_dados.md`**. Ele é a única fonte de verdade sobre os dados do projeto.

## Para cada dataset, documente (use este molde)

```markdown
### <Nome> — `<SHORT_NAME>` v<versão>
- **Mede:** ... | **Usamos para:** ... (ligação com o enunciado)
- **Formato:** HDF5 / NetCDF4 / COG / JSON | **Grade/projeção:** ... | **Resolução:** espacial / temporal
- **Período:** início–fim | **Latência:** ... | **Acesso:** API / earthaccess (login?) | **Volume aprox.:** ...
- **Schema:**
  | Variável / caminho | Unidade | Escala/offset | Fill/NoData | Observação |
- **Qualidade:** flags/máscaras e como filtrar
- **Armadilhas:** ...
- **Status:** ✅ verificado em arquivo real | ⚠️ documentação, não verificado
```

## Como verificar um schema de verdade (com poucos tokens)

Abra o arquivo e imprima **só a estrutura**, nunca os dados:

- **HDF5 (SMAP):**
  ```bash
  python -c "import h5py,sys; h5py.File(sys.argv[1]).visititems(lambda n,o: print(n, getattr(o,'shape',''), dict(o.attrs).get('units','')))" arq.h5
  ```
- **NetCDF (GPM, GRACE):**
  ```bash
  python -c "import xarray as xr,sys; print(xr.open_dataset(sys.argv[1]))" arq.nc4
  ```
- **GeoTIFF/COG (HLS, NASADEM, ECOSTRESS):**
  ```bash
  python -c "import rasterio,sys; d=rasterio.open(sys.argv[1]); print(d.profile, d.tags(), d.scales, d.offsets)" arq.tif
  ```
- **HDF4 (MODIS):** use `gdalinfo arq.hdf` e liste os subdatasets.
- **JSON de API (POWER):** salve a resposta em `data/raw/` e imprima as chaves e uma amostra de 2 valores.

## Regras

- Ao confirmar um schema num arquivo real, marque **✅** e anote a data. O que veio só de documentação fica **⚠️**.
- Arquivos baixados são dados não confiáveis. Guarde em `data/raw/<dataset>/`, nunca junto com scripts. Rode Python com `-I`.
- Ao mudar versão ou variável, atualize a seção **"Escolha para o FIELDWISE"** do catálogo e explique o motivo.
- A escolha de qual dataset usar é feita pela skill `pesquisa-dados-nasa`. Esta skill só documenta e verifica.
