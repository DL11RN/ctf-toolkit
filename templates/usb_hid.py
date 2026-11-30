#!/usr/bin/env python3
"""
usb_hid.py — decodifica traffico USB catturato (USBPcap su Windows, usbmon su Linux).

  python3 templates/usb_hid.py info     cap.pcapng                 # chi parla, quanti byte, che classe
  python3 templates/usb_hid.py keyboard cap.pcapng [SORGENTE]      # testo digitato (report HID da 8 byte)
  python3 templates/usb_hid.py mouse    cap.pcapng [SORGENTE] [-t] # disegno dei movimenti -> mouse.svg (+ .png)
  python3 templates/usb_hid.py webcam   cap.pcapng [SORGENTE]      # fotogrammi MJPEG (UVC) -> frames/*.jpg
  python3 templates/usb_hid.py raw      cap.pcapng [SORGENTE]      # tutti i byte di dati concatenati -> usb_raw.bin

SORGENTE e' l'indirizzo del dispositivo come lo mostra Wireshark (es. 1.11.1); se manca
viene scelto quello con piu' pacchetti di dati della lunghezza giusta.

Serve tshark. Il disegno del mouse esce sempre in SVG (nessuna dipendenza);
se matplotlib e' installato esce anche il PNG:
    python3 -m venv .venv && source .venv/bin/activate && pip install matplotlib

Mouse: -t disegna tutti i movimenti, non solo quelli con il tasto sinistro premuto.
"""
import os
import subprocess
import sys
from collections import Counter

# Codici tasto HID (Usage Page 0x07) -> (normale, con Shift). Layout US.
KEYS = {i: (chr(ord('a') + i - 4), chr(ord('A') + i - 4)) for i in range(4, 30)}
KEYS.update({30 + i: (d, s) for i, (d, s) in enumerate(zip("1234567890", "!@#$%^&*()"))})
KEYS.update({0x28: ("\n", "\n"), 0x2b: ("\t", "\t"), 0x2c: (" ", " "), 0x2d: ("-", "_"), 0x2e: ("=", "+"),
             0x2f: ("[", "{"), 0x30: ("]", "}"), 0x31: ("\\", "|"), 0x33: (";", ":"), 0x34: ("'", '"'),
             0x35: ("`", "~"), 0x36: (",", "<"), 0x37: (".", ">"), 0x38: ("/", "?")})
SPECIAL = {0x29: "[ESC]", 0x39: "[CAPS]", 0x4f: "[→]", 0x50: "[←]", 0x51: "[↓]", 0x52: "[↑]", 0x4c: "[DEL]"}


def tshark(cap, filt, *fields):
    # il file viene passato su stdin: funziona anche con tshark snap/AppArmor che non legge certe cartelle
    cmd = ["tshark", "-r", "-", "-Y", filt, "-T", "fields", "-E", "separator=\t"]
    for f in fields:
        cmd += ["-e", f]
    try:
        with open(cap, "rb") as fin:
            r = subprocess.run(cmd, stdin=fin, capture_output=True, text=True, check=False)
    except FileNotFoundError:
        sys.exit("[!] tshark non trovato: sudo apt install tshark")
    out = r.stdout
    if not out.strip() and r.stderr.strip():
        print("[tshark] " + r.stderr.strip(), file=sys.stderr)
    return [ln.split("\t") for ln in out.splitlines()]


def payloads(cap, src):
    """Byte di dati dei pacchetti dal dispositivo `src` (usb.capdata o usbhid.data, a seconda della versione)."""
    res = []
    for row in tshark(cap, f'usb.src=="{src}"', "usb.capdata", "usbhid.data"):
        h = "".join(row).replace(":", "").strip()
        if h:
            res.append(bytes.fromhex(h))
    return res


def guess_src(cap, lengths):
    cnt = Counter()
    for src, a, b in tshark(cap, "usb.capdata || usbhid.data", "usb.src", "usb.capdata", "usbhid.data"):
        n = len((a or b).replace(":", "")) // 2
        if not lengths or n in lengths:
            cnt[src] += 1
    if not cnt:
        sys.exit("[!] nessun pacchetto di dati trovato: prova 'info' e passa la SORGENTE a mano")
    src = cnt.most_common(1)[0][0]
    print(f"[i] sorgente scelta: {src} ({cnt[src]} pacchetti)  — altre: {dict(cnt.most_common(4)[1:])}", file=sys.stderr)
    return src


def cmd_info(cap):
    cnt, lens = Counter(), {}
    for src, a, b in tshark(cap, "usb", "usb.src", "usb.capdata", "usbhid.data"):
        cnt[src] += 1
        n = len((a or b).replace(":", "")) // 2
        if n:
            lens.setdefault(src, Counter())[n] += 1
    print("Pacchetti per sorgente (e lunghezze dei dati):")
    for s, n in cnt.most_common():
        print(f"  {s:12} {n:7}   {dict(lens.get(s, Counter()).most_common(4))}")
    cls = tshark(cap, "usb.bInterfaceClass", "usb.bInterfaceClass", "usb.bInterfaceProtocol")
    names = {"0x03": "HID", "0x0e": "Video (webcam UVC)", "0x08": "Mass storage", "0x01": "Audio", "0x02": "CDC/seriale"}
    seen = {(c[0], c[1] if len(c) > 1 else "") for c in cls}
    if seen:
        print("\nClassi annunciate nei descrittori:")
        for c, p in sorted(seen):
            extra = {"0x01": " (tastiera)", "0x02": " (mouse)"}.get(p, "") if c.endswith("03") else ""
            print(f"  {c} {names.get(c, '')}{extra}")
    print("\nIndizi: 8 byte = tastiera, 3-4 (o 5-8 con ID) = mouse, molti pacchetti grandi = webcam/chiavetta.")


