# Cobertura da terra por imóvel do CAR em Petrolina-PE

Código e resultados agregados do trabalho "Do pixel ao imóvel: cobertura da terra do MapBiomas por imóvel do CAR em Petrolina-PE, servida por uma API aberta para apoiar a análise do CAR e do PRA no Semiárido" (Prêmio MapBiomas, 9ª edição).

> Resultados **preliminares**. Os indicadores são de triagem. A estimativa de 2008 **não é dado do MapBiomas** e foi validada só por interpretação visual por amostra, com apoio computacional e sem conferência por especialista externo.

## O que este repositório faz
Cruza os perímetros públicos do Cadastro Ambiental Rural (CAR) de Petrolina-PE com:
- a cobertura e o uso da terra do **MapBiomas, Coleção 11**, ano **2025** (dado MapBiomas);
- uma **estimativa complementar própria** de vegetação nativa em **2008**, feita com imagens Landsat 5 e 8/9. **Não é dado MapBiomas.** O raster oficial de 2008 não estava disponível para download sem o Google Earth Engine;
- os alertas publicados do **MapBiomas Alerta** (WFS público) e, como controle, o **PRODES Caatinga** (INPE/TerraBrasilis);
- um **proxy de irrigação** por imóvel: lavouras (classes 41 e 48) do mapa de cobertura de 2025. **Não é o mapeamento de irrigação do MapBiomas.**

## Aviso importante
Os indicadores são de **triagem**. Não são laudo, não dizem se um imóvel cumpre a lei e não substituem a análise do CAR nem o PRA.

## Estrutura
```
scripts/            scripts de cálculo (um por etapa)
api_cobertura/      protótipo dos endpoints /cobertura (montado sobre o MVP B, InovaCAR)
resultados/         tabelas e resumos agregados; `validacao_visual_avaliacao.csv` e `validacao2008/` (amostra, leitura e métricas)
dados-auxiliares/   agrupamento de classes da legenda (Coleção 11)
LICENSE             Apache-2.0 (código)
```

## Dados de entrada (não incluídos aqui)
Os dados de entrada não são redistribuídos. Baixe-os nas fontes:
| Dado | Fonte | Acesso |
|---|---|---|
| Estatísticas municipais MapBiomas, Coleção 11 | https://brasil.mapbiomas.org/downloads/estatisticas/ | público, sem login |
| Raster de cobertura 2025, Coleção 11 | cópia de terceiro no Hugging Face (`sullyrex/mapbiomas-cog`), lida por faixas de bytes | público, sem login; conferido contra a tabela oficial (+0,003%) |
| Perímetros do CAR de Petrolina | WFS público do SICAR (`geoserver.car.gov.br`), camada `sicar:sicar_imoveis_pe` | público |
| Landsat 5 (2008) e Landsat 8/9 (2025), Coleção 2 Nível 2 | Planetary Computer (STAC) | público, sem login |
| MapBiomas Alerta | WFS `https://maps.alerta.mapbiomas.org/geoserver/ows`, camada `mapbiomas-alertas:dashboard-alert-shapefile` | público, sem login |
| PRODES Caatinga | WFS TerraBrasilis `prodes-caatinga-nb:yearly_deforestation` | público, sem login |
| Atlas Irrigação (ANA), tabela municipal | catálogo de metadados do SNIRH | público |
| Limite municipal | API de malhas do IBGE | público |

Pastas esperadas dentro de `MAPBIOMAS_DADOS` (padrão: `./dados`): `entrada/`, `recortes/`, `landsat/`, `limites/`, `alerta/`, `prodes/`, `resultados/`, `car/petrolina_car.geojson`. Os caminhos podem ser trocados pelas variáveis de ambiente `MAPBIOMAS_DADOS` e `CAR_PETROLINA`.

## Como rodar
```bash
python -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
python scripts/extrair_petrolina.py
python scripts/resumo_car_2025.py
python scripts/landsat_planoB.py && python scripts/landsat_composto.py && python scripts/ajuste_radiometrico.py
python scripts/classificar_2008_ajust.py
python scripts/comparar_2008_2025.py
python scripts/alertas_prodes_car.py
python scripts/irrigacao_car.py
python scripts/figuras.py
python scripts/validar_1km.py     # conferência a 1 km (Zenodo)
python scripts/irrigacao_indice.py
python scripts/validacao_sortear.py && python scripts/validacao_chips.py   # amostra por imóvel
python scripts/validacao2008_sortear.py && python scripts/validacao2008_fichas.py && python scripts/validacao2008_metricas.py
```
**Antes de rodar:** copie `dados-auxiliares/legenda_col11_grupos.csv` para `$MAPBIOMAS_DADOS` e `resultados/validacao2008/` para `$MAPBIOMAS_DADOS/validacao2008/` (é de onde `validacao2008_metricas.py` lê a amostra e a leitura).

