import io
import math
import textwrap
import time
import urllib.request
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

import ephem
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Ellipse, Polygon, Rectangle

from climate_pages import GLYPH, INK, PAPER, PINK, RED, fmt_off, moon_events, nice, page, panel, std_offset, utc

LIT, DARK = (0.97, 0.93, 0.70), (0.22, 0.24, 0.32)
UA = "Mozilla/5.0 (compatible; calendar-generator)"

TX = {
    "it": dict(
        moon="LUNA E CIELO", moon_sub="Illuminazione lunare per giorno (anello rosso: fase principale)", lun="Lunazioni (ora civile locale)", ecl="Eclissi (calcolo approssimato, globali)",
        evt="Eventi planetari", met="Piogge meteoriche", ecl_note="Approssimazione geometrica: la visibilità dal luogo non è calcolata.", met_note="ZHR tipico indicativo; % = illuminazione lunare al picco.",
        sol_t="Eclissi totale di Sole", sol_a="Eclissi anulare di Sole", sol_p="Eclissi parziale di Sole", lun_t="Eclissi totale di Luna", lun_p="Eclissi parziale di Luna", lun_n="Eclissi penombrale di Luna",
        opp="opposizione", sup="cong. superiore", inf="cong. inferiore", gee="elong. max est", gew="elong. max ovest", con="congiunzione", per="perielio", aph="afelio",
        pl=dict(Mercury="Mercurio", Venus="Venere", Mars="Marte", Jupiter="Giove", Saturn="Saturno", Uranus="Urano", Neptune="Nettuno"), none="nessuna",
        showers=("Quadrantidi", "Liridi", "Eta Acquaridi", "Perseidi", "Orionidi", "Leonidi", "Geminidi", "Ursidi"),
        clock="OROLOGIO MONDIALE", clock_sub="Ore d'ufficio 9-18 delle città, mostrate nell'ora locale del luogo di riferimento", city="Città", std="Standard", dst="Estiva", dgen="Diff. 15 gen", dlug="Diff. 15 lug",
        dstd="Date ora legale", nodst="nessuna", ref="Riferimento", clk_note="Nelle settimane tra i cambi d'ora di aree diverse (es. USA ed Europa) la differenza può variare di 1 ora.",
        scales="SCALE E TABELLE", beau="Scala Beaufort", uv="Indice UV (OMS)", rain="Intensità della pioggia", conv="Conversioni", wind_h="Vento", temp_h="Temperatura", mm_h="Pioggia",
        bn=("Calma", "Bava di vento", "Brezza leggera", "Brezza tesa", "Vento moderato", "Vento teso", "Vento fresco", "Vento forte", "Burrasca", "Burrasca forte", "Tempesta", "Tempesta violenta", "Uragano"),
        uvn=("Basso", "Moderato", "Alto", "Molto alto", "Estremo"), rn=("Debole", "Moderata", "Forte", "Violenta"), rd="Giornata: ≥1 mm piovosa, ≥10 mm forte, ≥20 mm molto forte",
        cloud="Nuvolosità giornaliera: sereno <25%, variabile 25-75%, coperto >75%", hourly="mm/h",
        place="SCHEDA DEL LUOGO", coast="Distanza dalla costa", coastal="entro la soglia: luogo costiero", lat="Latitudine", lon="Longitudine", elev="Quota", tz="Fuso orario", dstr="Ora legale", era="Cella ERA5", land="Cella ERA5-Land", dist="distanza dal luogo", period="Periodo di riferimento",
        map_c="Mappa topografica", att="Mappa: © OpenStreetMap contributors, SRTM | stile: © OpenTopoMap (CC-BY-SA)", nomap="Mappa non disponibile (rete o tile non raggiungibili).", m="m", km="km",
    ),
    "en": dict(
        moon="MOON AND SKY", moon_sub="Moon illumination per day (red ring: main phase)", lun="Lunations (local civil time)", ecl="Eclipses (approximate computation, global)",
        evt="Planetary events", met="Meteor showers", ecl_note="Geometric approximation: visibility from the place is not computed.", met_note="Typical indicative ZHR; % = Moon illumination at peak.",
        sol_t="Total solar eclipse", sol_a="Annular solar eclipse", sol_p="Partial solar eclipse", lun_t="Total lunar eclipse", lun_p="Partial lunar eclipse", lun_n="Penumbral lunar eclipse",
        opp="opposition", sup="superior conj.", inf="inferior conj.", gee="max elong. east", gew="max elong. west", con="conjunction", per="perihelion", aph="aphelion",
        pl=dict(Mercury="Mercury", Venus="Venus", Mars="Mars", Jupiter="Jupiter", Saturn="Saturn", Uranus="Uranus", Neptune="Neptune"), none="none",
        showers=("Quadrantids", "Lyrids", "Eta Aquariids", "Perseids", "Orionids", "Leonids", "Geminids", "Ursids"),
        clock="WORLD CLOCK", clock_sub="City office hours 9-18, shown in the local time of the reference place", city="City", std="Standard", dst="Summer", dgen="Diff. 15 Jan", dlug="Diff. 15 Jul",
        dstd="DST dates", nodst="none", ref="Reference", clk_note="In the weeks between daylight saving changes of different regions (e.g. US and Europe) the difference can change by 1 hour.",
        scales="SCALES AND TABLES", beau="Beaufort scale", uv="UV index (WHO)", rain="Rain intensity", conv="Conversions", wind_h="Wind", temp_h="Temperature", mm_h="Rain",
        bn=("Calm", "Light air", "Light breeze", "Gentle breeze", "Moderate breeze", "Fresh breeze", "Strong breeze", "Near gale", "Gale", "Strong gale", "Storm", "Violent storm", "Hurricane force"),
        uvn=("Low", "Moderate", "High", "Very high", "Extreme"), rn=("Light", "Moderate", "Heavy", "Violent"), rd="Day: ≥1 mm rainy, ≥10 mm heavy, ≥20 mm very heavy",
        cloud="Daily cloud cover: clear <25%, partly 25-75%, overcast >75%", hourly="mm/h",
        place="PLACE SHEET", coast="Distance from coast", coastal="within threshold: coastal place", lat="Latitude", lon="Longitude", elev="Elevation", tz="Time zone", dstr="Daylight saving", era="ERA5 cell", land="ERA5-Land cell", dist="distance from the place", period="Reference period",
        map_c="Topographic map", att="Map: © OpenStreetMap contributors, SRTM | style: © OpenTopoMap (CC-BY-SA)", nomap="Map not available (network or tiles unreachable).", m="m", km="km",
    ),
}

