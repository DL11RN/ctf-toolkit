#!/usr/bin/env python3
"""
Proof of Work solver generico per CTF. Solo libreria standard
(opzionali: numpy per le tabelle precalcolate, gmpy2 per kCTF ~10x piu' veloce).

Formati riconosciuti in automatico (comando `parse` / `remote`):
  - prefisso/suffisso dell'hash:   sha256(bytes.fromhex(x)) starts with 3ff5d8 | md5(X)[:5] == 'abcde' | sha1(X)[-6:] = 86d113
  - hash completo con XXXX:        sha256(XXXX + salt) == <64 hex>        (anche ****, ????, ordine invertito)
  - bit a zero:                    sha256(prefix + S) has 22 leading zero bits | sha256(unhex("ab12" + S)) ends with 32 zero bits
  - formato Balsn:                 sha256(prefix + ???) == 0000000000(22)
  - stringa con prefisso imposto:  string starting with 'abc' such that sha1(...) ...
  - hashcash:                      hashcash -mb26 risorsa
  - kCTF / redpwn (sloth, non e' un hash):  ... solve s.AAU5.AACV7mM375HM8wElUbxsknqD

Uso (in venv: python3 -m venv .venv && source .venv/bin/activate):
  python3 pow_solver.py parse "sha256(XXXX+abc) == 1f2e..."     # riconosce, stima, risolve, stampa la risposta
  python3 pow_solver.py estimate "Give me x so that sha256(...) starts with 3ff5d8"
  python3 pow_solver.py remote HOST PORT                        # loop: risolve ogni round e stampa il resto (flag)
  python3 pow_solver.py remote HOST PORT --interactive          # dopo il PoW passa a te il terminale
  python3 pow_solver.py solve --algo sha256 --prefix-hex ab12 --lzbits 26 --answer hex
  python3 pow_solver.py kctf s.AAU5.AACV7mM375HM8wElUbxsknqD
  python3 pow_solver.py hashcash 26 risorsa
  python3 pow_solver.py table build --bits 27 [opzioni del template]   # serve numpy
  python3 pow_solver.py remote HOST PORT --table pow_table.npy        # round istantanei
  python3 pow_solver.py bench --algo sha256
Le opzioni di `solve` funzionano anche con parse/remote per correggere cio' che il parser ha dedotto.
Da script:  from pow_solver import solve_line ; risposta = solve_line(riga_del_server)

Didattico, da usare sulle sfide assegnate.
"""
import argparse
import base64
import hashlib
import itertools
import json
import math
import os
import re
import select
import socket
import string
import sys
import time
from multiprocessing import Pool, cpu_count

ALGOS = ["sha3_224", "sha3_256", "sha3_384", "sha3_512", "blake2b", "blake2s",
         "sha224", "sha256", "sha384", "sha512", "sha1", "md5"]
CHARSETS = {
    "digits": string.digits, "lower": string.ascii_lowercase, "upper": string.ascii_uppercase,
    "alpha": string.ascii_letters, "alnum": string.ascii_letters + string.digits,
    "hex": "0123456789abcdef", "printable": "".join(chr(c) for c in range(33, 127)),
    "b64": string.ascii_letters + string.digits + "+/", "lowernum": string.ascii_lowercase + string.digits,
}


def log(*a):
    print(*a, file=sys.stderr, flush=True)


# ============================================================ specifica
def new_spec():
    """Descrive il problema. Tutti i campi sono serializzabili (servono ai processi worker)."""
    return {
        "kind": "hash",          # hash | kctf | hashcash
        "algo": "sha256",
        "pre": b"", "suf": b"",  # byte fissi prima/dopo la parte incognita
        "mode": "charset",       # charset (stringhe da un alfabeto) | counter (byte grezzi)
        "charset": CHARSETS["alnum"],
        "minlen": 1, "maxlen": 8,
        "width": 0,              # byte del contatore (0 = automatico)
        "answer": "raw",         # raw | hex | b64 | full | fullhex
        "conds": [],             # [("prefix", hex) | ("suffix", hex) | ("equal", hex) | ("lzbits", n) | ("tzbits", n) | ("contains", hex)]
        "extra": {},             # kctf: challenge ; hashcash: bits, resource
        "why": [],               # cosa ha dedotto il parser
    }


def difficulty_bits(spec):
    """log2 dei tentativi attesi."""
    if spec["kind"] == "kctf":
        return None
    if spec["kind"] == "hashcash":
        return spec["extra"]["bits"]
    b = 0.0
    for c, v in spec["conds"]:
        if c in ("prefix", "suffix"):
            b += 4 * len(v)
        elif c in ("lzbits", "tzbits"):
            b += v
        elif c == "equal":
            b += 4 * len(v)
        elif c == "contains":
            b += max(0, 4 * len(v) - 6)
    space = search_space_bits(spec)
    return min(b, space) if space is not None else b


def search_space_bits(spec):
    if spec["mode"] != "charset":
        return None
    n = len(spec["charset"])
    return math.log2(sum(n ** L for L in range(spec["minlen"], spec["maxlen"] + 1)))


