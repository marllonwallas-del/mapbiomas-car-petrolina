"""Irrigação por imóvel: proxy = classes 41 (outras lavouras temporárias) e 48 (outras lavouras perenes) do raster MapBiomas Coleção 11, 2025.
Não é o mapeamento de irrigação do MapBiomas. Complemento: índice próprio NDMI de estação seca (Landsat 8/9, set-out/2025), estimativa."""

import os
BASE = os.environ.get('MAPBIOMAS_DADOS', os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'dados')))
CAR = os.environ.get('CAR_PETROLINA', os.path.join(BASE, 'car', 'petrolina_car.geojson'))
MVPB = os.environ.get('MVPB_DIR', '')
RAIZ_REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))

import sys; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import numpy as np, pandas as pd, geopandas as gpd, rasterio, json
from shapely.validation import make_valid
from shapely.ops import unary_union
from zonal_frac import zonal_classes, row_areas
B=BASE
G=f'{B}/recortes/cobertura_col11_2025_petrolina.tif'
cls=rasterio.open(G).read(1); prof=rasterio.open(G).profile
X=np.load(f'{B}/landsat/X_composto_2025.npy'); ndmi=X[...,7]
mun=np.load(f'{B}/landsat/inside_mun.npy'); pa=rasterio.open(f'{B}/recortes/area_pixel_ha.tif').read(1)
e08=rasterio.open(f'{B}/landsat/nativa_est_2008_landsat5_ajust.tif').read(1)
lav=np.isin(cls,[41,48])
# códigos: 1 = lavoura 41/48; 2 = lavoura 41/48 E estimativa nativa 2008; 3 = lavoura 41/48 E NDMI>=0 (proxy úmido de estação seca)
r=np.zeros(cls.shape,'uint8'); r[lav]=1; r[lav&(e08==1)]=2
prof.update(dtype='uint8',nodata=255,compress='lzw')
with rasterio.open(f'{B}/landsat/lavouras_2025.tif','w',**prof) as o: o.write(np.where(lav,1,0).astype('uint8'),1)
# código: 1 lavoura seca/sem estimativa 2008; 2 lavoura sobre nativa estimada 2008
# separar em dois rasters simples
with rasterio.open(f'{B}/landsat/lavouras_sobre_nativa2008est.tif','w',**prof) as o: o.write(np.where(lav&(e08==1),1,0).astype('uint8'),1)
wet=lav&(~np.isnan(ndmi))&(ndmi>=0.0)
with rasterio.open(f'{B}/landsat/lavouras_ndmi_umido.tif','w',**prof) as o: o.write(np.where(wet,1,0).astype('uint8'),1)
ra=row_areas(G)
car=gpd.read_file(CAR)
car['geometry']=car.geometry.apply(lambda g: g if g.is_valid else make_valid(g))
def col(path,name):
    res=zonal_classes(path,list(car.geometry),ra,sub=10)
    return np.array([x.get(1,0.0) for x in res])
base=pd.read_csv(f'{B}/resultados/car_petrolina_2008_x_2025_estimado_por_imovel.csv')
base['lavouras_2025_ha']=col(f'{B}/landsat/lavouras_2025.tif','l')
base['lavouras_sobre_nativa2008est_ha']=col(f'{B}/landsat/lavouras_sobre_nativa2008est.tif','l')
base['lavouras_ndmi_umido_2025_ha']=col(f'{B}/landsat/lavouras_ndmi_umido.tif','l')
base.to_csv(f'{B}/resultados/car_petrolina_irrigacao_proxy_por_imovel.csv',index=False)
ap=base[base.status_imovel.isin(['AT','PE'])].copy(); ap['faixa']=np.where(ap.m_fiscal<=4,'ate4','acima4')
out={}
for k,g in [('todos_AT_PE',ap),('ate_4_MF',ap[ap.faixa=='ate4']),('acima_4_MF',ap[ap.faixa=='acima4'])]:
    out[k]={'imoveis':int(len(g)),
      'lavouras_2025_ha_soma_sem_dissolver':float(g.lavouras_2025_ha.sum()),
      'lavouras_sobre_nativa2008est_ha_soma_sem_dissolver':float(g.lavouras_sobre_nativa2008est_ha.sum()),
      'lavouras_ndmi_umido_ha_soma_sem_dissolver':float(g.lavouras_ndmi_umido_2025_ha.sum()),
      'imoveis_com_lavoura_ge_1ha':int((g.lavouras_2025_ha>=1).sum()),
      'imoveis_com_lavoura_sobre_nativa2008est_ge_1ha':int((g.lavouras_sobre_nativa2008est_ha>=1).sum())}
mung=gpd.read_file(f'{B}/limites/petrolina_ibge.geojson').geometry.iloc[0]
u=unary_union(car[car.status_imovel.isin(['AT','PE'])].geometry.values).intersection(mung)
for nm,path in [('lavouras_2025','lavouras_2025.tif'),('lavouras_sobre_nativa2008est','lavouras_sobre_nativa2008est.tif'),('lavouras_ndmi_umido','lavouras_ndmi_umido.tif')]:
    z=zonal_classes(f'{B}/landsat/{path}',[mung,u],ra,sub=10)
    out[nm+'_municipio_ha']=z[0].get(1,0.0); out[nm+'_uniao_AT_PE_ha']=z[1].get(1,0.0)
# municipal por classe do raster e NDMI
for c in (41,48):
    out[f'classe_{c}_municipio_ha']=float(pa[mun&(cls==c)].sum())
out['lavouras_ndmi_umido_municipio_raster_ha']=float(pa[mun&wet].sum())
json.dump(out,open(f'{B}/resultados/resumo_irrigacao_proxy.json','w'),ensure_ascii=False,indent=1)
print(json.dumps(out,ensure_ascii=False,indent=1))
