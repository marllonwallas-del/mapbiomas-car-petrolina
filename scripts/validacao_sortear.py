"""Sorteio estratificado de 40 imóveis do CAR (AT+PE) de Petrolina para validação visual. Semente fixa = 20261209."""

import os
BASE = os.environ.get('MAPBIOMAS_DADOS', os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'dados')))
CAR = os.environ.get('CAR_PETROLINA', os.path.join(BASE, 'car', 'petrolina_car.geojson'))
MVPB = os.environ.get('MVPB_DIR', '')
RAIZ_REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))

import pandas as pd, numpy as np, geopandas as gpd, shapely
from shapely.validation import make_valid
B=BASE
d=pd.read_csv(f'{B}/resultados/car_petrolina_indicadores_completos_por_imovel.csv')
d=d[d.status_imovel.isin(['AT','PE'])].copy()
d=d[d.area_geodesica_ha>=2]
grandes=d[d.m_fiscal>4]; d=d[d.m_fiscal<=4]  # imóveis com menos de ~2 ha (~22 pixels) não permitem leitura visual confiável
car=gpd.read_file(CAR)
car=car[['cod_imovel','geometry']]
g=pd.concat([d,grandes]).merge(car,on='cod_imovel')
g=gpd.GeoDataFrame(g,geometry='geometry',crs=4326)
S=g.supressao_provavel.astype(bool); A=g.area_alerta_ha>=0.3
g['estrato']=np.select([S&A, S&~A, ~S&A],['S_e_alerta','S_sem_alerta','alerta_sem_S'],'nenhum')
rng=np.random.default_rng(20261209)
alvo={'S_e_alerta':10,'S_sem_alerta':10,'alerta_sem_S':8,'nenhum':12}
sel=[]
for k,n in alvo.items():
    sub=g[g.estrato==k]
    # metade pequenos (<=4 MF) ... mantém proporção natural, mas garante >=2 acima de 4 MF no estrato se houver
    idx=rng.choice(sub.index.values,size=min(n,len(sub)),replace=False)
    sel.append(g.loc[idx])
sel.append(g[g.m_fiscal>4].sample(n=min(6,len(g[g.m_fiscal>4])),random_state=20261209))
s=pd.concat(sel).reset_index(drop=True)
# remove duplicatas geométricas (mesmo perímetro com dois códigos do CAR): mantém a primeira
keep=[]
for i,gm in enumerate(s.geometry.values):
    if not any(gm.symmetric_difference(s.geometry.values[j]).area < 1e-6*max(gm.area,1e-12) for j in keep): keep.append(i)
print('duplicatas geométricas removidas:',len(s)-len(keep))
s=s.loc[keep].reset_index(drop=True)
s['amostra_id']=['A%02d'%(i+1) for i in range(len(s))]
s.drop(columns='geometry').to_csv(f'{B}/validacao/amostra_40.csv',index=False)
s[['amostra_id','cod_imovel','estrato','geometry']].to_file(f'{B}/validacao/amostra_40.geojson',driver='GeoJSON')
print(s.estrato.value_counts(), len(s), (s.m_fiscal>4).sum())