def describe(spec):
    k = spec["kind"]
    if k == "kctf":
        diff = decode_kctf(spec["extra"]["challenge"])[0]
        return f"kCTF/redpwn sloth, difficolta' {diff} (passi sequenziali, NON parallelizzabile)"
    if k == "hashcash":
        e = spec["extra"]
        return f"hashcash: sha1 con {e['bits']} bit a zero iniziali, risorsa {e['resource']!r}"
    conds = ", ".join(f"{c}={v}" for c, v in spec["conds"])
    unk = (f"contatore di byte" if spec["mode"] == "counter"
           else f"stringa {spec['minlen']}-{spec['maxlen']} car. da {len(spec['charset'])} simboli")
    return (f"{spec['algo']}( {spec['pre']!r} + <{unk}> + {spec['suf']!r} )  condizioni: {conds}  "
            f"risposta: {spec['answer']}")


def estimate(spec, workers=None):
    workers = workers or cpu_count()
    b = difficulty_bits(spec)
    if spec["kind"] == "kctf":
        diff = decode_kctf(spec["extra"]["challenge"])[0]
        return f"~{diff / 1337 * (1 if _have_gmpy() else 10):.1f} s (stima kCTF: 1337 ~ 1 s con gmpy2)"
    tries = 2 ** b
    t1 = tries / measure_speed(spec["algo"] if spec["kind"] == "hash" else "sha1")
    tn = t1 / workers
    tip = ("brute force semplice va bene" if tn < 1 else
           "parallelo su tutti i core (automatico)" if tn < 30 else
           "pesante: tabella precalcolata se il template e' fisso, altrimenti C/hashcat")
    return (f"~2^{b:.1f} = {tries:,.0f} tentativi attesi -> ~{t1:.1f} s su 1 core, ~{tn:.1f} s su {workers} core. {tip}. "
            f"Nota: e' una MEDIA, singoli round possono costare molto di piu'.")


def measure_speed(algo, secs=0.2, _cache={}):
    """hash/s su un core, misurati al volo (0.2 s)."""
    if algo not in _cache:
        h = getattr(hashlib, algo); n = 0; t0 = time.time()
        while time.time() - t0 < secs:
            for i in range(5000):
                h(i.to_bytes(8, "big")).digest()
            n += 5000
        _cache[algo] = n / (time.time() - t0) * 0.8     # margine per copy()/update() e controlli
    return _cache[algo]


