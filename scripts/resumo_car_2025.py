"""Resumo do cruzamento CAR × MapBiomas Col. 11 (2025), Petrolina-PE. Só agregados."""

import os
BASE = os.environ.get('MAPBIOMAS_DADOS', os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'dados')))
CAR = os.environ.get('CAR_PETROLINA', os.path.join(BASE, 'car', 'petrolina_car.geojson'))
MVPB = os.environ.get('MVPB_DIR', '')
RAIZ_REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))

import sys; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import geopandas as gpd, pandas as pd, numpy as np, json, hashlib
from shapely.validation import make_valid
from shapely.ops import unary_union
from pyproj import Geod
from zonal_frac import zonal_classes, row_areas

B=BASE
RAS=f'{B}/recortes/cobertura_col11_2025_petrolina.tif'
geod=Geod(ellps='WGS84')
car=gpd.read_file(CAR)
car['geometry']=car.geometry.apply(lambda g: g if g.is_valid else make_valid(g))
mun=gpd.read_file(f'{B}/limites/petrolina_ibge.geojson').geometry.iloc[0]
df=pd.read_csv(f'{B}/resultados/car_petrolina_cobertura_2025_por_imovel.csv')
leg=pd.read_csv(f'{B}/legenda_col11_grupos.csv'); grupo=dict(zip(leg.classe,leg.grupo)); grupo[13]='vegetacao_nativa'
ra=row_areas(RAS)

def grp(res):
    g={'vegetacao_nativa':0.0,'agropecuaria':0.0,'nao_vegetado':0.0,'agua':0.0,'sem_grupo':0.0}
    for k,v in res.items(): g[grupo.get(k,'sem_grupo')]+=v
    return g

ap=car[car.status_imovel.isin(['AT','PE'])]
u=unary_union(ap.geometry.values)
u_in=u.intersection(mun)
r=zonal_classes(RAS,[mun,u_in],ra,sub=10)
gm=grp(r[0]); gu=grp(r[1])
area_mun=abs(geod.geometry_area_perimeter(mun)[0])/1e4
area_u=abs(geod.geometry_area_perimeter(u)[0])/1e4
area_uin=abs(geod.geometry_area_perimeter(u_in)[0])/1e4

# por imóvel (AT+PE), sem dissolver: soma (conta sobreposições)
sub=df[df.status_imovel.isin(['AT','PE'])]
pct=sub.vegetacao_nativa_2025_pct
out={
 'ano_raster':2025,'colecao':'MapBiomas Coleção 11 (cobertura 30 m)',
 'imoveis_total':int(len(df)),
 'imoveis_por_status':df.status_imovel.value_counts().to_dict(),
 'imoveis_AT_PE':int(len(sub)),
 'geometrias_corrigidas':int(df.geom_corrigida.sum()),
 'area_municipio_ibge_ha':area_mun,
 'area_uniao_imoveis_AT_PE_ha':area_u,
 'area_uniao_AT_PE_dentro_municipio_ha':area_uin,
 'sobreposicao_entre_imoveis_AT_PE_ha':float(sub.area_geodesica_ha.sum()-area_u),
 'cobertura_2025_municipio_ha':gm,
 'cobertura_2025_dentro_uniao_AT_PE_no_municipio_ha':gu,
}
out['vn_2025_pct_municipio']=gm['vegetacao_nativa']/sum(gm.values())*100
out['vn_2025_pct_dentro_uniao_AT_PE']=gu['vegetacao_nativa']/sum(gu.values())*100
out['por_imovel_AT_PE_vn_2025_pct']={
 'mediana':float(pct.median()),'media':float(pct.mean()),
 'q25':float(pct.quantile(.25)),'q75':float(pct.quantile(.75)),
 'imoveis_vn_abaixo_20pct':int((pct<20).sum()),
 'imoveis_vn_zero':int((sub.vegetacao_nativa_2025_ha<=0.0001).sum()),
}
sub=sub.copy(); sub['faixa']=np.where(sub.m_fiscal<=4,'até 4 MF','acima de 4 MF')
fx={}
for f,g in sub.groupby('faixa'):
    fx[f]={'imoveis':int(len(g)),'mediana_vn_2025_pct':float(g.vegetacao_nativa_2025_pct.median()),
           'soma_area_imoveis_ha':float(g.area_geodesica_ha.sum()),'soma_vn_2025_ha_sem_dissolver':float(g.vegetacao_nativa_2025_ha.sum())}
out['por_faixa_modulos_fiscais']=fx
tip={}
for f,g in sub.groupby('tipo_imovel'):
    tip[f]={'imoveis':int(len(g)),'mediana_vn_2025_pct':float(g.vegetacao_nativa_2025_pct.median())}
out['por_tipo']=tip
out['imoveis_pequenos_menos_1ha_AT_PE']=int((sub.area_raster_ha<1).sum())
json.dump(out,open(f'{B}/resultados/resumo_car_2025.json','w'),ensure_ascii=False,indent=2,default=float)
print(json.dumps(out,ensure_ascii=False,indent=1,default=float))
