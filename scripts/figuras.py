"""Figuras 1 a 6 da proposta MapBiomas (Petrolina-PE). Saída: <pasta de figuras>/*.png (200 dpi)."""

import os
BASE = os.environ.get('MAPBIOMAS_DADOS', os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'dados')))
CAR = os.environ.get('CAR_PETROLINA', os.path.join(BASE, 'car', 'petrolina_car.geojson'))
MVPB = os.environ.get('MVPB_DIR', '')
RAIZ_REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))

import numpy as np, pandas as pd, geopandas as gpd, rasterio, json, sys
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap, BoundaryNorm
from matplotlib.patches import Patch
from matplotlib.lines import Line2D
from shapely.ops import unary_union
from shapely.validation import make_valid
B=BASE; OUT=os.path.join(BASE, 'figuras')
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':9,'axes.spines.top':False,'axes.spines.right':False,'axes.titlesize':11,'axes.titleweight':'bold'})
CRED='Fontes: Projeto MapBiomas – Coleção 11 (CC BY 4.0); SICAR/SFB/MGI (perímetros do CAR); IBGE (limite municipal).'
CRED_EST=' Estimativa de 2008: classificação própria com Landsat 5/8/9 (USGS C2 L2, Planetary Computer); NÃO é dado MapBiomas.'
mun=gpd.read_file(f'{B}/limites/petrolina_ibge.geojson').to_crs(4326)
car=gpd.read_file(CAR).to_crs(4326)
import shapely
car['geometry']=car.geometry.apply(lambda g: g if g.is_valid else make_valid(g))
def _polys(g):
    if g.geom_type in ('Polygon','MultiPolygon'): return g
    ps=[p for p in shapely.get_parts(g) if p.geom_type=='Polygon']
    return shapely.MultiPolygon(ps) if ps else shapely.Polygon()
car['geometry']=[_polys(g) for g in shapely.make_valid(shapely.force_2d(car.geometry.values),method='structure')]
ap=car[car.status_imovel.isin(['AT','PE'])]
uni=gpd.GeoDataFrame(geometry=[unary_union(ap.geometry.values)],crs=4326)
print('uniao',uni.geometry.iloc[0].geom_type)
G=f'{B}/recortes/cobertura_col11_2025_petrolina.tif'
src=rasterio.open(G); cls=src.read(1); b=src.bounds; ext=[b.left,b.right,b.bottom,b.top]
leg=pd.read_csv(f'{B}/legenda_col11_grupos.csv'); grp=dict(zip(leg.classe,leg.grupo))
grp[13]='vegetacao_nativa'
grpcode={'vegetacao_nativa':1,'agropecuaria':2,'nao_vegetado':3,'agua':4}
lut=np.zeros(256,'uint8')
for k,v in grp.items(): lut[k]=grpcode[v]
gg=lut[cls]
inside=np.load(f'{B}/landsat/inside_mun.npy')
def fora(a, nod=0):
    a=a.astype('float32').copy(); a[~inside]=np.nan; return a
COLS={1:'#1f8d49',2:'#ffefc3',3:'#d4271e',4:'#2532e4'}
NOMES={1:'Vegetação nativa',2:'Agropecuária',3:'Área não vegetada',4:'Água'}
def mapa_base(ax,title):
    ax.set_xlim(-40.99,-40.18); ax.set_ylim(-9.52,-8.60)
    ax.set_xlabel('Longitude'); ax.set_ylabel('Latitude'); ax.set_title(title,loc='left')
    ax.set_aspect(1/np.cos(np.deg2rad(9)))
    # escala ~20 km
    x0,y0=-40.95,-9.47; dx=20/ (111.32*np.cos(np.deg2rad(9)))
    ax.plot([x0,x0+dx],[y0,y0],'k-',lw=2.5); ax.text(x0+dx/2,y0+0.015,'20 km',ha='center',fontsize=8)
    # norte
    ax.annotate('N',xy=(-40.24,-8.68),xytext=(-40.24,-8.78),ha='center',fontsize=10,fontweight='bold',arrowprops=dict(arrowstyle='-|>',color='k',lw=1.2))
def rodape(fig,txt):
    fig.text(0.01,0.005,txt,fontsize=6.5,color='#444444',ha='left',va='bottom',wrap=True)