# ============================================================ controllo hash
def make_check(conds):
    """Funzione veloce che controlla il digest (bytes) contro le condizioni."""
    fns = []
    for c, v in conds:
        if c == "prefix":
            even, nib = v[: len(v) // 2 * 2], (int(v[-1], 16) if len(v) % 2 else None)
            pb = bytes.fromhex(even); k = len(pb)
            fns.append((lambda d, pb=pb: d.startswith(pb)) if nib is None
                       else (lambda d, pb=pb, k=k, nib=nib: d.startswith(pb) and d[k] >> 4 == nib))
        elif c == "suffix":
            if len(v) % 2 == 0:
                sb = bytes.fromhex(v); fns.append(lambda d, sb=sb: d.endswith(sb))
            else:
                sb = bytes.fromhex(v[1:]); nib = int(v[0], 16); k = len(sb) + 1
                fns.append(lambda d, sb=sb, nib=nib, k=k: d.endswith(sb) and (d[-k] & 15) == nib)
        elif c == "equal":
            eb = bytes.fromhex(v); fns.append(lambda d, eb=eb: d == eb)
        elif c == "lzbits":
            zb, r = divmod(v, 8); z = bytes(zb)
            fns.append((lambda d, z=z: d.startswith(z)) if r == 0
                       else (lambda d, z=z, zb=zb, r=r: d.startswith(z) and d[zb] >> (8 - r) == 0))
        elif c == "tzbits":
            zb, r = divmod(v, 8); z = bytes(zb); m = (1 << r) - 1
            fns.append((lambda d, z=z: d.endswith(z)) if r == 0
                       else (lambda d, z=z, zb=zb, m=m: d.endswith(z) and (d[-zb - 1] & m) == 0))
        elif c == "contains":
            fns.append(lambda d, v=v: v in d.hex())
        else:
            raise ValueError(f"condizione sconosciuta {c}")
    if len(fns) == 1:
        return fns[0]
    return lambda d: all(f(d) for f in fns)


def format_answer(spec, x):
    a = spec["answer"]
    full = spec["pre"] + x + spec["suf"]
    if a == "raw":
        return x.decode("latin1")
    if a == "hex":
        return x.hex()
    if a == "b64":
        return base64.b64encode(x).decode()
    if a == "full":
        return full.decode("latin1")
    if a == "fullhex":
        return full.hex()
    raise ValueError(a)


def counter_width(spec):
    if spec["width"]:
        return spec["width"]
    b = difficulty_bits(spec) or 24
    return max(4, math.ceil((b + 8) / 8))


# ============================================================ worker paralleli
def _worker(task):
    spec, part, nparts = task
    h0 = getattr(hashlib, spec["algo"])(spec["pre"])
    suf = spec["suf"]
    check = make_check(spec["conds"])
    if spec["mode"] == "counter":
        w = counter_width(spec)
        i = part
        while True:
            x = i.to_bytes(w, "big")
            h = h0.copy(); h.update(x)
            if suf:
                h.update(suf)
            if check(h.digest()):
                return x
            i += nparts
    cs = spec["charset"].encode("latin1")
    firsts = cs[part::nparts]
    for L in range(spec["minlen"], spec["maxlen"] + 1):
        for f in firsts:
            fb = bytes([f])
            if L == 1:
                tails = [b""]
            else:
                tails = map(bytes, itertools.product(cs, repeat=L - 1))
            for t in tails:
                x = fb + t
                h = h0.copy(); h.update(x)
                if suf:
                    h.update(suf)
                if check(h.digest()):
                    return x
    return None


def brute(spec, workers=None, timeout=None):
    workers = workers or cpu_count()
    n = workers if spec["mode"] == "counter" else min(workers * 4, len(spec["charset"]))
    t0 = time.time()
    if workers == 1:
        res = None
        for p in range(n):
            res = _worker((spec, p, n))
            if res is not None:
                break
    else:
        res = None
        with Pool(workers) as pool:
            it = pool.imap_unordered(_worker, [(spec, p, n) for p in range(n)])
            try:
                for r in it:
                    if r is not None:
                        res = r
                        break
                    if timeout and time.time() - t0 > timeout:
                        break
            finally:
                pool.terminate()
    if res is None:
        return None
    log(f"[+] trovato in {time.time() - t0:.2f} s")
    return format_answer(spec, res)


# ============================================================ tabella precalcolata
def _table_meta(spec, K):
    return {"algo": spec["algo"], "pre": spec["pre"].hex(), "suf": spec["suf"].hex(), "mode": spec["mode"],
            "width": counter_width(spec) if spec["mode"] == "counter" else 0,
            "charset": spec["charset"] if spec["mode"] == "charset" else "",
            "len": spec["maxlen"] if spec["mode"] == "charset" else 0, "K": K}


def _index_to_x(meta, i):
    if meta["mode"] == "counter":
        return i.to_bytes(meta["width"], "big")
    cs, L = meta["charset"], meta["len"]
    out = []
    for _ in range(L):
        i, r = divmod(i, len(cs))
        out.append(cs[r])
    return "".join(reversed(out)).encode("latin1")


def _table_worker(task):
    from array import array
    meta, start, end = task
    K = meta["K"]
    t = array("I", [0xFFFFFFFF]) * (1 << (4 * K))
    h0 = getattr(hashlib, meta["algo"])(bytes.fromhex(meta["pre"]))
    suf = bytes.fromhex(meta["suf"])
    shift = 8 * 4 - 4 * K       # prendo i primi K nibble dai primi 4 byte
    for i in range(start, end):
        h = h0.copy(); h.update(_index_to_x(meta, i))
        if suf:
            h.update(suf)
        d = h.digest()
        k = int.from_bytes(d[:4], "big") >> shift
        if t[k] == 0xFFFFFFFF:
            t[k] = i
    return t.tobytes()


def table_build(spec, bits, K, path, workers=None):
    import numpy as np
    if K > 6:
        sys.exit("[!] chiave massima 6 nibble (2^24 voci, 64 MB per processo)")
    meta = _table_meta(spec, K)
    total = 1 << bits
    if spec["mode"] == "charset":
        total = min(total, len(spec["charset"]) ** spec["maxlen"])
    workers = workers or cpu_count()
    step = max(1, total // (workers * 4))
    tasks = [(meta, s, min(s + step, total)) for s in range(0, total, step)]
    log(f"[*] tabella: {total:,} candidati, chiave = primi {K} nibble, {workers} core")
    t0 = time.time()
    table = np.full(1 << (4 * K), 0xFFFFFFFF, dtype=np.uint32)
    with Pool(workers) as pool:
        for part in pool.imap_unordered(_table_worker, tasks):
            p = np.frombuffer(part, dtype=np.uint32)
            table = np.where(table == 0xFFFFFFFF, p, table)
    np.save(path, table)
    with open(path + ".json", "w") as f:
        json.dump(meta, f)
    log(f"[+] {path} in {time.time() - t0:.0f} s, copertura {(table != 0xFFFFFFFF).mean() * 100:.2f}%")


def table_lookup(spec, path, _cache={}):
    import numpy as np
    if path not in _cache:
        with open(path + ".json") as f:
            meta = json.load(f)
        _cache[path] = (np.load(path), meta)
    table, meta = _cache[path]
    want = _table_meta(spec, meta["K"])
    same = all(want[k] == meta[k] for k in ("algo", "pre", "suf", "mode", "charset"))
    if meta["mode"] == "charset":
        same = same and spec["minlen"] == spec["maxlen"] == meta["len"]
    if not same:
        log("[i] tabella non compatibile con questa sfida (template diverso): uso il brute force")
        return None
    pref = [v for c, v in spec["conds"] if c == "prefix"]
    if len(spec["conds"]) != 1 or not pref:
        return None
    t, K = pref[0], meta["K"]
    if len(t) >= K:
        i = int(table[int(t[:K], 16)])
    else:
        lo = int(t, 16) << (4 * (K - len(t))); hi = lo + (1 << (4 * (K - len(t))))
        seg = table[lo:hi]; nz = np.nonzero(seg != 0xFFFFFFFF)[0]
        i = int(seg[nz[0]]) if len(nz) else 0xFFFFFFFF
    if i == 0xFFFFFFFF:
        return None
    x = _index_to_x(meta, i)
    d = getattr(hashlib, spec["algo"])(spec["pre"] + x + spec["suf"]).digest()
    return format_answer(spec, x) if make_check(spec["conds"])(d) else None


# ============================================================ kCTF / redpwn (sloth)
KCTF_MOD = 2 ** 1279 - 1


def _have_gmpy():
    try:
        import gmpy2  # noqa: F401
        return True
    except ImportError:
        return False


def decode_kctf(ch):
    parts = ch.strip().split(".")
    if parts[0] != "s":
        raise ValueError("versione kCTF sconosciuta (atteso 's.')")
    return [int.from_bytes(base64.b64decode(p), "big") for p in parts[1:]]


def encode_kctf_num(n):
    size = (n.bit_length() // 24) * 3 + 3
    return base64.b64encode(n.to_bytes(size, "big")).decode()


def kctf_solve(ch):
    diff, x = decode_kctf(ch)
    exp = (KCTF_MOD + 1) // 4
    t0 = time.time()
    if _have_gmpy():
        import gmpy2
        x = gmpy2.mpz(x)
        for _ in range(diff):
            x = gmpy2.powmod(x, exp, KCTF_MOD).bit_flip(0)
        x = int(x)
    else:
        log("[i] gmpy2 non installato: ~10x piu' lento (pip install gmpy2)")
        for _ in range(diff):
            x = pow(x, exp, KCTF_MOD) ^ 1
    log(f"[+] kCTF risolto in {time.time() - t0:.1f} s")
    return "s." + encode_kctf_num(x)


def kctf_verify(ch, sol):
    diff, x = decode_kctf(ch)
    y = decode_kctf(sol)[0]
    for _ in range(diff):
        y = pow(y ^ 1, 2, KCTF_MOD)
    return x == y or KCTF_MOD - x == y


# ============================================================ hashcash
def hashcash_mint(bits, resource, stamp_seconds=False, keep_case=False):
    if not keep_case:
        resource = resource.lower()       # il tool `hashcash` originale la scrive in minuscolo
    fmt = "%y%m%d%H%M%S" if stamp_seconds else "%y%m%d"
    rand = base64.b64encode(os.urandom(12)).decode().rstrip("=").replace("+", "x").replace("/", "y")[:16]
    head = f"1:{bits}:{time.strftime(fmt)}:{resource}::{rand}:".encode()
    spec = new_spec()
    spec.update(algo="sha1", pre=head, mode="charset", charset="0123456789abcdef", minlen=1, maxlen=12,
                answer="full", conds=[("lzbits", bits)])
    return brute(spec)


# ============================================================ parser automatico
PLACEHOLDER = re.compile(r"^(?:X{2,}|x{2,}|\*{2,}|\?{2,}|_{2,}|\.{3,}|[xXsS]|answer|input|your[_ ]?input|suffix|nonce|work|proof|data)$")
NUMWORDS = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8}


def _call_arg(text, start):
    """Restituisce il contenuto tra parentesi bilanciate a partire da text[start] == '('."""
    depth = 0
    for i in range(start, len(text)):
        if text[i] == "(":
            depth += 1
        elif text[i] == ")":
            depth -= 1
            if depth == 0:
                return text[start + 1:i], i
    return None, None


def _split_plus(expr):
    parts, depth, cur, q = [], 0, "", None
    for ch in expr:
        if q:
            cur += ch
            if ch == q:
                q = None
            continue
        if ch in "\"'":
            q = ch
        elif ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
        if ch == "+" and depth == 0:
            parts.append(cur.strip()); cur = ""
        else:
            cur += ch
    parts.append(cur.strip())
    return [p for p in parts if p]


def _unquote(s):
    s = s.strip()
    if len(s) >= 2 and s[0] in "\"'" and s[-1] == s[0]:
        return s[1:-1], True
    for p in ("b'", 'b"'):
        if s.startswith(p) and s.endswith(s[1]):
            return s[2:-1], True
    return s, False


def parse_line(text):
    """Riconosce la sfida PoW nel testo. Restituisce una spec o None."""
    t = text.replace("\r", "")
    m = re.search(r"\b(s\.[A-Za-z0-9+/]+=*\.[A-Za-z0-9+/]+=*)", t)
    if m and re.search(r"pow|solve|proof|kctf|pwn\.red", t, re.I):
        spec = new_spec(); spec["kind"] = "kctf"; spec["extra"] = {"challenge": m.group(1)}
        spec["why"].append("stringa s.<diff>.<x> = schema kCTF/redpwn")
        return spec
    m = re.search(r"hashcash\s+(?:-m\s*)?(?:-m?b\s*=?\s*(\d+)|-m\s+-b\s*(\d+))\s+(\S+)", t)
    if m:
        spec = new_spec(); spec["kind"] = "hashcash"
        spec["extra"] = {"bits": int(m.group(1) or m.group(2)), "resource": m.group(3)}
        spec["why"].append("comando hashcash")
        return spec

    am = re.search(r"\b(" + "|".join(ALGOS) + r")\s*\(", t, re.I)
    if not am:
        return None
    spec = new_spec()
    spec["algo"] = am.group(1).lower()
    arg, end = _call_arg(t, am.end() - 1)
    if arg is None:
        return None
    after = t[end + 1:]
    low = t.lower()

    # --- input: hex-decodificato?
    hexin = False
    im = re.match(r"\s*(?:bytes\.fromhex|unhex|binascii\.unhexlify|unhexlify|bytes\.fromhex)\s*\((.*)\)\s*$", arg, re.S)
    if im:
        hexin, arg = True, im.group(1)
    em = re.match(r"\s*(.*?)\.encode\(\s*\)\s*$", arg, re.S)
    if em:
        arg = em.group(1)
    parts = _split_plus(arg)
    unk_i = None
    for i, p in enumerate(parts):
        val, quoted = _unquote(p)
        if not quoted and PLACEHOLDER.match(val):
            unk_i = i
            if re.fullmatch(r"X{2,}|x{2,}|\*{2,}|\?{2,}|_{2,}", val) and val[0] != "?":
                spec["minlen"] = spec["maxlen"] = len(val)
                spec["why"].append(f"incognita di {len(val)} caratteri ({val})")
            elif val.startswith("?"):
                spec["why"].append("incognita di lunghezza libera (???)")
            break
    if unk_i is None:
        if len(parts) == 1:
            unk_i = 0                      # sha256(x)
        else:
            unk_i = len(parts) - 1         # caso peggiore: ultima parte
    def resolve(p):
        val, quoted = _unquote(p)
        if not quoted and re.fullmatch(r"[A-Za-z_]\w*", val):
            d = re.search(r"\b" + re.escape(val) + r"\s*(?:=|:|is)\s*['\"]?([^\s'\",)]+)", t)
            if d:
                spec["why"].append(f"{val} = {d.group(1)!r} (definito nella riga)")
                return d.group(1)
        return val
    lit = lambda ps: b"".join((bytes.fromhex(resolve(p)) if hexin else resolve(p).encode()) for p in ps)
    try:
        spec["pre"], spec["suf"] = lit(parts[:unk_i]), lit(parts[unk_i + 1:])
    except ValueError:
        return None
    if hexin:
        spec["mode"], spec["answer"] = "counter", "hex"
        spec["why"].append("input hex-decodificato: contatore di byte, risposta in hex")

    # --- vincoli sulla stringa
    m = re.search(r"len\s*\(\s*\w+\s*\)\s*={1,2}\s*(\d+)|length\s+(?:of\s+)?(\d+)|(\d+)\s+(?:chars|characters|caratteri)", low)
    if m:
        L = int(next(g for g in m.groups() if g))
        spec["minlen"] = spec["maxlen"] = L
        spec["why"].append(f"lunghezza fissa {L}")
    for name, words in (("printable", ("printable", "stampabil")), ("hex", ("hex string", "hexadecimal string")),
                        ("lower", ("lowercase letters",)), ("digits", ("digits only", "only digits", "numeric"))):
        if any(w in low for w in words) and not hexin:
            spec["charset"] = CHARSETS[name]; spec["why"].append(f"alfabeto {name}")
    m = re.search(r"(?:string|input|answer|x|stringa)\s+(?:that\s+|which\s+|che\s+)?(?:starts?|starting|begins?|beginning|inizia)\s+with\s+['\"]([^'\"]+)['\"]", t, re.I)
    if m and not spec["pre"]:
        spec["pre"] = m.group(1).encode(); spec["answer"] = "full"
        spec["why"].append(f"la stringa deve iniziare con {m.group(1)!r}: invio la stringa intera")

    # --- condizione sull'hash
    hx = r"['\"]?([0-9a-fA-F]+)['\"]?"
    rules = [
        (r"\)\s*\[\s*:\s*(\d+)\s*\]\s*={1,2}\s*" + hx, lambda g: ("prefix", g[1])),
        (r"\)\s*\[\s*-\s*(\d+)\s*:\s*\]\s*={1,2}\s*" + hx, lambda g: ("suffix", g[1])),
        (r"==\s*(0+)\s*\(\s*(\d+)\s*\)", lambda g: ("lzbits", int(g[1]))),
        (r"(?:ends?|ending|finisc\w*)\s+with\s+(\d+)\s+(?:zero|0)\s*bits?|(\d+)\s+trailing\s+(?:zero|0)(?:e?s)?\s*(?:bits?)?",
         lambda g: ("tzbits", int(g[0] or g[1]))),
        (r"(\d+)\s+(?:leading\s+)?zero(?:es|s)?\s*(?:bits?|in binary|binary)|(\d+)\s+(?:leading\s+)?(?:0|zero)\s*bits?",
         lambda g: ("lzbits", int(g[0] or g[1]))),
        (r"(?:starts?|starting|begins?|beginning|inizia)\s+with\s+(\d+|" + "|".join(NUMWORDS) + r")\s+(?:hex\s+)?zero(?:e?s)?\b",
         lambda g: ("prefix", "0" * int(NUMWORDS.get(g[0], g[0])))),
        (r"(?:starts?|starting|begins?|beginning|inizia)\s+with\s+(?:the\s+)?(?:hex\s+)?" + hx, lambda g: ("prefix", g[0])),
        (r"(?:ends?|ending|finisce)\s+with\s+(?:the\s+)?(?:hex\s+)?" + hx, lambda g: ("suffix", g[0])),
        (r"={1,2}\s*['\"]?([0-9a-fA-F]{32,128})['\"]?", lambda g: ("equal", g[0])),
    ]
    zone = t[end:]
    for rx, mk in rules:
        m = re.search(rx, zone, re.I) or re.search(rx, after, re.I)
        if m:
            c = mk(m.groups())
            if c[0] in ("prefix", "suffix", "equal"):
                c = (c[0], c[1].lower())
            spec["conds"].append(c)
            spec["why"].append(f"condizione {c[0]} {c[1]}")
            break
    if not spec["conds"]:
        return None
    if spec["conds"][0][0] == "equal" and spec["maxlen"] > 6 and spec["mode"] == "charset":
        spec["maxlen"] = min(spec["maxlen"], 5)
        spec["why"].append("hash completo: ha senso solo con incognita corta (limito a 5)")
    return spec


def normalize(spec):
    """Con lunghezza libera parto da una lunghezza sufficiente a contenere la difficolta' (evita di sprecare tempo)."""
    if (spec["kind"] == "hash" and spec["mode"] == "charset" and spec["minlen"] == 1 and spec["conds"]
            and spec["conds"][0][0] != "equal"):
        n = len(spec["charset"])
        spec["minlen"] = max(1, math.ceil((difficulty_bits(spec) + 2) / math.log2(n)))
        spec["maxlen"] = max(spec["maxlen"], spec["minlen"] + 3)
    return spec


def solve_spec(spec, workers=None, table=None, timeout=None):
    k = spec["kind"]
    if k == "kctf":
        return kctf_solve(spec["extra"]["challenge"])
    if k == "hashcash":
        return hashcash_mint(spec["extra"]["bits"], spec["extra"]["resource"])
    normalize(spec)
    if table and os.path.exists(table):
        ans = table_lookup(spec, table)
        if ans is not None:
            return ans
    ans = brute(spec, workers, timeout)
    if ans is None and spec["mode"] == "charset" and spec["charset"] == CHARSETS["alnum"]:
        log("[i] niente con l'alfabeto alfanumerico: riprovo con tutti i caratteri stampabili")
        spec = dict(spec, charset=CHARSETS["printable"])
        ans = brute(spec, workers, timeout)
    return ans


def verify(spec, ans):
    if spec["kind"] == "kctf":
        return kctf_verify(spec["extra"]["challenge"], ans)
    if spec["kind"] == "hashcash":
        d = hashlib.sha1(ans.encode()).digest()
        return make_check([("lzbits", spec["extra"]["bits"])])(d)
    a = spec["answer"]
    if a in ("full", "fullhex"):
        data = ans.encode("latin1") if a == "full" else bytes.fromhex(ans)
    else:
        x = {"raw": lambda s: s.encode("latin1"), "hex": bytes.fromhex, "b64": base64.b64decode}[a](ans)
        data = spec["pre"] + x + spec["suf"]
    return make_check(spec["conds"])(getattr(hashlib, spec["algo"])(data).digest())


def solve_line(line, workers=None, table=None, **override):
    spec = parse_line(line)
    if spec is None:
        raise ValueError("sfida PoW non riconosciuta: usa `solve` con le opzioni manuali")
    spec.update(override)
    return solve_spec(spec, workers, table)


# ============================================================ rete
def remote_loop(host, port, args, overrides):
    s = socket.create_connection((host, port), timeout=args.connect_timeout)
    s.settimeout(None)
    buf, solved, last = b"", 0, time.time()
    out = sys.stdout.buffer
    while True:
        r, _, _ = select.select([s], [], [], 0.25)
        if r:
            data = s.recv(65536)
            if not data:
                log("\n[-] connessione chiusa dal server")
                break
            out.write(data); out.flush()
            buf += data; last = time.time()
            continue
        # nessun dato nuovo: provo a riconoscere una sfida in cio' che e' arrivato
        if buf:
            text = buf[-4096:].decode("latin1")
            if args.match:
                m = re.search(args.match, text, re.S)
                spec = manual_spec(args, m.groupdict()) if m else None
            else:
                spec = parse_line(text)
                if spec:
                    apply_overrides(spec, overrides)
            if spec:
                log(f"\n[*] {describe(spec)}")
                ans = solve_spec(spec, args.workers, args.table)
                if ans is None:
                    log("[!] nessuna soluzione trovata"); break
                s.sendall(ans.encode("latin1") + b"\n")
                solved += 1
                log(f"[>] round {solved}: {ans}")
                buf = b""
                if args.interactive and (not args.rounds or solved >= args.rounds):
                    interactive(s); return
                continue
            buf = buf[-8192:]
        if time.time() - last > args.idle:
            log(f"\n[*] nessuna nuova sfida da {args.idle}s (round risolti: {solved})")
            if args.interactive:
                interactive(s)
            break
    s.close()


def interactive(s):
    log("[*] modalita' interattiva (Ctrl-D per uscire)")
    while True:
        r, _, _ = select.select([s, sys.stdin], [], [])
        if s in r:
            d = s.recv(65536)
            if not d:
                log("[-] connessione chiusa"); return
            sys.stdout.buffer.write(d); sys.stdout.flush()
        if sys.stdin in r:
            line = sys.stdin.buffer.readline()
            if not line:
                return
            s.sendall(line)


# ============================================================ CLI
def add_spec_args(p):
    g = p.add_argument_group("template dell'input  (hash = ALGO(prefix + X + suffix))")
    g.add_argument("--algo", choices=ALGOS)
    g.add_argument("--prefix", help="testo fisso prima dell'incognita")
    g.add_argument("--prefix-hex", help="byte fissi prima (hex)")
    g.add_argument("--suffix", help="testo fisso dopo l'incognita")
    g.add_argument("--suffix-hex", help="byte fissi dopo (hex)")
    g.add_argument("--charset", help=f"nome ({', '.join(CHARSETS)}) o caratteri espliciti")
    g.add_argument("--len", type=int, help="lunghezza fissa dell'incognita")
    g.add_argument("--min-len", type=int); g.add_argument("--max-len", type=int)
    g.add_argument("--counter", action="store_true", help="incognita = byte grezzi (contatore)")
    g.add_argument("--width", type=int, help="byte del contatore")
    g.add_argument("--answer", choices=["raw", "hex", "b64", "full", "fullhex"],
                   help="cosa inviare: raw=incognita, hex/b64=incognita codificata, full=prefix+X+suffix")
    c = p.add_argument_group("condizione sull'hash (combinabili)")
    c.add_argument("--startswith", help="hex"); c.add_argument("--endswith", help="hex")
    c.add_argument("--equals", help="digest completo hex"); c.add_argument("--contains", help="hex")
    c.add_argument("--lzbits", type=int, help="bit a zero iniziali"); c.add_argument("--tzbits", type=int, help="bit a zero finali")
    p.add_argument("--workers", type=int, help="processi (default: tutti i core)")
    p.add_argument("--table", help="file .npy creato con `table build`")


def collect_overrides(a):
    o = {}
    if a.algo: o["algo"] = a.algo
    if a.prefix is not None: o["pre"] = a.prefix.encode()
    if a.prefix_hex is not None: o["pre"] = bytes.fromhex(a.prefix_hex)
    if a.suffix is not None: o["suf"] = a.suffix.encode()
    if a.suffix_hex is not None: o["suf"] = bytes.fromhex(a.suffix_hex)
    if a.charset: o["charset"] = CHARSETS.get(a.charset, a.charset); o["mode"] = "charset"
    if a.len: o["minlen"] = o["maxlen"] = a.len
    if a.min_len: o["minlen"] = a.min_len
    if a.max_len: o["maxlen"] = a.max_len
    if a.counter: o["mode"] = "counter"
    if a.width: o["width"] = a.width
    if a.answer: o["answer"] = a.answer
    conds = []
    if a.startswith: conds.append(("prefix", a.startswith.lower()))
    if a.endswith: conds.append(("suffix", a.endswith.lower()))
    if a.equals: conds.append(("equal", a.equals.lower()))
    if a.contains: conds.append(("contains", a.contains.lower()))
    if a.lzbits: conds.append(("lzbits", a.lzbits))
    if a.tzbits: conds.append(("tzbits", a.tzbits))
    if conds: o["conds"] = conds
    return o


def apply_overrides(spec, o):
    spec.update({k: v for k, v in o.items()})
    if "mode" in o and o["mode"] == "counter" and "answer" not in o and spec["answer"] == "raw":
        spec["answer"] = "hex"


def manual_spec(a, groups=None):
    """Spec dalle opzioni; con --match i gruppi nominati (target, prefix, suffix, bits) riempiono i campi variabili."""
    spec = new_spec()
    apply_overrides(spec, collect_overrides(a))
    g = groups or {}
    if g.get("prefix"): spec["pre"] = g["prefix"].encode()
    if g.get("suffix"): spec["suf"] = g["suffix"].encode()
    if g.get("target"):
        kind = spec["conds"][0][0] if spec["conds"] else "prefix"
        spec["conds"] = [(kind, g["target"].lower())]
    if g.get("bits"):
        kind = spec["conds"][0][0] if spec["conds"] and spec["conds"][0][0] in ("lzbits", "tzbits") else "lzbits"
        spec["conds"] = [(kind, int(g["bits"]))]
    return spec


def main():
    ap = argparse.ArgumentParser(description="Proof of Work solver generico per CTF",
                                 formatter_class=argparse.RawDescriptionHelpFormatter, epilog=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("parse", help="riconosce la sfida in una riga e la risolve"); p.add_argument("line"); add_spec_args(p)
    p.add_argument("--dry", action="store_true", help="solo riconoscimento e stima")
    p = sub.add_parser("estimate", help="riconosce e stima il tempo, senza risolvere"); p.add_argument("line"); add_spec_args(p)
    p = sub.add_parser("solve", help="specifica manuale"); add_spec_args(p)
    p = sub.add_parser("remote", help="si collega e risolve tutti i round")
    p.add_argument("host"); p.add_argument("port", type=int); add_spec_args(p)
    p.add_argument("--match", help="regex con gruppi (?P<target>..) (?P<prefix>..) (?P<suffix>..) (?P<bits>..) per formati non riconosciuti")
    p.add_argument("--interactive", action="store_true", help="dopo il PoW passa il terminale a te")
    p.add_argument("--rounds", type=int, help="con --interactive: quanti round prima di passare la mano")
    p.add_argument("--idle", type=float, default=4, help="secondi senza nuove sfide prima di chiudere")
    p.add_argument("--connect-timeout", type=float, default=10)
    p = sub.add_parser("kctf", help="schema kCTF/redpwn s.xxx.yyy"); p.add_argument("challenge")
    p = sub.add_parser("hashcash", help="hashcash -mbBITS risorsa"); p.add_argument("bits", type=int); p.add_argument("resource")
    p.add_argument("--keep-case", action="store_true", help="non convertire la risorsa in minuscolo")
    p = sub.add_parser("table", help="tabella precalcolata (numpy)"); p.add_argument("action", choices=["build"])
    add_spec_args(p); p.add_argument("--bits", type=int, default=27, help="log2 dei candidati (default 27)")
    p.add_argument("--key", type=int, default=6, help="nibble della chiave (default 6 = 24 bit)")
    p.add_argument("--out", default="pow_table.npy")
    p = sub.add_parser("bench", help="misura hash/s"); p.add_argument("--algo", default="sha256", choices=ALGOS)
    a = ap.parse_args()

    if a.cmd == "kctf":
        print(kctf_solve(a.challenge)); return
    if a.cmd == "hashcash":
        print(hashcash_mint(a.bits, a.resource, keep_case=a.keep_case)); return
    if a.cmd == "bench":
        h = getattr(hashlib, a.algo); n = 0; t0 = time.time()
        while time.time() - t0 < 1:
            for i in range(20000):
                h(i.to_bytes(8, "big")).digest()
            n += 20000
        sp = n / (time.time() - t0)
        print(f"{a.algo}: {sp:,.0f} hash/s per core, ~{sp * cpu_count():,.0f} hash/s su {cpu_count()} core"); return
    if a.cmd == "remote":
        remote_loop(a.host, a.port, a, collect_overrides(a)); return
    if a.cmd == "table":
        spec = manual_spec(a)
        if spec["mode"] == "charset" and not a.len:
            sys.exit("[!] per una tabella su stringhe serve --len (oppure usa --counter)")
        table_build(spec, a.bits, a.key, a.out, a.workers); return

    if a.cmd in ("parse", "estimate"):
        spec = parse_line(a.line)
        if spec is None:
            sys.exit("[!] formato non riconosciuto: usa `solve` con --startswith/--equals/--lzbits ... "
                     "oppure `remote --match` con una regex")
        apply_overrides(spec, collect_overrides(a))
        for w in spec["why"]:
            log(f"    · {w}")
    else:
        spec = manual_spec(a)
        if not spec["conds"]:
            sys.exit("[!] serve almeno una condizione (--startswith, --equals, --lzbits, ...)")
    log(f"[*] {describe(spec)}")
    log(f"[*] {estimate(spec, a.workers)}")
    if a.cmd == "estimate" or getattr(a, "dry", False):
        return
    ans = solve_spec(spec, a.workers, a.table)
    if ans is None:
        sys.exit("[!] nessuna soluzione nello spazio di ricerca (allarga --max-len o --charset)")
    log(f"[*] verifica: {'OK' if verify(spec, ans) else 'FALLITA'}")
    print(ans)


if __name__ == "__main__":
    main()
