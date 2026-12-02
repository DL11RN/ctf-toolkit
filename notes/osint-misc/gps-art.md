# OSINT/MISC — GPS art: coordinate EXIF che disegnano la flag

Keyword per `./search.sh`: gps art, coordinate, exif gps, plotta, disegno coordinate, around the world, guess where, foto gps, latitudine longitudine, geoplot.

Quando una sfida dà **tante foto** con coordinate GPS nell'EXIF (nomi file a caso, latitudini in una fascia strettissima, longitudini sparse) i luoghi non sono veri: le coordinate, **plottate**, formano del testo. Nome tipico: "Around the World", "Guess Where", "Villa Pisani".

## Riconoscerlo
- `exiftool -gps* *.jpg` restituisce solo numeri, nessun commento/flag.
- Le latitudini variano di poco (es. 45–47), le longitudini molto (0–26): è una "striscia" fatta per scriverci sopra.

## Estrai coordinata + orario (l'ordine è la chiave)
```bash
exiftool -n -T -DateTimeOriginal -GPSLatitude -GPSLongitude *.jpg | sort
```
`-n` = gradi decimali, `-T` = tab, `sort` ordina per data. Senza l'orario non ricostruisci l'ordine del tratto.

## Il trucco: un giorno = una lettera
Le foto sono spesso raggruppate per **giornata**. Uniscendo i punti di uno stesso giorno in ordine di orario ottieni un glifo; i giorni in fila (la longitudine cresce nel tempo) compongono la scritta. **Non** collegare punti di giorni diversi.
```bash
python3 templates/gps_art_from_exif.py cartella_foto/ gps_art.png
```
Lo script estrae GPS+data, raggruppa per giorno, collega in ordine di orario e salva il disegno.

## Se non sai del raggruppamento
Plotta prima **tutti i punti uniti in ordine di tempo**: esce spaghetti, ma con **salti lunghi ricorrenti** = i "pen-up" tra una lettera e l'altra. Spezzando la linea dove il salto è grande (o a ogni cambio data) emergono i glifi. Usa sempre un plot ad **aspetto equal** (altrimenti le lettere si deformano) e tieni i pallini (`-o`) per vedere l'ordine.

## Varianti
- A volte è un **unico tratto** (around the world = un percorso): collega tutto in ordine di tempo.
- A volte il disegno è una forma/logo, non testo: guardalo comunque.