# ---------- FIGURA 1
cmap=ListedColormap(['#ffffff']+[COLS[i] for i in (1,2,3,4)])
fig,ax=plt.subplots(figsize=(8.2,9.2))
show=np.where(inside,gg,0)
ax.imshow(show,extent=ext,cmap=cmap,vmin=0,vmax=4,interpolation='nearest')
uni.boundary.plot(ax=ax,color='#ff7f00',lw=0.35,alpha=0.85,aspect=None)
mun.boundary.plot(ax=ax,color='black',lw=1.3,aspect=None)
mapa_base(ax,'Figura 1. Petrolina-PE: cobertura e uso da terra em 2025 (MapBiomas, Coleção 11)')
h=[Patch(facecolor=COLS[i],edgecolor='#999999',label=NOMES[i]) for i in (1,2,3,4)]
h+= [Line2D([0],[0],color='black',lw=1.3,label='Limite municipal (IBGE)'),Line2D([0],[0],color='#ff7f00',lw=1.2,label='União dos imóveis do CAR (AT+PE), dissolvida')]
ax.legend(handles=h,loc='upper left',bbox_to_anchor=(0.0,1.0),frameon=True,framealpha=0.95,fontsize=8,title='Legenda')
rodape(fig,CRED+' Perímetros do CAR de 08/12/2026. Pixel de 30 m.')
fig.tight_layout(rect=(0,0.02,1,1)); fig.savefig(f'{OUT}/figura1_cobertura_2025.png',dpi=200); plt.close(fig)

# ---------- FIGURA 2
c=pd.read_csv(f'{B}/petrolina-tabelas/cobertura_petrolina_col11.csv')
yrs=[f'y{y}' for y in range(1985,2026)]
c['grupo']=c['class'].map(grp)
ser=c.groupby('grupo')[yrs].sum().T; ser.index=[int(i[1:]) for i in ser.index]
irr=pd.read_csv(f'{B}/petrolina-tabelas/irrigacao_petrolina_col11.csv')
si=irr[yrs].sum().T; si.index=[int(i[1:]) for i in si.index]
fig,ax=plt.subplots(figsize=(9,5.4))
for gname,col,lab in [('vegetacao_nativa','#1f8d49','Vegetação nativa'),('agropecuaria','#e0b400','Agropecuária'),('nao_vegetado','#d4271e','Área não vegetada'),('agua','#2532e4','Água')]:
    ax.plot(ser.index,ser[gname]/1000,color=col,lw=2.2,label=lab)
ax.plot(si.index,si/1000,color='#00a0b0',lw=1.8,ls='--',marker='o',ms=2.5,label='Sistemas de irrigação (MapBiomas;\nsubconjunto da agropecuária)')
ax.axvline(2008,color='k',ls=':',lw=1.2); ax.text(2008.3,ax.get_ylim()[1]*0.97,'2008\nmarco do\nCódigo Florestal',fontsize=7.5,va='top')
ax.set_xlabel('Ano'); ax.set_ylabel('Área (mil ha)'); ax.set_xlim(1985,2025)
ax.set_title('Figura 2. Petrolina-PE: série anual de cobertura e irrigação no município, 1985–2025',loc='left')
ax.legend(loc='center right',bbox_to_anchor=(1.0,0.62),fontsize=8,frameon=False); ax.grid(axis='y',alpha=0.25)
rodape(fig,CRED+' Estatísticas municipais oficiais (tabelas por município). Série do MUNICÍPIO inteiro, não só dos imóveis do CAR. Irrigação: produto "Sistemas de irrigação" do MapBiomas.')
fig.tight_layout(rect=(0,0.03,1,1)); fig.savefig(f'{OUT}/figura2_serie_municipal.png',dpi=200); plt.close(fig)
print('f1 f2 ok')

