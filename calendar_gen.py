#!/usr/bin/env python3
import argparse
import calendar
import re
import sys
import tempfile
from datetime import date, datetime, timedelta, timezone
from math import cos, pi, sin
from pathlib import Path
from zoneinfo import ZoneInfo

import ephem
import holidays
from babel import Locale
from babel.dates import get_day_names, get_month_names
from reportlab.lib.units import mm
from reportlab.lib.utils import simpleSplit
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas
from timezonefinder import TimezoneFinder

PAGE_W, PAGE_H = 297 * mm, 420 * mm
PINK = (0.957, 0.737, 0.737)
RED = (0.79, 0.11, 0.17)
PAPER = (0.96, 0.97, 0.97)
INK = (0.12, 0.10, 0.09)
GREY = (0.62, 0.62, 0.62)
WHITE = (1, 1, 1)
HOL_BG = (0.98, 0.82, 0.82)
SAT_BG = (0.99, 0.91, 0.91)
BR_BG = (1.0, 0.95, 0.78)

M = 8 * mm
LX, LW = M, 88 * mm
RX, RW = 100 * mm, 189 * mm
COLW = 92 * mm
GAP = RW - 2 * COLW
BAN_H = 22 * mm
GRID_TOP = PAGE_H - M - BAN_H - 4 * mm
GRID_BOT = M
RH = (GRID_TOP - GRID_BOT) / 16

REG, BOLD = "Serif", "Serif-Bold"

# note, sun, moon, sunrise, sunset, day, week
LABELS = {
    "it": ("NOTE", "IL SOLE", "LA LUNA", "Sorge", "Tramonto", "Giorno", "Sett."),
    "en": ("NOTES", "THE SUN", "THE MOON", "Rise", "Set", "Day", "Wk"),
    "fr": ("NOTES", "LE SOLEIL", "LA LUNE", "Lever", "Coucher", "Jour", "Sem."),
    "es": ("NOTAS", "EL SOL", "LA LUNA", "Salida", "Puesta", "Día", "Sem."),
    "pt": ("NOTAS", "O SOL", "A LUA", "Nascer", "Pôr", "Dia", "Sem."),
    "ro": ("NOTE", "SOARELE", "LUNA", "Răsărit", "Apus", "Ziua", "Săpt."),
    "nl": ("NOTITIES", "DE ZON", "DE MAAN", "Opkomst", "Ondergang", "Dag", "Wk"),
    "cs": ("POZNÁMKY", "SLUNCE", "MĚSÍC", "Východ", "Západ", "Den", "Týd."),
    "sk": ("POZNÁMKY", "SLNKO", "MESIAC", "Východ", "Západ", "Deň", "Týž."),
    "sl": ("ZAPISKI", "SONCE", "LUNA", "Vzhod", "Zahod", "Dan", "Ted."),
    "hr": ("BILJEŠKE", "SUNCE", "MJESEC", "Izlazak", "Zalazak", "Dan", "Tj."),
    "sq": ("SHËNIME", "DIELLI", "HËNA", "Lindja", "Perëndimi", "Dita", "Java"),
    "bg": ("БЕЛЕЖКИ", "СЛЪНЦЕ", "ЛУНА", "Изгрев", "Залез", "Ден", "Седм."),
    "el": ("ΣΗΜΕΙΩΣΕΙΣ", "ΗΛΙΟΣ", "ΣΕΛΗΝΗ", "Ανατολή", "Δύση", "Ημέρα", "Εβδ."),
    "tr": ("NOTLAR", "GÜNEŞ", "AY", "Doğuş", "Batış", "Gün", "Hf."),
    "uk": ("НОТАТКИ", "СОНЦЕ", "МІСЯЦЬ", "Схід", "Захід", "День", "Тиж."),
    "fi": ("MUISTIINPANOT", "AURINKO", "KUU", "Nousu", "Lasku", "Päivä", "Vk"),
    "hu": ("JEGYZETEK", "NAP", "HOLD", "Napkelte", "Napnyugta", "Nap", "Hét"),
    "sv": ("ANTECKNINGAR", "SOLEN", "MÅNEN", "Uppgång", "Nedgång", "Dag", "V."),
    "no": ("NOTATER", "SOLEN", "MÅNEN", "Soloppgang", "Solnedgang", "Dag", "Uke"),
    "da": ("NOTER", "SOLEN", "MÅNEN", "Opgang", "Nedgang", "Dag", "Uge"),
    "pl": ("NOTATKI", "SŁOŃCE", "KSIĘŻYC", "Wschód", "Zachód", "Dzień", "Tyg."),
    "et": ("MÄRKMED", "PÄIKE", "KUU", "Tõus", "Loojang", "Päev", "Näd."),
    "lt": ("PASTABOS", "SAULĖ", "MĖNULIS", "Patekėjimas", "Nusileidimas", "Diena", "Sav."),
    "lv": ("PIEZĪMES", "SAULE", "MĒNESS", "Saullēkts", "Saulriets", "Diena", "Ned."),
    "is": ("ATHUGASEMDIR", "SÓLIN", "TUNGLIÐ", "Sólris", "Sólsetur", "Dagur", "Vika"),
    "ga": ("NÓTAÍ", "AN GHRIAN", "AN GHEALACH", "Éirí", "Luí", "Lá", "Seacht."),
    "sr": ("БЕЛЕШКЕ", "СУНЦЕ", "МЕСЕЦ", "Излазак", "Залазак", "Дан", "Нед."),
}

SAINT_FRANCIS = {"it": "San Francesco d'Assisi, patrono d'Italia"}

