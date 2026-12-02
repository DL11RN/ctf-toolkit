# CRYPTO — RSA: albero degli attacchi

Keyword per `./search.sh`: rsa, fattorizzazione, factordb, fermat, wiener, hastad, common modulus, small e, e=3, coppersmith, pollard, chiave privata, n e c, decifrare rsa, modulo pubblico.

Hai `n`, `e`, `c` (a volte `p`,`q`,`d`,`phi`). La domanda è **quale debolezza** c'è. Script che prova gli attacchi offline:
```bash
python3 templates/rsa_toolkit.py n=<N> e=<E> c=<C>          # prova tutto
python3 templates/rsa_toolkit.py p=<P> q=<Q> e=<E> c=<C>    # decifra avendo i fattori
```

## Decisione rapida (dall'indizio al colpo)
- **n piccolo** (< ~100 cifre) o noto → fattorizza: `factordb.com` (se hai rete), poi Fermat / Pollard offline.
- **p e q vicini** (generati insieme, stesso bit-length) → **Fermat** (`rsa_toolkit`).
- **e piccolo** (3, 5, 17) e messaggio corto → `m^e < n`: **radice e-esima** del ciphertext. Se `e=3` e 3 ciphertext/moduli diversi → **Håstad** (CRT + cube root).
- **stesso n, due e coprimi**, due ciphertext → **common modulus** (`--common`).
- **d piccolo** (e enorme, ~stessa taglia di n) → **Wiener**.
- **p=q** o `n` quadrato → `phi = p(p-1)`.
- **più primi** / **fattori condivisi** tra due n → `gcd(n1,n2)` smaschera un primo comune.
- **dato phi** → `d = e^-1 mod phi`. **dato d** → decifra. **dato dp/dq** (CRT) → recupera p con `gcd(m^(e*dp)-m, n)`.
- **LSB/MSB oracle** (il server rivela un bit) → attacco a dimezzamento.

## Formule chiave
```python
phi = (p-1)*(q-1)
d   = pow(e, -1, phi)
m   = pow(c, d, n)
m.to_bytes((m.bit_length()+7)//8, "big")   # -> flag
# fattore comune tra due moduli:
import math; p = math.gcd(n1, n2)
```

## Håstad (e=3, 3 destinatari)
Stesso `m`, `e=3`, moduli `n1,n2,n3` diversi → per CRT trovi `m^3 mod (n1*n2*n3)`, che è `m^3` intero → radice cubica.

## Con rete (training, non in gara offline)
- `factordb.com/api?query=<n>` — se n è già fattorizzato lo ritorna.
- SageMath / `sympy.factorint`, `pycryptodome`, `gmpy2.iroot`, lo script `RsaCtfTool` provano decine di attacchi.

## Offline, senza debolezze
Se n è grande e "sano" non si fa nulla: cerca la debolezza altrove (e/d/phi/dp dati, oracle, primi riusati, generazione prevedibile → vedi `prng-prediction.md`).
