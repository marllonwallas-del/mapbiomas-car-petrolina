"""MapBiomas Alerta (WFS público maps.alerta.mapbiomas.org, camada dashboard-alert-shapefile) e PRODES Caatinga (TerraBrasilis WFS)
× imóveis do CAR de Petrolina. Áreas geodésicas (WGS84). Interseções calculadas em EPSG:5880 (SIRGAS 2000 / Brazil Polyconic) só para topologia."""

import os
BASE = os.environ.get('MAPBIOMAS_DADOS', os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'dados')))
CAR = os.environ.get('CAR_PETROLINA', os.path.join(BASE, 'car', 'petrolina_car.geojson'))
MVPB = os.environ.get('MVPB_DIR', '')
RAIZ_REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))

import sys; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import numpy as np, pandas as pd, geopandas as gpd, json
from shapely.validation import make_valid
from shapely.ops import unary_union
from shapely import make_valid as _mv
import shapely
from shapely import force_2d
def polys(gs):
    gs=shapely.make_valid(force_2d(np.asarray(gs,dtype=object)))
    res=[]
    for g in gs:
        if g.geom_type in ('Polygon','MultiPolygon'): res.append(g); continue
        ps=[p for p in shapely.get_parts(g) if p.geom_type=='Polygon']
        res.append(shapely.MultiPolygon(ps) if ps else shapely.Polygon())
    return np.array(res,dtype=object)
from pyproj import Geod
B=BASE
geod=Geod(ellps='WGS84')
def garea(g):
    if g is None or g.is_empty: return 0.0
    return abs(geod.geometry_area_perimeter(g)[0])/1e4
