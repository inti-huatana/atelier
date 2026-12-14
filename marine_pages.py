import numpy as np
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages

from climate_pages import INK, ORANGE, PAPER, RAIN, TMAX, WIND, nice, page, panel, rose_plot
from info_pages import fmt_dms

CM = {
    "it": dict(title="MARE", sub="Punto di mare: {la}, {lo}. Distanza del luogo dalla costa: {d:.1f} km.", sst="Temperatura del mare (media giornaliera)", mean="media", band="fascia 10°-90°", ref="20 °C",
               hs="Onde: altezza significativa massima giornaliera", med="mediana", p90="90° percentile", rough="giorni ≥1,25 m (mare molto mosso o peggio)", rough2="giorni ≥2,5 m (agitato o peggio)",
               rose="Direzione di provenienza delle onde", comp="NESO", tide="Livello del mare: escursione giornaliera (m)", tide_m="media", tide_p="90° percentile", notide="Livello del mare non disponibile.",
               src="Dati: Open-Meteo Marine API, {a}-{b}. Linea di costa: Natural Earth. Le onde e il livello sono prodotti di modello a bassa risoluzione.", pct="% dei giorni"),
    "en": dict(title="SEA", sub="Sea point: {la}, {lo}. Distance of the place from the coast: {d:.1f} km.", sst="Sea temperature (daily mean)", mean="mean", band="10°-90° band", ref="20 °C",
               hs="Waves: daily maximum significant height", med="median", p90="90th percentile", rough="days ≥1.25 m (very rough or worse)", rough2="days ≥2.5 m (rough or worse)",
               rose="Direction waves come from", comp="NESW", tide="Sea level: daily range (m)", tide_m="mean", tide_p="90th percentile", notide="Sea level not available.",
               src="Data: Open-Meteo Marine API, {a}-{b}. Coastline: Natural Earth. Waves and sea level are low-resolution model products.", pct="% of days"),
}


