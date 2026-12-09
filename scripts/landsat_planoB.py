"""Plano B: estimativa de vegetação nativa 2008 (Landsat 5) a partir de classificador treinado em 2025 (Landsat 9) com rótulos MapBiomas Col. 11 de 2025.
NÃO é dado MapBiomas. Fontes: Planetary Computer STAC (sem login), Landsat Collection 2 Level 2 (USGS/NASA, domínio público).
Etapas: (1) baixar só a janela de Petrolina de cada cena; (2) reamostrar para a grade do raster MapBiomas (EPSG:4326, ~30 m); (3) features; (4) RF; (5) validar."""

import os
BASE = os.environ.get('MAPBIOMAS_DADOS', os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'dados')))
CAR = os.environ.get('CAR_PETROLINA', os.path.join(BASE, 'car', 'petrolina_car.geojson'))
MVPB = os.environ.get('MVPB_DIR', '')
RAIZ_REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))

import numpy as np, rasterio, json, sys
from rasterio.warp import reproject, Resampling, transform_bounds
from rasterio.windows import from_bounds
from pystac_client import Client
import planetary_computer as pc

B = BASE
GRID = f'{B}/recortes/cobertura_col11_2025_petrolina.tif'
cat = Client.open('https://planetarycomputer.microsoft.com/api/stac/v1', modifier=pc.sign_inplace)
with rasterio.open(GRID) as g:
    GT, GCRS, GH, GW = g.transform, g.crs, g.height, g.width
    gb = g.bounds

def carregar(item_id, bandas):
    it = next(cat.search(collections=['landsat-c2-l2'], ids=[item_id]).items())
    out = {}
    for nome, asset in bandas.items():
        href = it.assets[asset].href
        with rasterio.open(href) as src:
            l, b, r, t = transform_bounds(GCRS, src.crs, *gb, densify_pts=21)
            w = from_bounds(l, b, r, t, src.transform).round_offsets().round_lengths()
            w = w.intersection(rasterio.windows.Window(0, 0, src.width, src.height))
            a = src.read(1, window=w).astype('float32')
            tr = src.window_transform(w)
            dst = np.full((GH, GW), np.nan, dtype='float32')
            src_nd = np.where(a == 0, np.nan, a)  # fill
            reproject(src_nd, dst, src_transform=tr, src_crs=src.crs, dst_transform=GT, dst_crs=GCRS,
                      resampling=Resampling.bilinear if nome != 'qa' else Resampling.nearest, src_nodata=np.nan, dst_nodata=np.nan)
            out[nome] = dst
    return it, out

def sr(dn):  # Collection 2 L2 surface reflectance
    return dn * 0.0000275 - 0.2

def montar(item_id, sensor):
    if sensor == 'L5':
        mapa = {'blue': 'blue', 'green': 'green', 'red': 'red', 'nir': 'nir08', 'swir1': 'swir16', 'swir2': 'swir22', 'qa': 'qa_pixel'}
    else:
        mapa = {'blue': 'blue', 'green': 'green', 'red': 'red', 'nir': 'nir08', 'swir1': 'swir16', 'swir2': 'swir22', 'qa': 'qa_pixel'}
    it, d = carregar(item_id, mapa)
    qa = d.pop('qa')
    qai = np.nan_to_num(qa, nan=1).astype('uint16')
    # bits: 0 fill, 1 dilated cloud, 2 cirrus (L8/9), 3 cloud, 4 shadow, 5 snow
    ruim = (qai & ((1 << 0) | (1 << 1) | (1 << 3) | (1 << 4) | (1 << 5))) > 0
    R = {k: sr(v) for k, v in d.items()}
    if sensor == 'L8/9':
        # harmonização OLI -> ETM+ (Roy et al. 2016, OLS), aproximando TM ~ ETM+
        coef = {'blue': (0.8474, 0.0003), 'green': (0.8483, 0.0088), 'red': (0.9047, 0.0061),
                'nir': (0.8462, 0.0412), 'swir1': (0.8937, 0.0254), 'swir2': (0.9071, 0.0172)}
        R = {k: v * coef[k][0] + coef[k][1] for k, v in R.items()}
    for k in R:
        R[k] = np.where(ruim | (R[k] < -0.05) | (R[k] > 1.2), np.nan, R[k])
    return it, R

def feats(R):
    e = 1e-6
    ndvi = (R['nir'] - R['red']) / (R['nir'] + R['red'] + e)
    ndmi = (R['nir'] - R['swir1']) / (R['nir'] + R['swir1'] + e)
    nbr = (R['nir'] - R['swir2']) / (R['nir'] + R['swir2'] + e)
    mndwi = (R['green'] - R['swir1']) / (R['green'] + R['swir1'] + e)
    bsi = ((R['swir1'] + R['red']) - (R['nir'] + R['blue'])) / ((R['swir1'] + R['red']) + (R['nir'] + R['blue']) + e)
    X = np.stack([R['blue'], R['green'], R['red'], R['nir'], R['swir1'], R['swir2'], ndvi, ndmi, nbr, mndwi, bsi], axis=-1)
    return X.astype('float32')

if __name__ == '__main__':
    for nome, iid, sens in [('2025_L9_20250912', 'LC09_L2SP_217066_20250912_02_T1', 'L8/9'),
                            ('2008_L5_20080921', 'LT05_L2SP_217066_20080921_02_T1', 'L5'),
                            ('2008_L5_20080905', 'LT05_L2SP_217066_20080905_02_T1', 'L5')]:
        it, R = montar(iid, sens)
        X = feats(R)
        np.save(f'{B}/landsat/X_{nome}.npy', X)
        v = ~np.isnan(X[..., 0])
        print(nome, it.datetime.date(), 'nuvem cena', it.properties['eo:cloud_cover'], 'pixels válidos %', round(v.mean() * 100, 1))