# clock change, clock minus true solar time, spring equinox, summer solstice, autumn equinox, winter solstice
XL = {
    "it": ("Cambio ora", "Ora del fuso meno ora solare vera", "Equinozio di primavera", "Solstizio d'estate", "Equinozio d'autunno", "Solstizio d'inverno"),
    "en": ("Clock change", "Clock time minus true solar time", "Spring equinox", "Summer solstice", "Autumn equinox", "Winter solstice"),
    "fr": ("Changement d'heure", "Heure légale moins heure solaire vraie", "Équinoxe de printemps", "Solstice d'été", "Équinoxe d'automne", "Solstice d'hiver"),
    "es": ("Cambio de hora", "Hora oficial menos hora solar verdadera", "Equinoccio de primavera", "Solsticio de verano", "Equinoccio de otoño", "Solsticio de invierno"),
    "pt": ("Mudança de hora", "Hora legal menos hora solar verdadeira", "Equinócio de primavera", "Solstício de verão", "Equinócio de outono", "Solstício de inverno"),
    "ro": ("Schimbarea orei", "Ora oficială minus ora solară adevărată", "Echinocțiul de primăvară", "Solstițiul de vară", "Echinocțiul de toamnă", "Solstițiul de iarnă"),
    "nl": ("Tijdwisseling", "Kloktijd min ware zonnetijd", "Lente-equinox", "Zomerzonnewende", "Herfst-equinox", "Winterzonnewende"),
    "cs": ("Změna času", "Pásmový čas minus pravý sluneční čas", "Jarní rovnodennost", "Letní slunovrat", "Podzimní rovnodennost", "Zimní slunovrat"),
    "sk": ("Zmena času", "Pásmový čas mínus pravý slnečný čas", "Jarná rovnodennosť", "Letný slnovrat", "Jesenná rovnodennosť", "Zimný slnovrat"),
    "sl": ("Sprememba ure", "Uradni čas minus pravi sončni čas", "Pomladno enakonočje", "Poletni sončev obrat", "Jesensko enakonočje", "Zimski sončev obrat"),
    "hr": ("Promjena vremena", "Zonsko vrijeme minus pravo sunčevo vrijeme", "Proljetni ekvinocij", "Ljetni solsticij", "Jesenski ekvinocij", "Zimski solsticij"),
    "sq": ("Ndryshimi i orës", "Ora zyrtare minus ora diellore e vërtetë", "Barazimi pranveror", "Solstici veror", "Barazimi vjeshtor", "Solstici dimëror"),
    "bg": ("Смяна на часа", "Официално време минус истинско слънчево време", "Пролетно равноденствие", "Лятно слънцестоене", "Есенно равноденствие", "Зимно слънцестоене"),
    "el": ("Αλλαγή ώρας", "Επίσημη ώρα μείον πραγματική ηλιακή ώρα", "Εαρινή ισημερία", "Θερινό ηλιοστάσιο", "Φθινοπωρινή ισημερία", "Χειμερινό ηλιοστάσιο"),
    "tr": ("Saat değişimi", "Resmî saat eksi gerçek güneş saati", "İlkbahar ekinoksu", "Yaz gündönümü", "Sonbahar ekinoksu", "Kış gündönümü"),
    "uk": ("Перехід годинника", "Поясний час мінус справжній сонячний час", "Весняне рівнодення", "Літнє сонцестояння", "Осіннє рівнодення", "Зимове сонцестояння"),
    "fi": ("Kellonajan muutos", "Kellonaika miinus todellinen aurinkoaika", "Kevätpäiväntasaus", "Kesäpäivänseisaus", "Syyspäiväntasaus", "Talvipäivänseisaus"),
    "hu": ("Óraátállítás", "Zónaidő mínusz valódi napidő", "Tavaszi napéjegyenlőség", "Nyári napforduló", "Őszi napéjegyenlőség", "Téli napforduló"),
    "sv": ("Tidsomställning", "Klocktid minus verklig soltid", "Vårdagjämning", "Sommarsolstånd", "Höstdagjämning", "Vintersolstånd"),
    "no": ("Tidsendring", "Klokketid minus sann soltid", "Vårjevndøgn", "Sommersolverv", "Høstjevndøgn", "Vintersolverv"),
    "da": ("Tidsskift", "Klokkeslæt minus sand soltid", "Forårsjævndøgn", "Sommersolhverv", "Efterårsjævndøgn", "Vintersolhverv"),
    "pl": ("Zmiana czasu", "Czas urzędowy minus prawdziwy czas słoneczny", "Równonoc wiosenna", "Przesilenie letnie", "Równonoc jesienna", "Przesilenie zimowe"),
    "et": ("Kellakeeramine", "Kellaaeg miinus tõeline päikeseaeg", "Kevadine pööripäev", "Suvine pööripäev", "Sügisene pööripäev", "Talvine pööripäev"),
    "lt": ("Laiko keitimas", "Zoninis laikas minus tikrasis saulės laikas", "Pavasario lygiadienis", "Vasaros saulėgrįža", "Rudens lygiadienis", "Žiemos saulėgrįža"),
    "lv": ("Laika maiņa", "Joslas laiks mīnus patiesais Saules laiks", "Pavasara ekvinokcija", "Vasaras saulgrieži", "Rudens ekvinokcija", "Ziemas saulgrieži"),
    "is": ("Klukkubreyting", "Klukkutími að frádregnum sönnum sóltíma", "Vorjafndægur", "Sumarsólstöður", "Haustjafndægur", "Vetrarsólstöður"),
    "ga": ("Athrú ama", "Am an chloig lúide fíor-am na gréine", "Cothrom an Earraigh", "Grianstad an tSamhraidh", "Cothrom an Fhómhair", "Grianstad an Gheimhridh"),
    "sr": ("Промена времена", "Зонско време минус право сунчево време", "Пролећна равнодневица", "Летњи солстициј", "Јесења равнодневица", "Зимски солстициј"),
}

