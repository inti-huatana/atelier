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

import coast
from calendar_gen import parse_coord

URL = "https://marine-api.open-meteo.com/v1/marine"
VARS = ["wave_height", "wave_direction", "wave_period", "wind_wave_height", "swell_wave_height", "sea_surface_temperature", "sea_level_height_msl"]


def get_year(lat, lon, year, hourly):
    q = urllib.parse.urlencode({
        "latitude": lat, "longitude": lon, "start_date": f"{year}-01-01", "end_date": f"{year}-12-31", "hourly": ",".join(hourly), "timezone": "GMT",
    })
    for k in range(5):
        try:
            with urllib.request.urlopen(f"{URL}?{q}", timeout=180) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            body = e.read()[:300].decode("utf8", "ignore")
            if e.code == 400:
                return {"error": True, "reason": body}
            print(f"{year}: HTTP {e.code} {body}, retry {k + 1}", file=sys.stderr)
        except Exception as e:
            print(f"{year}: {e}, retry {k + 1}", file=sys.stderr)
        time.sleep(10 * (k + 1))
    sys.exit(f"Download failed for {year}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--lat", help="sea point latitude")
    ap.add_argument("--lon", help="sea point longitude")
    ap.add_argument("--place-lat", help="place latitude: the nearest sea point is found automatically")
    ap.add_argument("--place-lon")
    ap.add_argument("--coast-km", type=float, default=5, help="refuse inland places farther than this from the coast")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--cache-dir", default=str(Path.home() / ".cache" / "calendar_gen"))
    ap.add_argument("--start", type=int, default=1991)
    ap.add_argument("--end", type=int, default=2025)
    ap.add_argument("--variables", default=",".join(VARS))
    ap.add_argument("--output", required=True)
    a = ap.parse_args()

    coast_km = None
    if a.lat and a.lon:
        lat, lon = parse_coord(a.lat, "lat"), parse_coord(a.lon, "lon")
    elif a.place_lat and a.place_lon:
        plat, plon = parse_coord(a.place_lat, "lat"), parse_coord(a.place_lon, "lon")
        sp = coast.sea_point(plat, plon, coast.load_coast(a.cache_dir), coast.load_land(a.cache_dir))
        if sp is None:
            sys.exit("No sea point found near the place")
        lat, lon, coast_km = sp
        print(f"coast distance {coast_km:.1f} km, sea point {lat:.4f}, {lon:.4f}", file=sys.stderr)
        if coast_km > a.coast_km and not a.force:
            sys.exit(f"The place is {coast_km:.1f} km from the coast (> {a.coast_km} km): use --force to download anyway")
    else:
        sys.exit("Pass --lat/--lon (sea point) or --place-lat/--place-lon")

    hourly = a.variables.split(",")
    times, cols, grid = [], {v: [] for v in hourly}, None
    for y in range(a.start, a.end + 1):
        d = get_year(lat, lon, y, hourly)
        if d.get("error"):
            print(f"{y}: {d.get('reason')}", file=sys.stderr)
            continue
        grid = (d["latitude"], d["longitude"])
        times.append(np.array(d["hourly"]["time"], dtype="datetime64[m]"))
        for v in hourly:
            cols[v].append(np.array([np.nan if x is None else x for x in d["hourly"].get(v, [None] * len(d["hourly"]["time"]))], dtype=float))
        print(y, file=sys.stderr)
        time.sleep(3)
    if not times:
        sys.exit("No data downloaded")
    out = Path(a.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(out, time=np.concatenate(times).astype("int64"), grid=np.array(grid), coast_km=np.array(np.nan if coast_km is None else coast_km),
                        **{v: np.concatenate(cols[v]) for v in hourly})


if __name__ == "__main__":
    main()