# ---------- FIGURA 3: supressão pós-2008 (estimativa) em hexágonos de ~2 km
from matplotlib.collections import PolyCollection
tr=rasterio.open(f'{B}/landsat/transicao_est_2008_2025.tif').read(1)  # 1 perda, 2 ganho, 3 nativa estavel, 4 outro estavel, 255 sem dado
pa=rasterio.open(f'{B}/recortes/area_pixel_ha.tif').read(1)
T=src.transform
rows,cols=np.nonzero(inside)
xs=T.c+(cols+0.5)*T.a; ys=T.f+(rows+0.5)*T.e
# coordenadas métricas locais
kx=111.32*np.cos(np.deg2rad(9)); ky=110.57
X=(xs+40.6)*kx; Y=(ys+9.05)*ky
size=2.0  # km (distância entre centros de hexágonos ~2 km)
# hexagonos pointy-top: largura = sqrt(3)*r ; usar grade axial com espaçamento 'size'
r=size/np.sqrt(3)
q=(np.sqrt(3)/3*X - 1/3*Y)/r; rr=(2/3*Y)/r
# cube round
cx=q; cz=rr; cy=-cx-cz
rx=np.round(cx); ry=np.round(cy); rz=np.round(cz)
dx=np.abs(rx-cx); dy=np.abs(ry-cy); dz=np.abs(rz-cz)
m1=(dx>dy)&(dx>dz); m2=(~m1)&(dy>dz)
rx=np.where(m1,-ry-rz,rx); ry=np.where(m2,-rx-rz,ry); rz=np.where(~m1&~m2,-rx-ry,rz)
key=rx.astype(np.int64)*100000+rz.astype(np.int64)
tvals=tr[rows,cols]; avals=pa[rows,cols]
df=pd.DataFrame({'key':key,'perda':np.where(tvals==1,avals,0),'valido':np.where(tvals!=255,avals,0),'q':rx,'rr':rz})
agg=df.groupby('key').agg(perda=('perda','sum'),valido=('valido','sum'),q=('q','first'),rr=('rr','first')).reset_index()
agg=agg[agg.valido>=0.5*(np.sqrt(3)*size*size/2)*100*0.6]  # pelo menos ~60% da célula dentro do município com estimativa válida
agg['pct']=agg.perda/agg.valido*100
# centro do hex em km
agg['cx']=r*np.sqrt(3)*(agg.q+agg.rr/2); agg['cy']=r*3/2*agg.rr
def hexpoly(cx,cy):
    ang=np.deg2rad(np.arange(0,360,60)+30)
    return np.c_[cx+r*np.cos(ang),cy+r*np.sin(ang)]
fig,ax=plt.subplots(figsize=(8.2,9.2))
pc=PolyCollection([hexpoly(a,b) for a,b in zip(agg.cx,agg.cy)],array=agg.pct.values,cmap='YlOrRd',edgecolors='#bbbbbb',linewidths=0.2)
pc.set_clim(0,40); ax.add_collection(pc)
cb=fig.colorbar(pc,ax=ax,shrink=0.55,pad=0.02,extend='max'); cb.set_label('% da célula com perda estimada de vegetação nativa 2008 → 2025')
mm=mun.to_crs(4326).copy()
def to_km(geom):
    import shapely as st
    return shapely.transform(geom, lambda c: np.c_[(c[:,0]+40.6)*kx,(c[:,1]+9.05)*ky])
gpd.GeoSeries([to_km(g) for g in mm.geometry],crs=None).boundary.plot(ax=ax,color='black',lw=1.2,aspect=None)
gpd.GeoSeries([to_km(g) for g in uni.geometry],crs=None).boundary.plot(ax=ax,color='#1f4e9e',lw=0.3,alpha=0.7,aspect=None)
ax.autoscale_view(); ax.set_aspect('equal')
ax.set_xlabel('km (leste, origem arbitrária)'); ax.set_ylabel('km (norte)')
ax.set_title('Figura 3. Perda estimada de vegetação nativa 2008 → 2025 em hexágonos de ~2 km\n(ESTIMATIVA COMPLEMENTAR PRÓPRIA, NÃO é dado MapBiomas)',loc='left',fontsize=10)
h=[Line2D([0],[0],color='black',lw=1.2,label='Limite municipal (IBGE)'),Line2D([0],[0],color='#1f4e9e',lw=0.8,label='União dos imóveis do CAR (AT+PE)')]
ax.legend(handles=h,loc='upper left',fontsize=8,framealpha=0.95)
# barra de escala 20 km
x0=ax.get_xlim()[0]+3; y0=ax.get_ylim()[0]+3
ax.plot([x0,x0+20],[y0,y0],'k-',lw=2.5); ax.text(x0+10,y0+1,'20 km',ha='center',fontsize=8)
rodape(fig,CRED+CRED_EST+' Perda = pixel nativo em 2008 e não nativo em 2025 na estimativa (erro por pixel ~7% infla a perda bruta). Sem identificação de imóvel.')
fig.tight_layout(rect=(0,0.035,1,1)); fig.savefig(f'{OUT}/figura3_perda_estimada_hexagonos.png',dpi=200); plt.close(fig)
print('f3 ok', len(agg), agg.pct.describe().round(1).to_dict())

