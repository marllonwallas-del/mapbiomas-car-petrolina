"""Estimativa própria de área irrigada em 2025 (estação seca) a partir do Landsat 8/9 (composto de set-out/2025),
índice NDMI = (NIR - SWIR1)/(NIR + SWIR1), só em pixels que o MapBiomas 2025 classifica como agricultura
(agropecuária sem pastagem: 20 cana, 21 mosaico, 41 temporárias, 48 perenes). ESTIMATIVA, não é dado MapBiomas.
Limiar do NDMI escolhido para a área estimada no município bater com a estatística oficial de irrigação (Coleção 11) de 2025."""

import os
BASE = os.environ.get('MAPBIOMAS_DADOS', os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'dados')))
CAR = os.environ.get('CAR_PETROLINA', os.path.join(BASE, 'car', 'petrolina_car.geojson'))
MVPB = os.environ.get('MVPB_DIR', '')
RAIZ_REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))

import sys; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import numpy as np, rasterio, json
B=BASE
X=np.load(f'{B}/landsat/X_composto_2025.npy')  # 6 bandas + ndvi, ndmi, nbr, mndwi, bsi
ndmi=X[...,7]; ndvi=X[...,6]
g=rasterio.open(f'{B}/recortes/cobertura_col11_2025_petrolina.tif'); cls=g.read(1)
mun=np.load(f'{B}/landsat/inside_mun.npy')
ag=np.isin(cls,[20,21,41,48])
pa=cls==15
area=rasterio.open(f'{B}/recortes/area_pixel_ha.tif').read(1) if __import__('os').path.exists(f'{B}/recortes/area_pixel_ha.tif') else None
print('area pixel min/max', area.min(), area.max(), 'soma mun', area[mun].sum())
valid=~np.isnan(ndmi)
cand=mun&ag&valid
print('agro (sem pastagem) ha',area[cand].sum(),'pastagem ha',area[mun&pa].sum())
qs=np.arange(0.1,0.95,0.05)
for q in qs:
    t=np.nanquantile(ndmi[cand],q); print(round(q,2),round(float(t),3),round(float(area[cand&(ndmi>=t)].sum()),0))
# NDMI distribution by class
for c in (15,20,21,41,48,4,77):
    m=mun&(cls==c)&valid
    if m.sum(): print(c, int(m.sum()), np.round(np.nanpercentile(ndmi[m],[10,50,90]),3))
