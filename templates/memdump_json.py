#!/usr/bin/env python3
"""
memdump_json.py — esplora un dump di memoria in formato JSON (regioni base64).

Formato atteso (es. ".maxidump"): un array di regioni, ciascuna con
l'indirizzo base e i byte in base64:
    [ {"base_address": "7ffe0000", "data": "<base64>"}, ... ]
Volatility e la libreria `minidump` NON lo aprono: è testo, non un'immagine
di RAM né un MDMP. Questo script lo ricostruisce e ci fa le operazioni base.

  python3 templates/memdump_json.py list   dump.json
      elenca le regioni (indirizzo base + dimensione).
  python3 templates/memdump_json.py hex    dump.json <addr> [len]
      hexdump a un indirizzo virtuale (default len=256). addr in hex: 0x...
  python3 templates/memdump_json.py strings dump.json [minlen]
      stringhe ASCII con davanti l'indirizzo virtuale (default minlen=4).
  python3 templates/memdump_json.py grep   dump.json <testo> [ctx]
      cerca una stringa e mostra indirizzo + contesto hex (ctx byte, default 32).
  python3 templates/memdump_json.py carve  dump.json <outdir>
      "traduce le sezioni": un file .bin per regione + index.tsv.

Solo libreria standard. Per le chiavi di sessione SSH vedi ssh_decrypt_pcap.py.
"""
import sys, json, base64, os


def load(path):
    regs = json.load(open(path, encoding="utf-8"))
    return sorted((int(r["base_address"], 16), base64.b64decode(r["data"])) for r in regs)


def read(mem, addr, n):
    for base, data in mem:
        if base <= addr < base + len(data):
            off = addr - base
            return data[off:off + n]
    return b""


def hexdump(buf, base=0):
    out = []
    for i in range(0, len(buf), 16):
        chunk = buf[i:i + 16]
        hexs = " ".join(f"{b:02x}" for b in chunk)
        asci = "".join(chr(b) if 32 <= b < 127 else "." for b in chunk)
        out.append(f"{base + i:016x}  {hexs:<47}  {asci}")
    return "\n".join(out)


def cmd_list(mem):
    print(f"{'base_address':>18}  {'size':>10}")
    for base, data in mem:
        print(f"{base:#018x}  {len(data):>10}")
    print(f"\n{len(mem)} regioni, {sum(len(d) for _, d in mem)} byte totali")


def cmd_hex(mem, addr, n=256):
    buf = read(mem, addr, n)
    print(hexdump(buf, addr) if buf else "indirizzo non mappato")


def cmd_strings(mem, minlen=4):
    for base, data in mem:
        cur = b""; start = 0
        for i, b in enumerate(data):
            if 32 <= b < 127:
                if not cur:
                    start = i
                cur += bytes([b])
            else:
                if len(cur) >= minlen:
                    print(f"{base + start:#018x}: {cur.decode('ascii', 'replace')}")
                cur = b""
        if len(cur) >= minlen:
            print(f"{base + start:#018x}: {cur.decode('ascii', 'replace')}")


def cmd_grep(mem, needle, ctx=32):
    pat = needle.encode()
    for base, data in mem:
        s = 0
        while (i := data.find(pat, s)) >= 0:
            lo = max(0, i - ctx)
            print(f"\n>>> trovato a {base + i:#018x}")
            print(hexdump(data[lo:i + len(pat) + ctx], base + lo))
            s = i + 1


def cmd_carve(mem, outdir):
    os.makedirs(outdir, exist_ok=True)
    with open(os.path.join(outdir, "index.tsv"), "w") as idx:
        idx.write("base_address\tsize\tfilename\n")
        for base, data in mem:
            name = f"{base:016x}.bin"
            open(os.path.join(outdir, name), "wb").write(data)
            idx.write(f"{base:#018x}\t{len(data)}\t{name}\n")
    print(f"scritte {len(mem)} regioni in {outdir}/ (vedi index.tsv)")


def main():
    if len(sys.argv) < 3:
        print(__doc__); return
    cmd, path, args = sys.argv[1], sys.argv[2], sys.argv[3:]
    mem = load(path)
    if cmd == "list":
        cmd_list(mem)
    elif cmd == "hex":
        cmd_hex(mem, int(args[0], 0), int(args[1], 0) if len(args) > 1 else 256)
    elif cmd == "strings":
        cmd_strings(mem, int(args[0]) if args else 4)
    elif cmd == "grep":
        cmd_grep(mem, args[0], int(args[1]) if len(args) > 1 else 32)
    elif cmd == "carve":
        cmd_carve(mem, args[0])
    else:
        print("comando sconosciuto\n", __doc__)


if __name__ == "__main__":
    main()
