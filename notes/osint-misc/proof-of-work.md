# MISC — Proof of Work (PoW)

Keyword per `./search.sh`: proof of work, pow, too slow, hashcash, kctf, redpwn, XXXX, leading zero bits.
Strumento unico: `templates/pow_solver.py` (solo stdlib; numpy per le tabelle, gmpy2 per kCTF piu' veloce).
Nella pagina `triage.html` → tab **Strumenti** → *Proof of Work*: incolli la riga e ti da' il comando giusto.

## Metodo dal vivo (2-3 minuti, prima di scrivere codice)
1. **Leggi l'errore**: "Too slow" = limite di tempo, la logica e' giusta ma serve velocita'.
2. **Stima i tentativi**: ogni cifra hex imposta = 4 bit; N bit a zero = N bit. Tentativi medi = 2^bit.
   6 cifre hex → 2^24 ≈ 16,7 milioni. E' una **media**: alcuni round costano 3-4 volte di piu'.
3. **Misura la tua velocita'**: `python3 templates/pow_solver.py bench` (in Python ~1-2 M hash/s per core).
4. **Scegli** (oppure lascia che `estimate` lo dica per te):

| Tempo stimato per round | Cosa fare |
|---|---|
| < 1 s | brute force semplice |
| 1-30 s | parallelo su tutti i core (`pow_solver.py` lo fa da solo) |
| troppo, o tanti round | **tabella precalcolata** se il template e' fisso (niente sale variabile) |
| sale casuale a ogni round e molto lento | programma in C / hashcat, o abbassa la latenza (stessa rete) |
| `s.xxx.yyy` (kCTF/redpwn) | non e' un hash: radice modulare sequenziale, NON parallelizzabile → installa `gmpy2` |

## Formati che incontri (tutti riconosciuti da `parse` e `remote`)
| Il server scrive | Cosa vuole | Nota |
|---|---|---|
| `sha256(bytes.fromhex(x)) starts with 3ff5d8` | byte qualsiasi, risposta in hex | OliCyber; tabella possibile |
| `sha256(XXXX + salt) == <64 hex>` | 4 caratteri esatti | 0CTF e simili; a volte con simboli `!#$%&*-?` |
| `md5(X)[:5] == 'abcde'` / `sha256(X)[-6:] = 86d113` | prefisso / suffisso dell'hex | anche cifre dispari |
| `printable string X ... len(X) = 11` | alfabeto e lunghezza imposti | |
| `sha256(prefix + ???) == 0000…(22)` | 22 bit a zero iniziali | formato Balsn |
| `sha256(unhex("ab12" + S)) ends with 32 zero bits` | bit a zero finali, input hex | hxp |
| `string starting with 'abc' such that sha1(...)` | invii la stringa intera | prefisso imposto |
| `hashcash -mb26 risorsa` | timbro hashcash SHA-1 | risorsa in minuscolo come il tool |
| `python3 <(curl …kctf-pow) solve s.AAU5.AACV…` / `pwn.red/pow` | schema kCTF/redpwn | difficolta' = passi sequenziali |

## Comandi
```bash
python3 -m venv .venv && source .venv/bin/activate     # numpy/gmpy2 solo se servono
python3 templates/pow_solver.py estimate "<riga del server>"   # riconosce + stima + consiglio
python3 templates/pow_solver.py parse "<riga del server>"      # risolve e stampa la risposta
python3 templates/pow_solver.py remote HOST PORT               # tutti i round, poi stampa il resto (flag)
python3 templates/pow_solver.py remote HOST PORT --interactive # PoW come cancello: poi giochi tu
python3 templates/pow_solver.py table build --counter          # tabella 2^27 (pip install numpy)
python3 templates/pow_solver.py remote HOST PORT --table pow_table.npy
python3 templates/pow_solver.py kctf s.AAU5.AACV7mM375HM8wElUbxsknqD   # pip install gmpy2 per 10x
python3 templates/pow_solver.py hashcash 26 risorsa
```
Formato non riconosciuto? Descrivilo a mano, oppure in `remote` usa una regex con gruppi nominati:
```bash
python3 templates/pow_solver.py solve --algo md5 --prefix abc --len 6 --charset lower --startswith 00000 --answer full
python3 templates/pow_solver.py remote HOST PORT --match 'target: (?P<target>[0-9a-f]+)' --counter --startswith 0
```
Da uno script pwntools: `from pow_solver import solve_line; r.sendline(solve_line(riga).encode())`.

## Perche' la tabella funziona (e quando no)
Se l'input e' libero e il bersaglio e' piccolo (6 cifre hex = 2^24 prefissi possibili), lo stesso lavoro
si fa **una volta sola prima di collegarsi**: per ogni prefisso si salva un input che lo produce. Ogni round
diventa una ricerca istantanea, senza varianza. Se il server aggiunge un **sale diverso a ogni round**
(`sha256(salt + X)`), il risultato cambia ogni volta e la tabella non serve: resta il parallelo.