mun=gpd.read_file(f'{B}/limites/petrolina_ibge.geojson').to_crs(4326).geometry.iloc[0]
car=gpd.read_file(CAR)
car['geometry']=car.geometry.apply(lambda g: g if g.is_valid else make_valid(g))
ap=car[car.status_imovel.isin(['AT','PE'])].copy()
allcar=car.copy()
out={}
# ---------- ALERTA
a=gpd.read_file(f'{B}/alerta/dashboard-alert-shapefile.geojson').to_crs(4326)
a['geometry']=a.geometry.apply(lambda g: g if g.is_valid else make_valid(g))
a=a[a.intersects(mun)].copy()
a=a.drop_duplicates('alert_code')
a['status_name']=a.status_name.astype(str)
out['alerta_bruto_bbox']=int(len(a)); out['alerta_status']=a.status_name.value_counts().to_dict()
a=a[a.status_name.str.lower()=='published'].copy()
a['geom_mun']=a.geometry.intersection(mun)
a['area_alerta_no_municipio_ha']=[garea(g) for g in a.geom_mun]
a['ano']=a.year_detected_at.astype(int)
ua=unary_union(a.geom_mun.values)
out['alertas_publicados_municipio']=int(len(a))
out['area_alertas_dissolvida_municipio_ha']=garea(ua)
out['area_alertas_soma_municipio_ha']=float(a.area_alerta_no_municipio_ha.sum())
out['alertas_por_ano']=a.groupby('ano').size().to_dict()
out['area_dissolvida_por_ano_ha']={int(y):garea(unary_union(g.geom_mun.values)) for y,g in a.groupby('ano')}
out['fontes']=a.sources.value_counts().to_dict()
out['periodo']=[str(a.detected_at.min())[:10],str(a.detected_at.max())[:10]]
out['publicado_ate']=str(a.published_at.max())[:10]
# cruzamento com CAR AT+PE
al=gpd.GeoDataFrame(a[['alert_code','ano']],geometry=a.geom_mun.values,crs=4326)
app=ap[['cod_imovel','status_imovel','m_fiscal','geometry']].copy()
app['geometry']=polys(app.geometry.values)
allcar['geometry']=polys(allcar.geometry.values)
al['geometry']=polys(al.geometry.values)
j=gpd.overlay(al,app,how='intersection',keep_geom_type=False)
j['ha']=[garea(g) for g in j.geometry]
j=j[j.ha>0]
poralerta=j.groupby('alert_code').ha.sum()
out['alertas_que_tocam_AT_PE']=int(j.alert_code.nunique())
uap=unary_union(ap.geometry.values).intersection(mun)
out['area_alerta_dentro_uniao_AT_PE_ha']=garea(ua.intersection(uap))
uall=unary_union(allcar.geometry.values).intersection(mun)
fora=ua.difference(uall)
out['area_alerta_fora_de_qualquer_imovel_ha']=garea(fora)
# alertas fora: nenhum pedaço dentro de imóvel
tocam_qualquer=gpd.overlay(al,allcar[['cod_imovel','geometry']],how='intersection',keep_geom_type=False)
out['alertas_fora_de_qualquer_imovel']=int(len(a)-tocam_qualquer.alert_code.nunique())
out['alertas_que_tocam_algum_imovel_qualquer_status']=int(tocam_qualquer.alert_code.nunique())
# imóveis
im=j.groupby('cod_imovel').agg(n_alertas=('alert_code','nunique'),area_alerta_ha=('ha','sum')).reset_index()
out['imoveis_AT_PE_com_pelo_menos_um_alerta']=int(len(im))
# limiar 0,3 ha (área mínima de sobreposição do Alerta)
im03=j[j.ha>=0.3]
out['imoveis_AT_PE_com_alerta_sobreposicao_ge_0_3ha']=int(im03.cod_imovel.nunique())
out['alertas_com_sobreposicao_ge_0_3ha']=int(im03.alert_code.nunique())
im.to_csv(f'{B}/resultados/alertas_por_imovel_AT_PE.csv',index=False)
# ---------- PRODES Caatinga
p=gpd.read_file(f'{B}/prodes/prodes_caatinga_bbox.geojson').to_crs(4326)
p['geometry']=p.geometry.apply(lambda g: g if g.is_valid else make_valid(g))
p=p[p.intersects(mun)].copy()
out['prodes_classes_bbox']=p.main_class.value_counts().to_dict()
p=p[p.main_class=='DESMATAMENTO'].copy()
p['geom_mun']=p.geometry.intersection(mun)
p['ano']=p.year.astype(int)
out['prodes_poligonos_municipio']=int(len(p))
out['prodes_anos']=sorted(p.ano.unique().tolist())
pp=p[p.ano>=2009]
up=unary_union(pp.geom_mun.values)
out['prodes_pos2008_area_dissolvida_ha']=garea(up)
out['prodes_pos2008_poligonos']=int(len(pp))
out['prodes_area_por_ano_ha']={int(y):garea(unary_union(g.geom_mun.values)) for y,g in p.groupby('ano')}
out['prodes_pos2008_dentro_uniao_AT_PE_ha']=garea(up.intersection(uap))
pl=gpd.GeoDataFrame(pp[['uuid','ano']],geometry=pp.geom_mun.values,crs=4326)
pl['geometry']=polys(pl.geometry.values)
jp=gpd.overlay(pl,app,how='intersection',keep_geom_type=False)
jp['ha']=[garea(g) for g in jp.geometry]; jp=jp[jp.ha>0]
imp=jp.groupby('cod_imovel').ha.sum()
out['prodes_pos2008_imoveis_AT_PE_tocados']=int(len(imp))
out['prodes_pos2008_imoveis_AT_PE_ge_1ha']=int((imp>=1).sum())
imp.rename('prodes_pos2008_ha').reset_index().to_csv(f'{B}/resultados/prodes_pos2008_por_imovel_AT_PE.csv',index=False)
# sobreposição Alerta x PRODES pós-2008
out['alerta_x_prodes_pos2008_interseccao_ha']=garea(ua.intersection(up))
out['alerta_area_dissolvida_ha_ref']=garea(ua)
json.dump(out,open(f'{B}/resultados/resumo_alertas_prodes.json','w'),ensure_ascii=False,indent=1,default=str)
print(json.dumps(out,ensure_ascii=False,indent=1,default=str))
