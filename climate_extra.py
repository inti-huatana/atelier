import calendar
from datetime import date, timedelta

import matplotlib.pyplot as plt
import numpy as np

from climate_pages import CLEAR, INK, ORANGE, PAPER, RAIN, RED, TMAX, TMIN, WIND, nice, page, panel

THR = dict(frost=0.0, hard=-5.0, gdd=10.0, chill=(0.0, 7.2), wet=1.0, heavy=10.0, vheavy=20.0, hot=30.0, tropical=20.0, ice=0.0)
MONTHS_CHILL = (10, 11, 12, 1, 2, 3)
GREEN, BROWN = (0.25, 0.55, 0.30), (0.60, 0.40, 0.20)

CE = {
    "it": dict(
        frost_t="GELO, NEVE E COLTURE", fp="Probabilità di gelo per data", fp1="minima <0 °C", fp2="minima ≤-5 °C", ff="Prima e ultima gelata", last="ultima", first="prima",
        mediana="mediana", gdd="Gradi giorno di crescita cumulati (base 10 °C)", chill="Ore di freddo (0-7,2 °C) per mese", snow="Neve al suolo (ERA5-Land)", snowd="giorni con ≥1 cm", snowm="profondità massima, 90° perc. (cm)",
        nofrost="nessuna gelata", season="stagione senza gelo", gdd_tot="Totale annuo: mediana {m:.0f}",
        water_t="ACQUA", dry="Giorni asciutti consecutivi più lunghi nel mese (<1 mm)", dry_m="media", dry_p="90° percentile", heavy="Giorni di pioggia forte", h10="≥10 mm", h20="≥20 mm",
        bal="Bilancio pioggia meno evapotraspirazione (mm al mese)", p="pioggia", et="evapotraspirazione ET0", diff="differenza", yr_p="Anno: pioggia {p:.0f} mm, ET0 {e:.0f} mm, bilancio {d:+.0f} mm",
        energy_t="ENERGIA E CASA", hddcdd="Gradi giorno di riscaldamento e raffrescamento (Eurostat)", hdd="riscaldamento (18/15 °C)", cdd="raffrescamento (21/24 °C)", yr_hdd="Anno: HDD {h:.0f}, CDD {c:.0f}",
        rad="Irraggiamento solare medio giornaliero e ore di sole", rad_l="irraggiamento (kWh/m² al giorno; baffi: 10°-90°)", sun_l="ore di sole al giorno", yr_rad="Anno: {r:.0f} kWh/m²",
        use_t="GIORNI UTILI PER DATA", use_sub="Probabilità (%) che il giorno soddisfi le condizioni, periodo di riferimento, finestra di ±7 giorni",
        names=("Giorni gradevoli", "Edilizia: giorni lavorabili", "Agricoltura: lavori di campo", "Allevamento: assenza di stress", "Silvicoltura: utilizzazioni"),
        crit=("max 15-28 °C, min ≥5 °C, pioggia <1 mm, raffiche <10 m/s", "pioggia <1 mm, min ≥0 °C, max ≤35 °C, raffiche <10 m/s",
              "pioggia <1 mm (ieri <5 mm), suolo ≥4 °C, nessuna neve ≥1 cm", "THI massimo <72 e minima >-5 °C", "pioggia <1 mm (3 giorni prima <15 mm), raffiche <8 m/s, neve <10 cm"),
        counts="Giorni caldi, notti tropicali e giorni di ghiaccio per mese", hotd="giorni caldi (max ≥30 °C)", trop="notti tropicali (min ≥20 °C)", icd="giorni di ghiaccio (max <0 °C)",
        anom_t="ANOMALIA RECENTE", tyear="Temperatura media annua", tr="tendenza {s:+.2f} °C per decennio", refm="media {a}-{b}", tano="Anomalia di temperatura (°C)", per="{a}-{b} contro {c}-{d}",
        pano="Anomalia di pioggia (%)", hotyr="Giorni con massima ≥30 °C per anno", dd="Dati: ERA5 e ERA5-Land (Copernicus/ECMWF) tramite Open-Meteo.com.",
    ),
    "en": dict(
        frost_t="FROST, SNOW AND CROPS", fp="Frost probability by date", fp1="minimum <0 °C", fp2="minimum ≤-5 °C", ff="First and last frost", last="last", first="first",
        mediana="median", gdd="Cumulative growing degree days (base 10 °C)", chill="Chill hours (0-7.2 °C) per month", snow="Snow on the ground (ERA5-Land)", snowd="days with ≥1 cm", snowm="maximum depth, 90th pct (cm)",
        nofrost="no frost", season="frost-free season", gdd_tot="Annual total: median {m:.0f}",
        water_t="WATER", dry="Longest dry spell in the month (<1 mm)", dry_m="mean", dry_p="90th percentile", heavy="Heavy rain days", h10="≥10 mm", h20="≥20 mm",
        bal="Rain minus evapotranspiration balance (mm per month)", p="rain", et="evapotranspiration ET0", diff="difference", yr_p="Year: rain {p:.0f} mm, ET0 {e:.0f} mm, balance {d:+.0f} mm",
        energy_t="ENERGY AND HOME", hddcdd="Heating and cooling degree days (Eurostat)", hdd="heating (18/15 °C)", cdd="cooling (21/24 °C)", yr_hdd="Year: HDD {h:.0f}, CDD {c:.0f}",
        rad="Mean daily solar irradiation and sunshine hours", rad_l="irradiation (kWh/m² per day; whiskers: 10°-90°)", sun_l="sunshine hours per day", yr_rad="Year: {r:.0f} kWh/m²",
        use_t="USEFUL DAYS BY DATE", use_sub="Probability (%) that the day meets the conditions, reference period, ±7-day window",
        names=("Pleasant days", "Construction: workable days", "Farming: field work", "Livestock: no stress", "Forestry: harvesting"),
        crit=("max 15-28 °C, min ≥5 °C, rain <1 mm, gusts <10 m/s", "rain <1 mm, min ≥0 °C, max ≤35 °C, gusts <10 m/s",
              "rain <1 mm (yesterday <5 mm), soil ≥4 °C, no snow ≥1 cm", "max THI <72 and minimum >-5 °C", "rain <1 mm (previous 3 days <15 mm), gusts <8 m/s, snow <10 cm"),
        counts="Hot days, tropical nights and ice days per month", hotd="hot days (max ≥30 °C)", trop="tropical nights (min ≥20 °C)", icd="ice days (max <0 °C)",
        anom_t="RECENT ANOMALY", tyear="Mean annual temperature", tr="trend {s:+.2f} °C per decade", refm="mean {a}-{b}", tano="Temperature anomaly (°C)", per="{a}-{b} vs {c}-{d}",
        pano="Rain anomaly (%)", hotyr="Days with maximum ≥30 °C per year", dd="Data: ERA5 and ERA5-Land (Copernicus/ECMWF) via Open-Meteo.com.",
    ),
}


