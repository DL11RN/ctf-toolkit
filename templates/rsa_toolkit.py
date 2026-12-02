#!/usr/bin/env python3
"""
rsa_toolkit.py — attacchi RSA offline, solo libreria standard.

  python3 templates/rsa_toolkit.py n=<N> e=<E> c=<C>          # prova gli attacchi
  python3 templates/rsa_toolkit.py n=<N> e=<E> c=<C> --all    # anche Pollard p-1 (lento)
  python3 templates/rsa_toolkit.py p=<P> q=<Q> e=<E> c=<C>    # decifra avendo i fattori
  python3 templates/rsa_toolkit.py n=<N> e1=<E1> c1=<C1> e2=<E2> c2=<C2> --common  # common modulus

Valori in decimale o hex (0x...). Prova, in ordine: e piccolo (radice e-esima),
Fermat (primi vicini), fattori piccoli / Pollard rho, Wiener (d piccolo).
Per n grandi "normali" senza debolezze non c'è nulla da fare offline (cerca su
factordb quando hai rete).
"""
import sys, math

def iroot(x, n):
    """radice n-esima intera (floor) + flag se esatta."""
    if x < 0: return 0, False
    if x == 0: return 0, True
    hi = 1
    while hi ** n <= x: hi <<= 1
    lo = hi >> 1
    while lo < hi:
        mid = (lo + hi) // 2
        if mid ** n <= x: lo = mid + 1
        else: hi = mid
    r = lo - 1
    return r, r ** n == x

def decrypt(p, q, e, c):
    n = p * q
    phi = (p - 1) * (q - 1)
    d = pow(e, -1, phi)
    m = pow(c, d, n)
    return m

def to_bytes(m):
    b = m.to_bytes((m.bit_length() + 7) // 8, "big")
    return b

def small_e_root(n, e, c):
    """m^e < n: m = radice e-esima di c (nessun wrap mod n)."""
    r, exact = iroot(c, e)
    if exact:
        return r
    # prova anche c + k*n (Hastad singolo / padding mancante)
    for k in range(1, 20000):
        r, exact = iroot(c + k * n, e)
        if exact:
            return r
    return None

def fermat(n, rounds=5_000_000):
    """fattorizza n = p*q con p,q vicini."""
    a, _ = iroot(n, 2)
    a += 1
    for _ in range(rounds):
        b2 = a * a - n
        b, exact = iroot(b2, 2)
        if exact:
            return a - b, a + b
        a += 1
    return None

def pollard_rho(n):
    if n % 2 == 0: return 2
    import random
    while True:
        x = random.randrange(2, n); y = x; c = random.randrange(1, n); d = 1
        while d == 1:
            x = (x * x + c) % n
            y = (y * y + c) % n; y = (y * y + c) % n
            d = math.gcd(abs(x - y), n)
        if d != n:
            return d

def pollard_pm1(n, B=100000):
    a = 2
    for j in range(2, B):
        a = pow(a, j, n)
        d = math.gcd(a - 1, n)
        if 1 < d < n:
            return d
    return None

def trial(n, limit=1_000_000):
    for p in range(2, limit):
        if n % p == 0:
            return p
    return None

def wiener(n, e):
    """d piccolo: frazioni continue di e/n."""
    def cf(a, b):
        while b:
            q = a // b; yield q; a, b = b, a - q * b
    def convergents(seq):
        n0, n1 = 0, 1; d0, d1 = 1, 0
        for q in seq:
            n0, n1 = n1, q * n1 + n0
            d0, d1 = d1, q * d1 + d0
            yield n0, d0
    for k, d in convergents(cf(e, n)):
        if k == 0: continue
        if (e * d - 1) % k != 0: continue
        phi = (e * d - 1) // k
        # risolvi x^2 - (n-phi+1)x + n = 0
        b = n - phi + 1
        disc = b * b - 4 * n
        if disc < 0: continue
        s, exact = iroot(disc, 2)
        if exact and (b + s) % 2 == 0:
            return d
    return None

def common_modulus(n, e1, c1, e2, c2):
    g, a, b = _egcd(e1, e2)
    if g != 1: return None
    m = (pow(c1, a, n) * pow(c2, b, n)) % n
    return m

def _egcd(a, b):
    if b == 0: return a, 1, 0
    g, x, y = _egcd(b, a % b)
    return g, y, x - (a // b) * y

def show(m):
    if m is None:
        print("  -> fallito"); return
    b = to_bytes(m)
    print(f"  m = {m}")
    print(f"  bytes = {b!r}")
    try:
        print(f"  ascii = {b.decode()}")
    except Exception:
        pass

def parse(argv):
    kv = {}
    for a in argv:
        if "=" in a:
            k, v = a.split("=", 1)
            kv[k] = int(v, 0)
    flags = [a for a in argv if a.startswith("--")]
    return kv, flags

def main():
    kv, flags = parse(sys.argv[1:])
    if not kv:
        print(__doc__); return

    if "--common" in flags:
        m = common_modulus(kv["n"], kv["e1"], kv["c1"], kv["e2"], kv["c2"])
        print("[common modulus]"); show(m); return

    if "p" in kv and "q" in kv:
        print("[decrypt con p,q]"); show(decrypt(kv["p"], kv["q"], kv["e"], kv["c"])); return

    n, e, c = kv["n"], kv["e"], kv.get("c")

    if e <= 11 and c is not None:
        print(f"[e piccolo = {e}: radice e-esima]")
        m = small_e_root(n, e, c)
        if m: show(m); return
        print("  -> no")

    print("[Fermat: primi vicini]")
    f = fermat(n)
    if f:
        p, q = f; print(f"  p={p}\n  q={q}")
        if c is not None: show(decrypt(p, q, e, c))
        return
    print("  -> no")

    print("[fattori piccoli / Pollard rho]")
    p = trial(n) or (pollard_rho(n) if n.bit_length() <= 120 else None)
    if p and 1 < p < n:
        q = n // p; print(f"  p={p}\n  q={q}")
        if c is not None: show(decrypt(p, q, e, c))
        return
    print("  -> no")

    print("[Wiener: d piccolo]")
    d = wiener(n, e)
    if d:
        print(f"  d={d}")
        if c is not None: show(pow(c, d, n))
        return
    print("  -> no")

    if "--all" in flags:
        print("[Pollard p-1 (lento)]")
        p = pollard_pm1(n)
        if p:
            q = n // p; print(f"  p={p}\n  q={q}")
            if c is not None: show(decrypt(p, q, e, c))
            return
        print("  -> no")

    print("\nNessuna debolezza trovata offline. Con rete: prova factordb.com su n.")

if __name__ == "__main__":
    main()
