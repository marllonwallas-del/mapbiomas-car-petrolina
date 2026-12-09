"""Sorteio estratificado (4 estratos de transição 2008 est. -> 2025 est.) para validação do 2008 (Olofsson et al. 2014)."""
import os
BASE = os.environ.get('MAPBIOMAS_DADOS', os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'dados')))
REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
import numpy as np, pandas as pd, rasterio, geopandas as gpd, json
from rasterio.features import geometry_mask
import sys; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from zonal_frac import row_areas
B=BASE
G=f'{B}/recortes/cobertura_col11_2025_petrolina.tif'
src=rasterio.open(G); T=src.transform
t=rasterio.open(f'{B}/landsat/transicao_est_2008_2025.tif').read(1)
mun=gpd.read_file(f'{B}/limites/petrolina_ibge.geojson').to_crs(4326)
inside=~geometry_mask(mun.geometry,out_shape=t.shape,transform=T)
# afastar 2 pixels da borda do dado válido (sem dado vizinho) para a janela de 41x41 ficar completa
ra=row_areas(G)  # ha por pixel, por linha
nomes={1:'perda',2:'ganho',3:'nativa_estavel',4:'outro_estavel'}
areas={}; 
for k in nomes:
    m=(t==k)&inside
    areas[nomes[k]]=float((m*ra[:,None]).sum())
print(areas)
json.dump(areas,open(f'{B}/validacao2008/areas_estratos_ha.json','w'),indent=1)
aloc={1:40,2:20,3:25,4:25}
rng=np.random.default_rng(20261209)
pts=[]
margem=25
for k,n in aloc.items():
    rr,cc=np.where((t==k)&inside)
    ok=(rr>margem)&(rr<t.shape[0]-margem)&(cc>margem)&(cc<t.shape[1]-margem)
    rr,cc=rr[ok],cc[ok]
    idx=rng.permutation(len(rr)); sel=[]
    for i in idx:
        r,c=rr[i],cc[i]
        if all((r-a)**2+(c-b)**2>=100 for a,b in [(p[0],p[1]) for p in pts if True]+[(s[0],s[1]) for s in sel]):  # >=10 px (300 m)
            sel.append((r,c,k))
        if len(sel)==n: break
    pts+=sel
rng.shuffle(pts)
df=pd.DataFrame([{'ponto':f'P{i+1:03d}','linha':int(r),'coluna':int(c),'estrato':nomes[k],'lon':T.c+(c+.5)*T.a,'lat':T.f+(r+.5)*T.e} for i,(r,c,k) in enumerate(pts)])
df.to_csv(f'{B}/validacao2008/pontos.csv',index=False)
print(df.estrato.value_counts().to_dict(), len(df))