def marine_stats(path):
    z = np.load(path)
    t = z["time"].astype("int64").astype("datetime64[m]")
    day = t.astype("datetime64[D]")
    ud, inv = np.unique(day.astype(int), return_inverse=True)
    mon = (ud.astype("datetime64[D]").astype("datetime64[M]").astype(int) % 12) + 1
    yr = ud.astype("datetime64[D]").astype("datetime64[Y]").astype(int) + 1970
    cnt = np.bincount(inv)

    def dmean(a):
        ok = ~np.isnan(a)
        return np.bincount(inv, weights=np.where(ok, a, 0)) / np.maximum(np.bincount(inv, weights=ok), 1)

    def dmax(a):
        out = np.full(len(ud), np.nan)
        for i in np.flatnonzero(np.bincount(inv, weights=~np.isnan(a)) > 0):
            out[i] = np.nanmax(a[inv == i])
        return out

    M = dict(years=(int(yr.min()), int(yr.max())), grid=z["grid"], coast_km=float(z["coast_km"]))
    sst = dmean(z["sea_surface_temperature"]) if "sea_surface_temperature" in z.files else None
    if sst is not None and not np.all(np.isnan(sst)):
        M["sst"] = np.array([np.nanmean(sst[mon == m]) for m in range(1, 13)])
        M["sst_lo"] = np.array([np.nanpercentile(sst[mon == m], 10) for m in range(1, 13)])
        M["sst_hi"] = np.array([np.nanpercentile(sst[mon == m], 90) for m in range(1, 13)])
    if "wave_height" in z.files and not np.all(np.isnan(z["wave_height"])):
        hs = dmax(z["wave_height"])
        M["hs_med"] = np.array([np.nanmedian(hs[mon == m]) for m in range(1, 13)])
        M["hs_p90"] = np.array([np.nanpercentile(hs[mon == m], 90) for m in range(1, 13)])
        M["rough"] = np.array([np.nanmean(hs[mon == m] >= 1.25) * 100 for m in range(1, 13)])
        M["rough2"] = np.array([np.nanmean(hs[mon == m] >= 2.5) * 100 for m in range(1, 13)])
        if "wave_direction" in z.files:
            d, h = z["wave_direction"], z["wave_height"]
            ok = ~np.isnan(d) & ~np.isnan(h)
            sec = (((d[ok] + 11.25) % 360) // 22.5).astype(int) % 16
            cls = np.digitize(h[ok], (0.5, 1.25))
            M["rose"] = np.array([[((sec == k) & (cls == c)).sum() for k in range(16)] for c in range(3)]) / ok.sum() * 100
    if "sea_level_height_msl" in z.files and not np.all(np.isnan(z["sea_level_height_msl"])):
        lv = z["sea_level_height_msl"]
        mx = np.full(len(ud), np.nan)
        mn = np.full(len(ud), np.nan)
        for i in np.flatnonzero(np.bincount(inv, weights=~np.isnan(lv)) > 0):
            seg = lv[inv == i]
            mx[i], mn[i] = np.nanmax(seg), np.nanmin(seg)
        rg = mx - mn
        M["tide_mean"] = np.array([np.nanmean(rg[mon == m]) for m in range(1, 13)])
        M["tide_p90"] = np.array([np.nanpercentile(rg[mon == m], 90) for m in range(1, 13)])
    return M


def marine_page(M, L, year, place, ab):
    fig = page(f"{L['title']} {year}  {place.upper()}".strip(), L["src"].format(a=M["years"][0], b=M["years"][1]))
    fig.text(0.03, 0.940, L["sub"].format(la=fmt_dms(M["grid"][0], "N", "S"), lo=fmt_dms(M["grid"][1], "E", "W"), d=M["coast_km"]), fontsize=11.5, va="top")
    X = np.arange(1, 13)

    def months(a):
        a.set_xlim(0.4, 12.6)
        a.set_xticks(X)
        a.set_xticklabels(ab, fontsize=11)
        a.grid(axis="y", color="0.85", lw=0.5)

    a = panel(fig, [0.07, 0.64, 0.86, 0.25], L["sst"])
    if "sst" in M:
        a.fill_between(X, M["sst_lo"], M["sst_hi"], color=TMAX, alpha=0.2, label=L["band"])
        a.plot(X, M["sst"], "-o", color=TMAX, lw=2.2, ms=4, label=L["mean"])
        a.axhline(20, color=INK, lw=1, ls="--")
        a.text(12.55, 20, L["ref"], ha="right", va="bottom", fontsize=10.5)
        a.set_ylabel("°C", fontsize=12)
        a.legend(loc="upper left", fontsize=11, frameon=False)
    months(a)

    b = panel(fig, [0.07, 0.35, 0.86, 0.25], L["hs"])
    if "hs_med" in M:
        b.bar(X - 0.17, M["hs_med"], 0.34, color=RAIN, label=L["med"])
        b.bar(X + 0.17, M["hs_p90"], 0.34, color=(0.1, 0.2, 0.55), label=L["p90"])
        b.set_ylabel("m", fontsize=12)
        b.set_ylim(0, nice(np.nanmax(M["hs_p90"]) * 1.5, step=0.5))
        c = b.twinx()
        c.plot(X, M["rough"], "-o", color=INK, lw=1.6, ms=4, label=L["rough"])
        c.plot(X, M["rough2"], ":o", color=ORANGE, lw=1.6, ms=4, label=L["rough2"])
        c.set_ylabel(L["pct"], fontsize=11)
        c.tick_params(labelsize=12, length=2)
        h1, l1 = b.get_legend_handles_labels()
        h2, l2 = c.get_legend_handles_labels()
        b.legend(h1 + h2, l1 + l2, loc="upper left", fontsize=10, frameon=True, framealpha=0.85, ncol=2)
    months(b)

    fig.text(0.07, 0.315, L["rose"], fontsize=12.5, fontweight="bold")
    if "rose" in M:
        r = fig.add_axes([0.08, 0.04, 0.26, 0.26], projection="polar")
        rose_plot(r, M["rose"], L["comp"])

    d = panel(fig, [0.47, 0.06, 0.46, 0.24], L["tide"])
    if "tide_mean" in M:
        d.bar(X - 0.17, M["tide_mean"], 0.34, color=(0.35, 0.55, 0.8), label=L["tide_m"])
        d.bar(X + 0.17, M["tide_p90"], 0.34, color=(0.1, 0.25, 0.5), label=L["tide_p"])
        d.set_ylim(0, np.nanmax(M["tide_p90"]) * 1.4)
        d.legend(loc="upper left", fontsize=10.5, frameon=False)
        months(d)
    else:
        d.text(0.5, 0.5, L["notide"], transform=d.transAxes, ha="center", fontsize=12)
        d.set_xticks([])
        d.set_yticks([])
    return fig


def build_marine(out, path, year, place, lang, months):
    L = CM.get(lang, CM["en"])
    M = marine_stats(path)
    with PdfPages(out) as pdf:
        fig = marine_page(M, L, year, place, [m[:3] for m in months])
        pdf.savefig(fig)
        plt.close(fig)
    return ["marine"]
