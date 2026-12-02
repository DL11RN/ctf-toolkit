#!/usr/bin/env python3
"""
gps_art_from_exif.py — "GPS art": tante foto con coordinate GPS finte nell'EXIF
che, plottate, disegnano testo/la flag.

Idea: le coordinate non sono luoghi veri (latitudini in una fascia stretta,
longitudini che crescono nel tempo). Spesso le foto sono raggruppate per GIORNO
e ogni giorno disegna una lettera: si uniscono i punti di una stessa giornata
in ordine di orario, NON tutti insieme (altrimenti spaghetti).

  python3 templates/gps_art_from_exif.py <cartella_foto> [out.png]

Estrae GPS + DateTimeOriginal da ogni .jpg/.png, raggruppa per data, collega i
punti di ogni giorno in ordine di orario e salva il disegno. Se non ci sono date
utili, ripiega su: tutti i punti collegati in un solo tratto + scatter.

Dipendenza: pillow, matplotlib
  python3 -m venv .venv && source .venv/bin/activate && pip install pillow matplotlib
(se Pillow non legge il GPS, installa exiftool e lo script lo usa come fallback)
"""
import sys, os, glob, subprocess, json
from collections import OrderedDict

def _dms_to_deg(dms, ref):
    d, m, s = [float(x) for x in dms]
    v = d + m / 60 + s / 3600
    if ref in ("S", "W"):
        v = -v
    return v

def exif_pillow(path):
    """ritorna (datetime_str, lat, lon) o None."""
    from PIL import Image
    from PIL.ExifTags import TAGS, GPSTAGS
    img = Image.open(path)
    ex = img._getexif() or {}
    tags = {TAGS.get(k, k): v for k, v in ex.items()}
    dt = tags.get("DateTimeOriginal") or tags.get("DateTime")
    gps = tags.get("GPSInfo")
    if not gps:
        return None
    g = {GPSTAGS.get(k, k): v for k, v in gps.items()}
    try:
        lat = _dms_to_deg(g["GPSLatitude"], g.get("GPSLatitudeRef", "N"))
        lon = _dms_to_deg(g["GPSLongitude"], g.get("GPSLongitudeRef", "E"))
    except KeyError:
        return None
    return (dt, lat, lon)

def exif_exiftool(paths):
    """fallback: un colpo di exiftool su tutti i file -> dict path->(dt,lat,lon)."""
    try:
        out = subprocess.run(
            ["exiftool", "-n", "-json", "-DateTimeOriginal", "-GPSLatitude", "-GPSLongitude", *paths],
            capture_output=True, text=True, check=True).stdout
    except Exception:
        return {}
    res = {}
    for e in json.loads(out):
        if "GPSLatitude" in e and "GPSLongitude" in e:
            res[e["SourceFile"]] = (e.get("DateTimeOriginal"), float(e["GPSLatitude"]), float(e["GPSLongitude"]))
    return res

def collect(folder):
    paths = []
    for ext in ("*.jpg", "*.jpeg", "*.png", "*.JPG", "*.PNG", "*.tif", "*.tiff"):
        paths += glob.glob(os.path.join(folder, ext))
    pts = []  # (datetime, lon, lat)
    need_tool = []
    for p in sorted(paths):
        r = None
        try:
            r = exif_pillow(p)
        except Exception:
            r = None
        if r and r[1] is not None:
            dt, lat, lon = r
            pts.append((dt or "", lon, lat))
        else:
            need_tool.append(p)
    if need_tool:
        tool = exif_exiftool(need_tool)
        for p, (dt, lat, lon) in tool.items():
            pts.append((dt or "", lon, lat))
    return pts

def draw(pts, out):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    have_dates = sum(1 for dt, _, _ in pts if dt) >= len(pts) * 0.5
    fig, ax = plt.subplots(figsize=(min(26, max(10, len(pts) / 4)), 3))
    if have_dates:
        days = OrderedDict()
        for dt, lon, lat in pts:
            day = dt.split()[0] if dt else "?"
            days.setdefault(day, []).append((dt, lon, lat))
        for day, group in days.items():
            group.sort()                       # per orario
            xs = [g[1] for g in group]; ys = [g[2] for g in group]
            ax.plot(xs, ys, "-o", lw=2, ms=3)  # un tratto per giorno = una lettera
        print(f"[+] {len(pts)} punti in {len(days)} giorni (1 giorno = 1 glifo)")
    else:
        pts_sorted = sorted(pts)
        xs = [p[1] for p in pts_sorted]; ys = [p[2] for p in pts_sorted]
        ax.plot(xs, ys, "-o", lw=1, ms=3)
        ax.scatter([p[1] for p in pts], [p[2] for p in pts], s=20, c="black")
        print(f"[+] {len(pts)} punti, nessuna data utile: tratto unico + scatter")
    ax.set_aspect("equal"); ax.axis("off")
    fig.tight_layout(); fig.savefig(out, dpi=130, bbox_inches="tight")
    print(f"[+] salvato {out} — aprilo e leggi la scritta")

def main():
    if len(sys.argv) < 2:
        print(__doc__); return
    folder = sys.argv[1]
    out = sys.argv[2] if len(sys.argv) > 2 else "gps_art.png"
    pts = collect(folder)
    if not pts:
        print("[-] nessuna coordinata GPS trovata nelle foto"); return
    draw(pts, out)

if __name__ == "__main__":
    main()
