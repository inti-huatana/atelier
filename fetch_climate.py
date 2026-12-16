#!/usr/bin/env python3
import argparse
import json
import sys
import time
import urllib.parse
import urllib.request
from datetime import date, timedelta
from pathlib import Path

import numpy as np

from calendar_gen import parse_coord

URL = "https://archive-api.open-meteo.com/v1/archive"
VARS = ["temperature_2m", "relative_humidity_2m", "cloud_cover", "wind_speed_10m", "wind_direction_10m", "wind_gusts_10m", "precipitation",
        "shortwave_radiation", "sunshine_duration", "et0_fao_evapotranspiration", "soil_temperature_0_to_7cm", "snowfall"]


def get_year(lat, lon, year, hourly, model, cache):
    f = Path(cache) / "openmeteo" / f"{model}_{lat:.4f}_{lon:.4f}_{year}.json"
    if f.exists():
        return json.loads(f.read_text())
    q = urllib.parse.urlencode({
        "latitude": lat, "longitude": lon, "start_date": (date(year, 1, 1) - timedelta(days=1)).isoformat(), "end_date": f"{year}-12-31",
        "hourly": ",".join(hourly), "models": model, "timezone": "GMT", "wind_speed_unit": "ms",
    })
    for k in range(6):
        try:
            with urllib.request.urlopen(f"{URL}?{q}", timeout=180) as r:
                d = json.load(r)
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_text(json.dumps(d))
            return d
        except urllib.error.HTTPError as e:
            body = e.read()[:300].decode("utf8", "ignore")
            if e.code == 429 and "Daily" in body:
                sys.exit("Open-Meteo daily request limit reached. Run the same command again tomorrow: the years already downloaded are kept.")
            print(f"{year} {model}: HTTP {e.code} {body}, retry {k + 1}", file=sys.stderr)
            time.sleep(60 if e.code == 429 else 10 * (k + 1))
        except Exception as e:
            print(f"{year} {model}: {e}, retry {k + 1}", file=sys.stderr)
            time.sleep(10 * (k + 1))
    sys.exit(f"Download failed for {year}. Run the same command again: the years already downloaded are kept.")


def collect(lat, lon, y0, y1, hourly, model, cache):
    times, cols, grid = [], {v: [] for v in hourly}, None
    for y in range(y0, y1 + 1):
        d = get_year(lat, lon, y, hourly, model, cache)
        grid = (d["latitude"], d["longitude"], d.get("elevation"))
        times.append(np.array(d["hourly"]["time"], dtype="datetime64[m]"))
        for v in hourly:
            cols[v].append(np.array([np.nan if x is None else x for x in d["hourly"][v]], dtype=float))
        print(y, model, file=sys.stderr)
        time.sleep(3)
    t = np.concatenate(times).astype("int64")
    _, i = np.unique(t, return_index=True)
    return t[i], {v: np.concatenate(cols[v])[i] for v in hourly}, np.array([g if g is not None else np.nan for g in grid])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--lat", required=True)
    ap.add_argument("--lon", required=True)
    ap.add_argument("--start", type=int, default=1991)
    ap.add_argument("--end", type=int, default=2025)
    ap.add_argument("--cache-dir", default=str(Path.home() / ".cache" / "calendar_gen"))
    ap.add_argument("--output", required=True)
    a = ap.parse_args()
    lat, lon = parse_coord(a.lat, "lat"), parse_coord(a.lon, "lon")

    t, cols, grid = collect(lat, lon, a.start, a.end, VARS, "era5", a.cache_dir)
    tl, cl, grid_land = collect(lat, lon, a.start, a.end, ["snow_depth"], "era5_land", a.cache_dir)
    out = Path(a.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(out, time=t, grid=grid, time_land=tl, grid_land=grid_land, snow_depth=cl["snow_depth"], **cols)


if __name__ == "__main__":
    main()
