# CRYPTO — Cheatsheet (comandi e primitive)

## Riconoscimento rapido
```bash
# Encoding/testo: usa CyberChef "Magic" (vendor/cyberchef/)  -> ./scripts/cyberchef.sh
python3 -c "import base64;print(base64.b64decode('....'))"
echo -n "48656c6c6f" | xxd -r -p          # hex -> bytes
```
- `n`, `e`, `c` → RSA. Blocchi da 16 byte → AES. Chiave+testo stessa lunghezza → XOR/OTP.

## RSA — strumenti
```bash
# RsaCtfTool: prova molti attacchi in automatico
python3 vendor/rsactftool/RsaCtfTool.py --publickey key.pem --uncipher cipher.bin
python3 vendor/rsactftool/RsaCtfTool.py -n <n> -e <e> --uncipher <c> --attack wiener,hastad,...
# Fattorizzazione: factordb (online) o yafu/sympy offline
python3 -c "import sympy; print(sympy.factorint(<n>))"
```
Attacchi mirati (sorgente): `vendor/crypto-attacks/` (jvdsn) ha implementazioni pronte per
Wiener, Håstad, common modulus, Coppersmith, Franklin-Reiter, ecc. → vedi `00-triage.md`.

## Oracolo RSA (decrypt/sign) → blinding
Non chiedere il target: **mascheralo**. RSA è moltiplicativo, quindi:
`c' = c · rᵉ mod n` → l'oracolo restituisce `m · r` → `m = (m·r) · r⁻¹ mod n`.
Funziona anche con un **signing oracle** (firma tutto tranne il tuo messaggio).
Scaffold: `templates/rsa_oracle.py` (r=2, e=65537; se fallisce prova e=3).

## Affine su un byte (enc = m*x + q mod 256)
`m` dispari ⇒ invertibile mod 256 (conta solo `m mod 256`, 128 valori).
Con prefisso noto `flag{` recuperi `m`, oppure brute delle 128 chiavi dispari.
Scaffold: `templates/affine_break.py`.

## XOR: recupero chiave da plaintext noto
`chiave = cifrato ^ plaintext_noto`. Con `flag{` ricavi i primi byte di chiave
(il periodo = lunghezza della chiave). `templates/xor_tools.py`:
single-byte (256 chiavi), repeating key da known-plaintext, helper endianness per qword.

## Trasposizione colonnare (i caratteri ci sono, cambia l'ordine)
Riconoscimento: il testo cifrato **contiene già tutte le lettere del flag** (stessa
frequenza), ma mescolate; spesso compaiono `{` e `}` ma non in testa. Non è
sostituzione, è riordino → si inverte senza chiave se conosci il numero di colonne.
Schema tipico: il chiaro è scritto per righe in `k` colonne e il cifrato è la
concatenazione delle colonne; per decifrare si rimettono le colonne (lunghezza
`len//k`) e si legge **per righe**. Attento al padding (spesso `_`) che rende la
lunghezza multipla di `k`.
```bash
python3 templates/transposition.py "<enc>" 4       # k colonne note
python3 templates/transposition.py "<enc>" auto    # prova k=2..16, marca la riga tipo-flag
echo "<enc>" | python3 templates/transposition.py auto --brute   # prova anche gli ordini di colonna
```
A mano (k colonne, ordine naturale): `cols=[enc[i*n:(i+1)*n] for i in range(k)]` con
`n=len//k`, poi `"".join(c[i] for i in range(n) for c in cols)`.

## AES / cifrari a blocchi
- ECB: blocchi di plaintext uguali → blocchi di ciphertext uguali (riconoscibile a colpo d'occhio).
- Oracolo (il server cifra/decifra per te) → scrivi un client (`templates/nc_client.py`) e automatizza.
- `pycryptodome` per implementare: `from Crypto.Cipher import AES`.

## Hash / password
```bash
hashid '<hash>'                            # che tipo di hash è
john --wordlist=vendor/seclists/Passwords/Leaked-Databases/rockyou.txt hash.txt
hashcat -m <mode> hash.txt vendor/seclists/.../rockyou.txt
```

## CyberChef (vendor/cyberchef) — ricette rapide
Aprilo: `./scripts/cyberchef.sh` (o apri a mano `vendor/cyberchef/CyberChef_v*.html`).
- Hex → byte: **From Hex**. XOR: **XOR** (Key in HEX, Scheme Standard; ripete la chiave da sola). NOT = XOR 0xFF.
- XOR a chiave singola ignota: **XOR Brute Force** (mostra la chiave che produce testo tipo `flag{`).
- Costante a 64 bit → byte in **ordine di memoria**: **From Hex** → **Swap endianness** (Raw, Word length 8).
- Classici: **ROT13 Brute Force**, **Vigenère Decode**, **Frequency distribution**.
- Non sai cos'è: **Magic** (prova encoding/decoding a catena).

## Dove approfondire
`vendor/ctf-wiki/` (sezione crypto), `vendor/crypto-attacks/`, `vendor/hacktricks/`.
`./search.sh "wiener"`, `./search.sh "oracle"`, `./search.sh "affine"`, `./search.sh "lcg"`.
