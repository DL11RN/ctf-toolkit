# RIFERIMENTI — Conversioni, flag, porte, utility

Keyword per `./search.sh`: conversioni, bytes, int, endianness, flag regex, porte, nc.
Gli snippet Python girano in venv (`python3 -m venv .venv && source .venv/bin/activate`), solo stdlib.

## Conversioni Python che servono sempre
```python
bytes.fromhex("666c6167")            # hex -> bytes
b"flag".hex()                         # bytes -> hex
int.from_bytes(b"flag", "big")        # bytes -> intero
(0x666c6167).to_bytes(4, "big")       # intero -> bytes
m.to_bytes((m.bit_length()+7)//8, "big")   # intero di lunghezza qualsiasi -> bytes (RSA)
(0x67616c66).to_bytes(4, "little")    # endianness: b'flag'
bytes(b ^ 0xff for b in data)         # XOR con un byte
bytes(a ^ b for a, b in zip(x, y))    # XOR tra due sequenze
import base64; base64.b64decode(s); base64.b32decode(s)
chr(102), ord("f")                    # carattere <-> codice
pow(a, -1, n)                         # inverso modulare (Python 3.8+)
```

## Endianness in breve
Su x86-64 un valore in memoria è **little-endian**: `0x11223344` sta come `44 33 22 11`.
Quando copi una costante dal decompilato e il risultato è senza senso, prova l'altro ordine.

## Trovare la flag ovunque
```bash
grep -rhoaE '(flag|CCIT|OLICYBER)\{[^}]{1,200}\}' .        # in una cartella
strings -n6 file | grep -iE 'flag|ccit|\{'                    # in un binario
rg -a -o '(flag|CCIT)\{[^}]+\}' .                              # con ripgrep
```

## Interagire con un servizio (nc)
```bash
nc host porta                  # manuale
```
- Prompt senza newline (`Password: `) → in pwntools usa `recvuntil(b"Password:")`, non `recvline`.
- Molte domande/calcoli veloci → automatizza con `templates/nc_client.py`.
- Servizio HTTP o TCP? `curl` funziona solo su HTTP; su TCP puro usa `nc`.

## Porte comuni
| Porta | Servizio | Porta | Servizio |
|---|---|---|---|
| 21 | FTP | 389 | LDAP |
| 22 | SSH | 443 | HTTPS |
| 23 | Telnet | 445 | SMB |
| 25 | SMTP | 1433 | MSSQL |
| 53 | DNS | 3306 | MySQL |
| 80 | HTTP | 3389 | RDP |
| 110 | POP3 | 5432 | PostgreSQL |
| 111 | rpcbind | 6379 | Redis |
| 143 | IMAP | 8080 | HTTP alternativo |
| 161 | SNMP (UDP) | 27017 | MongoDB |

## Permessi e piccoli inciampi
- `permission denied` eseguendo un binario scaricato → `chmod +x file`.
- `zsh: no matches found` con un glob → il file non c'è (download fallito?) o metti il pattern tra apici.
- Download da GitHub con `wget` dà 404 → il nome dell'asset è sbagliato: copialo dalla sezione Assets della release.
