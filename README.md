# Calendario

## Installazione

    pip install -r requirements.txt

Serve un font serif TrueType (Liberation Serif, DejaVu Serif o Times New Roman): il programma lo cerca da solo, oppure passa `--font` e `--font-bold`.

## Un solo comando

    python3 make_calendar.py --year 2027 --place Padova --lat 45.4 --lon 11.9 --lang it --outdir output

Il PDF finale è `output/calendar_Padova_2027.pdf`. Coordinate in gradi decimali oppure DMS (es. `45:24:23N`, `11:52:36E`; con valori negativi usa `--lon=-11.9`).

Cosa fa:
1. Scarica una volta i dati climatici ERA5 1991-2025 da Open-Meteo e li salva in `output/climate_Padova_1991_2025.npz` (circa 70 richieste, 10-20 minuti). Alla seconda esecuzione li riusa.
2. Scarica le mappe (OpenTopoMap) e la linea di costa nella cartella `output/cache`.
3. Genera il calendario completo.

Se compare "daily request limit reached", rilancia lo stesso comando il giorno dopo: gli anni già scaricati vengono conservati.

Senza i dati climatici (cioè lanciando solo `calendar_gen.py` senza `--climate`) mancano tutte le pagine clima.

## Opzioni utili

- `--country IT` Paese per le festività (codice ISO).
- `--hours-per-day 8` ore lavorative al giorno.
- `--marine` scarica i dati del mare solo se il luogo è entro `--coast-km` (default 5) dalla costa.
- `--lis-hrfc FILE --lis-hrmc FILE` aggiunge la pagina dei fulmini NASA LIS/OTD (file NetCDF scaricati da https://ghrc.nsstc.nasa.gov/pub/lis/climatology/).
- `--climate FILE.npz` riusa un file climatico già scaricato.

## Passi separati

    python3 fetch_climate.py --lat 45.4 --lon 11.9 --output output/climate.npz
    python3 calendar_gen.py --year 2027 --place Padova --lat 45.4 --lon 11.9 --lang it --country IT --climate output/climate.npz --output output/calendario.pdf