# ---------- FIGURA 4: distribuição da % de vegetação nativa por imóvel
d=pd.read_csv(f'{B}/resultados/car_petrolina_indicadores_completos_por_imovel.csv')
d=d[d.status_imovel.isin(['AT','PE'])].copy()
d['faixa']=np.where(d.m_fiscal<=4,'Até 4 módulos fiscais','Acima de 4 módulos fiscais')
fig,axs=plt.subplots(1,2,figsize=(10,4.8),sharey=True)
bins=np.linspace(0,100,26)
for ax,f in zip(axs,['Até 4 módulos fiscais','Acima de 4 módulos fiscais']):
    g_all=d[d.faixa==f]; g=g_all.dropna(subset=['vn_2008_est_pct']); g25=g_all.dropna(subset=['vegetacao_nativa_2025_pct'])
    ax.hist(g.vn_2008_est_pct,bins=bins,density=True,histtype='stepfilled',color='#7fc8a9',alpha=0.55,label='2008 – estimativa complementar (Landsat)')
    ax.hist(g.vn_2008_est_pct,bins=bins,density=True,histtype='step',color='#1f8d49',lw=1.4)
    ax.hist(g25.vegetacao_nativa_2025_pct,bins=bins,density=True,histtype='step',color='#b5651d',lw=2.0,label='2025 – MapBiomas Coleção 11')
    m08=g.vn_2008_est_pct.median(); m25=g25.vegetacao_nativa_2025_pct.median()
    ax.axvline(m08,color='#1f8d49',ls='--',lw=1); ax.axvline(m25,color='#b5651d',ls='--',lw=1)
    ax.set_title(f'{f}\n({len(g25):,} imóveis; {len(g):,} com estimativa de 2008)'.replace(',','.'),fontsize=9.5)
    ax.set_xlabel('% do imóvel com vegetação nativa')
    ax.text(0.03,0.95,f'Mediana 2008 (estimativa): {m08:.1f}%\nMediana 2025 (MapBiomas): {m25:.1f}%'.replace('.',','),transform=ax.transAxes,va='top',fontsize=8,bbox=dict(fc='white',ec='#cccccc'))
    ax.grid(axis='y',alpha=0.25)
axs[0].set_ylabel('Densidade (proporção de imóveis)')
axs[1].legend(loc='upper center',bbox_to_anchor=(0.5,0.72),fontsize=8,frameon=True)
fig.suptitle('Figura 4. Distribuição da % de vegetação nativa por imóvel do CAR (AT+PE): 2008 × 2025',fontsize=11,fontweight='bold',x=0.01,ha='left')
rodape(fig,CRED+CRED_EST+' As medianas de 2008 são da estimativa própria (73,5% e 90,2%); a do 2025 é o dado MapBiomas (51,0% e 78,7%). As duas distribuições não são do mesmo produto; comparar com cautela.')
fig.tight_layout(rect=(0,0.05,1,0.95)); fig.savefig(f'{OUT}/figura4_distribuicao_vn_imovel.png',dpi=200); plt.close(fig)
print('f4 ok')

# ---------- FIGURA 5: alertas do MapBiomas Alerta sobre grade de ~2 km
al=gpd.read_file(f'{B}/alerta/dashboard-alert-shapefile.geojson').to_crs(4326)
al['geometry']=[_polys(g) for g in shapely.make_valid(shapely.force_2d(al.geometry.values),method='structure')]
al=al[al.intersects(mun.geometry.iloc[0])].drop_duplicates('alert_code')
al=al[al.status_name.astype(str).str.lower()=='published'].copy()
mung=mun.geometry.iloc[0]
al['gm']=al.geometry.intersection(mung)
uap=unary_union(ap.geometry.values)
uall=unary_union(car.geometry.values)
from shapely.prepared import prep
pall=prep(uall)
al['fora']=[not pall.intersects(g) for g in al.gm]
print('alertas',len(al),'fora',int(al.fora.sum()))
# grade hexagonal: área de alerta por célula (interseção)
from shapely.geometry import Polygon, box
hexes=[]
qs=np.arange(-40,41); rs=np.arange(-40,41)
def hex_km(q,rr):
    cx=r*np.sqrt(3)*(q+rr/2); cy=r*3/2*rr
    ang=np.deg2rad(np.arange(0,360,60)+30)
    return Polygon(np.c_[cx+r*np.cos(ang),cy+r*np.sin(ang)])
