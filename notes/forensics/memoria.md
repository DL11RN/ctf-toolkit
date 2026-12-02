# FORENSICS — Memoria (RAM): Volatility e "know normal"

Keyword per `./search.sh`: dump di memoria, memdump, .raw, .mem, .vmem, volatility, vol3, pslist, psscan, malfind, hashdump, filescan, dumpfiles.
Percorso guidato: tab **Percorsi** → *Dump di memoria Windows* / *Dump di memoria Linux*.
Fonti: [📄 Windows Memory Forensics II](../../docs/guide/Windows_Memory_Forensics_Guide_Part2.pdf) ·
[📄 Volatility cheat sheet CCDCOE](../../docs/ccdcoe/Volatility_cheat_sheet.pdf) ·
[📄 Hunt Evil](../../docs/poster/Hunt-Evil.pdf) · [📄 Caso pratico CCDCOE](../../docs/ccdcoe/Memory_forensics_NTFS_tools.pdf)

## Riconoscere il dump
- Estensioni tipiche: `.raw .mem .vmem .dmp .lime .img`, spesso centinaia di MB o GB.
- `.vmem` (VMware) e `.sav`/`.bin` di VirtualBox sono RAM della VM; `hiberfil.sys` e `pagefile.sys` contengono pezzi di memoria.
- Prima mossa sempre: `strings -n 8 dump.raw | grep -iE 'flag\{|ctf\{'` (a volte basta, in UTF-16 aggiungi `-el`).

