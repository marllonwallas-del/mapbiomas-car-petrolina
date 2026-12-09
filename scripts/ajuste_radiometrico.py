"""Ajuste radiométrico 2008 -> 2025 por mapeamento de quantis, por banda, ancorado em pixels que são vegetação nativa no MapBiomas 2025
(proxy de pixels estáveis; ~97% da nativa de 2025 já era nativa em 2008 segundo as estatísticas oficiais).
Não usa nenhum dado de 2008 do MapBiomas."""

import os
BASE = os.environ.get('MAPBIOMAS_DADOS', os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'dados')))
CAR = os.environ.get('CAR_PETROLINA', os.path.join(BASE, 'car', 'petrolina_car.geojson'))
MVPB = os.environ.get('MVPB_DIR', '')
RAIZ_REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))

import numpy as np, rasterio, sys
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import landsat_planoB as L
B=BASE
NAT=[3,4,5,6,7,11,12,13,29,32,49,50,77]
cls=rasterio.open(f'{B}/recortes/cobertura_col11_2025_petrolina.tif').read(1)
inside=np.load(f'{B}/landsat/inside_mun.npy')
X25=np.load(f'{B}/landsat/X_composto_2025.npy'); X08=np.load(f'{B}/landsat/X_composto_2008.npy')
anc=np.isin(cls,NAT)&inside&~np.isnan(X08[...,0])&~np.isnan(X25[...,0])
q=np.linspace(0.5,99.5,100)
Y=X08[...,:6].copy()
tabela={}
for i,n in enumerate(['blue','green','red','nir','swir1','swir2']):
    a=np.percentile(X08[...,i][anc],q); b=np.percentile(X25[...,i][anc],q)
    # extrapola com deslocamento das pontas
    xs=np.concatenate([[a[0]-1],a,[a[-1]+1]]); ys=np.concatenate([[b[0]-1+(a[0]-a[0])],b,[b[-1]+1]])
    ys[0]=b[0]-(a[0]-xs[0]); ys[-1]=b[-1]+(xs[-1]-a[-1])
    v=~np.isnan(Y[...,i]); Y[...,i][v]=np.interp(Y[...,i][v],xs,ys)
    tabela[n]={'p50_2008':float(np.percentile(X08[...,i][anc],50)),'p50_2025':float(np.percentile(X25[...,i][anc],50))}
R={k:Y[...,i] for i,k in enumerate(['blue','green','red','nir','swir1','swir2'])}
Xn=L.feats(R)
np.save(f'{B}/landsat/X_composto_2008_ajust.npy',Xn)
print(tabela)
