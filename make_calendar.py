#!/usr/bin/env python3
import argparse
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def run(script, *args):
    return subprocess.run([sys.executable, str(HERE / script), *map(str, args)]).returncode


def main():
    ap = argparse.ArgumentParser(description="Download the climate data (once) and build the whole calendar")
    ap.add_argument("--year", type=int, required=True)
    ap.add_argument("--place", required=True)
    ap.add_argument("--lat", required=True)
    ap.add_argument("--lon", required=True)
    ap.add_argument("--country", default="IT")
    ap.add_argument("--lang", default="it")
    ap.add_argument("--outdir", default="output")
    ap.add_argument("--start", type=int, default=1991)
    ap.add_argument("--end", type=int, default=2025)
    ap.add_argument("--climate", help="reuse an existing climate .npz instead of downloading")
    ap.add_argument("--marine", action="store_true", help="download marine data if the place is within --coast-km of the coast")
    ap.add_argument("--coast-km", type=float, default=5)
    ap.add_argument("--lis-hrfc", help="LIS/OTD HRFC file or URL")
    ap.add_argument("--lis-hrmc", help="LIS/OTD HRMC file or URL")
    ap.add_argument("--hours-per-day", type=float, default=8)
    a = ap.parse_args()

    out = Path(a.outdir)
    out.mkdir(parents=True, exist_ok=True)
    cache = out / "cache"
    place = a.place.replace(" ", "_")
    extra = []

    climate = Path(a.climate) if a.climate else out / f"climate_{place}_{a.start}_{a.end}.npz"
    if not climate.exists():
        if run("fetch_climate.py", "--lat", a.lat, "--lon", a.lon, "--start", a.start, "--end", a.end, "--cache-dir", cache, "--output", climate):
            sys.exit("Climate download did not finish. Run the same command again (downloaded years are kept).")
    extra += ["--climate", climate]

    if a.marine:
        marine = out / f"marine_{place}.npz"
        if not marine.exists():
            run("fetch_marine.py", "--place-lat", a.lat, "--place-lon", a.lon, "--coast-km", a.coast_km, "--cache-dir", cache, "--output", marine)
        if marine.exists():
            extra += ["--marine", marine]
    if a.lis_hrfc:
        lis = out / f"lis_{place}.npz"
        if not lis.exists():
            cmd = ["--lat", a.lat, "--lon", a.lon, "--hrfc", a.lis_hrfc, "--cache-dir", cache, "--output", lis]
            run("fetch_lis.py", *cmd, *(["--hrmc", a.lis_hrmc] if a.lis_hrmc else []))
        if lis.exists():
            extra += ["--lis", lis]

    pdf = out / f"calendar_{place}_{a.year}.pdf"
    rc = run("calendar_gen.py", "--output", pdf, "--year", a.year, "--place", a.place, "--lat", a.lat, "--lon", a.lon, "--country", a.country, "--lang", a.lang,
             "--cache-dir", cache, "--coast-km", a.coast_km, "--hours-per-day", a.hours_per_day, *extra)
    if rc == 0:
        print(f"Done: {pdf}")
    sys.exit(rc)


if __name__ == "__main__":
    main()