## Volatility 3 vs 2
Vol3 non usa i "profili": scarica/usa i simboli da solo per Windows. Vol2 richiede `--profile=` (trovato con `imageinfo`/`kdbgscan`).
```bash
python3 -m venv .venv && source .venv/bin/activate && pip install volatility3
vol -f dump.raw windows.info              # versione di Windows, ora di acquisizione
# Volatility 2 (dump vecchi / plugin che in vol3 mancano):
vol.py -f dump.raw imageinfo              # profili suggeriti
vol.py -f dump.raw kdbgscan               # piu' affidabile: scarta i falsi KDBG (0 processi)
vol.py -f dump.raw --profile=Win7SP1x64 pslist
```
Da Windows 8 a 64 bit il blocco KDBG e' cifrato: `kdbgscan` mostra l'offset di `KdCopyDataBlock` da passare con `-g`
([📄 p.4](../../docs/guide/Windows_Memory_Forensics_Guide_Part2.pdf#page=4)).

## Metodo in 6 fasi (SANS)
1. processi anomali → 2. DLL e handle → 3. rete → 4. code injection → 5. rootkit → 6. dump di processi/driver sospetti
([📄 p.3](../../docs/guide/Windows_Memory_Forensics_Guide_Part2.pdf#page=3)).

## Comandi Volatility 3 (Windows) per obiettivo
| Obiettivo | Plugin vol3 | Equivalente vol2 |
|---|---|---|
| Info sistema | `windows.info` | `imageinfo`, `kdbgscan` |
| Processi (lista del kernel) | `windows.pslist` | `pslist` |
| Processi nascosti/terminati | `windows.psscan` | `psscan`, `psxview` |
| Albero padre/figlio | `windows.pstree` | `pstree -v` (con cmdline e path) |
| Riga di comando | `windows.cmdline` | `cmdline` |
| Comandi digitati in console | `windows.consoles` / `windows.cmdscan` | `consoles`, `cmdscan` |
| DLL caricate | `windows.dlllist --pid N` | `dlllist -p N` |
| Handle (file, mutex, chiavi) | `windows.handles --pid N` | `handles -p N` |
| Connessioni di rete | `windows.netscan` | `netscan` / `connscan` (XP) |
| Code injection | `windows.malfind [--dump]` | `malfind -D out/` |
| Rootkit (hook) | `windows.ssdt`, `windows.driverirp` | `ssdt`, `apihooks`, `driverirp` |
| File in memoria | `windows.filescan` | `filescan` |
| Estrarre un file | `windows.dumpfiles --virtaddr 0x.. / --physaddr 0x..` | `dumpfiles -Q 0x..` |
| Estrarre eseguibile/memoria di un processo | `windows.pslist --pid N --dump`, `windows.memmap --pid N --dump` | `procdump`, `memdump` |
| Hash password (SAM) | `windows.hashdump` | `hashdump` |
| Segreti LSA / cache dominio | `windows.lsadump`, `windows.cachedump` | `lsadump`, `cachedump` |
| Hive e chiavi del registro | `windows.registry.hivelist`, `windows.registry.printkey --key "..."` | `hivelist`, `printkey -K` |
| UserAssist (programmi lanciati) | `windows.registry.userassist` | `userassist` |
| Timeline | `timeliner.Timeliner` | `timeliner` |
| Clipboard / browser / notepad | — (plugin terzi) | `clipboard`, `iehistory`, `notepad`, `screenshot` |

Su Windows aggiungi `set PYTHONIOENCODING=utf-8` se l'output va in errore di codifica (appunti CCDCOE).

## Know normal: processi di sistema (Hunt Evil)
| Processo | Padre atteso | Istanze | Percorso |
|---|---|---|---|
| System | nessuno | 1 | — |
| smss.exe | System | 1 (+ figli temporanei per sessione) | `System32` |
| wininit.exe | smss.exe (che termina) | 1 | `System32` |
| services.exe | wininit.exe | 1 | `System32` |
| lsass.exe | wininit.exe | 1, quasi mai figli | `System32` |
| svchost.exe | services.exe | molte, sempre con `-k <gruppo>` | `System32` |
| csrss.exe | smss.exe (che termina) | 1 per sessione | `System32` |
| winlogon.exe | smss.exe (che termina) | 1 per sessione interattiva | `System32` |
| explorer.exe | userinit.exe (che termina) | 1 per utente | `C:\Windows` (non System32) |
| taskhostw.exe, RuntimeBroker.exe | svchost.exe | una o piu' | `System32` |

Campanelli d'allarme ([📄 checklist p.16](../../docs/guide/Windows_Memory_Forensics_Guide_Part2.pdf#page=16)):
nomi quasi giusti (`scvhost`, `lsass` doppio), padre sbagliato (explorer → svchost, browser → cmd),
percorso strano (`ProgramData`, `Temp`, `AppData`), processo in `psscan` ma non in `pslist`, `False` inspiegati in `psxview -R`.

## Dove sta la flag di solito
- **Riga di comando / console**: `cmdline`, `consoles` (anche l'output dei comandi), conhost: `memdump -n conhost` + `strings -el`.
- **File aperti**: `filescan | grep -iE 'flag|\.txt|\.zip|\.png|Desktop'` → `dumpfiles`.
- **Clipboard / notepad / paint**: `memmap --dump` del processo, poi `strings` o apri il dump come immagine raw in GIMP (larghezza = risoluzione).
- **Password**: `hashdump` → crack (percorso *Password e hash*), `lsadump` per segreti in chiaro.
- **Browser**: dump di `chrome.exe`/`firefox.exe` e `strings | grep http`.
- **Codice iniettato**: `malfind --dump`, poi analizza i dump con `strings`/Ghidra.

## Linux e altri casi
```bash
vol -f dump.lime banners.Banners            # versione esatta del kernel
# simboli: crea un ISF con dwarf2json dal vmlinux con debug info dello stesso kernel
./dwarf2json linux --elf vmlinux > kernel.json && mv kernel.json volatility3/symbols/linux/
vol -f dump.lime linux.pslist ; vol -f dump.lime linux.bash   # cronologia bash in memoria
```
Crash dump Windows (`MEMORY.DMP`) → WinDbg: `!process 0 0`, `!analyze -v`
([📄 WinDbg CCDCOE](../../docs/ccdcoe/WinDbg_cheat_sheet.pdf)).


## Dump di memoria in formato JSON (regioni base64)
A volte il "dump" non è un'immagine di RAM né un MDMP: è **testo JSON**, una lista di regioni di memoria del processo nella forma `[{"base_address":"..","data":"<base64>"}]` (dumper custom, estensioni fantasiose tipo `.maxidump`). Volatility fallisce con `kernel.layer_name ... Unsatisfied` (non è RAM di sistema) e la libreria `minidump` con `SignatureMismatch` (non inizia con `MDMP`): strumento giusto, file sbagliato.

Riconoscerlo e aprirlo a mano (niente script):
```bash
file dump.maxidump ; head -c 120 dump.maxidump          # ASCII text + inizia con [ { "base_address" -> è JSON
jq length dump.maxidump ; jq '.[0]|keys' dump.maxidump   # quante regioni e che campi (base_address, data)
jq -r '.[0].data' dump.maxidump | base64 -d | xxd | less   # guarda DENTRO una regione (cambia l'indice .[N])
# stringhe/flag su TUTTE le regioni (il while decodifica ogni blob base64 separatamente):
jq -r '.[].data' dump.maxidump | while read -r x; do printf %s "$x" | base64 -d; done | strings | grep -iE 'flag\{|ctf\{'
```
Con lo script: `python3 templates/memdump_json.py list|hex|strings|grep|carve dump.maxidump`. Il comando `carve` "traduce le sezioni": un `.bin` per regione (nome = indirizzo base) da aprire con `xxd`/`r2`/ImHex.

**Limite di `strings`:** mostra solo testo. Nome del cifrario, riga di comando e utenti si vedono; **chiavi, IV e strutture binarie no**. Per quelle devi seguire i puntatori nella struct giusta -> vedi la catena *SSH cifrato nel pcap + dump di memoria* e `notes/network/analisi-avanzata.md#SSH: decifrare un pcap con le chiavi dalla memoria`.
