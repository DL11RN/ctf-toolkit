# RIFERIMENTI — Encoding, magic bytes, hash

Keyword per `./search.sh`: base64, base32, base85, hex, magic bytes, firma file, hash lunghezza.

## Riconoscere un encoding a colpo d'occhio
| Aspetto | Probabile | Decodifica |
|---|---|---|
| `A-Z a-z 0-9 + /`, lunghezza multipla di 4, `=`/`==` finali | Base64 | `base64 -d` |
| `- _` al posto di `+ /` | Base64 URL-safe | CyberChef "From Base64" (alfabeto URL) |
| Solo `A-Z 2-7`, padding `=` | Base32 | `base32 -d` |
| `<~ ... ~>` o caratteri `!`-`u` | Base85 / Ascii85 | CyberChef "From Base85" |
| Solo `0-9 a-f`, lunghezza pari | Hex | `xxd -r -p` |
| Solo `0` e `1`, gruppi da 8 | Binario | CyberChef "From Binary" |
| Numeri 32-126 separati | Decimale ASCII | CyberChef "From Decimal" |
| `%41%42` | URL encoding | `python3 -c "import urllib.parse as u;print(u.unquote('...'))"` |
| `.- -... -.-.` | Morse | CyberChef "From Morse Code" |
| Lettere spostate, parole riconoscibili | ROT13 / Caesar | ROT brute (tab Strumenti) |
| `\x41\x42` o `A` | Escape | CyberChef "Unescape string" |
| Inizia con `eyJ` | JSON in Base64 (spesso JWT) | decodifica le parti separate da `.` |
| Inizia con `H4sI` | gzip in Base64 | From Base64 → Gunzip |
| Inizia con `UEsDB` | zip in Base64 | From Base64 → salva come .zip |

Catene di encoding: decodifica un livello alla volta finché compare testo o un magic byte noto.

## Magic bytes (firma all'inizio del file)
| Hex iniziale | ASCII | Tipo |
|---|---|---|
| `89 50 4E 47 0D 0A 1A 0A` | `.PNG....` | PNG (termina con chunk `IEND`) |
| `FF D8 FF` | | JPEG (termina con `FF D9`) |
| `47 49 46 38 39 61` | `GIF89a` | GIF |
| `42 4D` | `BM` | BMP |
| `25 50 44 46` | `%PDF` | PDF |
| `50 4B 03 04` | `PK..` | ZIP (anche docx/xlsx/jar/apk) |
| `52 61 72 21` | `Rar!` | RAR |
| `37 7A BC AF 27 1C` | `7z..` | 7-Zip |
| `1F 8B` | | gzip |
| `42 5A 68` | `BZh` | bzip2 |
| `FD 37 7A 58 5A 00` | `.7zXZ` | xz |
| `7F 45 4C 46` | `.ELF` | eseguibile Linux |
| `4D 5A` | `MZ` | eseguibile Windows (PE) |
| `CA FE BA BE` | | classe Java / Mach-O universale |
| `D4 C3 B2 A1` / `0A 0D 0D 0A` | | pcap / pcapng |
| `52 49 46 46 .. .. .. .. 57 41 56 45` | `RIFF....WAVE` | WAV |
| `49 44 33` | `ID3` | MP3 con tag |
| `4F 67 67 53` | `OggS` | Ogg |
| `53 51 4C 69 74 65` | `SQLite` | database SQLite |

```bash
xxd file | head -2            # guarda i primi byte
file file                     # identificazione automatica
binwalk file                  # firme anche nel mezzo del file
```
Header corrotto? Confronta con un file sano dello stesso tipo e correggi i primi byte (`hexedit`, o Python).

## Hash: riconoscerli dalla lunghezza (hex)
| Caratteri hex | Probabile | hashcat `-m` |
|---|---|---|
| 32 | MD5 (o NTLM) | 0 (MD5), 1000 (NTLM) |
| 40 | SHA-1 | 100 |
| 56 | SHA-224 | 1300 |
| 64 | SHA-256 | 1400 |
| 96 | SHA-384 | 10800 |
| 128 | SHA-512 | 1700 |
| `$2a$` / `$2b$` | bcrypt | 3200 |
| `$1$` | md5crypt | 500 |
| `$6$` | sha512crypt (Linux shadow) | 1800 |

```bash
hashid '<hash>'      # suggerisce i tipi possibili
```
