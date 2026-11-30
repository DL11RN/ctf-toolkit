# REVERSE — Cheatsheet (comandi e strumenti)

## Prima occhiata
```bash
file ./chall
strings -n6 ./chall | less
strings -n6 ./chall | grep -iE 'flag|correct|wrong|CCIT|\{'
nm -C ./chall 2>/dev/null | grep -i -E 'main|check|win|flag'
ltrace ./chall ; strace -f ./chall           # cosa chiama a runtime
```

## Disassemblatori / decompilatori
| Tipo | Strumento | Note |
|---|---|---|
| ELF/PE | **Ghidra** | gratis, ottimo decompilatore. `analyzeHeadless` per script |
| ELF/PE | radare2 / Cutter | `r2 -A ./chall`, `aaa`, `pdf @ main` |
| ELF/PE | IDA Free | decompilatore limitato ma comodo |
| .pyc | `pycdc` / `decompyle3` / `uncompyle6` | Python compilato |
| .NET | dnSpy / ILSpy | |
| Java | CFR / procyon / jd-gui | `java -jar cfr.jar app.jar` |
| packed | `upx -d` | poi rianalizza |

## radare2 minimo
```
r2 -A ./chall
afl                 # lista funzioni
s main ; pdf        # disassembla main
VV                  # vista grafo
iz                  # stringhe nel data
```

## Flag/password hardcoded, print_flag, attese artificiali
```bash
strings -n6 ./b | grep -iE 'pass|secret|admin|flag|getenv'   # password/flag in chiaro
# getenv("FLAG") nel binario => la flag VERA e' una env var sul server remoto;
#   l'eventuale flag{...} embedded e' solo di test.

# Chiamare direttamente la funzione che stampa la flag (serve che i simboli ci siano):
gdb -q -batch -ex 'break main' -ex run -ex 'call (void) print_flag()' ./b
# ...oppure saltarci se non dipende da stato precedente:
#   (gdb) break main ; run ; jump print_flag
# (se 'call' restituisce spazzatura => la flag dipende da un calcolo fatto prima: vedi sotto)

# Binario con attesa infinita / molti sleep / crash prima della flag: azzera i sleep
printf 'unsigned int sleep(unsigned int s){return 0;}\nint usleep(unsigned int s){return 0;}\n' > nosleep.c
gcc -shared -fPIC -o nosleep.so nosleep.c
LD_PRELOAD=./nosleep.so ./b                 # esegue tutto all'istante, ci arriva da solo

# Estrarre una funzione in assembly senza aprire Ghidra:
objdump -d -M intel ./b | sed -n '/<print_flag>:/,/ret/p'
objdump -d -M intel ./b | sed -n '/<main>:/,/ret/p'
```
Se `print_flag` costruisce la flag da **costanti** e poi fa `^`/offset prima di `puts`:
è cifrata nel binario → **decodifica statica** con `templates/xor_tools.py`
(chiave = cifrato ^ `flag{`; se i byte vengono da un qword, occhio all'endianness).

## Ghidra: interfaccia minuscola (HiDPI)
Aggiungi in `ghidra_*/support/launch.properties`:
```
VMARGS=-Dsun.java2d.uiScale=2
```
(oppure `export _JAVA_OPTIONS='-Dsun.java2d.uiScale=2'` prima di `./ghidraRun`).
Importa: New Project → Import File → doppio click → Analyze (Yes) → Symbol Tree > Functions.

## Automazione (quando la logica è un vincolo)
- **angr** → `templates/angr_find.py` (raggiungi "success", evita "wrong").
- **z3** → `templates/solve_z3.py` (inverti trasformazioni carattere-per-carattere).

## Approccio
1. Trova la funzione di **confronto** (dove l'input incontra il "giusto").
2. Trasformazione reversibile? Invertila (a mano o z3).
3. Validatore complesso / molti rami? angr.
4. Anti-debug / anti-tamper? Patcha i salti condizionali o risolvi staticamente.

## Dove
`vendor/ctf-wiki/` (reverse), `vendor/hacktricks/`. `./search.sh "angr"`, `./search.sh "ghidra"`, `./search.sh "print_flag"`.