SHOWERS = ((283.15, 110), (32.32, 18), (45.5, 50), (140.0, 100), (208.0, 20), (235.27, 15), (262.2, 150), (270.7, 10))


def fmt_dms(v, pos, neg):
    t = round(abs(v) * 3600)
    return f"{t // 3600}°{t % 3600 // 60:02d}'{t % 60:02d}\" {pos if v >= 0 else neg}"


def loc(d, tz):
    return d.datetime().replace(tzinfo=timezone.utc).astimezone(tz)


def moon_poly(cx, cy, rx, ry, f, waxing, flip):
    th = np.linspace(0, np.pi, 30)
    s = 1 if (waxing != flip) else -1
    limb = np.c_[s * rx * np.sin(th), ry * np.cos(th)]
    term = np.c_[-s * (2 * f - 1) * rx * np.sin(th[::-1]), ry * np.cos(th[::-1])]
    return np.vstack([limb, term]) + [cx, cy]


def illum(d, tz):
    m = ephem.Moon()
    t0 = datetime(d.year, d.month, d.day, 12, tzinfo=tz)
    m.compute(utc(t0))
    p0 = m.phase
    m.compute(utc(t0 + timedelta(hours=6)))
    return p0 / 100, m.phase > p0


def eclipses(year, tz, T):
    out = []
    sun, moon = ephem.Sun(), ephem.Moon()
    Re = 6378.137
    for kind, f in (("new", ephem.next_new_moon), ("full", ephem.next_full_moon)):
        d = ephem.Date(utc(datetime(year, 1, 1, tzinfo=tz)) - timedelta(days=1))
        while True:
            d = f(d)
            t = loc(d, tz)
            if t.year > year:
                break
            sun.compute(d)
            moon.compute(d)
            dm = moon.earth_distance * 149597870.7
            pm = math.asin(Re / dm)
            ps = math.radians(8.794 / 3600) / sun.earth_distance
            rs, rm = sun.radius, moon.radius
            typ = None
            if kind == "new":
                s = ephem.separation((sun.g_ra, sun.g_dec), (moon.g_ra, moon.g_dec))
                if s < rs + rm + pm - ps:
                    typ = ("sol_t" if rm > rs else "sol_a") if s < pm - ps else "sol_p"
            else:
                ra, dec = (sun.g_ra + math.pi) % (2 * math.pi), -sun.g_dec
                s = ephem.separation((ra, dec), (moon.g_ra, moon.g_dec))
                u, p = 1.02 * (pm + ps - rs), 1.02 * (pm + ps + rs)
                typ = "lun_t" if s < u - rm else ("lun_p" if s < u + rm else ("lun_n" if s < p + rm else None))
            if typ and t.year == year:
                out.append((t, T[typ]))
    return sorted(out)


def wrap(a):
    return (a + math.pi) % (2 * math.pi) - math.pi


def planet_events(year, tz, T):
    names = ("Mercury", "Venus", "Mars", "Jupiter", "Saturn", "Uranus", "Neptune")
    bodies = {n: getattr(ephem, n)() for n in names}
    sun = ephem.Sun()
    t0 = ephem.Date(utc(datetime(year, 1, 1, tzinfo=tz)))
    n = int(366 * 4)
    el = {k: np.zeros(n) for k in names}
    ra = {k: np.zeros(n) for k in names}
    de = {k: np.zeros(n) for k in names}
    ds = np.zeros(n)
    for i in range(n):
        d = t0 + i * 0.25
        sun.compute(d)
        ds[i] = sun.earth_distance
        for k, b in bodies.items():
            b.compute(d)
            el[k][i], ra[k][i], de[k][i] = b.elong, b.a_ra, b.a_dec
    ev = []
    when = lambda i, frac=0.0: loc(ephem.Date(t0 + (i + frac) * 0.25), tz)
    end = loc(ephem.Date(t0 + n * 0.25), tz)

    def cross(arr, target):
        g = np.array([wrap(a - target) for a in arr])
        idx = np.flatnonzero((np.sign(g[:-1]) != np.sign(g[1:])) & (np.abs(g[:-1]) + np.abs(g[1:]) < 1.5))
        return [(i, abs(g[i]) / (abs(g[i]) + abs(g[i + 1]))) for i in idx]

    for k in names:
        if k in ("Mercury", "Venus"):
            for i, fr in cross(el[k], 0.0):
                b = bodies[k]
                b.compute(t0 + i * 0.25)
                ev.append((when(i, fr), f"{T['pl'][k]}: {T['inf'] if b.earth_distance < 1 else T['sup']}"))
        if k not in ("Mercury", "Venus"):
            for i, fr in cross(el[k], math.pi):
                ev.append((when(i, fr), f"{T['pl'][k]}: {T['opp']}"))
        else:
            a = np.abs(np.array([wrap(x) for x in el[k]]))
            for i in range(1, n - 1):
                if a[i] > 0.2 and a[i] >= a[i - 1] and a[i] > a[i + 1]:
                    east = wrap(el[k][i]) > 0
                    ev.append((when(i), f"{T['pl'][k]}: {T['gee'] if east else T['gew']} {math.degrees(a[i]):.0f}°"))
    for a_i in range(4):
        for b_i in range(a_i + 1, 5):
            ka, kb = names[a_i], names[b_i]
            sp = np.array([ephem.separation((ra[ka][i], de[ka][i]), (ra[kb][i], de[kb][i])) for i in range(n)])
            for i in range(1, n - 1):
                if sp[i] < math.radians(2.0) and sp[i] <= sp[i - 1] and sp[i] < sp[i + 1] and abs(el[ka][i]) > math.radians(15) and abs(el[kb][i]) > math.radians(15):
                    ev.append((when(i), f"{T['pl'][ka]}-{T['pl'][kb]}: {T['con']} {math.degrees(sp[i]):.1f}°"))
    i = int(np.argmin(ds[:-1]))
    ev.append((when(i), f"{T['per']} ({ds[i]:.4f} AU)"))
    i = int(np.argmax(ds[:-1]))
    ev.append((when(i), f"{T['aph']} ({ds[i]:.4f} AU)"))
    return sorted(e for e in ev if e[0].year == year and e[0] < end)


