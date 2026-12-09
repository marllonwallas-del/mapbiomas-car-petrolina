"""Estatística zonal com fração de cobertura do pixel, em blocos de linhas (memória baixa).
Área por pixel = área geodésica (elipsoide WGS84) calculada por linha. Classes = MapBiomas Coleção 11."""
import numpy as np, rasterio
from rasterio.features import rasterize
from rasterio.windows import Window
import shapely

def _window_for(geom, tr, h, w):
    minx, miny, maxx, maxy = geom.bounds
    c0, r0 = ~tr * (minx, maxy)
    c1, r1 = ~tr * (maxx, miny)
    c0 = max(int(np.floor(c0)) - 1, 0); r0 = max(int(np.floor(r0)) - 1, 0)
    c1 = min(int(np.ceil(c1)) + 1, w); r1 = min(int(np.ceil(r1)) + 1, h)
    return c0, r0, c1, r1

def zonal_classes(raster_path, geoms, row_area_ha, sub=10, bloco=400):
    """geoms: lista de geometrias shapely. Retorna lista de dict {classe: area_ha} e área total do polígono (geodésica)."""
    out = []
    with rasterio.open(raster_path) as src:
        H, W = src.height, src.width
        T = src.transform
        for g in geoms:
            res = {}
            if g is None or g.is_empty:
                out.append(res); continue
            c0, r0, c1, r1 = _window_for(g, T, H, W)
            if c1 <= c0 or r1 <= r0:
                out.append(res); continue
            shapely.prepare(g)
            for rb in range(r0, r1, bloco):
                rb1 = min(rb + bloco, r1)
                win = Window(c0, rb, c1 - c0, rb1 - rb)
                cls = src.read(1, window=win)
                nr, nc = cls.shape
                # sub-grade
                subT = T * rasterio.Affine.scale(1.0 / sub)
                # transform da janela na sub-grade
                x_off = T.c + c0 * T.a
                y_off = T.f + rb * T.e
                Ts = rasterio.Affine(T.a / sub, 0, x_off, 0, T.e / sub, y_off)
                m = rasterize([(g, 1)], out_shape=(nr * sub, nc * sub), transform=Ts, fill=0, dtype='uint8', all_touched=False)
                if m.sum() == 0:
                    continue
                frac = m.reshape(nr, sub, nc, sub).sum(axis=(1, 3)).astype('float64') / (sub * sub)
                if frac.sum() == 0:
                    continue
                areas = row_area_ha[rb:rb1][:, None]
                wgt = frac * areas
                u, inv = np.unique(cls, return_inverse=True)
                s = np.bincount(inv.ravel(), weights=wgt.ravel())
                for k, v in zip(u.tolist(), s.tolist()):
                    if v > 0:
                        res[int(k)] = res.get(int(k), 0.0) + v
            out.append(res)
    return out

def row_areas(raster_path):
    from pyproj import Geod
    geod = Geod(ellps='WGS84')
    with rasterio.open(raster_path) as r:
        T = r.transform; H = r.height
    ra = np.zeros(H)
    for i in range(H):
        top = T.f + i * T.e; bot = top + T.e
        l = T.c; rr = T.c + T.a
        a, _ = geod.polygon_area_perimeter([l, rr, rr, l], [top, top, bot, bot])
        ra[i] = abs(a) / 1e4
    return ra