def daily_frame(H):
    st = np.concatenate([[0], np.flatnonzero(np.diff(H["dday"])) + 1])
    cnt = np.diff(np.append(st, len(H["T"])))
    keep = (cnt >= 23) & (cnt <= 25)
    z = lambda a: np.nan_to_num(a)
    r = lambda f, a: f.reduceat(a, st)[keep]
    T, RHh = H["T"], H["RH"]
    thi = (1.8 * T + 32) - (0.55 - 0.0055 * RHh) * (1.8 * T - 26)
    h = np.arange(len(T))
    d = dict(y=H["year"][st][keep], m=H["month"][st][keep], d=H["day"][st][keep], tmax=r(np.maximum, T), tmin=r(np.minimum, T), tmean=r(np.add, T) / cnt[keep],
             pr=r(np.add, z(H["P"])), gu=r(np.maximum, H["G"]), thi=r(np.maximum, thi))
    if "SW" in H:
        d["rad"] = r(np.add, z(H["SW"])) / 1000
        d["sun"] = r(np.add, z(H["SUN"])) / 3600
        d["et0"] = r(np.add, z(H["ET"]))
        d["soil"] = r(np.add, z(H["SOIL"])) / cnt[keep]
    if "SD" in H:
        d["sd"] = r(np.fmax, H["SD"])
    return d