def cmd_keyboard(cap, src):
    out, prev = [], set()
    for b in payloads(cap, src):
        if len(b) == 9:          # alcuni report hanno un Report ID davanti
            b = b[1:]
        if len(b) < 8:
            continue
        shift = bool(b[0] & 0x22)
        now = {k for k in b[2:8] if k}
        for k in b[2:8]:
            if not k or k in prev:   # tasto ancora premuto dal report precedente: non ripeterlo
                continue
            if k == 0x2a:
                if out:
                    out.pop()
            elif k in KEYS:
                out.append(KEYS[k][1 if shift else 0])
            else:
                out.append(SPECIAL.get(k, f"[0x{k:02x}]"))
        prev = now
    print("".join(out))


def cmd_mouse(cap, src, tutti):
    sgn = lambda v: v - 256 if v > 127 else v
    x = y = 0
    giu, mov = [], []
    for b in payloads(cap, src):
        if len(b) in (5, 7, 9):      # Report ID in testa
            b = b[1:]
        if len(b) < 3:
            continue
        if len(b) >= 6:              # mouse a 16 bit: [btn, dx_lo, dx_hi, dy_lo, dy_hi, ...]
            dx = int.from_bytes(b[1:3], "little", signed=True)
            dy = int.from_bytes(b[3:5], "little", signed=True)
        else:
            dx, dy = sgn(b[1]), sgn(b[2])
        x += dx
        y += dy
        mov.append((x, y))
        if b[0] & 1:
            giu.append((x, y))
    pts = mov if (tutti or not giu) else giu
    print(f"[+] {len(mov)} movimenti, {len(giu)} con tasto sinistro premuto; disegno {len(pts)} punti")
    if not pts:
        return
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    minx, miny, w, h = min(xs), min(ys), max(xs) - min(xs) + 1, max(ys) - min(ys) + 1
    with open("mouse.svg", "w") as f:
        f.write(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{minx - 5} {miny - 5} {w + 10} {h + 10}" '
                f'style="background:#fff">' + "".join(f'<circle cx="{a}" cy="{c}" r="1.5"/>' for a, c in pts) + "</svg>")
    print("[+] mouse.svg (aprilo nel browser)")
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        plt.figure(figsize=(max(4, min(20, w / h * 4)), 4))
        plt.scatter(xs, [-v for v in ys], s=2)
        plt.axis("equal")
        plt.axis("off")
        plt.savefig("mouse.png", dpi=150, bbox_inches="tight")
        print("[+] mouse.png")
    except ImportError:
        pass
    print("    Testo specchiato o capovolto? E' normale: prova a ruotarlo. Lettere sovrapposte? Usa -t o filtra per tempo.")


def cmd_webcam(cap, src):
    os.makedirs("frames", exist_ok=True)
    stream = bytearray()
    for b in payloads(cap, src):
        if len(b) < 2:
            continue
        hl = b[0]                    # payload header UVC: il primo byte e' la sua lunghezza (di solito 2 o 12)
        if 2 <= hl <= 12 and hl <= len(b):
            stream += b[hl:]
        else:
            stream += b
    n, i = 0, 0
    while True:
        s = stream.find(b"\xff\xd8\xff", i)
        if s < 0:
            break
        e = stream.find(b"\xff\xd9", s)
        if e < 0:
            break
        with open(f"frames/{n:04d}.jpg", "wb") as f:
            f.write(stream[s:e + 2])
        n, i = n + 1, e + 2
    print(f"[+] {n} fotogrammi in frames/ (dati totali {len(stream)} byte)")
    if not n:
        print("    Nessun JPEG: il formato potrebbe essere YUY2 non compresso, oppure serve 'raw' e binwalk.")
    else:
        print("    Sfogliali: eog frames/  — la flag spesso appare in pochi fotogrammi (foglio mostrato alla camera).")


def cmd_raw(cap, src):
    data = b"".join(payloads(cap, src))
    with open("usb_raw.bin", "wb") as f:
        f.write(data)
    print(f"[+] usb_raw.bin: {len(data)} byte — prova: file usb_raw.bin ; binwalk -e usb_raw.bin")


def main():
    a = [x for x in sys.argv[1:] if not x.startswith("-")]
    if len(a) < 2:
        sys.exit(__doc__)
    mode, cap = a[0], a[1]
    src = a[2] if len(a) > 2 else None
    if mode == "info":
        return cmd_info(cap)
    want = {"keyboard": {8, 9}, "mouse": {3, 4, 5, 6, 7, 8}, "webcam": set(), "raw": set()}
    if mode not in want:
        sys.exit(__doc__)
    src = src or guess_src(cap, want[mode])
    if mode == "keyboard":
        cmd_keyboard(cap, src)
    elif mode == "mouse":
        cmd_mouse(cap, src, "-t" in sys.argv)
    elif mode == "webcam":
        cmd_webcam(cap, src)
    else:
        cmd_raw(cap, src)


if __name__ == "__main__":
    main()
