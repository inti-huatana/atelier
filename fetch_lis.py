#!/usr/bin/env python3
import argparse
import sys
import urllib.request
from pathlib import Path

import numpy as np

from calendar_gen import parse_coord

UA = "Mozilla/5.0 (compatible; calendar-generator)"


def local_path(src, cache):
    if not src.startswith("http"):
        return Path(src)
    p = Path(cache) / "lis" / src.rsplit("/", 1)[-1]
    if not p.exists():
        p.parent.mkdir(parents=True, exist_ok=True)
        with urllib.request.urlopen(urllib.request.Request(src, headers={"User-Agent": UA}), timeout=300) as r:
            p.write_bytes(r.read())
    return p


def read_var(path, lat, lon, flip_lat, res=0.5, lat0=-89.75, lon0=-179.75, half=2):
    import xarray as xr
    ds = xr.open_dataset(path, decode_times=False)
    name = next((v for v in ds.data_vars if v.upper().endswith("COM_FR")), None) or next((v for v in ds.data_vars if "COM_FR" in v.upper()), None)
    if name is None:
        sys.exit(f"{path}: no variable matching COM_FR among {list(ds.data_vars)}")
    v = ds[name]
    dl = next((d for d in v.dims if "lat" in d.lower()), None)
    dn = next((d for d in v.dims if "lon" in d.lower()), None)
    if dl is None or dn is None:
        sys.exit(f"{path}: cannot find latitude/longitude dimensions in {v.dims}")
    la = ds[dl].values if dl in ds.coords else lat0 + res * np.arange(v.sizes[dl])
    lo = ds[dn].values if dn in ds.coords else lon0 + res * np.arange(v.sizes[dn])
    if flip_lat:
        la = la[::-1]
        v = v.isel({dl: slice(None, None, -1)})
    i, j = int(np.abs(la - lat).argmin()), int(np.abs(lo - lon).argmin())
    sub = v.isel({dl: slice(max(i - half, 0), i + half + 1), dn: slice(max(j - half, 0), j + half + 1)}).values.astype(float)
    sub = np.where(sub < 0, np.nan, sub)
    units = str(v.attrs.get("units", ""))
    print(f"{Path(path).name}: variable {name}, units '{units}', dims {v.dims}, cell {la[i]:.2f}, {lo[j]:.2f}", file=sys.stderr)
    other = [d for d in v.dims if d not in (dl, dn)]
    return name, units, sub, other, (float(la[i]), float(lo[j])), v.dims.index(dl), v.dims.index(dn)


def to_year(a, units, days):
    u = units.lower()
    if "yr" in u or "year" in u:
        return a
    return a * days


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--lat", required=True)
    ap.add_argument("--lon", required=True)
    ap.add_argument("--hrfc", required=True, help="LIS/OTD HRFC file or URL (annual mean flash rate)")
    ap.add_argument("--hrmc", help="LIS/OTD HRMC file or URL (monthly climatology)")
    ap.add_argument("--flip-lat", action="store_true", help="use if the latitude axis runs north to south without coordinates")
    ap.add_argument("--cache-dir", default=str(Path.home() / ".cache" / "calendar_gen"))
    ap.add_argument("--output", required=True)
    a = ap.parse_args()
    lat, lon = parse_coord(a.lat, "lat"), parse_coord(a.lon, "lon")

    name, units, sub, other, cell, ia, ib = read_var(local_path(a.hrfc, a.cache_dir), lat, lon, a.flip_lat)
    sub = np.moveaxis(sub, [ia, ib], [0, 1])
    if sub.ndim == 3:
        grid = np.nanmean(sub, axis=2)
        per_day_len = sub.shape[2]
    else:
        grid, per_day_len = sub, 1
    out = dict(annual_grid=to_year(grid, units, 365.0), units=np.array(units), cell=np.array(cell), hrfc_var=np.array(name))
    if a.hrmc:
        n2, u2, sub2, other2, cell2, ia2, ib2 = read_var(local_path(a.hrmc, a.cache_dir), lat, lon, a.flip_lat)
        sub2 = np.moveaxis(sub2, [ia2, ib2], [0, 1])
        c = sub2.shape[0] // 2 if sub2.shape[0] < 5 else 2
        mid = sub2[min(2, sub2.shape[0] - 1), min(2, sub2.shape[1] - 1)]
        out["monthly"] = np.asarray(mid, dtype=float).ravel()
        out["monthly_units"] = np.array(u2)
    out_p = Path(a.output)
    out_p.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(out_p, **out)


if __name__ == "__main__":
    main()
