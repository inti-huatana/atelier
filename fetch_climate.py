#!/usr/bin/env python3
import argparse
import json
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

import numpy as np

from calendar_gen import parse_coord

URL = "https://archive-api.open-meteo.com/v1/archive"
VARS = ["temperature_2m", "relative_humidity_2m", "cloud_cover", "wind_speed_10m", "wind_direction_10m", "wind_gusts_10m", "precipitation"]


def get_year(lat, lon, year):
    q = urllib.parse.urlencode({
        "latitude": lat, "longitude": lon, "start_date": f"{year}-01-01", "end_date": f"{year}-12-31",
        "hourly": ",".join(VARS), "models": "era5", "timezone": "GMT", "wind_speed_unit": "ms",
    })
    for k in range(5):
        try:
            with urllib.request.urlopen(f"{URL}?{q}", timeout=120) as r:
                return json.load(r)
        except Exception as e:
            print(f"{year}: {e}, retry {k + 1}", file=sys.stderr)
            time.sleep(5 * (k + 1))
    sys.exit(f"Download failed for {year}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--lat", required=True)
    ap.add_argument("--lon", required=True)
    ap.add_argument("--start", type=int, default=1991)
    ap.add_argument("--end", type=int, default=2020)
    ap.add_argument("--output", required=True)
    a = ap.parse_args()
    lat, lon = parse_coord(a.lat, "lat"), parse_coord(a.lon, "lon")

    times, cols, grid = [], {v: [] for v in VARS}, None
    for y in range(a.start, a.end + 1):
        d = get_year(lat, lon, y)
        grid = (d["latitude"], d["longitude"], d.get("elevation"))
        times.append(np.array(d["hourly"]["time"], dtype="datetime64[m]"))
        for v in VARS:
            cols[v].append(np.array(d["hourly"][v], dtype=float))
        print(y, file=sys.stderr)
        time.sleep(1)

    out = Path(a.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(out, time=np.concatenate(times).astype("datetime64[m]").astype("int64"),
                        grid=np.array([g if g is not None else np.nan for g in grid]), **{v: np.concatenate(cols[v]) for v in VARS})


if __name__ == "__main__":
    main()
