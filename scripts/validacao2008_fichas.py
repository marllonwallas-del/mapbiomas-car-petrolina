"""Fichas cegas (sem rótulo do mapa) para interpretação visual: Landsat 5 (2008) cor verdadeira, falsa cor SWIR1-NIR-R, NDVI; Sentinel-2 (2025)."""
import os
BASE = os.environ.get('MAPBIOMAS_DADOS', os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'dados')))
REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
import numpy as np, pandas as pd, rasterio, sys, os
from rasterio.windows import from_bounds
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
B=BASE; V=f'{B}/validacao2008'
X=np.load(f'{B}/landsat/X_composto_2008.npy',mmap_mode='r')
S2=rasterio.open(f'{B}/sentinel/s2_2025_a.tif')
G=rasterio.open(f'{B}/recortes/cobertura_col11_2025_petrolina.tif'); T=G.transform
pts=pd.read_csv(f'{V}/pontos.csv')
H=20  # meia janela (41x41 px = 1,2 km)
def norm(a,lo,hi): return np.clip((a-lo)/(hi-lo),0,1)**0.8
def ficha(grupo,nome):
    n=len(grupo)
    fig,axs=plt.subplots(n,4,figsize=(10.5,2.7*n))
    axs=np.atleast_2d(axs)
    for i,(_,p) in enumerate(grupo.iterrows()):
        r,c=int(p.linha),int(p.coluna)
        w=np.array(X[r-H:r+H+1,c-H:c+H+1,:],dtype='float32')
        rgb=norm(w[...,[2,1,0]],0.03,0.32); fc=norm(w[...,[4,3,2]],0.02,0.45)
        nd=w[...,6]
        x0=T.c+(c-H)*T.a; x1=T.c+(c+H+1)*T.a; y1=T.f+(r-H)*T.e; y0=T.f+(r+H+1)*T.e
        win=from_bounds(x0,y0,x1,y1,transform=S2.transform)
        s=S2.read(window=win,out_shape=(3,123,123),boundless=True,fill_value=np.nan)
        s=np.moveaxis((s-1000)/10000,0,-1)
        s=np.nan_to_num(norm(s,0.02,0.30),nan=1.0)
        ims=[(rgb,'L5 2008 cor verdadeira'),(fc,'L5 2008 SWIR1-NIR-R'),(nd,'NDVI 2008'),(s,'S2 2025 cor verd.')]
        for j,(im,t) in enumerate(ims):
            ax=axs[i,j]
            if j==2: ax.imshow(im,cmap='RdYlGn',vmin=-0.05,vmax=0.6,extent=(0,41,41,0))
            else: ax.imshow(im,extent=(0,41,41,0))
            # marca: quadrado 3x3 px (90 m) no centro
            ax.add_patch(plt.Rectangle((H-1,H-1),3,3,fill=False,ec='#ff00ff',lw=1.0))
            ax.set_xticks([]); ax.set_yticks([])
            if i==0: ax.set_title(t,fontsize=8)
        axs[i,0].set_ylabel(p.ponto,fontsize=9,rotation=0,labelpad=22,va='center')
    fig.tight_layout(); fig.savefig(f'{V}/{nome}.png',dpi=100); plt.close(fig)
ids=pts.ponto.tolist()
for k in range(0,len(pts),6):
    ficha(pts.iloc[k:k+6],f'lote{k//6+1:02d}'); print('lote',k//6+1,flush=True)
