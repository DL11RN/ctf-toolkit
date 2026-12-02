# CRYPTO — PRNG prevedibili: random Python, Mersenne, LCG, LFSR

Keyword per `./search.sh`: random, prng, mersenne twister, getrandbits, randcrack, seed, lcg, lfsr, predict, numeri casuali, insecure random, random cycles, passphrase generator.

I generatori pseudocasuali **non crittografici** sono prevedibili: con abbastanza output (o un seed piccolo) ricostruisci lo stato e predici il resto. Sfide tipiche: "Random Cycles", "small/big LFSR", "Insecure/Secure Passphrase Generator", "Generatore Numeri (poco) Casuali", e ogni immagine/token "rumorizzato" con `random`.

## Python `random` (Mersenne Twister)
- `random.randint(0,255)` == `getrandbits(8)` (nessun rigetto): la sequenza di rumore sono byte consecutivi.
- **Seed piccolo** (es. `seed = randint(0,255)`): solo 256 possibilità → **brute force**. Rigeneri la stessa sequenza e la sottrai/XOR per annullare il rumore.
- **Seed ignoto ma molti output**: con **624 output a 32 bit consecutivi** ricostruisci lo stato completo e predici i successivi.
```bash
python3 -m venv .venv && source .venv/bin/activate && pip install randcrack
```
```python
from randcrack import RandCrack
rc = RandCrack()
for v in outputs_32bit[:624]:   # 624 getrandbits(32) consecutivi
    rc.submit(v)
print(rc.predict_randint(0, 2**32-1))   # prossimo valore
```

## Immagine/token "rumorizzati" con seed piccolo
Se il rumore è additivo mod N da un seed in `[0,255]`: per ogni seed rigenera la sequenza nello **stesso ordine** e fai `(valore - rumore) % N`. Quello giusto ridà un'immagine/testo coerente (gli altri restano rumore).

## LCG (Linear Congruential Generator)
Con pochi output consecutivi si ricavano `a`, `c`, `m` (differenze + inverso modulare) e poi tutti gli altri. `m` spesso noto/potenza di 2.

## LFSR
Se conosci i tap: lo stato è lineare → con output pari alla lunghezza del registro ricostruisci lo stato e vai avanti/indietro. Taps ignoti ma stream lungo → Berlekamp–Massey.

## Regola
Se la sfida "genera a caso" chiave/flag/rumore con un PRNG non-CSPRNG, **non craccare a forza bruta la chiave**: predici il PRNG.
