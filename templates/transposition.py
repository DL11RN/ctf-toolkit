#!/usr/bin/env python3
"""
transposition.py — decodifica una trasposizione colonnare (e varianti).

  echo "<enc>" | python3 templates/transposition.py
      AUTO: prova il numero di colonne (ordine naturale) e mostra le decodifiche
      che SEMBRANO una flag (iniziano con  parola{...}  ).

  python3 templates/transposition.py <enc> <k>
      decodifica con k colonne, ordine di lettura 0..k-1 (il caso piu' comune).

  python3 templates/transposition.py <enc> auto [opzioni]
      --cols A-B    intervallo di colonne da provare (default 2-16)
      --brute       prova anche tutti gli ORDINI di colonna (se k! <= --max-perm)
      --max-perm N  limite permutazioni per brute (default 5040 = 7!)
      --flag REGEX  pattern (ANCORATO all'inizio) per riconoscere la flag
                    (default:  [A-Za-z]\\w{0,15}\\{[^{}]+\\} )
      --all         stampa comunque TUTTE le decodifiche a ordine naturale
      --keep-pad    non togliere gli '_' di padding finali

Schema: il chiaro e' scritto per righe in k colonne; il cifrato e' la
concatenazione delle colonne (lette in un certo ordine). Per decodificare si
rimettono le colonne e si legge per righe. Se len non e' multiplo di k alcune
colonne sono piu' lunghe di 1 (gestito). Nessuna dipendenza: solo Python.
"""
import re
import sys
from itertools import permutations
from math import factorial

FLAG_DEFAULT = r"(?i)(?:flag|ctf|key|pwn|htb|ccit|cyber|olicyber)\w*\{[^{}]+\}"


def die(msg):
    sys.exit("[!] " + msg)


def decode(ct, order):
    """Decodifica colonnare. `order` = indici di colonna nell'ordine in cui
    compaiono nel cifrato. Gestisce colonne di lunghezza diversa."""
    k = len(order)
    L = len(ct)
    nrows = -(-L // k)                 # ceil(L/k)
    rem = L % k                        # colonne 'lunghe'; rem==0 => tutte uguali
    col_len = [nrows if (rem == 0 or c < rem) else nrows - 1 for c in range(k)]
    cols = [""] * k
    pos = 0
    for c in order:
        cols[c] = ct[pos:pos + col_len[c]]
        pos += col_len[c]
    out = []
    for r in range(nrows):
        for c in range(k):
            if r < len(cols[c]):
                out.append(cols[c][r])
    return "".join(out)


def opt_val(args, name, default=None):
    if name in args:
        i = args.index(name)
        if i + 1 >= len(args):
            die(f"manca il valore per {name}")
        return args[i + 1]
    return default


def main():
    argv = sys.argv[1:]
    flags = {"--brute", "--all", "--keep-pad"}
    brute = "--brute" in argv
    show_all = "--all" in argv
    keep_pad = "--keep-pad" in argv

    cols_range = opt_val(argv, "--cols", "2-16")
    max_perm = opt_val(argv, "--max-perm", "5040")
    flag_re = opt_val(argv, "--flag", FLAG_DEFAULT)

    # posizionali = tutto cio' che non e' un flag o un valore di opzione
    skip = set()
    for name in ("--cols", "--max-perm", "--flag"):
        if name in argv:
            i = argv.index(name)
            skip.update({i, i + 1})
    pos = [a for i, a in enumerate(argv)
           if i not in skip and a not in flags and not a.startswith("--")]

    # input + modo. Il cifrato e' il 1o posizionale, SALVO sia solo un token di
    # modo ('auto' o un numero): in quel caso arriva da stdin. Cosi' 'enc' come
    # argomento non resta mai in attesa su stdin.
    if pos and pos[0] != "auto" and not pos[0].isdigit():
        enc = pos[0]
        modeargs = pos[1:]
    else:
        if sys.stdin.isatty():
            sys.exit(__doc__)          # niente da leggere, non bloccarsi
        enc = sys.stdin.read()
        modeargs = pos
    enc = enc.strip("\r\n")
    if not enc:
        die("input vuoto (passa il cifrato come argomento o su stdin)")

    try:
        max_perm = int(max_perm)
    except ValueError:
        die(f"--max-perm non valido: '{max_perm}'")
    try:
        flag_rx = re.compile(flag_re)
    except re.error as e:
        die(f"--flag regex non valida: {e}")

    finish = (lambda s: s) if keep_pad else (lambda s: s.rstrip("_"))

    # --- modo 1: k esplicito ---
    if modeargs and modeargs[0] != "auto":
        try:
            k = int(modeargs[0])
        except ValueError:
            die(f"k non valido: '{modeargs[0]}' (numero di colonne, o 'auto')")
        if not (1 <= k <= len(enc)):
            die(f"k fuori range: 1..{len(enc)}")
        print(finish(decode(enc, list(range(k)))))
        return

    # --- modo auto ---
    try:
        a, _, b = cols_range.partition("-")
        lo, hi = int(a), int(b)
    except ValueError:
        die(f"--cols non valido: '{cols_range}' (usa p.es. 2-16)")
    lo, hi = max(2, lo), min(hi, len(enc))

    # tabella: una decodifica per numero di colonne (ordine naturale 0..k-1)
    results = [(k, finish(decode(enc, list(range(k))))) for k in range(lo, hi + 1)]
    flagged = [(k, d) for k, d in results if flag_rx.match(d)]

    print("[i] decodifiche per numero di colonne (ordine naturale):", file=sys.stderr)
    for k, d in results:
        print(f"  k={k:<2}: {d}{'   <-- flag?' if flag_rx.match(d) else ''}")

    # brute: prova tutti gli ORDINI di colonna, mostra solo quelli tipo-flag
    extra, seen = [], {d for _, d in flagged}
    if brute:
        for k in range(lo, hi + 1):
            if factorial(k) > max_perm:
                continue
            for p in permutations(range(k)):
                if list(p) == list(range(k)):
                    continue
                d = finish(decode(enc, list(p)))
                if flag_rx.match(d) and d not in seen:
                    seen.add(d)
                    extra.append((k, "".join(map(str, p)), d))
        if extra:
            print(f"[+] {len(extra)} candidati tipo-flag da ordini di colonna:", file=sys.stderr)
            for k, ordtxt, d in extra[:50]:
                print(f"  k={k} ordine={ordtxt}: {d}")

    if flagged:
        print(f"[+] probabile flag: {flagged[0][1]}", file=sys.stderr)
    elif not extra:
        print("[i] nessun match 'tipo-flag': guarda la tabella sopra e scegli la riga "
              "leggibile, o usa --brute / --flag REGEX.", file=sys.stderr)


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