def wprob(b, rd, idx, w=7):
    num = np.bincount(idx[rd & b], minlength=366).astype(float)
    den = np.bincount(idx[rd], minlength=366).astype(float)
    k = np.ones(2 * w + 1)
    f = lambda a: np.convolve(np.r_[a[-w:], a, a[:w]], k, "valid")
    return f(num) / np.maximum(f(den), 1) * 100


def longest_run(b):
    if not b.any():
        return 0
    x = np.r_[0, b.astype(int), 0]
    d = np.diff(x)
    return int((np.flatnonzero(d == -1) - np.flatnonzero(d == 1)).max())


def extra_stats(H, ref=(1991, 2020), recent=(2016, 2025)):
    d = daily_frame(H)
    y, m, dd = d["y"], d["m"], d["d"]
    rd = (y >= ref[0]) & (y <= ref[1])
    rc = (y >= recent[0]) & (y <= recent[1])
    tpl = np.array([[(date(2000, mm, k).timetuple().tm_yday - 1) if (mm >= 1 and 1 <= k <= calendar.monthrange(2000, mm)[1]) else 0 for k in range(32)] for mm in range(0, 13)])
    idx = tpl[m, dd]
    nl = np.array([[(date(2027, mm, min(k, calendar.monthrange(2027, mm)[1])) - date(2027, 1, 1)).days if mm >= 1 and k >= 1 else 0 for k in range(32)] for mm in range(0, 13)])
    doy = nl[m, dd]
    days27 = [(mm, k) for mm in range(1, 13) for k in range(1, calendar.monthrange(2027, mm)[1] + 1)]
    sel27 = np.array([tpl[mm, k] for mm, k in days27])
    ys = np.unique(y[rd])
    X = dict(ref=ref, recent=recent, d=d)

    X["frost0"] = wprob(d["tmin"] < THR["frost"], rd, idx)[sel27]
    X["frost5"] = wprob(d["tmin"] <= THR["hard"], rd, idx)[sel27]
    last, first = [], []
    for yy in ys:
        s = (y == yy) & (d["tmin"] < 0)
        spring, autumn = doy[s & (doy < 181)], doy[s & (doy >= 181)]
        if len(spring):
            last.append(spring.max())
        if len(autumn):
            first.append(autumn.min())
    X["last"] = np.percentile(last, [10, 50, 90]) if last else None
    X["first"] = np.percentile(first, [10, 50, 90]) if first else None
    mat = np.zeros((len(ys), 365))
    g = np.maximum(0, (d["tmax"] + d["tmin"]) / 2 - THR["gdd"])
    for i, yy in enumerate(ys):
        s = (y == yy) & ~((m == 2) & (dd == 29))
        mat[i, doy[s]] = g[s]
    cum = np.cumsum(mat, axis=1)
    X["gdd"] = np.percentile(cum, [10, 50, 90], axis=0)

    ymk = H["year"] * 100 + H["month"]
    u, inv = np.unique(ymk, return_inverse=True)
    ch = np.bincount(inv, weights=((H["T"] >= THR["chill"][0]) & (H["T"] <= THR["chill"][1])).astype(float))
    uy, um = u // 100, u % 100
    X["chill"] = np.array([ch[(um == mm) & (uy >= ref[0]) & (uy <= ref[1])].mean() for mm in MONTHS_CHILL])
    if "sd" in d:
        X["snow_days"] = np.array([np.mean([(d["sd"][(y == yy) & (m == mm)] >= 0.01).sum() for yy in ys]) for mm in range(1, 13)])
        X["snow_max"] = np.array([np.percentile([np.nanmax(d["sd"][(y == yy) & (m == mm)]) for yy in ys], 90) * 100 for mm in range(1, 13)])
    else:
        X["snow_days"] = X["snow_max"] = None

    per = lambda f: np.array([np.mean([f((y == yy) & (m == mm)) for yy in ys]) for mm in range(1, 13)])
    X["dry_mean"] = np.array([np.mean([longest_run(d["pr"][(y == yy) & (m == mm)] < THR["wet"]) for yy in ys]) for mm in range(1, 13)])
    X["dry_p90"] = np.array([np.percentile([longest_run(d["pr"][(y == yy) & (m == mm)] < THR["wet"]) for yy in ys], 90) for mm in range(1, 13)])
    X["h10"] = per(lambda s: (d["pr"][s] >= THR["heavy"]).sum())
    X["h20"] = per(lambda s: (d["pr"][s] >= THR["vheavy"]).sum())
    X["pr_m"] = per(lambda s: d["pr"][s].sum())
    if "et0" in d:
        X["et_m"] = per(lambda s: d["et0"][s].sum())
        X["rad_m"] = per(lambda s: d["rad"][s].mean())
        X["rad_lo"] = np.array([np.percentile([d["rad"][(y == yy) & (m == mm)].mean() for yy in ys], 10) for mm in range(1, 13)])
        X["rad_hi"] = np.array([np.percentile([d["rad"][(y == yy) & (m == mm)].mean() for yy in ys], 90) for mm in range(1, 13)])
        X["sun_m"] = per(lambda s: d["sun"][s].mean())
    hdd = np.where(d["tmean"] <= 15, 18 - d["tmean"], 0)
    cdd = np.where(d["tmean"] >= 24, d["tmean"] - 21, 0)
    X["hdd"] = per(lambda s: hdd[s].sum())
    X["cdd"] = per(lambda s: cdd[s].sum())
    X["hot"] = per(lambda s: (d["tmax"][s] >= THR["hot"]).sum())
    X["trop"] = per(lambda s: (d["tmin"][s] >= THR["tropical"]).sum())
    X["ice"] = per(lambda s: (d["tmax"][s] < THR["ice"]).sum())

    sh = lambda a, k: np.r_[np.zeros(k), a[:-k]]
    p1, p3 = sh(d["pr"], 1), sh(d["pr"], 1) + sh(d["pr"], 2) + sh(d["pr"], 3)
    sd = d.get("sd", np.zeros(len(y)))
    sdn = np.nan_to_num(sd)
    soil = d.get("soil", np.full(len(y), 10.0))
    crit = (
        (d["tmax"] >= 15) & (d["tmax"] <= 28) & (d["tmin"] >= 5) & (d["pr"] < 1) & (d["gu"] < 10),
        (d["pr"] < 1) & (d["tmin"] >= 0) & (d["tmax"] <= 35) & (d["gu"] < 10),
        (d["pr"] < 1) & (p1 < 5) & (soil >= 4) & (sdn < 0.01),
        (d["thi"] < 72) & (d["tmin"] > -5),
        (d["pr"] < 1) & (p3 < 15) & (d["gu"] < 8) & (sdn < 0.10),
    )
    X["useful"] = []
    for c in crit:
        p = wprob(c, rd, idx)
        M = np.full((12, 31), np.nan)
        for (mm, k), s in zip(days27, sel27):
            M[mm - 1, k - 1] = p[s]
        X["useful"].append(M)

    full = [yy for yy in np.unique(y) if (y == yy).sum() >= 360]
    X["years"] = np.array(full)
    X["tyear"] = np.array([d["tmean"][y == yy].mean() for yy in full])
    X["hotyear"] = np.array([(d["tmax"][y == yy] >= THR["hot"]).sum() for yy in full])
    X["tano"] = np.array([d["tmean"][(m == mm) & rc].mean() - d["tmean"][(m == mm) & rd].mean() for mm in range(1, 13)])
    ry = np.unique(y[rc])
    X["pano"] = np.array([(np.mean([d["pr"][(y == yy) & (m == mm)].sum() for yy in ry]) / np.mean([d["pr"][(y == yy) & (m == mm)].sum() for yy in ys]) - 1) * 100 for mm in range(1, 13)])
    return X


