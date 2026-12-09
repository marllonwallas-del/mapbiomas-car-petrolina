"""Extrai as linhas de Petrolina (IBGE 2611101) das tabelas oficiais de estatísticas do MapBiomas, Coleção 11.
Entrada: <pasta de dados>/entrada/*.xlsx (baixadas sem login em 08/12/2026).
Saída: petrolina-tabelas/*.csv + resumo.json. Só dados agregados por município; nada por imóvel."""

import os
BASE = os.environ.get('MAPBIOMAS_DADOS', os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'dados')))
CAR = os.environ.get('CAR_PETROLINA', os.path.join(BASE, 'car', 'petrolina_car.geojson'))
MVPB = os.environ.get('MVPB_DIR', '')
RAIZ_REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))

import pandas as pd, json, hashlib, os
B = BASE
E = f'{B}/entrada'; S = f'{B}/petrolina-tabelas'
GEO = '2611101'
jobs = [
    ('cobertura', f'{E}/MAPBIOMAS_BRAZIL-COL.11-BIOME_STATE_MUNICIPALITY.xlsx', 'COVERAGE_11', 'geocode'),
    ('irrigacao', f'{E}/MAPBIOMAS-BRAZIL-IRRIGATION-SYSTEMS-MUNICIPALITY-COLLECTION_11.xlsx', 'IRRIGATION_SYSTEMS', 'MUNICIPALITY_GEOCODE'),
    ('desmatamento', f'{E}/MAPBIOMAS-BRAZIL-DEFORESTATION-ANNUAL-MUNICIPALITY-COLLECTION_11.xlsx', 'ANNUAL_DEFORESTATION', 'GEOCODE'),
    ('vegetacao_secundaria', f'{E}/MAPBIOMAS-BRAZIL-SECONDARY-VEGETATION-MUNICIPALITY-COLLECTION_11.xlsx', 'ANNUAL_SECONDARY_VEGETATION', 'GEOCODE'),
]
resumo = {'fonte': 'Projeto MapBiomas – Coleção 11 (estatísticas oficiais, tabelas por município). Licença CC BY 4.0.', 'municipio': 'Petrolina-PE', 'geocode': GEO, 'tabelas': {}}
for nome, f, sh, gc in jobs:
    df = pd.read_excel(f, sheet_name=sh)
    g = df[gc].astype(str).str.replace(r'\.0$', '', regex=True)
    p = df[g == GEO].copy()
    out = f'{S}/{nome}_petrolina_col11.csv'
    p.to_csv(out, index=False)
    yrs = [c for c in p.columns if str(c).startswith('y') and str(c)[1:].isdigit()]
    resumo['tabelas'][nome] = {'linhas_petrolina': int(len(p)), 'anos': [yrs[0], yrs[-1]] if yrs else None,
                               'arquivo': out, 'sha256': hashlib.sha256(open(out, 'rb').read()).hexdigest()}
    print(nome, len(p), yrs[:1], yrs[-1:])
json.dump(resumo, open(f'{S}/resumo.json', 'w'), ensure_ascii=False, indent=2)