def showers(year, tz):
    sun = ephem.Sun()
    out = []
    t0 = ephem.Date(utc(datetime(year, 1, 1, tzinfo=tz)))
    prec = 0.01397 * (year - 2000)

    def lam(d):
        sun.compute(d)
        eps = math.radians(23.4393 - 0.0130 * (year - 2000) / 100)
        return math.degrees(math.atan2(math.sin(sun.g_ra) * math.cos(eps) + math.tan(sun.g_dec) * math.sin(eps), math.cos(sun.g_ra))) % 360

    for lam0, zhr in SHOWERS:
        target = (lam0 + prec) % 360
        lo, hi = None, None
        for i in range(367):
            a, b = lam(t0 + i), lam(t0 + i + 1)
            if (a - target + 180) % 360 - 180 < 0 <= (b - target + 180) % 360 - 180 and abs((b - a + 180) % 360 - 180) < 2:
                lo, hi = t0 + i, t0 + i + 1
                break
        if lo is None:
            out.append(None)
            continue
        for _ in range(20):
            mid = (lo + hi) / 2
            if (lam(mid) - target + 180) % 360 - 180 < 0:
                lo = mid
            else:
                hi = mid
        m = ephem.Moon()
        m.compute(lo)
        out.append((loc(ephem.Date(lo), tz), zhr, m.phase))
    return out


def moon_page(T, year, place, lat, tz, months, mon_abbr, lang):
    fig = page(f"{T['moon']} {year}  {place.upper()}".strip())
    fig.text(0.03, 0.940, T["moon_sub"], fontsize=12, va="top")
    ax = fig.add_axes([0.075, 0.57, 0.85, 0.33], facecolor=PAPER)
    ax.set_xlim(0, 12)
    ax.set_ylim(31, 0)
    cw, rh = 0.85 * 11.693 / 12, 0.33 * 16.535 / 31
    r = 0.07
    ev = {}
    for m in range(1, 13):
        for t, k in moon_events(year, m, tz):
            ev[t.date()] = k
    for m in range(1, 13):
        n = (date(year + (m == 12), m % 12 + 1, 1) - date(year, m, 1)).days
        for d in range(1, n + 1):
            dt = date(year, m, d)
            f, wax = illum(dt, tz)
            cx, cy = m - 0.5, d - 0.5
            if dt.weekday() == 6:
                ax.add_patch(Rectangle((m - 1, d - 1), 1, 1, fc=(0.98, 0.82, 0.82), ec="none", zorder=0))
            ax.add_patch(Ellipse((cx, cy), 2 * r / cw, 2 * r / rh, fc=DARK, ec="none"))
            ax.add_patch(Polygon(moon_poly(cx, cy, r / cw, r / rh, f, wax, lat < 0), fc=LIT, ec="none"))
            if dt in ev:
                ax.add_patch(Ellipse((cx, cy), 2.5 * r / cw, 2.5 * r / rh, fc="none", ec=RED, lw=1.6))
            ax.text(m - 0.97, cy, str(d), fontsize=6.5, va="center", ha="left", color=INK)
    ax.set_xticks(np.arange(12) + 0.5)
    ax.set_xticklabels([x[:3] for x in months], fontsize=12)
    ax.xaxis.tick_top()
    ax.set_yticks([])
    ax.set_xticks(range(13), minor=True)
    ax.set_yticks(range(32), minor=True)
    ax.grid(which="minor", color="0.75", lw=0.5)
    ax.tick_params(which="minor", length=0)

    fig.text(0.07, 0.545, T["lun"], fontsize=12.5, fontweight="bold")
    for half in range(2):
        x0 = 0.07 + half * 0.44
        for j, g in enumerate(("●", "◐", "○", "◑")):
            fig.text(x0 + 0.12 + j * 0.075, 0.525, g, fontsize=13, ha="left")
        for m in range(1, 7):
            mm = m + 6 * half
            y = 0.507 - (m - 1) * 0.0165
            fig.text(x0, y, months[mm - 1][:3], fontsize=10.5, fontweight="bold")
            row = {k: t for t, k in moon_events(year, mm, tz)}
            for k in range(4):
                t = row.get(k)
                fig.text(x0 + 0.12 + k * 0.075, y, f"{t.day:02d} {t:%H:%M}" if t else "-", fontsize=10.5)

    ye = 0.385
    fig.text(0.07, ye, T["ecl"], fontsize=12.5, fontweight="bold")
    y = ye - 0.022
    el = eclipses(year, tz, T)
    for t, lab in el or [(None, T["none"])]:
        fig.text(0.07, y, f"{t.day} {mon_abbr[t.month]}, {t:%H:%M}: {lab}" if t else lab, fontsize=10.5)
        y -= 0.0185
    for ln in textwrap.wrap(T["ecl_note"], 52):
        fig.text(0.07, y, ln, fontsize=9, color=(0.35, 0.35, 0.35))
        y -= 0.015
    y -= 0.012
    fig.text(0.07, y, T["met"], fontsize=12.5, fontweight="bold")
    y -= 0.022
    for name, s in zip(T["showers"], showers(year, tz)):
        if s:
            t, zhr, ph = s
            fig.text(0.07, y, f"{t.day} {mon_abbr[t.month]}: {name}, ZHR~{zhr}, {ph:.0f}%", fontsize=10.5)
            y -= 0.0185
    for ln in textwrap.wrap(T["met_note"], 52):
        fig.text(0.07, y, ln, fontsize=9, color=(0.35, 0.35, 0.35))
        y -= 0.015

    fig.text(0.40, ye, T["evt"], fontsize=12.5, fontweight="bold")
    ev2 = planet_events(year, tz, T)
    per = 21
    for i, (t, lab) in enumerate(ev2[:2 * per]):
        col, row = divmod(i, per)
        fig.text(0.40 + col * 0.28, ye - 0.022 - row * 0.0158, f"{t.day} {mon_abbr[t.month]}: {lab}"[:46], fontsize=10)
    return fig