def month_ticks(ax, n=365):
    st = [(date(2027, mm, 1) - date(2027, 1, 1)).days for mm in range(1, 13)]
    ax.set_xticks([s + 15 for s in st])
    ax.set_xticklabels(ax.figure._ab, fontsize=11)
    ax.set_xticks(st + [365], minor=True)
    ax.set_xlim(0, 364)
    ax.grid(which="minor", axis="x", color="0.82", lw=0.5)
    ax.tick_params(which="minor", length=0)
    ax.grid(axis="y", color="0.85", lw=0.5)


def bars_axis(ax, ab):
    ax.set_xlim(0.4, 12.6)
    ax.set_xticks(range(1, 13))
    ax.set_xticklabels(ab, fontsize=11)
    ax.grid(axis="y", color="0.85", lw=0.5)


def fmt_doy(v, mon):
    dt = date(2027, 1, 1) + timedelta(days=int(round(v)))
    return f"{dt.day} {mon[dt.month]}"


def mk(title, foot, ab, L):
    fig = page(title, foot)
    fig._ab = ab
    return fig


def frost_page(X, L, year, place, ab, mon, foot):
    fig = mk(f"{L['frost_t']}  {place.upper()}".strip(), foot, ab, L)
    x = np.arange(365)
    a = panel(fig, [0.07, 0.70, 0.86, 0.20], L["fp"])
    a.fill_between(x, X["frost0"], color=TMIN, alpha=0.25)
    a.plot(x, X["frost0"], color=TMIN, lw=2, label=L["fp1"])
    a.plot(x, X["frost5"], color=(0.4, 0.15, 0.6), lw=2, ls="--", label=L["fp2"])
    a.set_ylim(0, 105)
    a.set_ylabel("%", fontsize=12)
    month_ticks(a)
    a.legend(loc="upper center", fontsize=10.5, ncol=2, frameon=True, framealpha=0.85)

    b = panel(fig, [0.10, 0.40, 0.37, 0.21], L["ff"])
    b.set_xlim(0, 364)
    b.set_ylim(-0.7, 1.7)
    month_ticks(b)
    b.set_yticks([0, 1])
    b.set_yticklabels([L["first"], L["last"]], fontsize=11)
    for yv, key, col in ((1, "last", TMIN), (0, "first", (0.4, 0.15, 0.6))):
        v = X[key]
        if v is None:
            b.text(182, yv, L["nofrost"], ha="center", va="center", fontsize=11)
            continue
        b.barh(yv, v[2] - v[0], left=v[0], height=0.35, color=col, alpha=0.5)
        b.plot(v[1], yv, "D", color=col, ms=9)
        xt, ha = (v[0], "left") if v[1] < 80 else ((v[2], "right") if v[1] > 285 else (v[1], "center"))
        b.text(xt, yv + 0.28, f"{fmt_doy(v[1], mon)} ({fmt_doy(v[0], mon)} - {fmt_doy(v[2], mon)})", ha=ha, fontsize=10.5)
    if X["last"] is not None and X["first"] is not None:
        b.text(182, -0.55, f"{L['season']}: {X['first'][1] - X['last'][1]:.0f}", ha="center", fontsize=10.5, fontweight="bold")

    c = panel(fig, [0.55, 0.40, 0.38, 0.21], L["gdd"])
    g = X["gdd"]
    c.fill_between(x, g[0], g[2], color=GREEN, alpha=0.25)
    c.plot(x, g[1], color=GREEN, lw=2.2)
    month_ticks(c)
    c.set_ylabel("GDD", fontsize=11)
    c.text(0.03, 0.9, L["gdd_tot"].format(m=g[1][-1]), transform=c.transAxes, fontsize=11, fontweight="bold")

    d = panel(fig, [0.07, 0.08, 0.40, 0.21], L["chill"])
    d.bar(range(6), X["chill"], 0.6, color=(0.35, 0.55, 0.8))
    d.set_xticks(range(6))
    d.set_xticklabels([ab[m - 1] for m in (10, 11, 12, 1, 2, 3)], fontsize=11)
    d.grid(axis="y", color="0.85", lw=0.5)
    d.text(0.97, 0.9, f"{X['chill'].sum():.0f}", transform=d.transAxes, ha="right", fontsize=12, fontweight="bold")

    e = panel(fig, [0.55, 0.08, 0.38, 0.21], L["snow"])
    if X["snow_days"] is not None:
        e.bar(range(1, 13), X["snow_days"], 0.6, color=(0.6, 0.75, 0.9), label=L["snowd"])
        e.set_ylabel(L["snowd"], fontsize=10)
        f = e.twinx()
        f.plot(range(1, 13), X["snow_max"], "-o", color=INK, lw=1.5, ms=4, label=L["snowm"])
        f.tick_params(labelsize=11, length=2)
        f.set_ylabel(L["snowm"], fontsize=10)
        bars_axis(e, ab)
    return fig


