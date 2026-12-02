#!/usr/bin/env python3
"""
data_from_pcap.py — trova i dati in un pcap, li incatena e (se testo) li converte.

  python3 templates/data_from_pcap.py info    cap.pcap [porta] [filtri]
      elenca i flussi TCP/UDP con dati e gli IP coinvolti (cosa filtrare).

  python3 templates/data_from_pcap.py byip    cap.pcap [porta] [filtri] [--by src|dst]
      raggruppa i dati per IP (sorgente di default), concatena il payload di ogni
      pacchetto IN ORDINE DI CATTURA (togliendo un \\n finale) e mostra le stringhe,
      con in alto quelle che sembrano una flag. È il caso "tanti IP, uno manda la
      flag un carattere per pacchetto" (interceptor per IP).

  python3 templates/data_from_pcap.py streams cap.pcap [porta] [filtri]
      ricompone OGNI stream TCP per intero e stampa il testo (o hex se binario).

  python3 templates/data_from_pcap.py global  cap.pcap [porta] [filtri]
      concatena TUTTI i dati in ordine temporale (utile se e' un unico flusso).

  python3 templates/data_from_pcap.py order   cap.pcap <campo|auto> [porta] [filtri]
      caso "shuffled": l'ordine dei caratteri è nascosto in un CAMPO HEADER.
      Ordina i pacchetti-dati per <campo> e concatena il PRIMO byte di ciascuno.
        <campo>  es: ip.id, tcp.seq, tcp.window_size, ip.ttl, tcp.srcport
        auto     prova i campi tipici e sceglie quello che forma una
                 permutazione pulita (valori unici e contigui 0..N).

  filtri (opzionali, validi per tutti i comandi):
        --src IP     solo pacchetti inviati DA questo IP   (ip.src==IP)
        --dst IP     solo pacchetti inviati A questo IP     (ip.dst==IP)
        --ip  IP     in una delle due direzioni            (ip.addr==IP)

Quale comando?  Tanti IP sorgente, 1 char per pacchetto  -> byip
                Pacchetti mescolati con indice in un header -> order
                Un unico flusso                             -> global / streams

Il pcap viene dato a tshark su stdin: funziona anche con tshark snap/AppArmor.
Serve solo tshark (sudo apt install tshark), nessuna dipendenza pip.
"""
import os
import re
import string
import subprocess
import sys
from collections import Counter

PRINTABLE = set(string.printable) - set("\x0b\x0c")
CANDIDATI = ["ip.id", "tcp.seq", "tcp.window_size", "ip.ttl", "tcp.srcport", "udp.srcport"]
FLAGGY = re.compile(r"[A-Za-z0-9_]+\{[^{}]*\}")

EXTRA = ""   # condizioni di filtro aggiuntive (IP), impostate da main()


def die(msg):
    sys.exit("[!] " + msg)


def tshark(cap, filt, *fields):
    """Esegue tshark leggendo il pcap da stdin (aggira AppArmor/snap)."""
    try:
        fin = open(cap, "rb")
    except FileNotFoundError:
        die(f"file non trovato: {cap}")
    except PermissionError:
        die(f"permesso negato sul file: {cap}  (prova: sudo chown $USER {cap})")
    except IsADirectoryError:
        die(f"'{cap}' e' una cartella, non un file pcap")
    except OSError as e:
        die(f"impossibile aprire {cap}: {e}")

    cmd = ["tshark", "-r", "-", "-Y", filt, "-T", "fields", "-E", "separator=\t"]
    for f in fields:
        cmd += ["-e", f]
    try:
        with fin:
            r = subprocess.run(cmd, stdin=fin, capture_output=True, text=True, check=False)
    except FileNotFoundError:
        die("tshark non trovato: installa con  sudo apt install tshark")

    err = r.stderr.strip()
    if r.returncode != 0 and not r.stdout.strip():
        die("tshark non riesce a elaborare il pcap:\n    " + (err or "errore sconosciuto"))
    if not r.stdout.strip() and err:
        print("[tshark] " + err, file=sys.stderr)
    return [ln.split("\t") for ln in r.stdout.splitlines()]


def dfilter(port):
    f = "(tcp.len>0 or udp.length>8)"
    if port is not None:
        f += f" and (tcp.port=={port} or udp.port=={port})"
    if EXTRA:
        f += " and " + EXTRA
    return f


def tobytes(*cols):
    for c in cols:
        h = (c or "").replace(":", "").strip()
        if not h:
            continue
        if len(h) % 2:
            h = h[:-1]
        try:
            return bytes.fromhex(h)
        except ValueError:
            continue
    return b""


def is_texty(b):
    return bool(b) and sum(chr(x) in PRINTABLE for x in b) / len(b) >= 0.85


def show(b):
    return "".join(chr(x) if chr(x) in PRINTABLE else f"\\x{x:02x}" for x in b)