**Arquivos intermediários que estes scripts não baixam nem geram (limitação atual):** `car/petrolina_car.geojson` (download do WFS do SICAR), `car_petrolina_cobertura_2025_por_imovel.csv` e `car_petrolina_indicadores_completos_por_imovel.csv` (tabelas por imóvel), `landsat/inside_mun.npy`, `recortes/area_pixel_ha.tif` e `sentinel/s2_2025_a.tif`. Os downloads de CAR, Alerta, PRODES, IBGE, ANA e Zenodo estão descritos na tabela acima, sem script próprio. Por isso o fluxo completo ainda não roda do zero; os agregados e a validação, sim, a partir de `resultados/`.

A API de cobertura depende do protótipo MVP B (InovaCAR), que não está incluído. Aponte `MVPB_DIR` para a pasta dele.

## Método resumido da estimativa de 2008
1. Composições de mediana de cenas Landsat (estação seca), com máscara de nuvem e sombra pela banda QA_PIXEL.
2. Harmonização OLI → TM (Roy et al., 2016) e mapeamento de quantis por banda de 2008 para 2025, ancorado em pixels nativos do MapBiomas 2025.
3. Random Forest (150 árvores, 11 variáveis) treinado no composto de 2025 com rótulos "nativo × outro" do MapBiomas 2025, aplicado aos dois anos.
4. Validação: acerto de 92,9% em blocos espaciais retidos; no município, 2008 estimado 70,64% × oficial 70,72%.

## Validação visual por amostra
`scripts/validacao_sortear.py` sorteia a amostra estratificada (45 fichas, 44 perímetros únicos) e `scripts/validacao_chips.py` gera fichas com quatro painéis: Sentinel-2 cor verdadeira 2025 (10 m), MapBiomas Coleção 11 2025, Landsat 5 cor verdadeira 2008 e estimativa própria de 2008. O julgamento por imóvel está em `resultados/validacao_visual_avaliacao.csv`. Resultado: 2025, 82% de concordância (36/44); 2008 (estimativa própria), 62% entre os avaliáveis (20/32). A interpretação visual foi feita com apoio computacional e não teve conferência por especialista externo.

## Validação do mapa estimado de 2008 (110 pontos)
`scripts/validacao2008_sortear.py` sorteia 110 pixels estratificados pela transição estimada (perda 40, ganho 20, nativa estável 25, outro estável 25). `scripts/validacao2008_fichas.py` gera fichas **cegas** (Landsat 5 de 2008 em cor verdadeira, falsa cor e NDVI; Sentinel-2 de 2025). A leitura (`resultados/validacao2008/leitura.csv`) é uma interpretação visual com apoio computacional, sem conferência por especialista externo. `scripts/validacao2008_metricas.py` calcula as métricas no estimador estratificado de Olofsson et al. (2014), com IC por *bootstrap*.
Resultado: exatidão global 88,7% (IC 95%: 81,8–94,5%), kappa 0,73, 12 pontos duvidosos fora (pior caso 82,4%). Perda bruta ajustada 37.018 ha (IC 6.424–67.611) contra 60.245 ha no mapa: a perda bruta por pixel é superestimada.

## Licenças e créditos
- **Código:** Apache-2.0 (ver `LICENSE`).
- **Dados do MapBiomas** (cobertura, estatísticas, alertas): **CC BY 4.0**. Citação: "Projeto MapBiomas – Coleção 11 da Série Anual de Mapas de Cobertura e Uso da Terra do Brasil, acessado em 08/12/2026" e "MapBiomas Alerta".
- **CAR:** SICAR / Serviço Florestal Brasileiro / MGI.
- **PRODES:** INPE / TerraBrasilis.
- **Landsat:** USGS.
- **ANA:** Atlas Irrigação.
- **IBGE:** malha municipal.
- **Tabela por imóvel não publicada.** A tabela com indicadores por código de CAR (10.942 linhas) é gerada pelos scripts a partir dos perímetros públicos do SICAR e **não foi incluída aqui**: a licença de uso da base geoespacial do SICAR não está impressa no portal e os indicadores (como "indício de supressão") não são laudo. Só há agregados. Não há nome, CPF, CNPJ nem geometria de imóvel neste repositório.