def water_page(X, L, year, place, ab, mon, foot):
    fig = mk(f"{L['water_t']}  {place.upper()}".strip(), foot, ab, L)
    X1 = np.arange(1, 13)
    a = panel(fig, [0.07, 0.645, 0.86, 0.265], L["dry"])
    a.bar(X1 - 0.17, X["dry_mean"], 0.34, color=BROWN, label=L["dry_m"])
    a.bar(X1 + 0.17, X["dry_p90"], 0.34, color=(0.85, 0.65, 0.4), label=L["dry_p"])
    bars_axis(a, ab)
    a.legend(loc="upper left", fontsize=10.5, frameon=False)
    a.set_ylabel("d", fontsize=12)
    b = panel(fig, [0.07, 0.345, 0.86, 0.265], L["heavy"])
    b.bar(X1 - 0.17, X["h10"], 0.34, color=RAIN, label=L["h10"])
    b.bar(X1 + 0.17, X["h20"], 0.34, color=(0.1, 0.2, 0.55), label=L["h20"])
    bars_axis(b, ab)
    b.legend(loc="upper left", fontsize=10.5, frameon=False)
    b.set_ylabel("d", fontsize=12)
    c = panel(fig, [0.07, 0.045, 0.86, 0.265], L["bal"])
    if "et_m" in X:
        dif = X["pr_m"] - X["et_m"]
        c.bar(X1, dif, 0.55, color=[RAIN if v >= 0 else ORANGE for v in dif], alpha=0.6, label=L["diff"])
        c.plot(X1, X["pr_m"], "-o", color=RAIN, lw=2, ms=4, label=L["p"])
        c.plot(X1, X["et_m"], "-o", color=ORANGE, lw=2, ms=4, label=L["et"])
        c.axhline(0, color=INK, lw=0.8)
        c.text(0.99, 0.92, L["yr_p"].format(p=X["pr_m"].sum(), e=X["et_m"].sum(), d=dif.sum()), transform=c.transAxes, ha="right", fontsize=11, fontweight="bold")
        c.legend(loc="upper left", fontsize=10.5, ncol=3, frameon=False)
    bars_axis(c, ab)
    c.set_ylabel("mm", fontsize=12)
    return fig


