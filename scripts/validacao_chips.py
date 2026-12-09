"""Gera fichas de validação visual: Sentinel-2 (2025) e Landsat 5 (2008) em cor verdadeira, com os mapas classificados e o perímetro do imóvel."""
import os
BASE = os.environ.get('MAPBIOMAS_DADOS', os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'dados')))
CAR = os.environ.get('CAR_PETROLINA', os.path.join(BASE, 'car', 'petrolina_car.geojson'))
MVPB = os.environ.get('MVPB_DIR', '')
RAIZ_REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))

import numpy as np, pandas as pd, geopandas as gpd, rasterio, shapely, sys
from rasterio.warp import reproject, Resampling, transform_bounds
from rasterio.windows import from_bounds
import pystac_client, planetary_computer as pc
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap
from matplotlib.patches import Patch
from matplotlib.lines import Line2D
B=BASE; V=f'{B}/validacao'
amo=gpd.read_file(f'{V}/amostra_40.geojson').to_crs(4326)
comp25=None
comp08=np.load(f'{B}/landsat/X_composto_2008_ajust.npy',mmap_mode='r')
S2=rasterio.open(f'{B}/sentinel/s2_2025_a.tif')
S2EXT=[S2.bounds.left,S2.bounds.right,S2.bounds.bottom,S2.bounds.top]
tab=pd.read_csv(f'{V}/amostra_40.csv')
#cat=pystac_client.Client.open('https://planetarycomputer.microsoft.com/api/stac/v1', modifier=pc.sign_inplace)
G=rasterio.open(f'{B}/recortes/cobertura_col11_2025_petrolina.tif'); cls=G.read(1)
EXT=[G.bounds.left,G.bounds.right,G.bounds.bottom,G.bounds.top]
e08=rasterio.open(f'{B}/landsat/nativa_est_2008_landsat5_ajust.tif').read(1)
leg=pd.read_csv(f'{B}/legenda_col11_grupos.csv'); grp=dict(zip(leg.classe,leg.grupo)); grp[13]='vegetacao_nativa'
lut=np.zeros(256,'uint8')
for k,v in grp.items(): lut[k]={'vegetacao_nativa':1,'agropecuaria':2,'nao_vegetado':3,'agua':4}[v]
gg=lut[cls]
cmap=ListedColormap(['#ffffff','#1f8d49','#ffefc3','#d4271e','#2532e4'])
cmap2=ListedColormap(['#d9d9d9','#ffefc3','#1f8d49'])  # 255 sem dado, 0 outro, 1 nativa

def s2_items(bounds,date):
    s=cat.search(collections=['sentinel-2-l2a'],bbox=bounds,datetime=date,query={'eo:cloud_cover':{'lt':3}})
    its=list(s.items())
    # escolhe a data com mais tiles cobrindo; agrupa por data
    by={}
    for i in its: by.setdefault(i.datetime.date(),[]).append(i)
    best=max(by, key=lambda d:(len(by[d]), -sum(x.properties['eo:cloud_cover'] for x in by[d])))
    return best, by[best]

def landsat_items(bounds):
    out=[]
    for iid in ['LT05_L2SP_217066_20080921_02_T1','LT05_L2SP_217066_20080905_02_T1']:
        s=cat.search(collections=['landsat-c2-l2'],ids=[iid]); out+=list(s.items())
    return out

def read_rgb(items,bands,bounds_ll,res_deg,scale,offset):
    """mosaico de itens para uma janela em EPSG:4326."""
    w=int(np.ceil((bounds_ll[2]-bounds_ll[0])/res_deg)); h=int(np.ceil((bounds_ll[3]-bounds_ll[1])/res_deg))
    dst_tr=rasterio.transform.from_origin(bounds_ll[0],bounds_ll[3],res_deg,res_deg)
    out=np.full((3,h,w),np.nan,'float32')
    for it in items:
        for k,bn in enumerate(bands):
            href=it.assets[bn].href
            tmp=np.full((h,w),np.nan,'float32')
            try:
                with rasterio.open(href) as src:
                    reproject(rasterio.band(src,1),tmp,dst_transform=dst_tr,dst_crs='EPSG:4326',resampling=Resampling.bilinear,src_nodata=0,dst_nodata=np.nan)
            except Exception as ex:
                print('erro',it.id,bn,ex); continue
            tmp=tmp*scale+offset
            m=np.isnan(out[k])&~np.isnan(tmp)
            out[k][m]=tmp[m]
    return out,dst_tr

def stretch(rgb, win=None):
    sel=(slice(None),slice(*win[0]),slice(*win[1])) if win else (slice(None),)*3
    o=np.zeros_like(rgb)
    for k in range(3):
        a=rgb[k]; v=a[sel[1],sel[2]]; v=v[~np.isnan(v)]
        lo,hi=np.percentile(v,[2,98]) if v.size else (0,1)
        o[k]=np.clip((a-lo)/(hi-lo+1e-9),0,1)
    o=np.nan_to_num(o,nan=1.0)
    return np.moveaxis(o,0,-1)**0.9

