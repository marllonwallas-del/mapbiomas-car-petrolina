"""Comparação 2008 (estimativa Landsat 5, plano B) × 2025 por imóvel do CAR de Petrolina.
Estimativa complementar, NÃO é dado MapBiomas. O par consistente (Landsat 5 de 2008 × Landsat 9/8 de 2025, mesmo classificador) é usado para a MUDANÇA;
o MapBiomas 2025 oficial é usado para o NÍVEL de 2025."""

import os
BASE = os.environ.get('MAPBIOMAS_DADOS', os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'dados')))
CAR = os.environ.get('CAR_PETROLINA', os.path.join(BASE, 'car', 'petrolina_car.geojson'))
MVPB = os.environ.get('MVPB_DIR', '')
RAIZ_REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))

import sys; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import numpy as np, pandas as pd, geopandas as gpd, rasterio, json
from shapely.validation import make_valid
from shapely.ops import unary_union
from pyproj import Geod
from zonal_frac import zonal_classes, row_areas
B=BASE
G=f'{B}/recortes/cobertura_col11_2025_petrolina.tif'
p08=rasterio.open(f'{B}/landsat/nativa_est_2008_landsat5_ajust.tif').read(1)
p25=rasterio.open(f'{B}/landsat/nativa_est_2025_landsat9.tif').read(1)
# raster de transição (sub-classes): 1 perda, 2 ganho, 3 nativa estável, 4 outro estável; 255 sem dado
t=np.full(p08.shape,255,dtype='uint8'); ok=(p08!=255)&(p25!=255)
t[ok&(p08==1)&(p25==0)]=1; t[ok&(p08==0)&(p25==1)]=2; t[ok&(p08==1)&(p25==1)]=3; t[ok&(p08==0)&(p25==0)]=4
prof=rasterio.open(G).profile; prof.update(dtype='uint8',nodata=255,compress='lzw')
with rasterio.open(f'{B}/landsat/transicao_est_2008_2025.tif','w',**prof) as o: o.write(t,1)
with rasterio.open(f'{B}/landsat/estimativa_valida_2008.tif','w',**prof) as o: o.write(ok.astype('uint8'),1)
ra=row_areas(G); geod=Geod(ellps='WGS84')
car=gpd.read_file(CAR)
car['geometry']=car.geometry.apply(lambda g: g if g.is_valid else make_valid(g))
base=pd.read_csv(f'{B}/resultados/car_petrolina_cobertura_2025_por_imovel.csv')
# zonal por imóvel
rt=zonal_classes(f'{B}/landsat/transicao_est_2008_2025.tif',list(car.geometry),ra,sub=10)
rows=[]
for r in rt:
    rows.append({'perda_est_ha':r.get(1,0.0),'ganho_est_ha':r.get(2,0.0),'nat_estavel_est_ha':r.get(3,0.0),'outro_estavel_est_ha':r.get(4,0.0),'sem_estimativa_ha':r.get(255,0.0)})
d=pd.DataFrame(rows)
df=pd.concat([base.reset_index(drop=True),d],axis=1)
df['area_com_estimativa_ha']=df[['perda_est_ha','ganho_est_ha','nat_estavel_est_ha','outro_estavel_est_ha']].sum(axis=1)
df['vn_2008_est_ha']=df.perda_est_ha+df.nat_estavel_est_ha
df['vn_2025_est_ha']=df.ganho_est_ha+df.nat_estavel_est_ha
df['vn_2008_est_pct']=np.where(df.area_com_estimativa_ha>0,df.vn_2008_est_ha/df.area_com_estimativa_ha*100,np.nan)
df['vn_2025_est_pct']=np.where(df.area_com_estimativa_ha>0,df.vn_2025_est_ha/df.area_com_estimativa_ha*100,np.nan)
df['delta_vn_est_ha']=df.vn_2025_est_ha-df.vn_2008_est_ha
df['delta_vn_est_pp']=df.vn_2025_est_pct-df.vn_2008_est_pct
df['pixels_aprox']=df.area_com_estimativa_ha/0.0883
# indicadores de triagem conservadores
df['supressao_provavel']=(df.perda_est_ha>=1.0)&(df.delta_vn_est_pp<=-10)   # >=1 ha e queda líquida >=10 p.p.
df['confianca_baixa']=(df.pixels_aprox<11)|df.geom_corrigida|(df.area_com_estimativa_ha<0.9*df.area_geodesica_ha)
df.to_csv(f'{B}/resultados/car_petrolina_2008_x_2025_estimado_por_imovel.csv',index=False)
# agregados
ap=df[df.status_imovel.isin(['AT','PE'])].copy(); ap['faixa']=np.where(ap.m_fiscal<=4,'ate4','acima4')
def agg(g):
    return {'imoveis':int(len(g)),'vn_2008_est_mediana_pct':float(g.vn_2008_est_pct.median()),'vn_2025_est_mediana_pct':float(g.vn_2025_est_pct.median()),
            'vn_2025_mapbiomas_mediana_pct':float(g.vegetacao_nativa_2025_pct.median()),
            'imoveis_com_perda_ge_1ha':int((g.perda_est_ha>=1).sum()),'perda_est_ha_soma_sem_dissolver':float(g.perda_est_ha.sum()),
            'delta_vn_est_ha_soma':float(g.delta_vn_est_ha.sum()),'supressao_provavel':int(g.supressao_provavel.sum()),
            'area_supressao_provavel_ha':float(g.loc[g.supressao_provavel,'perda_est_ha'].sum()),'confianca_baixa':int(g.confianca_baixa.sum()),
            'vn_2008_est_ha_soma_sem_dissolver':float(g.vn_2008_est_ha.sum()),'vn_2025_est_ha_soma_sem_dissolver':float(g.vn_2025_est_ha.sum())}
out={'todos_AT_PE':agg(ap),'ate_4_MF':agg(ap[ap.faixa=='ate4']),'acima_4_MF':agg(ap[ap.faixa=='acima4'])}
# união dissolvida AT+PE dentro do município
mun=gpd.read_file(f'{B}/limites/petrolina_ibge.geojson').geometry.iloc[0]
u=unary_union(car[car.status_imovel.isin(['AT','PE'])].geometry.values).intersection(mun)
ru=zonal_classes(f'{B}/landsat/transicao_est_2008_2025.tif',[u,mun],ra,sub=10)
def tr(r): 
    c=r; v=sum(c.get(k,0) for k in (1,2,3,4))
    return {'perda_ha':c.get(1,0),'ganho_ha':c.get(2,0),'nat_estavel_ha':c.get(3,0),'outro_estavel_ha':c.get(4,0),'area_com_estimativa_ha':v,
            'vn_2008_est_ha':c.get(1,0)+c.get(3,0),'vn_2025_est_ha':c.get(2,0)+c.get(3,0),'vn_2008_est_pct':(c.get(1,0)+c.get(3,0))/v*100,'vn_2025_est_pct':(c.get(2,0)+c.get(3,0))/v*100}
out['uniao_AT_PE_dentro_municipio']=tr(ru[0]); out['municipio']=tr(ru[1])
# imóveis por categoria de perda
out['n_imoveis_AT_PE_vn_2008_est_zero']=int((ap.vn_2008_est_ha<=0.0001).sum())
json.dump(out,open(f'{B}/resultados/resumo_2008_x_2025_estimado.json','w'),ensure_ascii=False,indent=1,default=float)
print(json.dumps(out,ensure_ascii=False,indent=1,default=float))
