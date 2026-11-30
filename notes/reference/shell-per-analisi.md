# RIFERIMENTI — Shell per analizzare testo e log (grep, awk, sed, date, findstr)

Keyword per `./search.sh`: grep, egrep, awk, sed, sort, uniq, cut, tr, date, epoch, findstr, windows linux equivalenti.
Fonti: [📄 Hex File Headers and Regex](../../docs/cheatsheet/Hex-File-Regex-Cheatsheet.pdf) · [📄 Windows to Unix](../../docs/cheatsheet/Windows-to-Unix-Cheatsheet.pdf)

## Il "tubo" che risolve meta' delle sfide di log
```bash
cut -d' ' -f1 access.log | sort | uniq -c | sort -rn | head        # IP piu' frequenti
awk '{print $1, $7}' access.log | grep -v ' /static/' | sort -u      # IP e URL
awk -F: '{print $2}' file                                            # separatore diverso dallo spazio
grep -oE '([0-9]{1,3}\.){3}[0-9]{1,3}' log | sort -u                 # tutti gli IPv4
grep -oE '[A-Za-z0-9+/]{20,}={0,2}' log | sort -u                    # candidati base64
grep -rniE 'flag\{|ctf\{' . ; grep -A3 -B3 'errore' log              # contesto prima/dopo
sed 's/%20/ /g' ; tr -d '\n' ; tr 'A-Za-z' 'N-ZA-Mn-za-m'           # sostituire, unire righe, ROT13
```
Opzioni grep utili: `-i` maiuscole, `-v` inverti, `-c` conta, `-l` solo nomi file, `-o` solo la parte trovata,
`-P` regex Perl (`\d`, lookahead), `-a` tratta i binari come testo, `-f lista.txt` molti pattern da file.

## Date e timestamp
```bash
date -u -d @1284127201                    # epoch -> data
date -u +%s -d "2010-11-03 00:00"         # data -> epoch
python3 -c "import datetime;print(datetime.datetime(1601,1,1)+datetime.timedelta(microseconds=13312345678901234//10))"   # FILETIME Windows (100 ns dal 1601)
```
| Formato | Origine | Unita' |
|---|---|---|
| Unix | 1970-01-01 | secondi (ms in JS/Android) |
| FILETIME Windows / Chrome | 1601-01-01 | 100 ns (Chrome: µs) |
| Mac absolute time (iOS) | 2001-01-01 | secondi |
| WebKit / Safari | 2001 o 1601 a seconda del campo | — |

## Windows ↔ Linux
| Windows | Linux | Note |
|---|---|---|
| `findstr /I "A B" file` | `grep -iE 'A\|B' file` | in findstr piu' parole separate da spazio = OR |
| `findstr /S /M "flag" *` | `grep -rl flag .` | |
| `type file` | `cat file` | |
| `dir /R` | `getfattr -d` (ntfs-3g) / `ls` | `dir /R` mostra gli ADS |
| `tasklist /v`, `wmic process get commandline` | `ps aux` | |
| `netstat -ano` | `ss -tunap` | |
| `certutil -hashfile f SHA256` | `sha256sum f` | |
| `certutil -decode in.b64 out.bin` | `base64 -d` | spesso usato dai malware per scaricare/decodificare |
| `reg query HKLM\…` | `regipy-dump`, `reglookup` (su file hive) | |
| `Get-FileHash`, `Get-Content -Stream` | `sha256sum`, ADS non nativi | |
| `schtasks /query /fo LIST /v` | `crontab -l`, `systemctl list-timers` | persistenza |