def km_to_deg(geom):
    return shapely.transform(geom, lambda c: np.c_[c[:,0]/kx-40.6, c[:,1]/ky-9.05])
cells=[]
for q in qs:
    for rr in rs:
        h=hex_km(q,rr); hd=km_to_deg(h)
        if hd.intersects(mung):
            cells.append({'geometry':hd,'hexkm':h})
grid=gpd.GeoDataFrame(cells,crs=4326)
ald=gpd.GeoDataFrame(geometry=al.gm.values,crs=4326)
inter=gpd.overlay(grid,ald,how='intersection',keep_geom_type=False)
from pyproj import Geod
geod=Geod(ellps='WGS84')
inter['ha']=[abs(geod.geometry_area_perimeter(g)[0])/1e4 for g in inter.geometry]
# chave pelo centroide do hex
inter['k']=inter.hexkm.apply(lambda h: (round(h.centroid.x,4),round(h.centroid.y,4)))
grid['k']=grid.hexkm.apply(lambda h: (round(h.centroid.x,4),round(h.centroid.y,4)))
soma=inter.groupby('k').ha.sum()
grid['ha']=grid.k.map(soma).fillna(0)
# fração do hex dentro do município: descartar bordas muito parciais? manter todas com interseção
fig,ax=plt.subplots(figsize=(8.2,9.2))
polys_km=[np.array(p.exterior.coords) for p in grid.hexkm]
pc=PolyCollection(polys_km,array=grid.ha.values,cmap='PuRd',edgecolors='#cccccc',linewidths=0.2)
pc.set_clim(0,100); ax.add_collection(pc)
cb=fig.colorbar(pc,ax=ax,shrink=0.55,pad=0.02,extend='max'); cb.set_label('Área de alertas publicados (ha) por célula de ~2 km')
gpd.GeoSeries([to_km(g) for g in mun.geometry],crs=None).boundary.plot(ax=ax,color='black',lw=1.2,aspect=None)
# alertas fora do CAR
fora=al[al.fora]
if len(fora):
    gpd.GeoSeries([to_km(g) for g in fora.gm],crs=None).plot(ax=ax,facecolor='none',edgecolor='#0047ff',lw=1.3,aspect=None)
ax.autoscale_view(); ax.set_aspect('equal')
ax.set_xlabel('km (leste, origem arbitrária)'); ax.set_ylabel('km (norte)')
ax.set_title('Figura 5. MapBiomas Alerta em Petrolina: área de alertas publicados por célula de ~2 km\n(detecções de out/2020 a mai/2026; grade agregada, sem imóvel individual)',loc='left',fontsize=10)
h=[Line2D([0],[0],color='black',lw=1.2,label='Limite municipal (IBGE)'),Patch(facecolor='none',edgecolor='#0047ff',lw=1.3,label=f'Alerta fora de qualquer imóvel do CAR ({len(fora)} alertas)')]
ax.legend(handles=h,loc='upper left',fontsize=8,framealpha=0.95)
x0=ax.get_xlim()[0]+3; y0=ax.get_ylim()[0]+3
ax.plot([x0,x0+20],[y0,y0],'k-',lw=2.5); ax.text(x0+10,y0+1,'20 km',ha='center',fontsize=8)
rodape(fig,'Fontes: MapBiomas Alerta (WFS público maps.alerta.mapbiomas.org; alertas validados e publicados); SICAR/SFB/MGI (CAR); IBGE (limite municipal). Os alertas cobrem só 2020–2026; ausência de alerta não prova ausência de desmatamento.')
fig.tight_layout(rect=(0,0.03,1,1)); fig.savefig(f'{OUT}/figura5_alertas_grade.png',dpi=200); plt.close(fig)
print('f5 ok', grid.ha.sum())

