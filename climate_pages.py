import calendar
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import ephem
import matplotlib

matplotlib.use("Agg")
import matplotlib.patheffects as pe
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.lines import Line2D
from matplotlib.patches import Patch, Rectangle

plt.rcParams.update({"font.family": ["DejaVu Serif", "DejaVu Sans"], "pdf.fonttype": 42, "axes.linewidth": 0.8})

PINK, RED, PAPER, INK = (0.957, 0.737, 0.737), (0.79, 0.11, 0.17), (0.96, 0.97, 0.97), (0.12, 0.10, 0.09)
TMAX, TMIN, RAIN, RH, WIND = (0.80, 0.20, 0.15), (0.15, 0.38, 0.70), (0.30, 0.50, 0.78), (0.20, 0.55, 0.45), (0.45, 0.30, 0.60)
CLEAR, PART, OVER, ORANGE = (0.98, 0.85, 0.35), (0.80, 0.80, 0.80), (0.50, 0.50, 0.50), (0.90, 0.50, 0.05)
SUNC, MOONC = (0.85, 0.40, 0.02), (0.20, 0.30, 0.62)
GLYPH = {0: "●", 1: "◐", 2: "○", 3: "◑"}
H = np.arange(24)
FIG = (297 / 25.4, 420 / 25.4)

CL = {
    "it": dict(clima="CLIMA", cielo="CIELO", daily="Giornaliero", hourly="Orario, giorni {a}-{b}", t_p="Temperatura (°C) e precipitazione (mm)",
               t_rp="Temperatura e probabilità di pioggia", t_h="Temperatura (°C)", hc="Umidità e nuvolosità", hc_h="Umidità, nuvole (%)", wind="Vento a 10 m",
               wind_h="Vento (m/s)", tmax="max media (fascia 10°-90°)", tmin="min media (fascia 10°-90°)", tmax_d="max: mediana e fascia 10°-90°",
               tmin_d="min: mediana e fascia 10°-90°", rhm="umidità media", rhn="umidità minima (giornaliera)", clear="sereno (<25%)", part="variabile",
               over="coperto (>75%)", wspd="velocità media (m/s)", wspd_d="velocità: fascia 10°-90°", wmed="velocità mediana (m/s)",
               gust="giorni con raffiche ≥10 m/s (%)", mm="mm (barre: media mensile; baffi: 10°-90°)", dd="gg", dom="giorno del mese", hour="ora locale",
               rose="Rosa dei venti (da dove soffia)", comp="NESO", altaz="Sole (giorni {s}) e Luna (giorni delle fasi): altezza e azimut",
               altaz_x="azimut; punti = ore civili locali (numeri sulla curva del Sole del primo giorno)", alt="altezza (°)", sun="Sole, {d}",
               note_h="Orario: barre blu = probabilità di pioggia oraria (≥0,1 mm, %), puntini = quota di ore con raffiche ≥10 m/s (%), asse destro;\nlinee verticali arancioni = alba e tramonto tipici",
               src="Dati: ERA5 (Copernicus/ECMWF) tramite Open-Meteo.com, periodo {a}-{b}, cella {la:.2f}°, {lo:.2f}°. Alba e tramonto: calcolo astronomico.",
               sky_sub="Sorgere e tramontare di Sole e pianeti, con crepuscoli. Ogni riga va dal mezzogiorno al mezzogiorno seguente.\nOra civile senza ora legale ({off}): con l'ora legale aggiungere 1 ora.",
               day="giorno", civil="crepuscolo civile", naut="crepuscolo nautico", astro="crepuscolo astronomico", night="notte",
               pl=("Venere", "Marte", "Giove"), rises="sorge (continua, ▲)", sets="tramonta (tratteggiata, ▼)", thick="spessa: sopra l'orizzonte, Sole sotto -6°"),
    "en": dict(clima="CLIMATE", cielo="SKY", daily="Daily", hourly="Hourly, days {a}-{b}", t_p="Temperature (°C) and precipitation (mm)",
               t_rp="Temperature and rain probability", t_h="Temperature (°C)", hc="Humidity and cloud cover", hc_h="Humidity, cloud (%)", wind="Wind at 10 m",
               wind_h="Wind (m/s)", tmax="mean max (10°-90° band)", tmin="mean min (10°-90° band)", tmax_d="max: median and 10°-90° band",
               tmin_d="min: median and 10°-90° band", rhm="mean humidity", rhn="minimum humidity (daily)", clear="clear (<25%)", part="partly cloudy",
               over="overcast (>75%)", wspd="mean speed (m/s)", wspd_d="speed: 10°-90° band", wmed="median speed (m/s)",
               gust="days with gusts ≥10 m/s (%)", mm="mm (bars: monthly mean; whiskers: 10°-90°)", dd="d", dom="day of month", hour="local time",
               rose="Wind rose (direction wind blows from)", comp="NESW", altaz="Sun (days {s}) and Moon (main phase days): altitude and azimuth",
               altaz_x="azimuth; dots = local civil hours (numbers on the Sun curve of the first day)", alt="altitude (°)", sun="Sun, {d}",
               note_h="Hourly: blue bars = hourly rain probability (≥0.1 mm, %), dots = share of hours with gusts ≥10 m/s (%), right axis;\norange vertical lines = typical sunrise and sunset",
               src="Data: ERA5 (Copernicus/ECMWF) via Open-Meteo.com, period {a}-{b}, grid cell {la:.2f}°, {lo:.2f}°. Sunrise and sunset: astronomical computation.",
               sky_sub="Rise and set of the Sun and planets, with twilights. Each row runs from noon to the following noon.\nCivil time without daylight saving ({off}): add 1 hour when daylight saving applies.",
               day="day", civil="civil twilight", naut="nautical twilight", astro="astronomical twilight", night="night",
               pl=("Venus", "Mars", "Jupiter"), rises="rises (solid, ▲)", sets="sets (dashed, ▼)", thick="thick: above horizon, Sun below -6°"),
}


