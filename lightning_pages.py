import calendar
import textwrap

import numpy as np
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages

from climate_pages import INK, ORANGE, PAPER, RED, page, panel

LL = {
    "it": dict(title="FULMINI", grid="Densità annua di fulmini nelle celle di 0,5° attorno al luogo (fulmini per km² all'anno)", month="Densità di fulmini per mese (fulmini per km²)",
               annual="Anno: {v:.1f} fulmini/km²", note="Climatologia NASA LIS/OTD (cella di 0,5°, circa 40-55 km di lato). Include fulmini nube-nube e nube-suolo, corretti per l'efficienza di rilevamento.",
               nomonth="Climatologia mensile non fornita.", src="Dati: NASA LIS/OTD (GHRC DAAC), climatologia ad alta risoluzione."),
    "en": dict(title="LIGHTNING", grid="Annual lightning density in the 0.5° cells around the place (flashes per km² per year)", month="Lightning density per month (flashes per km²)",
               annual="Year: {v:.1f} flashes/km²", note="NASA LIS/OTD climatology (0.5° cell, about 40-55 km wide). Includes intracloud and cloud-to-ground flashes, corrected for detection efficiency.",
               nomonth="Monthly climatology not provided.", src="Data: NASA LIS/OTD (GHRC DAAC), high resolution climatology."),
}


def lightning_page(Z, L, year, place, ab):
    fig = page(f"{L['title']} {year}  {place.upper()}".strip(), L["src"])
    g = Z["annual_grid"]
    fig.text(0.03, 0.940, textwrap.fill(L["note"], 120), fontsize=11, va="top")
    a = fig.add_axes([0.10, 0.45, 0.50, 0.42], facecolor=PAPER)
    im = a.imshow(g[::-1], cmap="YlOrRd", vmin=0)
    ci, cj = (g.shape[0] - 1) // 2, (g.shape[1] - 1) // 2
    for i in range(g.shape[0]):
        for j in range(g.shape[1]):
            if not np.isnan(g[i, j]):
                a.text(j, g.shape[0] - 1 - i, f"{g[i, j]:.1f}", ha="center", va="center", fontsize=13, fontweight="bold" if (i, j) == (ci, cj) else "normal")
    a.add_patch(plt.Rectangle((cj - 0.5, g.shape[0] - 1 - ci - 0.5), 1, 1, fc="none", ec=INK, lw=3))
    a.set_xticks([])
    a.set_yticks([])
    a.set_title(L["grid"], loc="left", fontsize=11.5, fontweight="bold")
    fig.colorbar(im, ax=a, fraction=0.046, pad=0.03)
    v = g[ci, cj]
    fig.text(0.64, 0.80, L["annual"].format(v=v), fontsize=20, fontweight="bold", color=RED)

    b = panel(fig, [0.07, 0.08, 0.86, 0.30], L["month"])
    if "monthly" in Z.files and len(Z["monthly"]) == 12:
        m = Z["monthly"]
        un = str(Z["monthly_units"]).lower()
        days = np.array([calendar.monthrange(year, k)[1] for k in range(1, 13)])
        mm = m * days if "day" in un else m
        b.bar(range(1, 13), mm, 0.6, color=ORANGE)
        b.set_xticks(range(1, 13))
        b.set_xticklabels(ab, fontsize=11)
        b.grid(axis="y", color="0.85", lw=0.5)
    else:
        b.text(0.5, 0.5, L["nomonth"], transform=b.transAxes, ha="center", fontsize=12)
        b.set_xticks([])
        b.set_yticks([])
    return fig


def build_lightning(out, path, year, place, lang, months):
    L = LL.get(lang, LL["en"])
    Z = np.load(path)
    with PdfPages(out) as pdf:
        fig = lightning_page(Z, L, year, place, [m[:3] for m in months])
        pdf.savefig(fig)
        plt.close(fig)
    return ["lightning"]