def world_clock(T, year, place, tzname, tz, mon_abbr):
    cities = ["Pacific/Honolulu", "America/Anchorage", "America/Los_Angeles", "America/Denver", "America/Chicago", "America/New_York", "America/Sao_Paulo", "Atlantic/Reykjavik",
              "Europe/London", "Europe/Paris", "Europe/Athens", "Europe/Moscow", "Africa/Cairo", "Africa/Johannesburg", "Asia/Dubai", "Asia/Karachi", "Asia/Kolkata", "Asia/Dhaka",
              "Asia/Bangkok", "Asia/Shanghai", "Asia/Singapore", "Asia/Tokyo", "Australia/Sydney", "Pacific/Auckland"]
    ids = [tzname] + [c for c in cities if c != tzname]
    fig = page(f"{T['clock']} {year}  {place.upper()}".strip())
    fig.text(0.03, 0.940, T["clock_sub"], fontsize=12, va="top")
    n = len(ids)
    top, bot = 0.895, 0.07
    ya = fig.add_axes([0.03, bot, 0.52, top - bot])
    yb = fig.add_axes([0.57, bot, 0.40, top - bot], facecolor=PAPER)
    for a in (ya, yb):
        a.set_ylim(n + 1, 0)
    ya.set_xlim(0, 1)
    ya.axis("off")
    j15, l15 = datetime(year, 1, 15, 12), datetime(year, 7, 15, 12)
    off = lambda z, d: d.replace(tzinfo=ZoneInfo(z)).utcoffset()
    ref_j, ref_l = off(tzname, j15), off(tzname, l15)
    heads = (("city", 0.0), ("std", 0.20), ("dst", 0.32), ("dgen", 0.44), ("dlug", 0.58), ("dstd", 0.73))
    for k, x in heads:
        ya.text(x, 0.6, T[k], fontsize=10.5, fontweight="bold", va="center")

    def trans(z):
        zz = ZoneInfo(z)
        out, prev = [], None
        for i in range(367):
            d = date(year, 1, 1) + timedelta(days=i)
            o = datetime(d.year, d.month, d.day, 12, tzinfo=zz).utcoffset()
            if prev is not None and o != prev and d.year == year:
                out.append(d)
            prev = o
        return out

    def hm(td):
        mi = int(td.total_seconds() // 60)
        return f"{'+' if mi >= 0 else '-'}{abs(mi) // 60}:{abs(mi) % 60:02d}"

    for i, z in enumerate(ids):
        y = i + 1.6
        zz = ZoneInfo(z)
        offs = [datetime(year, m, 15, tzinfo=zz).utcoffset() for m in range(1, 13)]
        s, d = min(offs), max(offs)
        tr = trans(z)
        nm = z.split("/")[-1].replace("_", " ")
        if i == 0:
            ya.add_patch(Rectangle((0, y - 0.5), 1, 1, fc=(0.98, 0.82, 0.82), ec="none", transform=ya.transData))
        ya.text(0.0, y, nm + (f"  ({T['ref']})" if i == 0 else ""), fontsize=10.5, va="center", fontweight="bold" if i == 0 else "normal")
        ya.text(0.20, y, fmt_off(s), fontsize=10.5, va="center")
        ya.text(0.32, y, fmt_off(d) if d != s else "-", fontsize=10.5, va="center")
        ya.text(0.44, y, hm(off(z, j15) - ref_j), fontsize=10.5, va="center")
        ya.text(0.58, y, hm(off(z, l15) - ref_l), fontsize=10.5, va="center")
        ya.text(0.73, y, " / ".join(f"{t.day} {mon_abbr[t.month]}" for t in tr) if tr else T["nodst"], fontsize=10.5, va="center")
    yb.set_xlim(0, 24)
    yb.set_xticks(range(0, 25, 3))
    yb.tick_params(labelsize=10.5, length=2)
    yb.xaxis.tick_top()
    yb.set_yticks([])
    for i, z in enumerate(ids):
        y = i + 1.6
        for k, (dd, ref) in enumerate(((j15, ref_j), (l15, ref_l))):
            delta = (off(z, dd) - ref).total_seconds() / 3600
            a = (9 - delta) % 24
            for lo, hi in ((a, min(a + 9, 24)), (0, a + 9 - 24)) if a + 9 > 24 else ((a, a + 9),):
                ov = (max(lo, 9), min(hi, 18))
                yb.add_patch(Rectangle((lo, y - 0.42 + 0.4 * k), hi - lo, 0.36, fc=(0.55, 0.65, 0.85) if k == 0 else (0.95, 0.75, 0.45), ec="none"))
                if ov[1] > ov[0]:
                    yb.add_patch(Rectangle((ov[0], y - 0.42 + 0.4 * k), ov[1] - ov[0], 0.36, fc=(0.2, 0.55, 0.3), ec="none"))
    for v in (9, 18):
        yb.axvline(v, color=RED, lw=1.2, ls=":")
    yb.grid(axis="x", color="0.85", lw=0.5)
    fig.text(0.57, 0.052, "▬ " + T["dgen"], fontsize=10.5, color=(0.55, 0.65, 0.85))
    fig.text(0.72, 0.052, "▬ " + T["dlug"], fontsize=10.5, color=(0.9, 0.6, 0.25))
    fig.text(0.87, 0.052, "▬ 9-18", fontsize=10.5, color=(0.2, 0.55, 0.3))
    for k, ln in enumerate(textwrap.wrap(T["clk_note"], 150)):
        fig.text(0.03, 0.03 - k * 0.015, ln, fontsize=10)
    return fig


def beaufort(T):
    ms = ("<0.3", "0.3-1.5", "1.6-3.3", "3.4-5.4", "5.5-7.9", "8.0-10.7", "10.8-13.8", "13.9-17.1", "17.2-20.7", "20.8-24.4", "24.5-28.4", "28.5-32.6", "≥32.7")
    kh = ("<1", "1-5", "6-11", "12-19", "20-28", "29-38", "39-49", "50-61", "62-74", "75-88", "89-102", "103-117", "≥118")
    kn = ("<1", "1-3", "4-6", "7-10", "11-16", "17-21", "22-27", "28-33", "34-40", "41-47", "48-55", "56-63", "≥64")
    return [(str(i), T["bn"][i], ms[i], kh[i], kn[i]) for i in range(13)]


def table(fig, x, y, widths, head, rows, fs=11, rh=0.0185, colors=None):
    xs = np.cumsum([0] + list(widths))
    w = xs[-1]
    fig.add_artist(Rectangle((x, y - rh * 0.3), w, rh, transform=fig.transFigure, fc=RED, ec="none"))
    for j, h in enumerate(head):
        fig.text(x + xs[j] + 0.004, y, h, fontsize=fs, color="white", fontweight="bold", va="bottom")
    for i, row in enumerate(rows):
        yy = y - (i + 1) * rh
        fc = colors[i] if colors else (PAPER if i % 2 == 0 else (0.92, 0.93, 0.93))
        fig.add_artist(Rectangle((x, yy - rh * 0.3), w, rh, transform=fig.transFigure, fc=fc, ec="none"))
        for j, c in enumerate(row):
            fig.text(x + xs[j] + 0.004, yy, str(c), fontsize=fs, va="bottom")
    return y - (len(rows) + 1) * rh


def scales_page(T, year):
    fig = page(f"{T['scales']}")
    y = table(fig, 0.05, 0.89, (0.04, 0.17, 0.10, 0.09, 0.08), ("Bft", T["beau"], "m/s", "km/h", "kn"), beaufort(T), fs=11.5, rh=0.0215)
    uvc = ((0.30, 0.69, 0.31), (1.0, 0.92, 0.23), (1.0, 0.60, 0.0), (0.90, 0.22, 0.21), (0.62, 0.15, 0.70))
    rows = list(zip(("0-2", "3-5", "6-7", "8-10", "≥11"), T["uvn"]))
    y2 = table(fig, 0.05, y - 0.03, (0.10, 0.28), ("UV", T["uv"]), rows, fs=11.5, rh=0.0215, colors=uvc)
    rr = list(zip(("<2.5", "2.5-7.6", ">7.6", ">50"), T["rn"]))
    y3 = table(fig, 0.05, y2 - 0.03, (0.10, 0.28), (T["hourly"], T["rain"]), rr, fs=11.5, rh=0.0215)
    for k, ln in enumerate(textwrap.wrap(T["rd"], 60) + textwrap.wrap(T["cloud"], 60)):
        fig.text(0.05, y3 - 0.012 - k * 0.0165, ln, fontsize=10.5)
    x2 = 0.60
    yy = 0.89
    kmh = [3.6 * v for v in (1, 2, 5, 10, 15, 20, 25, 30, 40)]
    rows = [(f"{v}", f"{v * 3.6:.0f}", f"{v * 1.944:.0f}", f"{v * 2.237:.0f}") for v in (1, 2, 5, 10, 15, 20, 25, 30, 40)]
    yy = table(fig, x2, yy, (0.08, 0.08, 0.08, 0.08), ("m/s", "km/h", "kn", "mph"), rows, fs=11.5, rh=0.0215)
    rows = [(f"{c}", f"{c * 1.8 + 32:.0f}") for c in range(-30, 46, 5)]
    yy = table(fig, x2, yy - 0.03, (0.08, 0.08), ("°C", "°F"), rows, fs=11.5, rh=0.0185)
    rows = [(f"{v}", f"{v / 25.4:.2f}") for v in (1, 5, 10, 20, 50, 100)]
    yy = table(fig, x2 + 0.20, 0.89 - 10 * 0.0215 - 0.03, (0.08, 0.10), ("mm", "in"), rows, fs=11.5, rh=0.0185)
    rows = [(f"{v}", f"{v * 3.281:.0f}") for v in (0, 100, 500, 1000, 2000, 3000)]
    table(fig, x2 + 0.20, yy - 0.03, (0.08, 0.10), ("m", "ft"), rows, fs=11.5, rh=0.0185)
    return fig


def tile_xy(lat, lon, z):
    n = 2 ** z
    x = (lon + 180) / 360 * n
    y = (1 - math.log(math.tan(math.radians(lat)) + 1 / math.cos(math.radians(lat))) / math.pi) / 2 * n
    return x, y


def fetch(url, path, retries=3):
    if path.exists():
        return path.read_bytes()
    for k in range(retries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=30) as r:
                b = r.read()
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(b)
            return b
        except Exception:
            time.sleep(2 * (k + 1))
    return None


def elevation(lat, lon, cache):
    z = 12
    tx, ty = tile_xy(lat, lon, z)
    b = fetch(f"https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{int(tx)}/{int(ty)}.png", cache / "terrain" / f"{z}_{int(tx)}_{int(ty)}.png")
    if b is None:
        return None
    from PIL import Image
    im = np.asarray(Image.open(io.BytesIO(b)).convert("RGB")).astype(float)
    px, py = min(255, int((tx % 1) * 256)), min(255, int((ty % 1) * 256))
    return im[py, px, 0] * 256 + im[py, px, 1] + im[py, px, 2] / 256 - 32768


def hav(lat1, lon1, lat2, lon2):
    p = math.pi / 180
    a = math.sin((lat2 - lat1) * p / 2) ** 2 + math.cos(lat1 * p) * math.cos(lat2 * p) * math.sin((lon2 - lon1) * p / 2) ** 2
    return 12742 * math.asin(math.sqrt(a))


def place_page(T, year, place, lat, lon, tzname, tz, grid, grid_land, ref, cache_dir, mon_abbr, coast=None):
    fig = page(f"{T['place']}")
    cache = Path(cache_dir)
    el = None
    try:
        el = elevation(lat, lon, cache)
    except Exception:
        pass
    offs = [(m, datetime(year, m, 15, tzinfo=tz).utcoffset()) for m in range(1, 13)]
    std, mx = min(o for _, o in offs), max(o for _, o in offs)
    trans, prev = [], None
    for i in range(366):
        d = date(year, 1, 1) + timedelta(days=i)
        o = datetime(d.year, d.month, d.day, 12, tzinfo=tz).utcoffset()
        if prev is not None and o != prev and d.year == year:
            trans.append(f"{d.day} {mon_abbr[d.month]} ({fmt_off(prev)} → {fmt_off(o)})")
        prev = o
    lines = [(place.upper() or "-", 26, True),
             (f"{T['lat']}: {fmt_dms(lat, 'N', 'S')}      {T['lon']}: {fmt_dms(lon, 'E', 'W')}", 13, False),
             (f"{T['elev']}: {el:.0f} {T['m']}" if el is not None else f"{T['elev']}: n.d.", 13, False),
             (f"{T['tz']}: {tzname}, {fmt_off(std)}" + (f" / {fmt_off(mx)}" if mx != std else ""), 13, False),
             (f"{T['dstr']}: " + ("; ".join(trans) if trans else "-"), 13, False)]
    if grid is not None:
        lines.append((f"{T['era']}: {grid[0]:.2f}°, {grid[1]:.2f}° ({T['dist']}: {hav(lat, lon, grid[0], grid[1]):.1f} {T['km']}), {T['elev']} {grid[2]:.0f} {T['m']}", 13, False))
    if grid_land is not None:
        lines.append((f"{T['land']}: {grid_land[0]:.2f}°, {grid_land[1]:.2f}° ({T['dist']}: {hav(lat, lon, grid_land[0], grid_land[1]):.1f} {T['km']})", 13, False))
    if coast:
        lines.append((f"{T['coast']}: {coast[0]:.1f} {T['km']}" + (f" ({T['coastal']})" if coast[1] else ""), 13, False))
    if ref:
        lines.append((f"{T['period']}: {ref[0]}-{ref[1]}", 13, False))
    y = 0.925
    for txt, fs, bold in lines:
        fig.text(0.05, y, txt, fontsize=fs, fontweight="bold" if bold else "normal", va="top")
        y -= 0.026 if fs > 20 else 0.0215
    def mosaic(z, x0, y0, nx, ny):
        from PIL import Image
        img, ok = np.ones((ny * 256, nx * 256, 3)), True
        for i in range(nx):
            for j in range(ny):
                p = cache / "opentopomap" / f"{z}_{x0 + i}_{y0 + j}.png"
                had = p.exists()
                b = fetch(f"https://a.tile.opentopomap.org/{z}/{x0 + i}/{y0 + j}.png", p)
                if b is None:
                    ok = False
                    continue
                img[j * 256:(j + 1) * 256, i * 256:(i + 1) * 256] = np.asarray(Image.open(io.BytesIO(b)).convert("RGB")) / 255
                if not had:
                    time.sleep(0.4)
        return img, ok

    def box(ax, z, c, half, col, lw, ls="-"):
        a, b = tile_xy(c[0] + half, c[1] - half, z)
        e, f = tile_xy(c[0] - half, c[1] + half, z)
        ax.add_patch(Rectangle((a, b), e - a, f - b, fc="none", ec=col, lw=lw, ls=ls))

    z, nx, ny = 13, 8, 6
    tx, ty = tile_xy(lat, lon, z)
    x0, y0 = int(tx) - nx // 2, int(ty) - ny // 2
    mh = 0.90 * 11.693 / 16.535 * ny / nx
    ytop = y - 0.01
    ax = fig.add_axes([0.05, ytop - mh, 0.90, mh], facecolor=PAPER)
    img, ok = mosaic(z, x0, y0, nx, ny)
    if not ok:
        ax.text(0.5, 0.5, T["nomap"], transform=ax.transAxes, ha="center", fontsize=14)
        ax.set_xticks([])
        ax.set_yticks([])
        return fig
    ax.imshow(img, extent=(x0, x0 + nx, y0 + ny, y0), aspect="equal")
    if grid is not None:
        box(ax, z, grid, 0.125, RED, 2.5)
        gx, gy = tile_xy(grid[0], grid[1], z)
        ax.plot(gx, gy, "+", color=RED, ms=14, mew=2.5)
    if grid_land is not None:
        box(ax, z, grid_land, 0.05, (0.1, 0.3, 0.8), 2.2, "--")
    ax.plot(tx, ty, "o", ms=11, mfc="white", mec=INK, mew=2.5, zorder=5)
    ax.plot(tx, ty, "o", ms=4, color=RED, zorder=6)
    ax.set_xlim(x0, x0 + nx)
    ax.set_ylim(y0 + ny, y0)
    ax.set_xticks([])
    ax.set_yticks([])
    km_px = 40075.017 * math.cos(math.radians(lat)) / (2 ** z)
    sb = 5 / km_px
    ax.plot([x0 + 0.3, x0 + 0.3 + sb], [y0 + ny - 0.3] * 2, color=INK, lw=4)
    ax.text(x0 + 0.3, y0 + ny - 0.42, "5 km", fontsize=11, fontweight="bold", color=INK)
    ax.annotate("N", (x0 + nx - 0.4, y0 + 0.9), xytext=(x0 + nx - 0.4, y0 + 0.35), arrowprops=dict(arrowstyle="-|>", color=INK, lw=2), ha="center", fontsize=14, fontweight="bold")
    ax.text(x0 + nx - 0.05, y0 + ny - 0.08, T["att"], fontsize=9, ha="right", va="bottom", bbox=dict(fc="white", alpha=0.8, ec="none"))
    for k, (t, c) in enumerate((("▭ " + T["era"], RED), ("▭ " + T["land"], (0.1, 0.3, 0.8)))):
        ax.text(x0 + 0.08, y0 + 0.22 + k * 0.28, t, fontsize=11, color=c, fontweight="bold", bbox=dict(fc="white", alpha=0.85, ec="none"))

    z2, n2x, n2y = 10, 5, 4
    t2x, t2y = tile_xy(lat, lon, z2)
    a0, b0 = int(t2x) - n2x // 2, int(t2y) - n2y // 2
    oh = 0.43 * 11.693 / 16.535 * n2y / n2x
    ax2 = fig.add_axes([0.05, 0.03, 0.43, oh], facecolor=PAPER)
    img2, ok2 = mosaic(z2, a0, b0, n2x, n2y)
    if ok2:
        ax2.imshow(img2, extent=(a0, a0 + n2x, b0 + n2y, b0), aspect="equal")
        f = 2 ** (z - z2)
        ax2.add_patch(Rectangle((x0 / f, y0 / f), nx / f, ny / f, fc="none", ec=INK, lw=2))
        ax2.plot(t2x, t2y, "o", ms=8, mfc="white", mec=INK, mew=2, zorder=5)
        ax2.plot(t2x, t2y, "o", ms=3, color=RED, zorder=6)
        ax2.set_xlim(a0, a0 + n2x)
        ax2.set_ylim(b0 + n2y, b0)
        ax2.set_xticks([])
        ax2.set_yticks([])
        km2 = 40075.017 * math.cos(math.radians(lat)) / (2 ** z2)
        ax2.plot([a0 + 0.15, a0 + 0.15 + 25 / km2], [b0 + n2y - 0.15] * 2, color=INK, lw=3)
        ax2.text(a0 + 0.15, b0 + n2y - 0.24, "25 km", fontsize=10, fontweight="bold")
    return fig


GUIDE = {
    "it": ("COME LEGGERE E FONTI", [
        ("Il calendario", [
            "Ogni giorno mostra numero, nome del giorno, eventuale festività (in rosso), righe per gli appunti, il contatore N-M (N giorno dell'anno, M giorni che mancano), la settimana ISO nei lunedì e il simbolo della fase lunare nei giorni delle quattro fasi principali.",
            "Colori: rosato = domeniche e festività; rosato chiaro = sabato; giallo pallido = ponte.",
            "Ponte: giorno lavorativo non festivo compreso tra una festività e il fine settimana, quando i giorni in mezzo sono al massimo due (festività di martedì: il lunedì; di mercoledì: lunedì e martedì, oppure giovedì e venerdì; di giovedì: il venerdì).",
            "Giorni di riposo di un ponte: giorni liberi consecutivi che si ottengono usando i giorni di ponte.",
            "Settimane ISO 8601: iniziano di lunedì e la settimana 1 contiene il primo giovedì dell'anno. Il codice AASS è anno ISO e settimana.",
            "Giorni lavorativi: da lunedì a venerdì, esclusi i festivi del Paese scelto.",
        ]),
        ("Sole, crepuscoli e ora", [
            "Alba e tramonto: bordo superiore del Sole all'orizzonte standard (rifrazione di 34'), in ora civile locale con ora legale.",
            "Crepuscolo civile: Sole fino a 6° sotto l'orizzonte; nautico fino a 12°; astronomico fino a 18°.",
            "Ora solare vera: l'ora della meridiana. La differenza dall'orologio dipende dalla longitudine, dall'ora legale e dall'equazione del tempo.",
            "Pagina del cielo: ora civile senza ora legale. Per i pianeti la linea continua indica il sorgere, la tratteggiata il tramonto; è spessa quando il pianeta è sopra l'orizzonte con il Sole sotto -6°.",
        ]),
        ("Clima", [
            "Dati: rianalisi ERA5 e, per la neve, ERA5-Land, tramite Open-Meteo, periodo di riferimento 1991-2020 (norma climatica standard OMM). Celle di circa 30 km (ERA5) e 9 km (ERA5-Land). Non sono misure di stazione.",
            "Fasce 10°-90°: l'80% dei valori cade dentro la fascia. I valori giornalieri sono smussati con una finestra di ±7 giorni.",
            "Giorno piovoso: pioggia ≥1 mm; pioggia forte ≥10 mm e ≥20 mm. Nuvolosità giornaliera: sereno <25%, variabile 25-75%, coperto >75%.",
            "Rosa dei venti: direzione di provenienza, in percentuale delle ore; i colori più scuri indicano vento più forte (<2, 2-4, >4 m/s).",
            "Gelo: minima <0 °C. GDD: somma di max(0, (Tmax+Tmin)/2 - 10 °C). Ore di freddo: ore tra 0 e 7,2 °C. Giorno caldo: massima ≥30 °C. Notte tropicale: minima ≥20 °C. Giorno di ghiaccio: massima <0 °C.",
            "HDD: 18 - Tmedia se Tmedia ≤15 °C. CDD: Tmedia - 21 se Tmedia ≥24 °C (definizioni Eurostat). Bilancio idrico: pioggia meno evapotraspirazione di riferimento FAO-56.",
            "THI = (1,8·T+32) - (0,55 - 0,0055·UR)(1,8·T - 26): sotto 72 si considera assenza di stress termico per i bovini da latte.",
            "Giorni utili: soglie scelte da noi, indicate sulla pagina; sono indicative e vanno adattate al caso concreto.",
        ]),
        ("Limiti", [
            "ERA5 attenua gli estremi e tende a sottostimare vento locale e raffiche; nuvolosità e pioggia sono prodotti di modello. Per scelte critiche usare dati di stazione.",
            "Le eclissi sono approssimate con la geometria Sole-Luna-ombra e sono globali: la visibilità dal luogo non è calcolata. Per le piogge meteoriche le date derivano dalla longitudine solare del picco e lo ZHR è tipico e indicativo.",
            "Le informazioni sono indicative e non sostituiscono previsioni ufficiali, efemeridi o consulenza professionale.",
        ]),
        ("Fonti e crediti", [
            "Dati: Copernicus Climate Change Service (ERA5, ERA5-Land) tramite Open-Meteo.com, licenza CC BY 4.0. Fulmini (se inclusi): NASA LIS/OTD, GHRC DAAC. Mare (se incluso): Open-Meteo Marine API; linea di costa Natural Earth, pubblico dominio.",
            "Mappa: © OpenStreetMap contributors (ODbL), SRTM, stile OpenTopoMap (CC-BY-SA); quota da AWS Terrain Tiles.",
            "Festività: libreria Python holidays. Astronomia: PyEphem. Fusi orari: database IANA tz e timezonefinder. Mesi e giorni: Babel. Grafici: Matplotlib, ReportLab.",
            "Riferimenti: Hersbach et al. 2020, QJRMS, doi:10.1002/qj.3803 (ERA5); Muñoz-Sabater et al. 2021, ESSD, doi:10.5194/essd-13-4349-2021 (ERA5-Land); WMO-No. 1203 (2017), norme climatiche; Meeus, Astronomical Algorithms (1998), eclissi.",
        ]),
    ]),
    "en": ("HOW TO READ AND SOURCES", [
        ("The calendar", [
            "Each day shows number, weekday name, any holiday (in red), lines for notes, the N-M counter (N day of the year, M days left), the ISO week on Mondays and the Moon symbol on the four main phase days.",
            "Colors: pink = Sundays and holidays; light pink = Saturday; pale yellow = bridge day.",
            "Bridge day: a non-holiday working day between a holiday and the weekend, when at most two days lie between (Tuesday holiday: the Monday; Wednesday: Monday and Tuesday, or Thursday and Friday; Thursday: the Friday).",
            "Days off of a bridge: consecutive days off obtained by using the bridge days.",
            "ISO 8601 weeks start on Monday and week 1 contains the first Thursday of the year. The YYWW code is ISO year and week.",
            "Working days: Monday to Friday, excluding the public holidays of the chosen country.",
        ]),
        ("Sun, twilight and time", [
            "Sunrise and sunset: upper limb of the Sun at the standard horizon (34' refraction), in local civil time with daylight saving.",
            "Civil twilight: Sun up to 6° below the horizon; nautical up to 12°; astronomical up to 18°.",
            "True solar time: sundial time. Its difference from the clock depends on longitude, daylight saving and the equation of time.",
            "Sky page: civil time without daylight saving. For planets the solid line is rising, the dashed line is setting; thick when the planet is above the horizon with the Sun below -6°.",
        ]),
        ("Climate", [
            "Data: ERA5 reanalysis and, for snow, ERA5-Land, via Open-Meteo, reference period 1991-2020 (WMO standard climate normal). Cells of about 30 km (ERA5) and 9 km (ERA5-Land). These are not station measurements.",
            "10°-90° bands: 80% of values fall inside the band. Daily values are smoothed with a ±7-day window.",
            "Rainy day: rain ≥1 mm; heavy rain ≥10 mm and ≥20 mm. Daily cloud cover: clear <25%, partly 25-75%, overcast >75%.",
            "Wind rose: direction wind blows from, as a percentage of hours; darker colors mean stronger wind (<2, 2-4, >4 m/s).",
            "Frost: minimum <0 °C. GDD: sum of max(0, (Tmax+Tmin)/2 - 10 °C). Chill hours: hours between 0 and 7.2 °C. Hot day: maximum ≥30 °C. Tropical night: minimum ≥20 °C. Ice day: maximum <0 °C.",
            "HDD: 18 - Tmean if Tmean ≤15 °C. CDD: Tmean - 21 if Tmean ≥24 °C (Eurostat definitions). Water balance: rain minus FAO-56 reference evapotranspiration.",
            "THI = (1.8·T+32) - (0.55 - 0.0055·RH)(1.8·T - 26): below 72 is taken as no heat stress for dairy cattle.",
            "Useful days: thresholds chosen by us, shown on the page; they are indicative and should be adapted to the specific case.",
        ]),
        ("Limits", [
            "ERA5 smooths extremes and tends to underestimate local wind and gusts; cloud and rain are model products. For critical decisions use station data.",
            "Eclipses are approximated with Sun-Moon-shadow geometry and are global: visibility from the place is not computed. For meteor showers the dates come from the solar longitude of the peak and the ZHR is typical and indicative.",
            "The information is indicative and does not replace official forecasts, ephemerides or professional advice.",
        ]),
        ("Sources and credits", [
            "Data: Copernicus Climate Change Service (ERA5, ERA5-Land) via Open-Meteo.com, CC BY 4.0 license. Lightning (if included): NASA LIS/OTD, GHRC DAAC. Sea (if included): Open-Meteo Marine API; coastline from Natural Earth, public domain.",
            "Map: © OpenStreetMap contributors (ODbL), SRTM, OpenTopoMap style (CC-BY-SA); elevation from AWS Terrain Tiles.",
            "Holidays: Python library holidays. Astronomy: PyEphem. Time zones: IANA tz database and timezonefinder. Months and days: Babel. Charts: Matplotlib, ReportLab.",
            "References: Hersbach et al. 2020, QJRMS, doi:10.1002/qj.3803 (ERA5); Muñoz-Sabater et al. 2021, ESSD, doi:10.5194/essd-13-4349-2021 (ERA5-Land); WMO-No. 1203 (2017), climate normals; Meeus, Astronomical Algorithms (1998), eclipses.",
        ]),
    ]),
}


def guide_page(lang):
    title, secs = GUIDE.get(lang, GUIDE["en"])
    fig = page(title)
    lines = []
    for head, paras in secs:
        lines.append((head, True))
        for ptxt in paras:
            lines.extend((ln, False) for ln in textwrap.wrap(ptxt, 40))
            lines.append(("", False))
    per = 58
    cols = [lines[i:i + per] for i in range(0, len(lines), per)]
    for c, col in enumerate(cols[:3]):
        x = 0.05 + c * 0.315
        for i, (ln, bold) in enumerate(col):
            fig.text(x, 0.915 - i * 0.0148, ln, fontsize=14 if bold else 11.5, fontweight="bold" if bold else "normal", color=RED if bold else INK, va="top")
    return fig


def build_info(out, year, place, lat, lon, tzname, tz, lang, months, cache_dir, grid=None, grid_land=None, ref=None, coast=None):
    from matplotlib.backends.backend_pdf import PdfPages
    T = TX.get(lang, TX["en"])
    ab = {i + 1: m[:3] for i, m in enumerate(months)}
    keys = []
    with PdfPages(out) as pdf:
        for k, fig in (("place", place_page(T, year, place, lat, lon, tzname, tz, grid, grid_land, ref, cache_dir, ab, coast)),
                       ("clock", world_clock(T, year, place, tzname, tz, ab)),
                       ("moon", moon_page(T, year, place, lat, tz, months, ab, lang)),
                       ("scales", scales_page(T, year)),
                       ("guide", guide_page(lang))):
            pdf.savefig(fig)
            plt.close(fig)
            keys.append(k)
    return keys
