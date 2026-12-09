"""Protótipo dos endpoints de cobertura por imóvel, montado sobre o protótipo MVP B (InovaCAR). Só leitura de tabelas pré-calculadas.
Dados: MapBiomas Col. 11 (2025), estimativa complementar própria (2008), MapBiomas Alerta (WFS), proxy de irrigação. Sem dados pessoais."""

import os
BASE = os.environ.get('MAPBIOMAS_DADOS', os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'dados')))
CAR = os.environ.get('CAR_PETROLINA', os.path.join(BASE, 'car', 'petrolina_car.geojson'))
MVPB = os.environ.get('MVPB_DIR', '')
RAIZ_REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))

import sys, os
sys.path.insert(0, MVPB)
import json, math
import pandas as pd
from fastapi import Path
from fastapi.responses import JSONResponse
from app.main import create_app

R = os.path.join(BASE, 'resultados') + '/'
cob = pd.read_csv(R + 'car_petrolina_cobertura_2025_por_imovel.csv')
cmp_ = pd.read_csv(R + 'car_petrolina_2008_x_2025_estimado_por_imovel.csv')
irr = pd.read_csv(R + 'car_petrolina_irrigacao_proxy_por_imovel.csv')
ale = pd.read_csv(R + 'alertas_por_imovel_AT_PE.csv')
pro = pd.read_csv(R + 'prodes_pos2008_por_imovel_AT_PE.csv')

df = cob[['cod_imovel', 'status_imovel', 'tipo_imovel', 'm_fiscal', 'area_geodesica_ha',
          'vegetacao_nativa_2025_ha', 'vegetacao_nativa_2025_pct', 'agropecuaria_2025_ha', 'nao_vegetado_2025_ha', 'agua_2025_ha']].copy()
df = df.merge(cmp_[['cod_imovel', 'vn_2008_est_ha', 'vn_2008_est_pct', 'vn_2025_est_pct', 'delta_vn_est_pp', 'perda_est_ha', 'supressao_provavel', 'confianca_baixa']], on='cod_imovel', how='left')
df = df.merge(irr[['cod_imovel', 'lavouras_2025_ha', 'lavouras_sobre_nativa2008est_ha']], on='cod_imovel', how='left')
df = df.merge(ale, on='cod_imovel', how='left').merge(pro, on='cod_imovel', how='left')
for c in ('n_alertas', 'area_alerta_ha', 'prodes_pos2008_ha'):
    df[c] = df[c].fillna(0)
IDX = {r['cod_imovel']: r for r in df.to_dict('records')}

def clean(d):
    o = {}
    for k, v in d.items():
        if isinstance(v, float):
            o[k] = None if math.isnan(v) else round(v, 3)
        elif hasattr(v, 'item'):
            o[k] = v.item()
        else:
            o[k] = v
    return o

AVISO = ("2008 = estimativa complementar própria (Landsat), não dado MapBiomas. "
         "lavouras = proxy de irrigação (classes 41 e 48 do MapBiomas 2025). Não é laudo.")

app = create_app()

@app.get('/v1/imoveis/{cod_imovel}/cobertura', tags=['cobertura'])
def cobertura_imovel(cod_imovel: str = Path(max_length=60)):
    cod = cod_imovel.strip().upper()
    r = IDX.get(cod)
    if r is None:
        return JSONResponse({'erro': f'Imóvel {cod} sem dados de cobertura neste snapshot'}, status_code=404)
    d = clean(r); d['aviso'] = AVISO
    return JSONResponse(d)

@app.get('/v1/municipios/{ibge}/cobertura', tags=['cobertura'])
def cobertura_municipio(ibge: str):
    if ibge != '2611101':
        return {'erro': 'município sem dados'}
    return JSONResponse(json.load(open(os.path.join(os.path.dirname(__file__), 'municipio.json'))))
