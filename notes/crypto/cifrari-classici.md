# CRYPTO — Cifrari classici e primo soccorso

Keyword per `./search.sh`: caesar, cesare, rot13, rot47, vigenere, substitution, sostituzione, atbash, xor, base, morse, playfair, affine, rail fence, cifrario classico, frequency analysis, cyberchef.

Testo "strano" ma non binario → spesso un cifrario classico o un encoding. Prima regola: **CyberChef "Magic"** (`vendor/cyberchef/`) riconosce e sbroglia la maggior parte.

## Riconoscere
- Solo `A-Za-z`, stessa lunghezza dell'originale → sostituzione/trasposizione.
- `=` finale, `A-Za-z0-9+/` → base64; `A-Z2-7` → base32; solo hex → esadecimale.
- `.`/`-`/spazi → Morse. Numeri a gruppi → A1Z26, ASCII, o coordinate tastiera.

## Caesar / ROT
```bash
# prova tutti i 25 shift
python3 -c "s=input();[print(k,''.join(chr((ord(c)-97+k)%26+97) if c.isalpha() else c for c in s.lower())) for k in range(26)]"
```
`rot13`, `rot47` (tutti i printable), Atbash (a↔z).

## Vigenère
Chiave ripetuta. Se non hai la chiave: **Kasiski**/indice di coincidenza per la lunghezza, poi frequenze per colonna. Tool: dcode.fr "Vigenere" (automatico), o CyberChef. "Very strong Vigenere" = chiave lunga → serve più testo.

## Sostituzione monoalfabetica
**Analisi di frequenza** (in italiano/inglese `e`,`a`,`t`…) + bigrammi; quipqiup / dcode risolvono quasi da soli con testo sufficiente.

## Affine / A1Z26 / altri
- Affine: `E(x)=a*x+b mod 26`; forza `a∈{1,3,5,..25}` e `b`.
- A1Z26: numeri 1–26 → lettere.
- Rail fence / trasposizione colonnare: prova numeri di rail/colonne.

## XOR (ponte con crypto moderna)
- Single-byte: forza le 256 chiavi, scegli l'output più "testo" (vedi `templates/xor_tools.py`).
- Key ripetuta: lunghezza con Hamming, poi single-byte per colonna.
- Many-time-pad (stessa keystream riusata): crib-dragging.

## Flusso rapido
`strings`/`cat` → CyberChef **Magic** → se cifrario classico, dcode.fr con analisi di frequenza → se XOR/encoding, gli strumenti del repo.