def utc(d):
    return d.astimezone(timezone.utc).replace(tzinfo=None)


def std_offset(tz, year):
    return min(datetime(year, m, 15, tzinfo=tz).utcoffset() for m in range(1, 13))


def fmt_off(o):
    m = int(o.total_seconds() // 60)
    return f"UTC{'+' if m >= 0 else '-'}{abs(m) // 60}" + (f":{abs(m) % 60:02d}" if abs(m) % 60 else "")


VMAP = {"T": "temperature_2m", "RH": "relative_humidity_2m", "C": "cloud_cover", "W": "wind_speed_10m", "WD": "wind_direction_10m", "G": "wind_gusts_10m", "P": "precipitation",
        "SW": "shortwave_radiation", "SUN": "sunshine_duration", "ET": "et0_fao_evapotranspiration", "SOIL": "soil_temperature_0_to_7cm", "SNF": "snowfall"}


def hourly_frame(cache, tz):
    z = np.load(cache)
    t = z["time"].astype("int64")
    sec = t * 60
    offs = np.array([datetime.fromtimestamp(int(s), tz).utcoffset().total_seconds() for s in sec]).astype("int64")
    loc = (sec + offs).astype("datetime64[s]")
    dday = loc.astype("datetime64[D]")
    dmon = loc.astype("datetime64[M]")
    H = dict(year=dmon.astype("datetime64[Y]").astype(int) + 1970, month=dmon.astype(int) % 12 + 1, day=(dday - dmon).astype(int) + 1,
             hour=(loc - dday).astype("timedelta64[h]").astype(int), dday=dday.astype(int), grid=z["grid"])
    for k, v in VMAP.items():
        if v in z.files:
            H[k] = z[v]
    if "snow_depth" in z.files:
        tl = z["time_land"].astype("int64")
        i = np.clip(np.searchsorted(tl, t), 0, len(tl) - 1)
        H["SD"] = np.where(tl[i] == t, z["snow_depth"][i], np.nan)
        H["grid_land"] = z["grid_land"]
    return H


def load_stats(H, ref=(1991, 2020)):
    year, month, day, hour = H["year"], H["month"], H["day"], H["hour"]
    T, RHh, C, W, WD, G, P = (H[k] for k in ("T", "RH", "C", "W", "WD", "G", "P"))
    rm = (year >= ref[0]) & (year <= ref[1])
    st = np.concatenate([[0], np.flatnonzero(np.diff(H["dday"])) + 1])
    cnt = np.diff(np.append(st, len(T)))
    keep = (cnt >= 23) & (cnt <= 25)
    red = lambda f, a: f.reduceat(a, st)[keep]
    dl = dict(
        y=year[st][keep], m=month[st][keep], d=day[st][keep],
        tmax=red(np.maximum, T), tmin=red(np.minimum, T), rh=red(np.add, RHh) / cnt[keep], rhn=red(np.minimum, RHh),
        cl=red(np.add, C) / cnt[keep], ws=red(np.add, W) / cnt[keep], gu=red(np.maximum, G), pr=red(np.add, P),
    )
    rd = (dl["y"] >= ref[0]) & (dl["y"] <= ref[1])
    dl = {k: v[rd] for k, v in dl.items()}
    tpl = np.array([[(date(2000, m, d).timetuple().tm_yday - 1) if (m >= 1 and 1 <= d <= calendar.monthrange(2000, m)[1]) else 0 for d in range(32)] for m in range(0, 13)])
    idx = tpl[dl["m"], dl["d"]]

    pc = lambda a, q: np.percentile(a, q)
    ann = {k: np.zeros(12) for k in ("tmax", "tmax_lo", "tmax_hi", "tmin", "tmin_lo", "tmin_hi", "pr", "pr_lo", "pr_hi", "rainy", "rh", "rhn", "clear", "part", "over", "ws", "gu")}
    for m in range(1, 13):
        s = dl["m"] == m
        i = m - 1
        ann["tmax"][i], ann["tmax_lo"][i], ann["tmax_hi"][i] = dl["tmax"][s].mean(), pc(dl["tmax"][s], 10), pc(dl["tmax"][s], 90)
        ann["tmin"][i], ann["tmin_lo"][i], ann["tmin_hi"][i] = dl["tmin"][s].mean(), pc(dl["tmin"][s], 10), pc(dl["tmin"][s], 90)
        ys = np.unique(dl["y"][s])
        tot = np.array([dl["pr"][s & (dl["y"] == y)].sum() for y in ys])
        rdn = np.array([(dl["pr"][s & (dl["y"] == y)] >= 1).sum() for y in ys])
        ann["pr"][i], ann["pr_lo"][i], ann["pr_hi"][i], ann["rainy"][i] = tot.mean(), pc(tot, 10), pc(tot, 90), rdn.mean()
        ann["rh"][i], ann["rhn"][i] = dl["rh"][s].mean(), dl["rhn"][s].mean()
        c = dl["cl"][s]
        ann["clear"][i], ann["over"][i] = (c < 25).mean() * 100, (c > 75).mean() * 100
        ann["part"][i] = 100 - ann["clear"][i] - ann["over"][i]
        ann["ws"][i], ann["gu"][i] = dl["ws"][s].mean(), (dl["gu"][s] >= 10).mean() * 100

    dist = lambda k: np.minimum(np.abs(idx - k), 366 - np.abs(idx - k))
    daily = {}
    for m in range(1, 13):
        for d in range(1, calendar.monthrange(2027, m)[1] + 1):
            s = dist(tpl[m, d]) <= 7
            c = dl["cl"][s]
            daily[(m, d)] = dict(
                tmax=[pc(dl["tmax"][s], q) for q in (10, 50, 90)], tmin=[pc(dl["tmin"][s], q) for q in (10, 50, 90)],
                rain=(dl["pr"][s] >= 1).mean() * 100, rh=np.median(dl["rh"][s]), rhn=np.median(dl["rhn"][s]),
                clear=(c < 25).mean() * 100, over=(c > 75).mean() * 100, ws=[pc(dl["ws"][s], q) for q in (10, 50, 90)], gu=(dl["gu"][s] >= 10).mean() * 100)

    hourly = {}
    for m in range(1, 13):
        for half, (a, b) in enumerate(((1, 15), (16, 31))):
            sel = (month == m) & (day >= a) & (day <= b) & rm
            o = {k: np.zeros(24) for k in ("t", "t_lo", "t_hi", "rain", "rh", "clear", "over", "w", "w_lo", "w_hi", "gu")}
            for h in range(24):
                s = sel & (hour == h)
                o["t"][h], o["t_lo"][h], o["t_hi"][h] = T[s].mean(), pc(T[s], 10), pc(T[s], 90)
                o["rain"][h], o["rh"][h] = (P[s] >= 0.1).mean() * 100, RHh[s].mean()
                o["clear"][h], o["over"][h] = (C[s] < 25).mean() * 100, (C[s] > 75).mean() * 100
                o["w"][h], o["w_lo"][h], o["w_hi"][h], o["gu"][h] = W[s].mean(), pc(W[s], 10), pc(W[s], 90), (G[s] >= 10).mean() * 100
            hourly[(m, half)] = o

    rose = {}
    for m in range(1, 13):
        s = (month == m) & rm
        sec_i = (((WD[s] + 11.25) % 360) // 22.5).astype(int) % 16
        cls = np.digitize(W[s], (2, 4))
        rose[m] = np.array([[((sec_i == k) & (cls == c)).sum() for k in range(16)] for c in range(3)]) / s.sum() * 100

    return dict(ann=ann, daily=daily, hourly=hourly, rose=rose, grid=H["grid"], ref=ref)


def page(title, foot=None):
    fig = plt.figure(figsize=FIG, facecolor=PINK)
    fig.add_artist(Rectangle((0.03, 0.945), 0.94, 0.035, transform=fig.transFigure, fc=RED, ec="none"))
    fig.text(0.5, 0.9625, title, color="white", ha="center", va="center", fontsize=28, fontweight="bold")
    if foot:
        fig.text(0.5, 0.004, foot, fontsize=9, ha="center", va="bottom", color=INK)
    return fig


def panel(fig, rect, title=None):
    ax = fig.add_axes(rect, facecolor=PAPER)
    for s in ax.spines.values():
        s.set_color(INK)
    ax.tick_params(labelsize=12, length=2)
    if title:
        ax.set_title(title, loc="left", fontsize=12.5, fontweight="bold", color=INK, pad=3)
    return ax


def nice(v, up=True, step=5):
    return float((np.ceil if up else np.floor)(v / step) * step)


def rose_plot(ax, R, comp):
    th = np.linspace(0, 2 * np.pi, 16, endpoint=False)
    ax.set_theta_zero_location("N")
    ax.set_theta_direction(-1)
    bot = np.zeros(16)
    for c, col in zip(R, ((0.78, 0.72, 0.86), (0.55, 0.42, 0.72), (0.32, 0.18, 0.50))):
        ax.bar(th, c, width=2 * np.pi / 16 * 0.9, bottom=bot, color=col, edgecolor="white", lw=0.3)
        bot += c
    ax.set_facecolor(PAPER)
    ax.set_yticklabels([])
    ax.set_xticks(th[::4])
    ax.set_xticklabels(list(comp), fontsize=12)
    ax.grid(color="0.8", lw=0.4)
    ax.spines["polar"].set_color(INK)


def annual_page(S, L, year, place, months, foot):
    A = S["ann"]
    X = np.arange(1, 13)
    ab = [m[:3] for m in months]
    fig = page(f"{L['clima']} {year}  {place.upper()}".strip(), foot)

    ax = panel(fig, [0.07, 0.645, 0.86, 0.265], L["t_p"])
    ax2 = ax.twinx()
    ax2.bar(X, A["pr"], 0.55, color=RAIN, alpha=0.85)
    ax2.errorbar(X, A["pr"], yerr=[A["pr"] - A["pr_lo"], A["pr_hi"] - A["pr"]], fmt="none", ecolor=INK, capsize=3, lw=0.9)
    for x, r in zip(X, A["rainy"]):
        ax2.text(x, A["pr_hi"].max() * 0.015, f"{r:.0f} {L['dd']}", ha="center", va="bottom", fontsize=10.5, color="white", fontweight="bold")
    ax2.set_ylim(0, nice(A["pr_hi"].max() * 1.1, step=20))
    ax2.set_ylabel(L["mm"], fontsize=10.5)
    ax2.tick_params(labelsize=12, length=2)
    ax.fill_between(X, A["tmax_lo"], A["tmax_hi"], color=TMAX, alpha=0.15)
    ax.fill_between(X, A["tmin_lo"], A["tmin_hi"], color=TMIN, alpha=0.15)
    ax.plot(X, A["tmax"], "-o", color=TMAX, ms=3, lw=1.8, label=L["tmax"])
    ax.plot(X, A["tmin"], "-o", color=TMIN, ms=3, lw=1.8, label=L["tmin"])
    ax.set_ylim(nice(A["tmin_lo"].min(), False), nice(A["tmax_hi"].max()))
    ax.set_zorder(ax2.get_zorder() + 1)
    ax.patch.set_visible(False)
    ax.set_ylabel("°C", fontsize=12)
    ax.legend(loc="upper left", fontsize=11, frameon=False)

    def months_axis(a):
        a.set_xlim(0.4, 12.6)
        a.set_xticks(X)
        a.set_xticklabels(ab)
        a.grid(axis="y", color="0.8", lw=0.5)

    months_axis(ax)
    ax = panel(fig, [0.07, 0.345, 0.86, 0.265], L["hc"])
    ax.bar(X, A["clear"], 0.6, color=CLEAR, alpha=0.6, label=L["clear"])
    ax.bar(X, A["part"], 0.6, bottom=A["clear"], color=PART, alpha=0.6, label=L["part"])
    ax.bar(X, A["over"], 0.6, bottom=A["clear"] + A["part"], color=OVER, alpha=0.6, label=L["over"])
    ax.fill_between(X, A["rhn"], A["rh"], color=RH, alpha=0.25)
    ax.plot(X, A["rh"], color=RH, lw=2, label=L["rhm"])
    ax.plot(X, A["rhn"], "--", color=RH, lw=1.6, label=L["rhn"])
    ax.set_ylim(0, 125)
    ax.set_yticks(range(0, 101, 20))
    ax.set_ylabel("%", fontsize=12)
    ax.legend(loc="upper center", fontsize=9.5, frameon=True, framealpha=0.85, ncol=5)
    months_axis(ax)

    ax = panel(fig, [0.07, 0.045, 0.86, 0.265], L["wind"])
    ax.bar(X, A["ws"], 0.55, color=WIND, alpha=0.85, label=L["wspd"])
    ax.set_ylim(0, nice(A["ws"].max() * 2.2, step=1))
    ax.set_ylabel("m/s", fontsize=12)
    b = ax.twinx()
    b.plot(X, A["gu"], ":o", color=INK, ms=3, lw=1.4, label=L["gust"])
    b.set_ylim(0, max(10, nice(A["gu"].max() * 1.6, step=10)))
    b.tick_params(labelsize=12, length=2)
    h1, l1 = ax.get_legend_handles_labels()
    h2, l2 = b.get_legend_handles_labels()
    ax.legend(h1 + h2, l1 + l2, loc="upper center", fontsize=9.5, frameon=True, framealpha=0.85, ncol=3)
    months_axis(ax)
    return fig


def hourly_set(fig, x0, w, ys, hh, o, sun_h, L):
    def ha(a):
        a.set_xlim(-0.6, 23.6)
        a.set_xticks(range(0, 24, 6))
        a.tick_params(labelsize=10.5, length=2)
        a.grid(axis="y", color="0.8", lw=0.5)
        for v in sun_h:
            a.axvline(v, color=ORANGE, ls=":", lw=1.3, zorder=4)

    a = panel(fig, [x0, ys[0], w, hh], L["t_h"])
    b = a.twinx()
    b.bar(H, o["rain"], 0.7, color=RAIN, alpha=0.8)
    pm = max(10, nice(o["rain"].max(), step=10))
    b.set_ylim(0, pm * 5)
    b.set_yticks(np.arange(0, pm + 1, pm / 2))
    b.tick_params(labelsize=10, length=2)
    a.set_zorder(b.get_zorder() + 1)
    a.patch.set_visible(False)
    a.fill_between(H, o["t_lo"], o["t_hi"], color=TMAX, alpha=0.18)
    a.plot(H, o["t"], color=TMAX, lw=1.8)
    a.set_ylim(nice(o["t_lo"].min(), False, 5) - 2, nice(o["t_hi"].max(), True, 5) + 2)
    ha(a)

    a = panel(fig, [x0, ys[1], w, hh], L["hc_h"])
    part = 100 - o["clear"] - o["over"]
    a.bar(H, o["clear"], 0.8, color=CLEAR, alpha=0.6)
    a.bar(H, part, 0.8, bottom=o["clear"], color=PART, alpha=0.6)
    a.bar(H, o["over"], 0.8, bottom=o["clear"] + part, color=OVER, alpha=0.6)
    a.plot(H, o["rh"], color=RH, lw=2)
    a.set_ylim(0, 100)
    ha(a)

    a = panel(fig, [x0, ys[2], w, hh], L["wind_h"])
    a.fill_between(H, o["w_lo"], o["w_hi"], color=WIND, alpha=0.2)
    a.plot(H, o["w"], color=WIND, lw=2)
    a.set_ylim(0, nice(o["w_hi"].max() * 1.15, step=1))
    b = a.twinx()
    b.plot(H, o["gu"], ":", color=INK, lw=1.4)
    gm = max(10, nice(o["gu"].max() * 1.2, step=10))
    b.set_ylim(0, gm)
    b.tick_params(labelsize=10, length=2)
    ha(a)
    a.set_xlabel(L["hour"], fontsize=10.5)


def sun_hours(lat, lon, tz, year, month, d):
    o = ephem.Observer()
    o.lat, o.lon, o.elevation, o.pressure, o.horizon = str(lat), str(lon), 0, 0, "-0:34"
    s = ephem.Sun()
    t0 = datetime(year, month, d, tzinfo=tz)
    o.date = utc(t0)
    out = []
    for f in (o.next_rising, o.next_setting):
        try:
            t = f(s, use_center=True).datetime().replace(tzinfo=timezone.utc).astimezone(tz)
            out.append(t.hour + t.minute / 60)
        except (ephem.AlwaysUpError, ephem.NeverUpError):
            out.append(np.nan)
    return out


def moon_events(year, month, tz):
    start = datetime(year, month, 1, tzinfo=tz)
    end = datetime(year + (month == 12), month % 12 + 1, 1, tzinfo=tz)
    s0 = utc(start) - timedelta(minutes=1)
    ev = []
    for k, f in enumerate((ephem.next_new_moon, ephem.next_first_quarter_moon, ephem.next_full_moon, ephem.next_last_quarter_moon)):
        d = ephem.Date(s0)
        while True:
            d = f(d)
            t = d.datetime().replace(tzinfo=timezone.utc).astimezone(tz) + timedelta(seconds=30)
            if t >= end:
                break
            ev.append((t, k))
    return sorted(ev)


def altaz(ax, lat, lon, tz, year, month, sun_days, L):
    obs = ephem.Observer()
    obs.lat, obs.lon, obs.elevation, obs.pressure, obs.horizon = str(lat), str(lon), 0, 0, "0"
    for lo, hi, c in ((0, -6, (0.62, 0.70, 0.88)), (-6, -12, (0.36, 0.45, 0.72)), (-12, -18, (0.18, 0.24, 0.50)), (-18, -20, (0.05, 0.07, 0.22))):
        ax.axhspan(lo, hi, color=c, alpha=0.55, lw=0)
    ax.axhline(0, color=INK, lw=1)
    south = lat < 0

    def draw(b, d, color, ls, lab, hours):
        t0 = datetime(year, month, d, tzinfo=tz)
        az, al = [], []
        for k in range(289):
            obs.date = utc(t0 + timedelta(minutes=5 * k))
            b.compute(obs)
            az.append(np.degrees(b.az))
            al.append(np.degrees(b.alt))
        az, al = np.array(az), np.array(al)
        if south:
            az = (az + 180) % 360
        a2 = np.where(al >= -20, al, np.nan)
        x = az.copy()
        x[np.where(np.abs(np.diff(az)) > 180)[0] + 1] = np.nan
        ax.plot(x, a2, color=color, ls=ls, lw=2, label=lab)
        for k in range(0, 288, 12):
            if not np.isnan(a2[k]):
                ax.plot(az[k], a2[k], "o", color=color, ms=3.5)
                if hours and (k // 12) % 2 == 0:
                    ax.annotate(str(k // 12), (az[k], a2[k]), xytext=(0, 6), textcoords="offset points", fontsize=9, ha="center", color=color)
        return az, a2

    sun = ephem.Sun()
    for d, ls in zip(sun_days, ("-", "--")):
        draw(sun, d, SUNC, ls, L["sun"].format(d=d), d == sun_days[0])
    moon = ephem.Moon()
    for t, k in moon_events(year, month, tz):
        az, al = draw(moon, t.day, MOONC, "-", None, False)
        if not np.all(np.isnan(al)):
            i = int(np.nanargmax(al))
            ax.annotate(f"{GLYPH[k]} {t.day}", (az[i], al[i]), xytext=(0, 8), textcoords="offset points", fontsize=11, ha="center", color=MOONC, fontweight="bold")
    ax.set_xlim(0, 360)
    ax.set_ylim(-20, 84)
    c = L["comp"] if not south else L["comp"]
    ax.set_xticks([0, 90, 180, 270, 360])
    ax.set_xticklabels([c[0], c[1], c[2], c[3], c[0]], fontsize=12)
    ax.tick_params(labelsize=11, length=2)
    ax.set_yticks([-18, -12, -6, 0, 20, 40, 60, 80])
    ax.grid(color="0.8", lw=0.4)
    ax.set_ylabel(L["alt"], fontsize=11)
    ax.set_xlabel(L["altaz_x"], fontsize=9)
    ax.legend(loc="upper right", fontsize=9, frameon=True, framealpha=0.85)


def month_page(S, L, year, place, months, month, lat, lon, tz, foot):
    n = calendar.monthrange(year, month)[1]
    D = np.arange(1, n + 1)
    dd = [S["daily"][(month, d)] for d in D]
    g = lambda k, i=None: np.array([x[k] if i is None else x[k][i] for x in dd])
    fig = page(f"{months[month - 1].upper()}  {place.upper()}  {L['clima']}".replace("  ", " ", 0).strip(), foot)
    ys, hh = (0.72, 0.505, 0.29), 0.155

    def dax(a):
        a.set_xlim(0.4, n + 0.6)
        a.set_xticks(D[::2])
        a.tick_params(labelsize=12, length=2)
        a.grid(axis="y", color="0.8", lw=0.5)

    a = panel(fig, [0.07, ys[0], 0.37, hh], L["t_rp"])
    b = a.twinx()
    rain = g("rain")
    b.bar(D, rain, 0.7, color=RAIN, alpha=0.8)
    pm = max(10, nice(rain.max(), step=10))
    b.set_ylim(0, pm * 3.5)
    b.set_yticks(np.arange(0, pm + 1, 10 if pm <= 40 else 20))
    b.tick_params(labelsize=10.5, length=2)
    a.set_zorder(b.get_zorder() + 1)
    a.patch.set_visible(False)
    a.fill_between(D, g("tmax", 0), g("tmax", 2), color=TMAX, alpha=0.18)
    a.fill_between(D, g("tmin", 0), g("tmin", 2), color=TMIN, alpha=0.18)
    a.plot(D, g("tmax", 1), color=TMAX, lw=1.8, label=L["tmax_d"])
    a.plot(D, g("tmin", 1), color=TMIN, lw=1.8, label=L["tmin_d"])
    a.set_ylim(nice(g("tmin", 0).min(), False, 5) - 2, nice(g("tmax", 2).max(), True, 5) + 5)
    a.legend(loc="upper right", fontsize=9, frameon=False)
    dax(a)

    a = panel(fig, [0.07, ys[1], 0.37, hh], L["hc"])
    cl, ov = g("clear"), g("over")
    a.bar(D, cl, 0.8, color=CLEAR, alpha=0.6, label=L["clear"])
    a.bar(D, 100 - cl - ov, 0.8, bottom=cl, color=PART, alpha=0.6, label=L["part"])
    a.bar(D, ov, 0.8, bottom=100 - ov, color=OVER, alpha=0.6, label=L["over"])
    a.fill_between(D, g("rhn"), g("rh"), color=RH, alpha=0.25)
    a.plot(D, g("rh"), color=RH, lw=2, label=L["rhm"])
    a.plot(D, g("rhn"), "--", color=RH, lw=1.6, label=L["rhn"])
    a.set_ylim(0, 140)
    a.set_yticks(range(0, 101, 20))
    a.set_ylabel("%", fontsize=12)
    a.legend(loc="upper center", fontsize=9, frameon=True, framealpha=0.85, ncol=2)
    dax(a)

    a = panel(fig, [0.07, ys[2], 0.37, hh], L["wind"])
    a.fill_between(D, g("ws", 0), g("ws", 2), color=WIND, alpha=0.2, label=L["wspd_d"])
    a.plot(D, g("ws", 1), color=WIND, lw=2, label=L["wmed"])
    a.set_ylim(0, nice(g("ws", 2).max() * 1.6, step=1))
    a.set_ylabel("m/s", fontsize=12)
    b = a.twinx()
    b.plot(D, g("gu"), ":", color=INK, lw=1.4, label=L["gust"])
    b.set_ylim(0, max(10, nice(g("gu").max() * 1.6, step=10)))
    b.tick_params(labelsize=12, length=2)
    h1, l1 = a.get_legend_handles_labels()
    h2, l2 = b.get_legend_handles_labels()
    a.legend(h1 + h2, l1 + l2, loc="upper center", fontsize=9, frameon=True, framealpha=0.85, ncol=2)
    dax(a)
    a.set_xlabel(L["dom"], fontsize=10.5)

    fig.text(0.07, 0.895, L["daily"], fontsize=13.5, fontweight="bold")
    for half, x0 in ((0, 0.52), (1, 0.75)):
        a_, b_ = (1, 15) if half == 0 else (16, n)
        d_ref = 8 if half == 0 else 23
        sh = sun_hours(lat, lon, tz, year, month, min(d_ref, n))
        hourly_set(fig, x0, 0.18, ys, hh, S["hourly"][(month, half)], sh, L)
        fig.text(x0, 0.895, L["hourly"].format(a=a_, b=b_), fontsize=13.5, fontweight="bold")
    fig.text(0.93, 0.255, L["note_h"], fontsize=9, ha="right", va="top", linespacing=1.5)
    fig.text(0.07, 0.215, L["rose"], fontsize=12, fontweight="bold")
    r = fig.add_axes([0.075, 0.03, 0.17, 0.16], projection="polar")
    rose_plot(r, S["rose"][month], L["comp"])
    a = panel(fig, [0.35, 0.055, 0.58, 0.14], L["altaz"].format(s="1, 15"))
    altaz(a, lat, lon, tz, year, month, [1, 15], L)
    return fig


def brk(a):
    a = a.copy()
    a[np.where(np.abs(np.diff(a)) > 12)[0] + 1] = np.nan
    return a


def sky_page(L, year, place, lat, lon, tz, months, foot):
    n = 366 if calendar.isleap(year) else 365
    std = std_offset(tz, year)
    starts = [ephem.Date(datetime(year, 1, 1) + timedelta(days=i, hours=12) - std) for i in range(n)]
    obs = ephem.Observer()
    obs.lat, obs.lon, obs.elevation, obs.pressure, obs.horizon = str(lat), str(lon), 0, 0, "-0:34"
    sun = ephem.Sun()
    bodies = (ephem.Venus(), ephem.Mars(), ephem.Jupiter())

    def evt(f, b, s):
        try:
            return 12 + (f(b, start=s, use_center=True) - s) * 24
        except (ephem.AlwaysUpError, ephem.NeverUpError):
            return np.nan

    sets, rises = {}, {}
    for h in ("-0:34", "-6", "-12", "-18"):
        obs.horizon = h
        sets[h] = np.array([evt(obs.next_setting, sun, s) for s in starts])
        rises[h] = np.array([evt(obs.next_rising, sun, s) for s in starts])
    obs.horizon = "-0:34"
    pr = [np.array([evt(obs.next_rising, b, s) for s in starts]) for b in bodies]
    ps = [np.array([evt(obs.next_setting, b, s) for s in starts]) for b in bodies]
    vis = [np.zeros(n, bool) for _ in bodies]
    o2 = ephem.Observer()
    o2.lat, o2.lon, o2.elevation, o2.pressure, o2.horizon = str(lat), str(lon), 0, 0, "0"
    grid = np.arange(96) / 96
    for d in range(n):
        sa = np.empty(96)
        pa = [np.empty(96) for _ in bodies]
        for j, gg in enumerate(grid):
            o2.date = starts[d] + gg
            sun.compute(o2)
            sa[j] = sun.alt
            for k, b in enumerate(bodies):
                b.compute(o2)
                pa[k][j] = b.alt
        for k in range(3):
            vis[k][d] = np.any((pa[k] > np.radians(-0.567)) & (sa < np.radians(-6)))

    fig = page(f"{L['cielo']} {year}  {place.upper()}".strip(), foot)
    fig.text(0.03, 0.940, L["sky_sub"].format(off=fmt_off(std)), fontsize=11, va="top", color=INK)
    ax = fig.add_axes([0.11, 0.035, 0.78, 0.80])
    yy = np.arange(n) + 0.5
    ax.set_xlim(12, 36)
    ax.set_ylim(n, 0)
    ax.set_facecolor((1.0, 0.96, 0.78))
    cols = {"-0:34": (0.62, 0.70, 0.88), "-6": (0.36, 0.45, 0.72), "-12": (0.18, 0.24, 0.50), "-18": (0.05, 0.07, 0.22)}
    for h in cols:
        ax.fill_betweenx(yy, sets[h], rises[h], color=cols[h], lw=0)
    halo = lambda lw, c="white": [pe.withStroke(linewidth=lw + 2.4, foreground=c)]
    ax.plot(rises["-0:34"], yy, color=(1, 0.80, 0.1), lw=1.8, path_effects=halo(1.8, "black"))
    ax.plot(sets["-0:34"], yy, color=(1, 0.80, 0.1), lw=1.8, ls="--", path_effects=halo(1.8, "black"))
    pc = ((0.85, 0.0, 0.70), (0.95, 0.10, 0.05), (0.0, 0.70, 0.35))
    mk = np.arange(15, n, 30)
    for k in range(3):
        for a, ls, m_ in ((pr[k], "-", "^"), (ps[k], "--", "v")):
            ax.plot(brk(a), yy, color=pc[k], lw=1.1, ls=ls, path_effects=halo(1.1))
            ax.plot(brk(np.where(vis[k], a, np.nan)), yy, color=pc[k], lw=3.2, ls=ls, path_effects=halo(3.2))
            ok = mk[~np.isnan(a[mk])]
            ax.plot(a[ok], yy[ok], m_, color=pc[k], ms=8, mec="white", mew=1.2, ls="none")
    ax.set_xticks(range(12, 37, 3))
    ax.set_xticklabels([f"{h % 24:02d}" for h in range(12, 37, 3)], fontsize=12)
    ax.tick_params(top=True, labeltop=True, labelsize=12, length=3)
    ax.grid(axis="x", color="white", alpha=0.25, lw=0.6)
    mst = [(date(year, m, 1) - date(year, 1, 1)).days for m in range(1, 13)] + [n]
    mid = [(mst[i] + mst[i + 1]) / 2 for i in range(12)]
    ax.set_yticks(mid)
    ax.set_yticklabels(months, fontsize=13)
    for v in mst[1:-1]:
        ax.axhline(v, color="white", alpha=0.35, lw=0.7)
    ax2 = ax.twinx()
    ax2.set_ylim(n, 0)
    ax2.set_yticks(mid)
    ax2.set_yticklabels(months, fontsize=13)
    ax2.tick_params(length=0)
    hs = [Patch(fc=(1.0, 0.96, 0.78), ec="0.5", label=L["day"]), Patch(fc=cols["-0:34"], label=L["civil"]), Patch(fc=cols["-6"], label=L["naut"]),
          Patch(fc=cols["-12"], label=L["astro"]), Patch(fc=cols["-18"], label=L["night"])]
    hs += [Line2D([], [], color=pc[k], lw=3, path_effects=halo(3), label=L["pl"][k]) for k in range(3)]
    hs += [Line2D([], [], color="0.3", lw=1.5, ls="-", marker="^", ms=7, label=L["rises"]), Line2D([], [], color="0.3", lw=1.5, ls="--", marker="v", ms=7, label=L["sets"]),
           Line2D([], [], color="0.3", lw=3.2, label=L["thick"])]
    fig.legend(handles=hs, loc="upper center", bbox_to_anchor=(0.5, 0.905), ncol=4, fontsize=10, frameon=False, handlelength=2.4, columnspacing=1.4)
    return fig


def build(out, year, lat, lon, tzname, place, lang, months, cache=None, H=None, no_sky=False):
    L = CL.get(lang, CL["en"])
    tz = ZoneInfo(tzname)
    if H is None and cache:
        H = hourly_frame(cache, tz)
    S = load_stats(H) if H is not None else None
    pages = []
    with PdfPages(out) as pdf:
        def add(key, fig):
            pdf.savefig(fig)
            plt.close(fig)
            pages.append(key)

        foot = L["src"].format(a=S["ref"][0], b=S["ref"][1], la=S["grid"][0], lo=S["grid"][1]) if S else None
        if S:
            add("annual", annual_page(S, L, year, place, months, foot))
        if not no_sky:
            add("sky", sky_page(L, year, place, lat, lon, tz, months, None))
        if S:
            for m in range(1, 13):
                add(f"m{m}", month_page(S, L, year, place, months, m, lat, lon, tz, foot))
    return pages