def pad(row, n):
    return row + [""] * (n - len(row))


def ipcounts(cap, port):
    rows = tshark(cap, dfilter(port), "ip.src", "ip.dst")
    src, dst = Counter(), Counter()
    for r in rows:
        r = pad(r, 2)
        if r[0].strip():
            src[r[0].strip()] += 1
        if r[1].strip():
            dst[r[1].strip()] += 1
    return src, dst


def group_streams(cap, port):
    rows = tshark(cap, dfilter(port), "tcp.stream", "udp.stream", "tcp.payload", "data")
    streams, order = {}, []
    for r in rows:
        r = pad(r, 4)
        sid = r[0].strip() or ("u" + r[1].strip() if r[1].strip() else "?")
        b = tobytes(r[2], r[3])
        if not b:
            continue
        if sid not in streams:
            streams[sid] = bytearray()
            order.append(sid)
        streams[sid] += b
    return streams, order


def cmd_info(cap, port):
    streams, order = group_streams(cap, port)
    if not order:
        die("nessun pacchetto con dati applicativi" + (f" sulla porta {port}" if port else "") +
            (" con questo filtro IP" if EXTRA else "") + " (controlla file/porta/filtri)")
    tot = sum(len(v) for v in streams.values())
    print(f"[+] {len(order)} flussi con dati, {tot} byte totali")
    src, dst = ipcounts(cap, port)
    if src or dst:
        print("[i] IP sorgenti : " + ", ".join(f"{k} ({v})" for k, v in src.most_common(6)) +
              (f"  (+{len(src) - 6} altri)" if len(src) > 6 else ""))
        print("[i] IP dest.    : " + ", ".join(f"{k} ({v})" for k, v in dst.most_common(6)))
        print("    filtra con:  --src <ip>  |  --dst <ip>  |  --ip <ip>")
    tiny = sum(1 for v in streams.values() if len(v) <= 4)
    if len(order) >= 20 and tiny >= len(order) * 0.8:
        if len(src) >= 5:
            print(f"[i] {tiny} flussi minuscoli e {len(src)} IP sorgente diversi: tipico interceptor PER IP.")
            print("    Prova:  data_from_pcap.py byip <cap>" + (f" {port}" if port else ""))
        else:
            print(f"[i] {tiny} flussi minuscoli (<=4 byte): forse ordine nascosto in un header.")
            print("    Prova:  data_from_pcap.py order <cap> auto" + (f" {port}" if port else ""))
    for sid in order[:40]:
        b = bytes(streams[sid])
        prev = show(b)[:60] if is_texty(b) else "hex:" + b.hex()[:60]
        print(f"  stream {sid:>6}  {len(b):>6} B  {prev}")
    if len(order) > 40:
        print(f"  ... e altri {len(order) - 40} flussi (usa 'streams' per vederli tutti)")


def cmd_byip(cap, port, by):
    field = "ip.dst" if by == "dst" else "ip.src"
    rows = tshark(cap, dfilter(port), field, "tcp.payload", "data")
    groups, order = {}, []
    for r in rows:
        r = pad(r, 3)
        who = r[0].strip()
        b = tobytes(r[1], r[2])
        if not who or not b:
            continue
        if b[-1:] in (b"\n", b"\r"):     # ogni pacchetto porta 'carattere + newline'
            b = b[:-1]
        if who not in groups:
            groups[who] = bytearray()
            order.append(who)
        groups[who] += b
    if not order:
        die(f"nessun dato raggruppabile per {field}" + (f" sulla porta {port}" if port else ""))
    pairs = [(w, bytes(groups[w])) for w in order]
    hit_ids = {w for w, b in pairs if FLAGGY.search(show(b))}
    print(f"[+] {len(pairs)} gruppi per {field}; {len(hit_ids)} somigliano a una flag", file=sys.stderr)
    for w, b in pairs:
        if w in hit_ids:
            print(f"\U0001f6a9 {w}: {show(b)}")
    others = [(w, b) for w, b in pairs if w not in hit_ids]
    for w, b in others[:30]:
        t = show(b)
        print(f"   {w}: {t[:70]}" + (" …" if len(t) > 70 else ""))
    if len(others) > 30:
        print(f"   ... e altri {len(others) - 30} gruppi (restringi con --src/--dst o la porta)")


def cmd_streams(cap, port):
    streams, order = group_streams(cap, port)
    if not order:
        die("nessuno stream con dati" + (f" sulla porta {port}" if port else "") +
            (" con questo filtro IP" if EXTRA else ""))
    print(f"[+] {len(order)} stream con dati\n", file=sys.stderr)
    for sid in order:
        b = bytes(streams[sid])
        print(f"--- stream {sid} ({len(b)} byte) ---")
        print(show(b) if is_texty(b) else "hex: " + b.hex())