# ---------- FIGURA 6: exemplo de resposta JSON do endpoint /cobertura
import subprocess, textwrap
code=r'''
import os, sys; sys.path.insert(0,os.path.join(RAIZ_REPO, 'api_cobertura'))
from fastapi.testclient import TestClient
import cobertura_api as A, json
with TestClient(A.app) as c:
    # escolhe um imóvel AT com alerta e lavoura, para mostrar todos os campos
    cand=[k for k,v in A.IDX.items() if v["status_imovel"]=="AT" and (v.get("n_alertas") or 0)>0 and (v.get("lavouras_2025_ha") or 0)>5 and k.startswith("PE-2611101")]
    k=sorted(cand)[len(cand)//2]
    r=c.get(f"/v1/imoveis/{k}/cobertura").json()
    r["cod_imovel"]="PE-2611101-[CÓDIGO ANONIMIZADO]"
    for kk,vv in list(r.items()):  # arredonda para impedir a identificação do imóvel pela área
        if isinstance(vv,float):
            r[kk]=(round(vv/10)*10 if kk.endswith("_ha") else round(vv/5)*5 if kk.endswith(("_pct","_pp")) else round(vv) if kk=="m_fiscal" else vv)
    print(json.dumps(r,ensure_ascii=False,indent=2))
'''
out=subprocess.run([os.environ.get('API_PYTHON',sys.executable),'-c',f'RAIZ_REPO={RAIZ_REPO!r}\n'+code],capture_output=True,text=True,env={**__import__('os').environ,'CAR_RATE_LIMIT':'0'})
js=out.stdout.strip()
assert js.startswith('{'), out.stderr[-500:]
open(f'{OUT}/figura6_resposta_json.json','w').write(js+'\n')
lines=[]
for l in js.split('\n'):
    if len(l)>92:
        ind=len(l)-len(l.lstrip())
        parts=textwrap.wrap(l.strip(),width=92-ind-2)
        lines.append(' '*ind+parts[0]); lines+=[' '*(ind+2)+p for p in parts[1:]]
    else: lines.append(l)
fig,axs=plt.subplots(1,2,figsize=(12.0,0.21*len(lines)+1.6),gridspec_kw={'width_ratios':[1.25,1]})
ax=axs[0]
axr=axs[1]; axr.axis('off')
axr.imshow(np.where(inside,gg,0),extent=ext,cmap=cmap,vmin=0,vmax=4,interpolation='nearest')
mun.boundary.plot(ax=axr,color='black',lw=1.0,aspect=None)
axr.set_xlim(-40.99,-40.18); axr.set_ylim(-9.52,-8.60); axr.set_aspect(1/np.cos(np.deg2rad(9)))
axr.set_title('Localização do município (cobertura 2025, MapBiomas Col. 11)\nO imóvel do exemplo não é mostrado, por anonimização',fontsize=8.5,loc='left')
hh=[Patch(facecolor=COLS[i],edgecolor='#999999',label=NOMES[i]) for i in (1,2,3,4)]
axr.legend(handles=hh,loc='upper left',fontsize=7.5,framealpha=0.95)
axr.set_xticks([]); axr.set_yticks([])
ax.axis('off')
ax.add_patch(plt.Rectangle((0.005,0.005),0.99,0.99,transform=ax.transAxes,fc='#f6f8fa',ec='#d0d7de',lw=1,zorder=0))
ax.text(0.03,0.975,'GET /v1/imoveis/{cod_imovel}/cobertura   →   200 OK   (application/json)',transform=ax.transAxes,fontsize=9,fontweight='bold',va='top',family='DejaVu Sans Mono',color='#0a3069')
ax.text(0.03,0.93,'\n'.join(lines),transform=ax.transAxes,fontsize=8.2,va='top',family='DejaVu Sans Mono',color='#24292f',linespacing=1.25)
fig.suptitle('Figura 6. Exemplo de resposta do endpoint de cobertura por imóvel (imóvel anonimizado; valores ilustrativos, arredondados)',fontsize=11,fontweight='bold',x=0.01,ha='left')
rodape(fig,'Protótipo local sobre o MVP B (InovaCAR). Fontes: MapBiomas Coleção 11 (CC BY 4.0); MapBiomas Alerta (WFS público); SICAR/SFB/MGI.\nCampos "*_est_*" = estimativa complementar própria de 2008 (não é dado MapBiomas); "lavouras" = proxy de irrigação.')
fig.tight_layout(rect=(0,0.10,1,0.965)); fig.savefig(f'{OUT}/figura6_resposta_json.png',dpi=200); plt.close(fig)
print('f6 ok', len(lines))