def crop_cls(arr,bounds_ll):
    win=from_bounds(*bounds_ll,transform=G.transform)
    r0,c0=int(np.floor(win.row_off)),int(np.floor(win.col_off)); r1,c1=int(np.ceil(win.row_off+win.height)),int(np.ceil(win.col_off+win.width))
    r0=max(r0,0);c0=max(c0,0)
    sub=arr[r0:r1,c0:c1]
    t=G.transform
    ext=[t.c+c0*t.a, t.c+c1*t.a, t.f+r1*t.e, t.f+r0*t.e]
    return sub,ext

def janela(geom,margem=0.35,minimo=0.012):
    x0,y0,x1,y1=geom.bounds
    w=max(x1-x0,y1-y0); m=max(w*margem,minimo*0.5)
    cx,cy=(x0+x1)/2,(y0+y1)/2; half=max(w/2+m,minimo/2)
    return (cx-half,cy-half,cx+half,cy+half)

if __name__=='__main__':
    quais=sys.argv[1:] or [a for a in amo.amostra_id.tolist() if not os.path.exists(f'{V}/ficha_{a}.png')]
    # Sentinel data escolhida para cobrir o município: 2025-10-19 e 2025-11-18 (poucas nuvens)
    for aid in quais:
        row=amo[amo.amostra_id==aid].iloc[0]; geom=row.geometry
        bb=janela(geom)
        # Landsat 8/9 2025: composto local de set-out/2025 (mesma grade de 30 m do MapBiomas)
        T2=S2.transform
        w2=from_bounds(bb[0],bb[1],bb[2],bb[3],transform=T2).round_offsets().round_lengths()
        fw=max(1,int(np.ceil(max(w2.width,w2.height)/1600)))
        rgb=S2.read(window=w2,out_shape=(S2.count,max(1,int(w2.height/fw)),max(1,int(w2.width/fw))))
        wb=rasterio.windows.bounds(w2,T2); S2EXT=[wb[0],wb[2],wb[1],wb[3]]
        rgb08=np.moveaxis(comp08[...,[2,1,0]],-1,0)
        T=G.transform
        c0=int((bb[0]-T.c)/T.a); c1=int(np.ceil((bb[2]-T.c)/T.a)); r0=int((T.f-bb[3])/(-T.e)); r1=int(np.ceil((T.f-bb[1])/(-T.e)))
        win=((max(r0,0),min(r1,comp08.shape[0])),(max(c0,0),min(c1,comp08.shape[1])))
        q0=int((bb[0]-T2.c)/T2.a); q1=int(np.ceil((bb[2]-T2.c)/T2.a)); p0=int((T2.f-bb[3])/(-T2.e)); p1=int(np.ceil((T2.f-bb[1])/(-T2.e)))
        fig,axs=plt.subplots(1,4,figsize=(17,4.8))
        axs[0].imshow(stretch(rgb),extent=S2EXT,interpolation='nearest'); axs[0].set_title('Sentinel-2 cor verdadeira, 19/10/2025 (10 m)',fontsize=9)
        sub,ext=crop_cls(gg,bb)
        axs[1].imshow(np.where(sub==0,0,sub),extent=ext,cmap=cmap,vmin=0,vmax=4,interpolation='nearest'); axs[1].set_title('MapBiomas Col. 11, 2025 (30 m)',fontsize=9)
        axs[2].imshow(stretch(rgb08,win),extent=EXT,interpolation='nearest'); axs[2].set_title('Landsat 5 cor verdadeira, set/2008 (30 m)',fontsize=9)
        sub8,ext8=crop_cls(e08,bb)
        axs[3].imshow(np.where(sub8==255,0,sub8+1),extent=ext8,cmap=cmap2,vmin=0,vmax=2,interpolation='nearest'); axs[3].set_title('Estimativa própria 2008 (Landsat; NÃO é MapBiomas)',fontsize=9)
        for ax in axs:
            gpd.GeoSeries([geom],crs=4326).boundary.plot(ax=ax,color='#ff00ff',lw=1.6,aspect=None)
            ax.set_xlim(bb[0],bb[2]); ax.set_ylim(bb[1],bb[3]); ax.set_xticks([]); ax.set_yticks([]); ax.set_xlabel(''); ax.set_ylabel('')
        t=tab[tab.amostra_id==aid].iloc[0]
        fig.suptitle(f"{aid}  |  estrato: {t.estrato}  |  área {t.area_geodesica_ha:.1f} ha  |  {t.m_fiscal:.2f} MF  |  veg. nativa 2025 (MapBiomas): {t.vegetacao_nativa_2025_pct:.0f}%  |  veg. nativa 2008 (estimativa): {t.vn_2008_est_pct:.0f}%",fontsize=10,x=0.01,ha='left')
        h=[Patch(facecolor='#1f8d49',label='Vegetação nativa'),Patch(facecolor='#ffefc3',ec='#999',label='Agropecuária / outro'),Patch(facecolor='#d4271e',label='Não vegetado'),Patch(facecolor='#2532e4',label='Água'),Patch(facecolor='#d9d9d9',label='Sem estimativa'),Line2D([0],[0],color='#ff00ff',lw=1.6,label='Perímetro do imóvel (CAR)')]
        fig.legend(handles=h,loc='lower center',ncol=6,fontsize=8,frameon=False)
        fig.tight_layout(rect=(0,0.05,1,0.95)); fig.savefig(f'{V}/ficha_{aid}.png',dpi=110); plt.close(fig)
        print(aid,'ok')