def cmd_global(cap, port):
    rows = tshark(cap, dfilter(port), "tcp.payload", "data")
    buf = bytearray()
    for r in rows:
        r = pad(r, 2)
        buf += tobytes(r[0], r[1])
    if not buf:
        die("nessun dato applicativo trovato" + (f" sulla porta {port}" if port else "") +
            (" con questo filtro IP" if EXTRA else ""))
    b = bytes(buf)
    print(f"[+] {len(b)} byte totali (ordine temporale)", file=sys.stderr)
    print(show(b) if is_texty(b) else b.hex())


def raccogli(cap, field, port):
    rows = tshark(cap, dfilter(port), field, "tcp.payload", "data")
    pairs = []
    for r in rows:
        r = pad(r, 3)
        v = r[0].strip()
        b = tobytes(r[1], r[2])
        if not v or not b:
            continue
        try:
            k = int(v, 0)
        except ValueError:
            continue
        pairs.append((k, b[0]))
    if not pairs:
        return None
    pairs.sort(key=lambda p: p[0])
    return [k for k, _ in pairs], bytes(b for _, b in pairs)


def diagnosi(field, keys):
    n, uniq = len(keys), len(set(keys))
    pulita = uniq == n and max(keys) - min(keys) + 1 == n
    nota = "permutazione pulita" if pulita else ("duplicati" if uniq < n else "con buchi")
    return pulita, f"{field:16} n={n} range={min(keys)}..{max(keys)} unici={uniq}  [{nota}]"


def cmd_order(cap, field, port):
    if field == "auto":
        best = None
        for f in CANDIDATI:
            res = raccogli(cap, f, port)
            if not res:
                continue
            keys, out = res
            pulita, msg = diagnosi(f, keys)
            print("[i] " + msg, file=sys.stderr)
            score = (pulita, is_texty(out), len(set(keys)))
            if best is None or score > best[0]:
                best = (score, f, out)
        if best is None:
            die("nessun campo candidato utilizzabile: passa il campo a mano (es. ip.id)")
        print(f"[+] campo scelto: {best[1]}", file=sys.stderr)
        print(show(best[2]))
    else:
        res = raccogli(cap, field, port)
        if not res:
            die(f"campo '{field}' vuoto o assente nei pacchetti-dati "
                f"(verifica il nome, es. ip.id / tcp.seq / tcp.window_size)")
        keys, out = res
        _, msg = diagnosi(field, keys)
        print("[i] " + msg, file=sys.stderr)
        print(show(out) if is_texty(out) else "hex: " + out.hex())


def parse_port(pos, idx):
    if len(pos) <= idx:
        return None
    try:
        return int(pos[idx])
    except ValueError:
        die(f"porta non valida: '{pos[idx]}' (dev'essere un numero, es. 5555)")


def main():
    global EXTRA
    argv = sys.argv[1:]
    pos, src, dst, ip, by = [], None, None, None, "src"
    i = 0
    while i < len(argv):
        a = argv[i]
        if a in ("-h", "--help"):
            sys.exit(__doc__)
        if a in ("--src", "--dst", "--ip", "--by"):
            if i + 1 >= len(argv):
                die(f"manca il valore per {a}")
            val = argv[i + 1]
            i += 2
        elif a.startswith("--") and "=" in a:
            key, _, val = a[2:].partition("=")
            a = "--" + key
            if a not in ("--src", "--dst", "--ip", "--by"):
                die(f"opzione sconosciuta: --{key}")
            i += 1
        elif a.startswith("-"):
            die(f"opzione sconosciuta: {a}")
        else:
            pos.append(a)
            i += 1
            continue
        if a == "--src":
            src = val
        elif a == "--dst":
            dst = val
        elif a == "--ip":
            ip = val
        else:
            by = val.lower()
            if by not in ("src", "dst"):
                die("--by accetta 'src' o 'dst'")

    conds = []
    if src:
        conds.append(f"ip.src=={src}")
    if dst:
        conds.append(f"ip.dst=={dst}")
    if ip:
        conds.append(f"ip.addr=={ip}")
    EXTRA = " and ".join(conds)

    if len(pos) < 2:
        sys.exit(__doc__)
    mode, cap = pos[0], pos[1]

    if mode == "order":
        if len(pos) < 3:
            die("manca il campo: data_from_pcap.py order <cap> <campo|auto> [porta]")
        return cmd_order(cap, pos[2], parse_port(pos, 3))

    port = parse_port(pos, 2)
    if mode == "info":
        return cmd_info(cap, port)
    if mode == "byip":
        return cmd_byip(cap, port, by)
    if mode == "streams":
        return cmd_streams(cap, port)
    if mode == "global":
        return cmd_global(cap, port)
    die(f"comando sconosciuto: '{mode}'\n" + __doc__)


if __name__ == "__main__":
    try:
        main()
    except BrokenPipeError:
        try:
            sys.stdout.close()
        except Exception:
            pass
    except KeyboardInterrupt:
        sys.exit(130)