def energy_page(X, L, year, place, ab, mon, foot):
    fig = mk(f"{L['energy_t']}  {place.upper()}".strip(), foot, ab, L)
    X1 = np.arange(1, 13)
    a = panel(fig, [0.07, 0.54, 0.86, 0.35], L["hddcdd"])
    a.bar(X1 - 0.17, X["hdd"], 0.34, color=(0.8, 0.3, 0.2), label=L["hdd"])
    a.bar(X1 + 0.17, X["cdd"], 0.34, color=(0.2, 0.5, 0.8), label=L["cdd"])
    bars_axis(a, ab)
    a.legend(loc="upper center", fontsize=11, ncol=2, frameon=False)
    a.text(0.99, 0.92, L["yr_hdd"].format(h=X["hdd"].sum(), c=X["cdd"].sum()), transform=a.transAxes, ha="right", fontsize=11, fontweight="bold")
    b = panel(fig, [0.07, 0.09, 0.86, 0.35], L["rad"])
    if "rad_m" in X:
        b.bar(X1, X["rad_m"], 0.55, color=(0.95, 0.75, 0.2), label=L["rad_l"])
        b.errorbar(X1, X["rad_m"], yerr=[X["rad_m"] - X["rad_lo"], X["rad_hi"] - X["rad_m"]], fmt="none", ecolor=INK, capsize=3, lw=0.9)
        b.set_ylabel("kWh/m²", fontsize=12)
        c = b.twinx()
        c.plot(X1, X["sun_m"], "-o", color=INK, lw=2, ms=4, label=L["sun_l"])
        c.set_ylabel("h", fontsize=12)
        c.tick_params(labelsize=12, length=2)
        c.set_ylim(0, max(12, nice(X["sun_m"].max() * 1.3, step=2)))
        h1, l1 = b.get_legend_handles_labels()
        h2, l2 = c.get_legend_handles_labels()
        b.legend(h1 + h2, l1 + l2, loc="upper left", fontsize=11, frameon=True, framealpha=0.85)
        b.text(0.99, 0.92, L["yr_rad"].format(r=(X["rad_m"] * np.array([calendar.monthrange(2027, m)[1] for m in range(1, 13)])).sum()), transform=b.transAxes, ha="right", fontsize=11, fontweight="bold")
    bars_axis(b, ab)
    return fig


