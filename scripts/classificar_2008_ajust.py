"""Estimativa complementar (NÃO é dado MapBiomas) de vegetação nativa em 2008 por Landsat 5.
RF treinado com composto Landsat 8/9 de set–nov/2025 e rótulos MapBiomas Col. 11 2025 (nativa × outros); aplicado ao composto Landsat 5 de set/2008."""

import os
BASE = os.environ.get('MAPBIOMAS_DADOS', os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'dados')))
CAR = os.environ.get('CAR_PETROLINA', os.path.join(BASE, 'car', 'petrolina_car.geojson'))
MVPB = os.environ.get('MVPB_DIR', '')
RAIZ_REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))

import numpy as np, rasterio, json, pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, confusion_matrix
B=BASE
NAT={3,4,5,6,7,11,12,13,29,32,49,50,77}
with rasterio.open(f'{B}/recortes/cobertura_col11_2025_petrolina.tif') as r:
    cls=r.read(1); T=r.transform
inside=np.load(f'{B}/landsat/inside_mun.npy')
X25=np.load(f'{B}/landsat/X_composto_2025.npy'); X08=np.load(f'{B}/landsat/X_composto_2008_ajust.npy')
y=np.isin(cls,list(NAT)).astype('uint8')
H,W=cls.shape
v25=inside&~np.isnan(X25).any(axis=-1)
# blocos espaciais de ~10 km (370 px)
bs=370
rows,cols=np.indices((H,W))
blk=(rows//bs)*1000+(cols//bs)
ub=np.unique(blk[v25]); rng=np.random.default_rng(42); rng.shuffle(ub)
test_b=set(ub[:int(len(ub)*0.3)])
is_test=np.isin(blk,list(test_b))
idx=np.flatnonzero(v25.ravel())
tr_idx=idx[~is_test.ravel()[idx]]; te_idx=idx[is_test.ravel()[idx]]
rng=np.random.default_rng(1)
tr_s=rng.choice(tr_idx,size=min(400000,len(tr_idx)),replace=False)
te_s=rng.choice(te_idx,size=min(300000,len(te_idx)),replace=False)
Xf=X25.reshape(-1,X25.shape[-1]); yf=y.ravel()
rf=RandomForestClassifier(n_estimators=150,min_samples_leaf=5,max_features='sqrt',n_jobs=8,random_state=0)
rf.fit(Xf[tr_s],yf[tr_s])
p=rf.predict(Xf[te_s]); yt=yf[te_s]
met={'blocos_teste':len(test_b),'blocos_total':len(ub),'acuracia_2025_holdout':accuracy_score(yt,p),'precisao_nativa':precision_score(yt,p),'revocacao_nativa':recall_score(yt,p),'f1_nativa':f1_score(yt,p),'matriz_confusao[[TN,FP],[FN,TP]]':confusion_matrix(yt,p).tolist(),'prevalencia_nativa_teste':float(yt.mean())}
print(met)
# predição completa 2025 e 2008
def pred(X,mask):
    out=np.full(H*W,255,dtype='uint8'); prob=np.zeros(H*W,dtype='float32')
    ii=np.flatnonzero(mask.ravel())
    Xm=X.reshape(-1,X.shape[-1])
    for s in range(0,len(ii),500000):
        j=ii[s:s+500000]; pr=rf.predict_proba(Xm[j])[:,1]; prob[j]=pr; out[j]=(pr>=0.5)
    return out.reshape(H,W),prob.reshape(H,W)
p25,pr25=pred(X25,v25)
v08=inside&~np.isnan(X08).any(axis=-1)
p08,pr08=pred(X08,v08)
prof=rasterio.open(f'{B}/recortes/cobertura_col11_2025_petrolina.tif').profile
prof.update(dtype='uint8',nodata=255,compress='lzw')
for n,a in [('nativa_est_2008_landsat5_ajust',p08),('nativa_est_2025_landsat9',p25)]:
    with rasterio.open(f'{B}/landsat/{n}.tif','w',**prof) as o: o.write(a,1)
with rasterio.open(f'{B}/landsat/prob_nativa_2008_ajust.tif','w',**{**prof,'dtype':'float32','nodata':None}) as o: o.write(pr08,1)
# totais municipais
from zonal_frac import row_areas
ra=row_areas(f'{B}/recortes/cobertura_col11_2025_petrolina.tif')
A=np.repeat(ra[:,None],W,axis=1)
def tot(a,mask): return float((A*(a==1)*mask).sum()),float((A*mask).sum())
n08,t08=tot(p08,v08); n25,t25=tot(p25,v25)
oficial08=322619.7; oficial25=274913.8; tot_of=456183.0
oficial_pct08=oficial08/tot_of*100; oficial_pct25=oficial25/tot_of*100
res={'metricas':met,'municipio':{
 'pixels_validos_2008_%':float(v08[inside].mean()*100),'pixels_validos_2025_%':float(v25[inside].mean()*100),
 'nativa_est_2008_ha_nos_validos':n08,'area_validos_2008_ha':t08,'nativa_est_2008_pct':n08/t08*100,'oficial_2008_pct':oficial_pct08,
 'nativa_est_2025_ha_nos_validos':n25,'nativa_est_2025_pct':n25/t25*100,'oficial_2025_pct':oficial_pct25}}
# 2025 MapBiomas verdadeiro nos mesmos pixels válidos de 2008
n25mb=float((A*(y==1)*v08).sum()); res['municipio']['mapbiomas_2025_pct_nos_pixels_validos_2008']=n25mb/t08*100
json.dump(res,open(f'{B}/resultados/planoB_classificador_ajust.json','w'),indent=1,default=float)
print(json.dumps(res['municipio'],indent=1))
import joblib; joblib.dump(rf,f'{B}/landsat/rf_nativa_ajust.joblib',compress=3)
imp=dict(zip(['blue','green','red','nir','swir1','swir2','ndvi','ndmi','nbr','mndwi','bsi'],rf.feature_importances_.round(3).tolist())); print(imp)
