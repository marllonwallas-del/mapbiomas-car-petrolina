
import os
BASE = os.environ.get('MAPBIOMAS_DADOS', os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'dados')))
CAR = os.environ.get('CAR_PETROLINA', os.path.join(BASE, 'car', 'petrolina_car.geojson'))
MVPB = os.environ.get('MVPB_DIR', '')
RAIZ_REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))

import numpy as np, sys, os
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import landsat_planoB as L
B=os.path.join(BASE, 'landsat')
cenas = {
 '2025': [('LC09_L2SP_217066_20250912_02_T1','L8/9'),('LC09_L2SP_217066_20251014_02_T1','L8/9'),('LC09_L2SP_217066_20251030_02_T1','L8/9'),('LC08_L2SP_217066_20251006_02_T1','L8/9')],
 '2008': [('LT05_L2SP_217066_20080921_02_T1','L5'),('LT05_L2SP_217066_20080905_02_T1','L5')],
}
for ano, lst in cenas.items():
    arrs=[]
    for iid,sens in lst:
        f=f'{B}/bandas_{iid}.npy'
        if os.path.exists(f):
            arrs.append(np.load(f)); print('cache',iid); continue
        it,R=L.montar(iid,sens)
        A=np.stack([R[k] for k in ['blue','green','red','nir','swir1','swir2']],axis=-1).astype('float32')
        np.save(f,A); arrs.append(A)
        print(iid,'válido %',round((~np.isnan(A[...,0])).mean()*100,1),flush=True)
    S=np.stack(arrs,axis=0)
    med=np.nanmedian(S,axis=0).astype('float32')
    n=(~np.isnan(S[...,0])).sum(axis=0).astype('uint8')
    del S
    R={k:med[...,i] for i,k in enumerate(['blue','green','red','nir','swir1','swir2'])}
    X=L.feats(R)
    np.save(f'{B}/X_composto_{ano}.npy',X); np.save(f'{B}/n_obs_{ano}.npy',n)
    inside=np.load(f'{B}/inside_mun.npy')
    print(ano,'composto válido dentro do município %',round((~np.isnan(X[...,0]))[inside].mean()*100,1),'| n_obs médio',round(n[inside].mean(),2),flush=True)