# calendar, holidays, bridge days, days off
XL2 = {
    "it": ("Calendario", "Festività", "Ponti", "Giorni di riposo"),
    "en": ("Calendar", "Holidays", "Bridge days", "Days off"),
    "fr": ("Calendrier", "Jours fériés", "Ponts", "Jours de repos"),
    "es": ("Calendario", "Festivos", "Puentes", "Días de descanso"),
    "pt": ("Calendário", "Feriados", "Pontes", "Dias de descanso"),
    "ro": ("Calendar", "Sărbători legale", "Punți", "Zile libere"),
    "nl": ("Kalender", "Feestdagen", "Brugdagen", "Vrije dagen"),
    "cs": ("Kalendář", "Svátky", "Mosty", "Dny volna"),
    "sk": ("Kalendár", "Sviatky", "Mosty", "Dni voľna"),
    "sl": ("Koledar", "Prazniki", "Mostovi", "Dnevi počitka"),
    "hr": ("Kalendar", "Blagdani", "Mostovi", "Dani odmora"),
    "sq": ("Kalendar", "Festat", "Urat", "Ditë pushimi"),
    "bg": ("Календар", "Празници", "Мостове", "Почивни дни"),
    "el": ("Ημερολόγιο", "Αργίες", "Γέφυρες", "Ημέρες ανάπαυσης"),
    "tr": ("Takvim", "Tatiller", "Köprü günleri", "Dinlenme günleri"),
    "uk": ("Календар", "Свята", "Мости", "Вихідні дні"),
    "fi": ("Kalenteri", "Pyhäpäivät", "Siltapäivät", "Vapaapäivät"),
    "hu": ("Naptár", "Ünnepnapok", "Hidak", "Pihenőnapok"),
    "sv": ("Kalender", "Helgdagar", "Klämdagar", "Lediga dagar"),
    "no": ("Kalender", "Helligdager", "Klemdager", "Fridager"),
    "da": ("Kalender", "Helligdage", "Brodage", "Fridage"),
    "pl": ("Kalendarz", "Święta", "Mostki", "Dni wolne"),
    "et": ("Kalender", "Pühad", "Sillapäevad", "Puhkepäevad"),
    "lt": ("Kalendorius", "Šventės", "Tiltai", "Laisvos dienos"),
    "lv": ("Kalendārs", "Svētki", "Tilti", "Brīvdienas"),
    "is": ("Dagatal", "Frídagar", "Brúardagar", "Hvíldardagar"),
    "ga": ("Féilire", "Laethanta saoire", "Droichid", "Laethanta scíthe"),
    "sr": ("Календар", "Празници", "Мостови", "Дани одмора"),
}

FONT_PAIRS = [
    ("LiberationSerif-Regular.ttf", "LiberationSerif-Bold.ttf"),
    ("DejaVuSerif.ttf", "DejaVuSerif-Bold.ttf"),
    ("times.ttf", "timesbd.ttf"),
    ("Times New Roman.ttf", "Times New Roman Bold.ttf"),
]
FONT_DIRS = [
    "/usr/share/fonts", "/usr/local/share/fonts", "~/.fonts", "~/.local/share/fonts",
    "/Library/Fonts", "/System/Library/Fonts/Supplemental", "~/Library/Fonts", "C:/Windows/Fonts",
]


def find_fonts(reg, bold):
    if reg:
        return reg, bold or reg
    for r, b in FONT_PAIRS:
        for d in FONT_DIRS:
            d = Path(d).expanduser()
            if not d.is_dir():
                continue
            fr, fb = next(d.rglob(r), None), next(d.rglob(b), None)
            if fr and fb:
                return str(fr), str(fb)
    sys.exit("No serif TTF font found: pass --font and --font-bold")


def up(s, lang):
    if lang == "tr":
        s = s.replace("i", "İ").replace("ı", "I")
    return s.upper()


def cap(s):
    return s[:1].upper() + s[1:]


def fit(text, font, size, max_w):
    w = pdfmetrics.stringWidth(text, font, size)
    return size if w <= max_w else size * max_w / w


def fill(c, col):
    c.setFillColorRGB(*col)


def stroke(c, col, lw):
    c.setStrokeColorRGB(*col)
    c.setLineWidth(lw)


def spaced(c, s, font, size, cs, cx, y):
    w = pdfmetrics.stringWidth(s, font, size) + cs * (len(s) - 1)
    t = c.beginText(cx - w / 2, y)
    t.setFont(font, size)
    t.setCharSpace(cs)
    t.textOut(s)
    t.setCharSpace(0)
    c.drawText(t)


def banner(c, text, x, y, w, h, cs_ratio=0.3, maxr=0.8):
    sw1 = pdfmetrics.stringWidth(text, BOLD, 1)
    s = min(maxr * h, 0.92 * w / (sw1 + cs_ratio * (len(text) - 1)))
    spaced(c, text, BOLD, s, cs_ratio * s, x + w / 2, y + (h - 0.7 * s) / 2)


def year_art(c, text, x, y, w, h, color):
    s = 0.9 * w / pdfmetrics.stringWidth(text, BOLD, 1)
    k = min(3.5, 0.78 * h / (0.72 * s))
    c.saveState()
    fill(c, color)
    c.translate(x + w / 2, y + 0.11 * h)
    c.scale(1, k)
    c.setFont(BOLD, s)
    c.drawCentredString(0, 0, text)
    c.restoreState()


