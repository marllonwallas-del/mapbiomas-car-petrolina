
import os
BASE = os.environ.get('MAPBIOMAS_DADOS', os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'dados')))
CAR = os.environ.get('CAR_PETROLINA', os.path.join(BASE, 'car', 'petrolina_car.geojson'))
MVPB = os.environ.get('MVPB_DIR', '')
RAIZ_REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))

import numpy as np, rasterio, json
from rasterio.warp import reproject, Resampling
from rasterio.windows import from_bounds
B=BASE
g=rasterio.open(f'{B}/recortes/cobertura_col11_2025_petrolina.tif'); cls=g.read(1)
e08=rasterio.open(f'{B}/landsat/nativa_est_2008_landsat5_ajust.tif').read(1); e25=rasterio.open(f'{B}/landsat/nativa_est_2025_landsat9.tif').read(1)
def agg(a, valid, ref):
    dst=np.full(ref.shape,np.nan,dtype='float32'); v=np.where(valid,a,0).astype('float32'); w=valid.astype('float32')
    n=np.zeros(ref.shape,'float32'); s=np.zeros(ref.shape,'float32')
    reproject(v,s,src_transform=g.transform,src_crs=g.crs,dst_transform=ref.transform,dst_crs=ref.crs,resampling=Resampling.average)
    reproject(w,n,src_transform=g.transform,src_crs=g.crs,dst_transform=ref.transform,dst_crs=ref.crs,resampling=Resampling.average)
    return s,n
res={}
for yr,est in ((2008,e08),(2024,e25)):
    z=rasterio.open(f'{B}/zenodo/NAT_01K/BRAZIL_LULC-MB-INDEX_NAT_01K_X1C_{yr}.tif')
    win=from_bounds(*g.bounds,transform=z.transform).round_offsets().round_lengths()
    zt=z.window_transform(win); zz=z.read(1,window=win).astype('float32'); zz[zz==255]=np.nan
    class R: pass
    ref=R(); ref.shape=zz.shape; ref.transform=zt; ref.crs=z.crs
    water=(cls==33)|(cls==26)
    valid=(est!=255)
    nw=((est==1)|water)&valid
    s,n=agg(nw.astype('float32'),valid,ref)
    # fração estimada (nativa+água) em % entre pixels válidos; só células com >=90% cobertas e dentro do município (n alto)
    full=(n>=0.9)
    pred=np.where(full,s/np.maximum(n,1e-6)*100,np.nan)
    m=~np.isnan(zz)&~np.isnan(pred)
    a,b=zz[m],pred[m]
    res[yr]={'celulas':int(m.sum()),'r_pearson':float(np.corrcoef(a,b)[0,1]),'vies_pp':float((b-a).mean()),'mae_pp':float(np.abs(b-a).mean()),'rmse_pp':float(np.sqrt(((b-a)**2).mean())),
             'media_zenodo_pct':float(a.mean()),'media_estimado_pct':float(b.mean())}
    if yr==2008: A08=(a,b)
# variação 2008->2024 por célula
print(json.dumps(res,indent=1))
json.dump(res,open(f'{B}/resultados/validacao_1km_zenodo_NAT.json','w'),indent=1)
