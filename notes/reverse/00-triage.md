# REVERSE ENGINEERING — Triage

`[W]` = ctf-wiki (reverse) · `[HT]` = HackTricks

## Ispezione iniziale
```bash
file ./chall
strings -n6 ./chall | less        # flag in chiaro? messaggi? librerie?
nm -C ./chall 2>/dev/null          # simboli (se non stripped)
ltrace ./chall ; strace ./chall    # chiamate libc / syscall a runtime
```
Prima di decompilare: prova input ovvi, guarda `strings`, guarda cosa confronta.

## Dal tipo di binario → strumento
| Hai | Strumento consigliato | Dove |
|---|---|---|
| ELF/PE nativo | Ghidra (decompilatore), oppure IDA Free / Cutter(radare2) | `[W]` tools |
| Logica basata su confronti/vincoli | Esecuzione simbolica con **angr** | `templates/angr_find.py`, `[W]` angr |
| Trasformazioni su input per arrivare al flag | **z3** per invertire i vincoli | `templates/solve_z3.py` |
| Python compilato (.pyc) | Decompila: `pycdc`/`decompyle3`/`uncompyle6` | `[HT]` python |
| .NET | dnSpy / ILSpy | `[HT]` .NET |
| Java/JAR | jd-gui / CFR / procyon | `[HT]` java |
| Codice offuscato/packed | Controlla UPX (`upx -d`), poi dump a runtime | `[W]` |
| Anti-debug presente | Patcha i salti, oppure risolvi staticamente | `[W]` |

## Approccio tipico
1. Trova la funzione che **confronta** l'input con qualcosa (spesso `strcmp`, loop di confronto, check char-per-char).
2. Se è una trasformazione reversibile → invertila a mano o con z3.
3. Se è un keygen/validatore complesso → angr per raggiungere il blocco "success".

## Pattern frequenti in gara ("facili" misc/reverse)
Keyword per `./search.sh`: password hardcoded, getenv FLAG, print_flag, win function, sleep, XOR statico.

| Osservi | Tecnica | Come / dove |
|---|---|---|
| Chiede una password e la confronta (`strcmp`/`strncmp`) | **Password hardcoded** nel binario | `strings ./b \| grep -iE 'pass\|secret\|admin'`; o leggi `checkPassword` in Ghidra |
| `getenv("FLAG")` + nel binario c'è un `flag{...}` d'esempio | La flag **vera** è in una **env var** sul server; quella embedded è di **test** (depistaggio) | manda la password giusta al servizio remoto; ignora il flag locale |
| Binario che "scappa": loop infinito, molti `sleep`, animazione, poi crash | **Attesa artificiale**: non raggiungi mai la stampa | azzera i `sleep` con LD_PRELOAD, oppure salta alla funzione (cheatsheet) |
| Esiste `print_flag`/`win` ma non viene (mai) chiamata | **Invocala direttamente** | gdb: `call (void)print_flag()` o `jump print_flag` |
| `print_flag` riempie un buffer di **costanti** e poi fa `^` (XOR)/offset prima di `puts` | Flag **cifrata nel codice**: **decodifica statica**, non eseguire | leggi i byte, XOR con la chiave ricavata da `flag{` → `templates/xor_tools.py` |

Regola: se vedi `^` in un loop su byte dentro una funzione che stampa la flag → è XOR;
la chiave la ricavi dal prefisso noto (`chiave = cifrato ^ 'flag{'`), poi decifri offline.

## Malware e documenti
Eseguibili sospetti, packer, .NET, PyInstaller, macro Office, PDF, RTF, PowerShell offuscato: `notes/reverse/malware-e-documenti.md`.

## Template
`templates/angr_find.py` (raggiungi un indirizzo, evita un altro) · `templates/solve_z3.py` (vincoli) ·
`templates/xor_tools.py` (XOR/known-plaintext/endianness).

## Writeup OliCyber
`vendor/olicyber-writeups/` → Reverse. `./search.sh "angr"`, `./search.sh "pyc"`, `./search.sh "print_flag"`.