def background(c):
    fill(c, PINK)
    c.rect(0, 0, PAGE_W, PAGE_H, fill=1, stroke=0)


def load_holidays(country, years, lang):
    hol = None
    for kw in ({"language": lang}, {}):
        try:
            hol = holidays.country_holidays(country, years=years, **kw)
            break
        except Exception:
            continue
    if hol is None:
        sys.exit(f"Country not supported by the holidays package: {country}")
    if country.upper() == "IT":
        for y in years:
            d = date(y, 10, 4)
            if y >= 2026 and d not in hol:
                hol[d] = SAINT_FRANCIS.get(lang, "Saint Francis of Assisi")
    return hol


def get_tz(lat, lon):
    name = TimezoneFinder().timezone_at(lng=lon, lat=lat)
    if name is None:
        h = round(lon / 15)
        name = "UTC" if h == 0 else f"Etc/GMT{-h:+d}"
    return name, ZoneInfo(name)


def fmt_off(o):
    m = int(o.total_seconds() // 60)
    return f"UTC{'+' if m >= 0 else '-'}{abs(m) // 60:02d}:{abs(m) % 60:02d}"


def tz_month(tz, year, month):
    n = calendar.monthrange(year, month)[1]
    days = [date(year, month, 1) + timedelta(days=i) for i in range(n + 1)]
    starts = [datetime(d.year, d.month, d.day, tzinfo=tz).astimezone(timezone.utc) for d in days]
    offs = [t.astimezone(tz).utcoffset() for t in starts]
    changes = []
    for i in range(n):
        if offs[i] == offs[i + 1]:
            continue
        lo, hi = 0, int((starts[i + 1] - starts[i]).total_seconds() // 60)
        while hi - lo > 1:
            k = (lo + hi) // 2
            if (starts[i] + timedelta(minutes=k)).astimezone(tz).utcoffset() == offs[i]:
                lo = k
            else:
                hi = k
        t = starts[i] + timedelta(minutes=hi)
        changes.append((t + offs[i], t + offs[i + 1], offs[i], offs[i + 1]))
    return offs[0], changes


def season_event(year, month, tz):
    s = datetime(year, month, 1, tzinfo=tz).astimezone(timezone.utc).replace(tzinfo=None) - timedelta(minutes=1)
    d = ephem.next_equinox(ephem.Date(s)) if month in (3, 9) else ephem.next_solstice(ephem.Date(s))
    return d.datetime().replace(tzinfo=timezone.utc).astimezone(tz) + timedelta(seconds=30)


def solar_diff(d, obs, tz):
    obs.date = to_utc_naive(d, tz)
    t = obs.next_transit(ephem.Sun()).datetime().replace(tzinfo=timezone.utc).astimezone(tz)
    return round((t - datetime(t.year, t.month, t.day, 12, tzinfo=tz)).total_seconds())


def fmt_hms(sec):
    a = abs(sec)
    return f"{'+' if sec >= 0 else '-'}{a // 3600}:{a % 3600 // 60:02d}:{a % 60:02d}"


def parse_coord(s, axis):
    s = s.strip()
    hem = re.search(r"([NSEW])\s*$", s)
    h = hem.group(1) if hem else None
    nums = [float(x) for x in re.findall(r"\d+(?:\.\d+)?", s.replace(",", "."))]
    if not 1 <= len(nums) <= 3 or (h and h not in ("NS" if axis == "lat" else "EW")):
        sys.exit(f"Invalid {axis}: {s}")
    v = sum(x / 60 ** i for i, x in enumerate(nums))
    if s.startswith("-") or h in ("S", "W"):
        v = -v
    if abs(v) > (90 if axis == "lat" else 180):
        sys.exit(f"{axis} out of range: {s}")
    return v


def fmt_dms(v, pos, neg):
    t = round(abs(v) * 3600)
    return f"{t // 3600}°{t % 3600 // 60:02d}'{t % 60:02d}\" {pos if v >= 0 else neg}"


def to_utc_naive(d, tz):
    return datetime(d.year, d.month, d.day, tzinfo=tz).astimezone(timezone.utc).replace(tzinfo=None)


def sun_times(d, obs, tz):
    start = to_utc_naive(d, tz)
    out = []
    for fn in (obs.next_rising, obs.next_setting):
        obs.date = start
        try:
            t = fn(ephem.Sun(), use_center=True).datetime().replace(tzinfo=timezone.utc).astimezone(tz)
        except (ephem.AlwaysUpError, ephem.NeverUpError):
            out.append("--")
            continue
        t += timedelta(seconds=30)
        out.append(t.strftime("%H:%M") if t.date() == d else "--")
    return out


def moon_events(year, month, tz):
    start = datetime(year, month, 1, tzinfo=tz)
    end = datetime(year + (month == 12), month % 12 + 1, 1, tzinfo=tz)
    s = start.astimezone(timezone.utc).replace(tzinfo=None) - timedelta(minutes=1)
    fns = (ephem.next_new_moon, ephem.next_first_quarter_moon, ephem.next_full_moon, ephem.next_last_quarter_moon)
    ev = []
    for k, fn in enumerate(fns):
        d = ephem.Date(s)
        while True:
            d = fn(d)
            t = d.datetime().replace(tzinfo=timezone.utc).astimezone(tz) + timedelta(seconds=30)
            if t >= end:
                break
            if t >= start:
                ev.append((t, k))
    ev.sort()
    return ev


def draw_phase(c, cx, cy, r, k, flip):
    stroke(c, INK, max(0.5, r * 0.12))
    if k == 0:
        fill(c, INK)
        c.circle(cx, cy, r, fill=1, stroke=1)
        return
    fill(c, WHITE)
    c.circle(cx, cy, r, fill=1, stroke=1)
    if k in (1, 3):
        right = (k == 1) != flip
        fill(c, INK)
        p = c.beginPath()
        p.moveTo(cx, cy + r)
        p.arcTo(cx - r, cy - r, cx + r, cy + r, 90, -180 if right else 180)
        p.close()
        c.drawPath(p, fill=1, stroke=0)
        c.circle(cx, cy, r, fill=0, stroke=1)


def draw_sun(c, cx, cy, r):
    fill(c, RED)
    stroke(c, RED, r * 0.14)
    c.circle(cx, cy, r * 0.55, fill=1, stroke=0)
    for k in range(12):
        a = k * pi / 6
        c.line(cx + r * 0.7 * cos(a), cy + r * 0.7 * sin(a), cx + r * cos(a), cy + r * sin(a))


def draw_mini(c, ctx, x, top, w, h, y, m):
    lang, hol = ctx["lang"], ctx["hol"]
    band, head = 9 * mm, 5.5 * mm
    fill(c, PAPER)
    stroke(c, INK, 1)
    c.rect(x, top - h, w, h, fill=1, stroke=1)
    fill(c, RED)
    c.rect(x, top - band, w, band, fill=1, stroke=0)
    fill(c, WHITE)
    banner(c, f"{up(ctx['months'][m], lang)} {y}", x, top - band, w, band, 0.25, 0.55)
    cw = w / 7
    rh = (h - band - head) / 6
    for r, wk in enumerate(calendar.monthcalendar(y, m)):
        for i, dd in enumerate(wk):
            if not dd:
                continue
            dt = date(y, m, dd)
            bg = HOL_BG if (i == 6 or dt in hol) else (SAT_BG if i == 5 else (BR_BG if dt in ctx["bridge_days"] else None))
            if bg:
                fill(c, bg)
                c.rect(x + cw * i, top - band - head - (r + 1) * rh, cw, rh, fill=1, stroke=0)
    stroke(c, GREY, 0.4)
    for i in range(1, 7):
        c.line(x + cw * i, top - band, x + cw * i, top - h)
    for i in range(7):
        name = ctx["wd_abbr"][i]
        fill(c, RED if i == 6 else INK)
        c.setFont(BOLD, fit(name, BOLD, 5.5, cw - 1 * mm))
        c.drawCentredString(x + cw * (i + 0.5), top - band - head + 1.6 * mm, name)
    size = min(11, rh * 0.55)
    c.setFont(BOLD, size)
    for r, wk in enumerate(calendar.monthcalendar(y, m)):
        for i, dd in enumerate(wk):
            if not dd:
                continue
            dt = date(y, m, dd)
            fill(c, RED if (i == 6 or dt in hol) else INK)
            c.drawCentredString(x + cw * (i + 0.5), top - band - head - (r + 1) * rh + (rh - 0.66 * size) / 2, str(dd))


def draw_day(c, ctx, d, x, y, w, h, phase):
    hol = ctx["hol"]
    red = d in hol or d.weekday() == 6
    bg = HOL_BG if red else (SAT_BG if d.weekday() == 5 else (BR_BG if d in ctx["bridge_days"] else None))
    if bg:
        fill(c, bg)
        c.rect(x, y, w, h, fill=1, stroke=0)
    fill(c, RED if red else INK)
    fs = 0.56 * h
    c.setFont(BOLD, fs)
    c.drawString(x + 2.5 * mm, y + h / 2 - 0.33 * fs, str(d.day))
    wx = x + 0.27 * w
    avail = x + 0.60 * w - wx - 1 * mm
    name = ctx["wd_full"][d.weekday()]
    c.setFont(BOLD, fit(name, BOLD, 0.24 * h, avail))
    c.drawString(wx, y + 0.50 * h, name)
    hn = hol.get(d)
    if hn:
        fill(c, RED)
        size = 7
        lines = simpleSplit(hn, REG, size, avail)
        while len(lines) > 2 and size > 4.5:
            size -= 0.25
            lines = simpleSplit(hn, REG, size, avail)
        c.setFont(REG, size)
        for i, ln in enumerate(lines[:2]):
            c.drawString(wx, y + 0.36 * h - i * (size + 1.2), ln)
    fill(c, INK)
    if d.isoweekday() == 1 or d.day == 1:
        n = d.isocalendar()[1]
        lab = f"{n}ª {ctx['lab'][6]}" if ctx["lang"] == "it" else f"{ctx['lab'][6]} {n}"
        c.setFont(REG, 7)
        c.drawRightString(x + w - 2 * mm, y + 0.86 * h, lab)
    stroke(c, GREY, 0.4)
    for f in (0.74, 0.58, 0.42, 0.27):
        c.line(x + 0.60 * w, y + f * h, x + w - 2 * mm, y + f * h)
    doy = d.timetuple().tm_yday
    c.setFont(BOLD, 8)
    c.drawString(x + 0.60 * w, y + 0.08 * h, f"{doy}-{ctx['year_days'] - doy}")
    if phase is not None:
        draw_phase(c, x + w - 5 * mm, y + 0.13 * h, 2.2 * mm, phase, ctx["lat"] < 0)
    stroke(c, INK, 0.8)
    c.line(x, y, x + w, y)


def draw_box(c, ctx, x, y, w, h, m, events, n):
    lab = ctx["lab"]
    days = [1, 7, 14, 21, 28]
    rows = 1 + len(days)
    sp = min(5 * mm, (h - 3 * mm) / rows)
    fs = min(8, sp * 0.72)
    top = y + h - 1.5 * mm
    draw_sun(c, x + 7 * mm, y + h / 2, 5.5 * mm)
    xs = x + 14 * mm
    xr, xt = xs + 14 * mm, xs + 27.5 * mm
    xm = x + 58 * mm

    def base(i):
        return top - (i + 1) * sp + 0.28 * sp

    fill(c, RED)
    for txt, tx, mw in ((lab[1], xs, 13.5 * mm), (lab[3], xr, 12.5 * mm), (lab[4], xt, 12.5 * mm)):
        c.setFont(BOLD, fit(txt, BOLD, fs, mw))
        c.drawString(tx, base(0), txt)
    c.setFont(BOLD, fit(lab[2], BOLD, fs, x + w - 2 * mm - xm))
    c.drawString(xm, base(0), lab[2])
    fill(c, INK)
    c.setFont(REG, fs)
    for i, d in enumerate(days, start=1):
        rise, sset = sun_times(date(ctx["year"], m, d), ctx["obs"], ctx["tz"])
        c.drawString(xs, base(i), f"{lab[5]} {d}")
        c.drawString(xr, base(i), rise)
        c.drawString(xt, base(i), sset)
    r = min(1.5 * mm, sp * 0.4)
    for i, (t, k) in enumerate(events[: rows - 1], start=1):
        draw_phase(c, xm + 2 * mm, base(i) + 0.3 * fs, r, k, ctx["lat"] < 0)
        fill(c, INK)
        c.setFont(REG, fs)
        c.drawString(xm + 6 * mm, base(i), f"{t.day:02d}")
        c.drawString(xm + 12 * mm, base(i), t.strftime("%H:%M"))


def compute_bridges(hol, year):
    def work(d):
        return d.weekday() < 5 and d not in hol

    out = []
    for h in sorted(x for x in hol if abs(x.year - year) <= 1):
        w = h.weekday()
        for step, ok, n in ((1, (2, 3), 4 - w), (-1, (1, 2), w)):
            if w not in ok:
                continue
            days = [h + timedelta(days=step * k) for k in range(1, n + 1)]
            if all(work(d) for d in days):
                out.append((h, sorted(days), step))
    return sorted(out, key=lambda b: b[1][0])


def rest_block(days, hol):
    def rest(d):
        return d.weekday() >= 5 or d in hol

    a, b = days[0], days[-1]
    while rest(a - timedelta(days=1)):
        a -= timedelta(days=1)
    while rest(b + timedelta(days=1)):
        b += timedelta(days=1)
    return (b - a).days + 1


def draw_list(c, items, x, y, w, h, ncols):
    colw = w / ncols
    per = -(-len(items) // ncols) if items else 1
    cols = [items[k * per:(k + 1) * per] for k in range(ncols)]
    fs = 10.0
    while fs > 5:
        need = max(
            (sum(len(simpleSplit(t, REG, fs, colw - 6 * mm)) for it in col for t in it[0]) * fs * 1.3 + len(col) * fs * 0.5 for col in cols),
            default=0,
        )
        if need <= h - 4 * mm:
            break
        fs -= 0.5
    for k, col in enumerate(cols):
        yc = y + h - 3 * mm
        for lines, color in col:
            fill(c, color)
            c.setFont(REG, fs)
            for t in lines:
                for ln in simpleSplit(t, REG, fs, colw - 6 * mm):
                    yc -= fs * 1.3
                    c.drawString(x + k * colw + 3 * mm, yc, ln)
            yc -= fs * 0.5


def draw_annual(c, ctx):
    year, lang, hol, xl2 = ctx["year"], ctx["lang"], ctx["hol"], ctx["xl2"]
    wda, mon = ctx["wd_abbr"], ctx["mon_abbr"]
    background(c)
    top = PAGE_H - M
    fill(c, RED)
    c.rect(M, top - 20 * mm, PAGE_W - 2 * M, 20 * mm, fill=1, stroke=0)
    fill(c, WHITE)
    banner(c, str(year), M, top - 20 * mm, PAGE_W - 2 * M, 20 * mm)
    cw, ch = (PAGE_W - 2 * M - 10 * mm) / 3, 56 * mm
    gy = top - 24 * mm
    for m in range(1, 13):
        r, col = divmod(m - 1, 3)
        draw_mini(c, ctx, M + col * (cw + 5 * mm), gy - r * (ch + 4 * mm), cw, ch, year, m)

    def fmt_d(d):
        return f"{wda[d.weekday()]} {d.day} {mon[d.month]}" + (f" {d.year}" if d.year != year else "")

    hol_items = []
    for d in sorted(x for x in hol if x.year == year):
        hol_items.append(([f"{ctx['wd_full'][d.weekday()]} {d.day} {ctx['months'][d.month]}: {hol.get(d)}"], RED if d.weekday() == 6 else INK))
    br_items = []
    for h, days, step in ctx["bridges"]:
        if not any(d.year == year for d in days):
            continue
        last = days[-1]
        parts = [f"{wda[d.weekday()]} {d.day}" if (d.month, d.year) == (last.month, last.year) else fmt_d(d) for d in days[:-1]]
        ds = ", ".join(parts + [fmt_d(last)])
        name = f"{fmt_d(h)} ({hol.get(h)})"
        line1 = f"{ds} → {name}" if step < 0 else f"{name} → {ds}"
        br_items.append(([line1, f"{xl2[3]}: {rest_block(days, hol)}"], INK))

    ly = 145 * mm
    stroke(c, GREY, 0.5)
    fill(c, HOL_BG)
    c.rect(M, ly, 7 * mm, 4.5 * mm, fill=1, stroke=1)
    fill(c, INK)
    c.setFont(REG, 9)
    c.drawString(M + 9 * mm, ly + 1.2 * mm, xl2[1])
    if br_items:
        x2 = M + 19 * mm + pdfmetrics.stringWidth(xl2[1], REG, 9)
        fill(c, BR_BG)
        c.rect(x2, ly, 7 * mm, 4.5 * mm, fill=1, stroke=1)
        fill(c, INK)
        c.drawString(x2 + 9 * mm, ly + 1.2 * mm, xl2[2])

    py = 140 * mm
    panels = [(xl2[1], hol_items)] + ([(xl2[2], br_items)] if br_items else [])
    pw = (PAGE_W - 2 * M - (len(panels) - 1) * 5 * mm) / len(panels)
    for i, (title, items) in enumerate(panels):
        px = M + i * (pw + 5 * mm)
        fill(c, PAPER)
        stroke(c, INK, 1.2)
        c.rect(px, M, pw, py - M, fill=1, stroke=1)
        fill(c, RED)
        c.rect(px, py - 8 * mm, pw, 8 * mm, fill=1, stroke=0)
        fill(c, WHITE)
        banner(c, up(title, lang), px, py - 8 * mm, pw, 8 * mm, 0.3, 0.55)
        draw_list(c, items, px, M, pw, py - M - 8 * mm, 2 if len(panels) == 1 else 1)


def draw_cover(c, ctx):
    background(c)
    x, y, w, h = 25 * mm, 80 * mm, PAGE_W - 50 * mm, 260 * mm
    fill(c, PAPER)
    stroke(c, INK, 2.5)
    c.rect(x, y, w, h, fill=1, stroke=1)
    fill(c, RED)
    banner(c, up(ctx["xl2"][0], ctx["lang"]), x, y + 0.78 * h, w, 0.14 * h)
    year_art(c, str(ctx["year"]), x, y + 0.22 * h, w, 0.54 * h, RED)
    if ctx["place"]:
        fill(c, INK)
        banner(c, ctx["place"], x, y + 0.05 * h, w, 0.12 * h, 0.15, 0.6)


def info_lines(ctx, m):
    year, xl, tz, mon = ctx["year"], ctx["xl"], ctx["tz"], ctx["mon_abbr"]
    items = []
    if ctx["place"]:
        items.append((ctx["place"], BOLD, 9, INK))
    items.append((ctx["coord"], REG, 7, INK))
    off0, chg = tz_month(tz, year, m)
    if chg:
        zone = f"{ctx['tzname']}  {fmt_off(chg[0][2])} → {fmt_off(chg[-1][3])}"
    else:
        zone = f"{ctx['tzname']}  {fmt_off(off0)}"
    items.append((zone, REG, 7, INK))
    for a, b, _, _ in chg:
        items.append((f"{xl[0]}: {a.day} {mon[a.month]}, {a:%H:%M} → {b:%H:%M}", REG, 7, RED))
    if m in (3, 6, 9, 12):
        t = season_event(year, m, tz)
        idx = {3: 0, 6: 1, 9: 2, 12: 3}[m]
        if ctx["lat"] < 0:
            idx = (idx + 2) % 4
        items.append((f"{xl[2 + idx]}: {t.day} {mon[t.month]}, {t:%H:%M}", REG, 7, INK))
    n = calendar.monthrange(year, m)[1]
    ds = (1, 15, 30 if n >= 30 else 28)
    items.append((xl[1], REG, 7, INK))
    items.append(("  |  ".join(f"{d}: {fmt_hms(solar_diff(date(year, m, d), ctx['obs'], tz))}" for d in ds), BOLD, 7, INK))
    out = []
    for text, font, size, col in items:
        for ln in simpleSplit(text, font, size, LW - 6 * mm):
            out.append((ln, font, size, col))
    return out


def draw_month(c, ctx, m):
    year, lang = ctx["year"], ctx["lang"]
    n = calendar.monthrange(year, m)[1]
    background(c)

    fill(c, RED)
    c.rect(RX, PAGE_H - M - BAN_H, RW, BAN_H, fill=1, stroke=0)
    fill(c, WHITE)
    banner(c, up(ctx["months"][m], lang), RX, PAGE_H - M - BAN_H, RW, BAN_H)

    top = PAGE_H - M
    yh = 80 * mm
    fill(c, PAPER)
    stroke(c, INK, 1.2)
    c.rect(LX, top - yh, LW, yh, fill=1, stroke=1)
    year_art(c, str(year), LX, top - yh, LW, yh, RED)
    t = top - yh - 3 * mm
    prev = (year, m - 1) if m > 1 else (year - 1, 12)
    nxt = (year, m + 1) if m < 12 else (year + 1, 1)
    draw_mini(c, ctx, LX, t, LW, 52 * mm, *prev)
    t -= 55 * mm
    draw_mini(c, ctx, LX, t, LW, 52 * mm, *nxt)
    t -= 55 * mm
    nh = 14 * mm
    fill(c, RED)
    c.rect(LX, t - nh, LW, nh, fill=1, stroke=0)
    fill(c, WHITE)
    banner(c, ctx["lab"][0], LX, t - nh, LW, nh, 0.6, 0.55)
    t -= nh
    fill(c, PAPER)
    stroke(c, INK, 1.2)
    c.rect(LX, M, LW, t - M, fill=1, stroke=1)
    lines = info_lines(ctx, m)
    bh = sum(sz * 1.4 for _, _, sz, _ in lines) + 5 * mm
    stroke(c, GREY, 0.5)
    yy = t - 9 * mm
    while yy > M + bh + 4 * mm:
        c.line(LX + 3 * mm, yy, LX + LW - 3 * mm, yy)
        yy -= 9 * mm
    stroke(c, INK, 0.6)
    c.line(LX + 3 * mm, M + bh, LX + LW - 3 * mm, M + bh)
    yc = M + bh - 2 * mm
    for ln, font, sz, col in lines:
        yc -= sz * 1.15
        fill(c, col)
        c.setFont(font, sz)
        c.drawString(LX + 3 * mm, yc, ln)
        yc -= sz * 0.25

    xs = (RX, RX + COLW + GAP)
    for cx in xs:
        fill(c, PAPER)
        c.rect(cx, GRID_BOT, COLW, GRID_TOP - GRID_BOT, fill=1, stroke=0)
    events = moon_events(year, m, ctx["tz"])
    phase = {}
    for t_, k in events:
        phase.setdefault(t_.day, k)
    for day in range(1, n + 1):
        col, row = divmod(day - 1, 16)
        draw_day(c, ctx, date(year, m, day), xs[col], GRID_TOP - (row + 1) * RH, COLW, RH, phase.get(day))
    box_h = (32 - n) * RH
    draw_box(c, ctx, xs[1], GRID_BOT, COLW, box_h, m, events, n)
    stroke(c, INK, 2.5)
    for cx in xs:
        c.rect(cx, GRID_BOT, COLW, GRID_TOP - GRID_BOT, fill=0, stroke=1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--output", default="calendar.pdf")
    ap.add_argument("--year", type=int, required=True)
    ap.add_argument("--place", default="")
    ap.add_argument("--lat", required=True)
    ap.add_argument("--lon", required=True)
    ap.add_argument("--country", default="IT")
    ap.add_argument("--lang", default="it")
    ap.add_argument("--font")
    ap.add_argument("--font-bold")
    ap.add_argument("--climate", help="npz cache produced by fetch_climate.py")
    ap.add_argument("--no-sky", action="store_true")
    a = ap.parse_args()

    lang = a.lang.lower()
    if lang not in LABELS:
        sys.exit("Supported languages: " + ", ".join(sorted(LABELS)))
    lat, lon = parse_coord(a.lat, "lat"), parse_coord(a.lon, "lon")

    fr, fb = find_fonts(a.font, a.font_bold)
    pdfmetrics.registerFont(TTFont(REG, fr))
    pdfmetrics.registerFont(TTFont(BOLD, fb))

    loc = Locale.parse({"no": "nb"}.get(lang, lang))
    tzname, tz = get_tz(lat, lon)
    obs = ephem.Observer()
    obs.lat, obs.lon = str(lat), str(lon)
    obs.elevation, obs.pressure, obs.horizon = 0, 0, "-0:34"

    abbr = get_day_names("abbreviated", context="stand-alone", locale=loc)
    full = get_day_names("wide", context="stand-alone", locale=loc)
    ctx = {
        "year": a.year,
        "year_days": 366 if calendar.isleap(a.year) else 365,
        "lang": lang,
        "lab": LABELS[lang],
        "lat": lat,
        "place": a.place.strip(),
        "tzname": tzname,
        "xl": XL[lang],
        "mon_abbr": {k: v.rstrip(".") for k, v in get_month_names("abbreviated", context="stand-alone", locale=loc).items()},
        "tz": tz,
        "obs": obs,
        "hol": load_holidays(a.country.upper(), [a.year - 1, a.year, a.year + 1], lang),
        "months": get_month_names("wide", context="stand-alone", locale=loc),
        "wd_full": [cap(full[i]) for i in range(7)],
        "wd_abbr": [cap(abbr[i].rstrip(".")) for i in range(7)],
        "coord": f"{fmt_dms(lat, 'N', 'S')}   {fmt_dms(lon, 'E', 'W')}",
    }

    ctx["bridges"] = compute_bridges(ctx["hol"], a.year)
    ctx["bridge_days"] = {d for _, ds, _ in ctx["bridges"] for d in ds}
    ctx["xl2"] = XL2[lang]

    out = Path(a.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    extras = bool(a.climate) or not a.no_sky
    tmp = tempfile.TemporaryDirectory()
    cal = Path(tmp.name) / "cal.pdf" if extras else out
    c = canvas.Canvas(str(cal), pagesize=(PAGE_W, PAGE_H), pageCompression=1)
    c.setTitle(str(a.year))
    draw_cover(c, ctx)
    c.showPage()
    draw_annual(c, ctx)
    c.showPage()
    for m in range(1, 13):
        draw_month(c, ctx, m)
        c.showPage()
    c.save()
    if not extras:
        return

    import climate_pages
    from pypdf import PdfReader, PdfWriter

    cl = Path(tmp.name) / "climate.pdf"
    months = [cap(ctx["months"][m]) for m in range(1, 13)]
    keys = climate_pages.build(str(cl), a.year, lat, lon, tzname, a.place.strip(), lang, months, a.climate)
    pc, pcl = PdfReader(str(cal)), PdfReader(str(cl))
    cp = {k: pcl.pages[i] for i, k in enumerate(keys)}
    w = PdfWriter()
    w.add_page(pc.pages[0])
    w.add_page(pc.pages[1])
    for k in ("annual", "sky"):
        if k in cp:
            w.add_page(cp[k])
    for m in range(1, 13):
        w.add_page(pc.pages[1 + m])
        if f"m{m}" in cp:
            w.add_page(cp[f"m{m}"])
    w.add_metadata({"/Title": str(a.year)})
    with open(out, "wb") as f:
        w.write(f)
    tmp.cleanup()

if __name__ == "__main__":
    main()
