"""Exatidão do 2008 estimado (Olofsson et al. 2014, amostragem estratificada por transição). Interpretação visual com apoio computacional, sem conferência por especialista externo."""
import os
BASE = os.environ.get('MAPBIOMAS_DADOS', os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'dados')))
REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
import numpy as np, pandas as pd, json
B=os.path.join(BASE,'validacao2008')
pts=pd.read_csv(f'{B}/pontos.csv'); lei=pd.read_csv(f'{B}/leitura.csv'); A=json.load(open(f'{B}/areas_estratos_ha.json'))
d=pts.merge(lei,on='ponto'); assert len(d)==len(pts)==110
tot=sum(A.values()); W={k:v/tot for k,v in A.items()}
d['map08']=np.where(d.estrato.isin(['perda','nativa_estavel']),'N','O')
d['map25']=np.where(d.estrato.isin(['ganho','nativa_estavel']),'N','O')
rng=np.random.default_rng(1)
def est(df,ref,mapc,worst=False):
    x=df.copy()
    if worst:  # duvidoso conta como erro do mapa
        x[ref]=np.where(x[ref]=='D',np.where(x[mapc]=='N','O','N'),x[ref])
    else: x=x[x[ref]!='D']
    P=np.zeros((2,2)); cl=['N','O']
    for h,g in x.groupby('estrato'):
        for i,a in enumerate(cl):
            for j,b in enumerate(cl):
                P[i,j]+=W[h]*((g[mapc]==a)&(g[ref]==b)).sum()/len(g)
    return P
def metr(P):
    oa=np.trace(P); pi=P.sum(1); pj=P.sum(0)
    ua=np.diag(P)/pi; pa=np.diag(P)/pj
    pe=(pi*pj).sum(); k=(oa-pe)/(1-pe)
    return dict(oa=oa,kappa=k,ua_N=ua[0],ua_O=ua[1],pa_N=pa[0],pa_O=pa[1],pN_ref=pj[0])
def boot(df,ref,mapc,B_=2000):
    out=[]
    for _ in range(B_):
        s=pd.concat([g.sample(len(g),replace=True,random_state=int(rng.integers(1e9))) for _,g in df[df[ref]!='D'].groupby('estrato')])
        s=s.reset_index(drop=True)
        try: out.append(metr(est(s,ref,mapc)))
        except Exception: pass
    o=pd.DataFrame(out); return {c:[float(o[c].quantile(.025)),float(o[c].quantile(.975))] for c in o}
res={}
for ano,ref,mapc in [('2008','ref2008','map08'),('2025','ref2025','map25')]:
    P=est(d,ref,mapc); m=metr(P); ci=boot(d,ref,mapc)
    nD=int((d[ref]=='D').sum()); mw=metr(est(d,ref,mapc,worst=True))
    cm=pd.crosstab(d[d[ref]!='D'][mapc],d[d[ref]!='D'][ref]).reindex(index=['N','O'],columns=['N','O'],fill_value=0)
    res[ano]=dict(n=len(d),n_duvidosos=nD,n_avaliados=len(d)-nD,matriz_amostra_contagens_mapa_x_ref=cm.values.tolist(),
        proporcoes_ponderadas=P.tolist(),**m,ic95=ci,pior_caso_duvidoso_como_erro=mw,
        area_ha_ref_nativa=float(m['pN_ref']*tot),)
# área de perda ajustada: ref 2008 N e ref 2025 O
x=d[(d.ref2008!='D')&(d.ref2025!='D')].copy()
x['perda']=((x.ref2008=='N')&(x.ref2025=='O')).astype(int); x['ganho']=((x.ref2008=='O')&(x.ref2025=='N')).astype(int)
def area(x,col):
    return sum(W[h]*g[col].mean() for h,g in x.groupby('estrato'))*tot
def var(x,col):
    return sum((W[h]**2)*g[col].var(ddof=1)/len(g) for h,g in x.groupby('estrato') if len(g)>1)*tot**2
for col,mapa in [('perda',A['perda']),('ganho',A['ganho'])]:
    a=area(x,col); se=np.sqrt(var(x,col))
    res[f'area_{col}']=dict(n=len(x),mapa_ha=mapa,ajustada_ha=a,ep_ha=float(se),ic95=[a-1.96*se,a+1.96*se])
# liquida
x['liq']=x.ganho-x.perda
a=area(x,'liq'); se=np.sqrt(var(x,'liq')); res['variacao_liquida']=dict(mapa_ha=A['ganho']-A['perda'],ajustada_ha=a,ep_ha=float(se),ic95=[a-1.96*se,a+1.96*se],oficial_mapbiomas_ha=-47706)
# por estrato
res['por_estrato']={h:dict(n=int(len(g)),ref2008_N=int((g.ref2008=='N').sum()),ref2008_O=int((g.ref2008=='O').sum()),ref2008_D=int((g.ref2008=='D').sum()),
      ref2025_N=int((g.ref2025=='N').sum()),ref2025_O=int((g.ref2025=='O').sum()),ref2025_D=int((g.ref2025=='D').sum())) for h,g in d.groupby('estrato')}
res['por_estrato_perda_confirmada']={h:int(g.perda.sum()) for h,g in x.groupby('estrato')}
res['pesos']=W; res['area_total_ha']=tot
json.dump(res,open(f'{B}/metricas.json','w'),indent=1,ensure_ascii=False)
print(json.dumps({k:v for k,v in res.items() if k not in('pesos',)},indent=1,ensure_ascii=False)[:6000])