def useful_page(X, L, year, place, ab, mon, foot):
    fig = mk(f"{L['use_t']}  {place.upper()}".strip(), foot, ab, L)
    fig.text(0.03, 0.940, L["use_sub"], fontsize=11.5, va="top")
    for i, M in enumerate(X["useful"]):
        y0 = 0.805 - i * 0.135
        fig.text(0.07, y0 + 0.108, L["names"][i], fontsize=12.5, fontweight="bold")
        fig.text(0.07, y0 + 0.0915, L["crit"][i], fontsize=10, color=(0.3, 0.3, 0.3))
        ax = fig.add_axes([0.07, y0, 0.86, 0.088], facecolor=PAPER)
        ax.imshow(M, cmap="YlGn", vmin=0, vmax=100, aspect="auto")
        for r in range(12):
            for k in range(31):
                if not np.isnan(M[r, k]):
                    ax.text(k, r, f"{M[r, k]:.0f}", ha="center", va="center", fontsize=7.5, color="black" if M[r, k] < 70 else "white")
        ax.set_yticks(range(12))
        ax.set_yticklabels(ab, fontsize=9.5)
        ax.set_xticks(range(0, 31, 2))
        ax.set_xticklabels([str(k + 1) for k in range(0, 31, 2)], fontsize=9.5)
        ax.tick_params(length=0)
    c = panel(fig, [0.07, 0.045, 0.86, 0.125], L["counts"])
    X1 = np.arange(1, 13)
    c.bar(X1 - 0.27, X["hot"], 0.27, color=(0.85, 0.3, 0.2), label=L["hotd"])
    c.bar(X1, X["trop"], 0.27, color=(0.6, 0.2, 0.5), label=L["trop"])
    c.bar(X1 + 0.27, X["ice"], 0.27, color=(0.3, 0.5, 0.8), label=L["icd"])
    bars_axis(c, ab)
    c.legend(loc="upper right", fontsize=9.5, ncol=3, frameon=True, framealpha=0.85)
    return fig


