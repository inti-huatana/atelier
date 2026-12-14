import json
import math
import urllib.request
from pathlib import Path

import numpy as np
from matplotlib.path import Path as MPath

NE = "https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/"
UA = "Mozilla/5.0 (compatible; calendar-generator)"


def get(name, cache):
    p = Path(cache) / "naturalearth" / name
    if not p.exists():
        p.parent.mkdir(parents=True, exist_ok=True)
        req = urllib.request.Request(NE + name, headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=180) as r:
            p.write_bytes(r.read())
    return p


def load_coast(cache):
    npy = Path(cache) / "naturalearth" / "ne_10m_coastline_segments.npy"
    if npy.exists():
        return np.load(npy)
    d = json.loads(get("ne_10m_coastline.geojson", cache).read_text())
    segs = []
    for f in d["features"]:
        g = f["geometry"]
        for ln in [g["coordinates"]] if g["type"] == "LineString" else g["coordinates"]:
            a = np.array(ln)
            segs.append(np.c_[a[:-1], a[1:]])
    S = np.vstack(segs)
    np.save(npy, S)
    return S


def coast_distance(lat, lon, segs, box=2.0):
    m = (np.minimum(segs[:, 0], segs[:, 2]) < lon + box) & (np.maximum(segs[:, 0], segs[:, 2]) > lon - box) & \
        (np.minimum(segs[:, 1], segs[:, 3]) < lat + box) & (np.maximum(segs[:, 1], segs[:, 3]) > lat - box)
    s = segs[m]
    if not len(s):
        return None
    kx, ky = math.cos(math.radians(lat)) * 111.320, 110.574
    x1, y1 = (s[:, 0] - lon) * kx, (s[:, 1] - lat) * ky
    x2, y2 = (s[:, 2] - lon) * kx, (s[:, 3] - lat) * ky
    dx, dy = x2 - x1, y2 - y1
    t = np.clip(-(x1 * dx + y1 * dy) / np.maximum(dx * dx + dy * dy, 1e-12), 0, 1)
    px, py = x1 + t * dx, y1 + t * dy
    d = np.hypot(px, py)
    i = int(np.argmin(d))
    return float(d[i]), lat + py[i] / ky, lon + px[i] / kx


def load_land(cache):
    d = json.loads(get("ne_10m_land.geojson", cache).read_text())
    polys = []
    for f in d["features"]:
        g = f["geometry"]
        for poly in [g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"]:
            ext = np.array(poly[0])
            polys.append((ext[:, 0].min(), ext[:, 0].max(), ext[:, 1].min(), ext[:, 1].max(), MPath(ext), [MPath(np.array(h)) for h in poly[1:]]))
    return polys


def is_land(lat, lon, polys):
    for x0, x1, y0, y1, ext, holes in polys:
        if x0 <= lon <= x1 and y0 <= lat <= y1 and ext.contains_point((lon, lat)) and not any(h.contains_point((lon, lat)) for h in holes):
            return True
    return False


def sea_point(lat, lon, segs, polys, radii=(1, 2, 3, 5, 8, 12, 20, 30)):
    r = coast_distance(lat, lon, segs)
    if r is None:
        return None
    dist, clat, clon = r
    kx, ky = math.cos(math.radians(lat)) * 111.320, 110.574
    best = None
    for k in radii:
        for b in range(16):
            a = b * math.pi / 8
            la, lo = clat + k * math.cos(a) / ky, clon + k * math.sin(a) / kx
            if not is_land(la, lo, polys):
                d = math.hypot((lo - lon) * kx, (la - lat) * ky)
                if best is None or d < best[2]:
                    best = (la, lo, d)
        if best is not None:
            break
    return None if best is None else (best[0], best[1], dist)
