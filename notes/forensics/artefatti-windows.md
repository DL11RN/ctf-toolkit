# FORENSICS — Artefatti Windows (registro, esecuzione, USB, event log)

Keyword per `./search.sh`: registro, hive, SAM, SYSTEM, NTUSER, UserAssist, ShimCache, Amcache, Prefetch, ShellBags, USB, evtx, 4624, event log, Zimmerman, RegRipper, secretsdump.
Percorsi guidati: tab **Percorsi** → *Registro di Windows* · *Event log* · *Password e hash*.
Fonti: [📄 Windows Forensics poster](../../docs/poster/Windows-Forensics-Poster.pdf) · [📄 Zimmerman Tools](../../docs/poster/Zimmerman-Tools-Poster.pdf) ·
[📄 Hunt Evil (movimento laterale)](../../docs/poster/Hunt-Evil.pdf#page=2) · [📄 appunti reg query CCDCOE](../../docs/ccdcoe/Registry.txt)

## Le hive e dove stanno
| Hive | Percorso | Contiene |
|---|---|---|
| SAM | `Windows\System32\config\SAM` | utenti locali e hash (serve anche SYSTEM per decifrarli) |
| SYSTEM | `…\config\SYSTEM` | nome macchina, fuso orario, servizi, USB, ShimCache, BAM |
| SOFTWARE | `…\config\SOFTWARE` | programmi installati, versione OS, reti conosciute |
| SECURITY | `…\config\SECURITY` | segreti LSA, cache credenziali di dominio |
| NTUSER.DAT | `Users\<utente>\NTUSER.DAT` | attivita' dell'utente: UserAssist, RecentDocs, RunMRU, TypedURLs |
| UsrClass.dat | `Users\<utente>\AppData\Local\Microsoft\Windows\UsrClass.dat` | ShellBags (cartelle aperte), MuiCache |
| Amcache.hve | `Windows\AppCompat\Programs\Amcache.hve` | eseguibili con percorso e SHA-1 |

Le transazioni non ancora scritte stanno in `.LOG1/.LOG2` accanto alla hive: rigiocale prima di analizzare (RECmd lo fa da solo).
Con il sistema acceso le hive sono bloccate: `reg save HKLM\SAM sam.hiv` (admin) o FTK Imager *Obtain Protected Files*.

## Leggere il registro da Linux
```bash
python3 -m venv .venv && source .venv/bin/activate && pip install regipy impacket
regipy-dump NTUSER.DAT -p "\Software\Microsoft\Windows\CurrentVersion\Explorer\UserAssist"   # una chiave
reglookup -p "Microsoft/Windows NT/CurrentVersion" SOFTWARE | grep ProductName
rip.pl -r NTUSER.DAT -f ntuser > ntuser.txt          # RegRipper: tutti i plugin per tipo di hive
secretsdump.py -sam SAM -system SYSTEM LOCAL          # hash NTLM degli utenti locali
secretsdump.py -security SECURITY -system SYSTEM LOCAL   # segreti LSA (a volte password in chiaro)
```
Su Windows: `RECmd.exe -f NTUSER.DAT --sk UserAssist` o i batch `.reb` ([📄 Zimmerman](../../docs/poster/Zimmerman-Tools-Poster.pdf)).

## Chiavi che rispondono alle domande tipiche
| Domanda | Dove guardare |
|---|---|
| Nome del PC / fuso orario / versione | `SYSTEM\…\Control\ComputerName\ComputerName`, `SYSTEM\…\Control\TimeZoneInformation`, `SOFTWARE\Microsoft\Windows NT\CurrentVersion` |
| Ultimo spegnimento | `SYSTEM\…\Control\Windows` → `ShutdownTime` (FILETIME) |
| Reti Wi-Fi/LAN conosciute | `SOFTWARE\Microsoft\Windows NT\CurrentVersion\NetworkList\Profiles` e `\Nla\Cache` |
| Interfacce e IP | `SYSTEM\…\Services\Tcpip\Parameters\Interfaces` |
| Programmi all'avvio (persistenza) | `…\CurrentVersion\Run`, `RunOnce` (HKLM e HKCU), servizi in `SYSTEM\…\Services` |
| Programmi lanciati dall'utente | `NTUSER\…\Explorer\UserAssist\{GUID}\Count` — i nomi sono in **ROT13** |
| Comandi da Esegui (Win+R) | `NTUSER\…\Explorer\RunMRU` |
| Documenti recenti | `NTUSER\…\Explorer\RecentDocs`, `…\ComDlg32\OpenSavePidlMRU` |
| Ricerche in Explorer | `NTUSER\…\Explorer\WordWheelQuery` |
| URL digitati | `NTUSER\Software\Microsoft\Internet Explorer\TypedURLs` |
| Cartelle aperte | ShellBags in `UsrClass.dat` (`SBECmd`, ShellBags Explorer) |
| Office | `NTUSER\Software\Microsoft\Office\<versione>\…\File MRU`, `Trusted Documents` |
| Utenti locali, ultimo login, conteggio | `SAM\Domains\Account\Users` (RegRipper `samparse`) |

## Prove di esecuzione
| Artefatto | Dove | Cosa dice | Strumento |
|---|---|---|---|
| Prefetch | `C:\Windows\Prefetch\*.pf` | nome, conteggio, ultime 8 esecuzioni, file caricati | `PECmd -d …\Prefetch --csv out` |
| ShimCache (AppCompatCache) | `SYSTEM\…\Session Manager\AppCompatCache` | percorsi visti dal sistema (non sempre eseguiti) | `AppCompatCacheParser -f SYSTEM` |
| Amcache | `Amcache.hve` | percorso, **SHA-1**, prima esecuzione | `AmcacheParser -f Amcache.hve` |
| BAM/DAM | `SYSTEM\…\Services\bam\State\UserSettings\{SID}` | ultima esecuzione per utente (Win10+) | RegRipper `bam` |
| UserAssist | `NTUSER` (ROT13) | programmi GUI lanciati, conteggio, ultima volta | RegRipper `userassist`, CyberChef ROT13 |
| SRUM | `Windows\System32\sru\SRUDB.dat` | uso di rete/CPU per app, 30-60 giorni | `SrumECmd` |
| LNK e JumpList | `…\Recent\*.lnk`, `…\AutomaticDestinations` | file aperti, percorso originale, seriale volume | `LECmd`, `JLECmd` |
| Timeline Win10 | `ActivitiesCache.db` | app e file usati | `WxTCmd` |

## USB
`SYSTEM\…\Enum\USBSTOR` (marca, modello, seriale) → `SYSTEM\MountedDevices` (lettera) →
`NTUSER\…\Explorer\MountPoints2` (quale utente) → proprieta' `0064/0066/0067` = prima installazione / ultima connessione / ultima rimozione
([📄 poster](../../docs/poster/Windows-Forensics-Poster.pdf)). Anche `setupapi.dev.log` in `C:\Windows\INF`.

## Event log (.evtx)
```bash
python3 -m venv .venv && source .venv/bin/activate && pip install python-evtx
evtx_dump.py Security.evtx > security.xml && grep -c "<EventID>4625" security.xml
chainsaw hunt evtx/ -s sigma/ --mapping mappings/sigma-event-logs-all.yml   # se disponibile
hayabusa csv-timeline -d evtx/ -o timeline.csv                               # se disponibile
```
Su Windows: `EvtxECmd -d logs --csv out` oppure `Get-WinEvent -Path Security.evtx | ? Id -eq 4624`.

| ID | Log | Significato |
|---|---|---|
| 4624 / 4625 | Security | logon riuscito / fallito (guarda **Logon Type**: 2 locale, 3 rete, 7 sblocco, 10 RDP) |
| 4634 / 4647 | Security | logoff |
| 4648 | Security | logon con credenziali esplicite (runas, RDP con NLA) |
| 4672 | Security | privilegi speciali (admin) al logon |
| 4688 | Security | creazione processo (con riga di comando se abilitata) |
| 4720 / 4732 | Security | utente creato / aggiunto a gruppo |
| 4768 / 4769 / 4776 | Security (DC) | Kerberos TGT / ticket di servizio / NTLM |
| 5140 / 5145 | Security | accesso a condivisione di rete |
| 4698 / 4702 / 4699 | Security | attivita' pianificata creata / modificata / cancellata (anche 106/140/141 in TaskScheduler) |
| 7045 | System | **servizio installato** (PsExec lascia `PSEXESVC`) |
| 7034-7040 | System | servizi avviati/fermati/crashati/cambiati |
| 1102 | Security | log di sicurezza **cancellato** |
| 4103 / 4104 | PowerShell Operational | moduli / **script block** (spesso codice base64 da decodificare) |
| 21 / 22 / 25 | TerminalServices-LocalSessionManager | logon / shell / riconnessione RDP |
| 1024 / 1102 | TerminalServices-RDPClient | RDP in uscita (destinazione) |

## Movimento laterale: tracce tipiche (Hunt Evil)
- **RDP**: 4624 tipo 10 sulla destinazione, `mstsc.exe` in Prefetch/UserAssist sulla sorgente, `Terminal Server Client\Servers` in NTUSER.
- **PsExec / servizi**: 7045 + 4697 sulla destinazione, `psexesvc.exe`, chiavi `Sysinternals\PsExec\EulaAccepted`.
- **Attivita' pianificate**: 4698 e file in `C:\Windows\System32\Tasks\`.
- **WMI**: `wmiprvse.exe` padre di processi strani, log `WMI-Activity/Operational`.
- **PowerShell remoting**: 4103/4104, `wsmprovhost.exe`, log `WinRM/Operational`.
([📄 p.2](../../docs/poster/Hunt-Evil.pdf#page=2))

## Browser
| Browser | Cronologia | Note |
|---|---|---|
| Chrome / Edge (Chromium) | `AppData\Local\Google\Chrome\User Data\Default\History` (SQLite) | tabelle `urls`, `visits`, `downloads`; tempo in µs dal 1601 |
| Firefox | `AppData\Roaming\Mozilla\Firefox\Profiles\*\places.sqlite` | `moz_places`, `moz_historyvisits`; password in `logins.json` + `key4.db` |
| IE / Edge legacy | `AppData\Local\Microsoft\Windows\WebCache\WebCacheV01.dat` (ESE) | `esedbexport`, ESEDatabaseView |
```bash
sqlite3 History "select datetime(last_visit_time/1000000-11644473600,'unixepoch'),url from urls order by 1 desc limit 30;"
```