def anomaly_page(X, L, year, place, ab, mon, foot):
    fig = mk(f"{L['anom_t']}  {place.upper()}".strip(), foot, ab, L)
    yrs, ty = X["years"], X["tyear"]
    r0, r1 = X["ref"]
    a = panel(fig, [0.07, 0.70, 0.86, 0.20], L["tyear"])
    a.plot(yrs, ty, "-o", color=TMAX, lw=1.8, ms=4)
    sl, ic = np.polyfit(yrs, ty, 1)
    a.plot(yrs, sl * yrs + ic, color=INK, lw=1.8, ls="--", label=L["tr"].format(s=sl * 10))
    refm = ty[(yrs >= r0) & (yrs <= r1)].mean()
    a.axhline(refm, color="0.4", lw=1.2, ls=":", label=L["refm"].format(a=r0, b=r1) + f" ({refm:.1f} °C)")
    a.legend(loc="upper left", fontsize=11, frameon=False)
    a.set_xlim(yrs.min() - 0.5, yrs.max() + 0.5)
    a.grid(axis="y", color="0.85", lw=0.5)
    a.set_ylabel("°C", fontsize=12)
    X1 = np.arange(1, 13)
    b = panel(fig, [0.07, 0.40, 0.38, 0.22], L["tano"])
    b.set_xlabel(L["per"].format(a=X["recent"][0], b=X["recent"][1], c=r0, d=r1), fontsize=11)
    b.bar(X1, X["tano"], 0.6, color=[TMAX if v >= 0 else TMIN for v in X["tano"]])
    b.axhline(0, color=INK, lw=0.8)
    bars_axis(b, ab)
    c = panel(fig, [0.57, 0.40, 0.36, 0.22], L["pano"])
    c.bar(X1, X["pano"], 0.6, color=[RAIN if v >= 0 else ORANGE for v in X["pano"]])
    c.axhline(0, color=INK, lw=0.8)
    bars_axis(c, ab)
    d = panel(fig, [0.07, 0.08, 0.86, 0.22], L["hotyr"])
    hy = X["hotyear"]
    d.bar(yrs, hy, 0.7, color=(0.85, 0.35, 0.2))
    s2, i2 = np.polyfit(yrs, hy, 1)
    d.plot(yrs, s2 * yrs + i2, color=INK, lw=1.8, ls="--", label=L["tr"].format(s=s2 * 10).replace("°C", "d"))
    d.legend(loc="upper left", fontsize=11, frameon=False)
    d.set_xlim(yrs.min() - 0.8, yrs.max() + 0.8)
    d.grid(axis="y", color="0.85", lw=0.5)
    return fig


def build_extra(out, H, year, place, lang, months):
    L = CE.get(lang, CE["en"])
    ab = [m[:3] for m in months]
    mon = {i + 1: a for i, a in enumerate(ab)}
    X = extra_stats(H)
    foot = L["dd"] + f" {X['ref'][0]}-{X['ref'][1]}."
    from matplotlib.backends.backend_pdf import PdfPages
    keys = []
    with PdfPages(out) as pdf:
        for k, f in (("frost", frost_page), ("water", water_page), ("energy", energy_page), ("useful", useful_page), ("anomaly", anomaly_page)):
            fig = f(X, L, year, place, ab, mon, foot)
            pdf.savefig(fig)
            plt.close(fig)
            keys.append(k)
    return keys
