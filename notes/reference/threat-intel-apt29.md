# RIFERIMENTI — Threat intelligence e il caso APT29 (SVR)

Keyword per `./search.sh`: APT, APT29, SVR, TTP, IOC, MITRE ATT&CK, kill chain, diamond model, pyramid of pain, GraphicalProton, TeamCity, CVE-2023-42793.
Fonti: [📄 Advisory APT29 / TeamCity](../../docs/guide/APT29_SVR_TeamCity_Advisory_2023.pdf) ·
[📄 Threat Intelligence Consumption](../../docs/poster/Poster_Threat-Intelligence-Consumption.pdf)

## Concetti da sapere (domande teoriche e sfide "OSINT/IR")
| Concetto | In una riga |
|---|---|
| IOC | indizio tecnico di compromissione: hash, IP, dominio, nome file, chiave di registro |
| TTP | come opera l'attaccante (tattiche, tecniche, procedure) |
| MITRE ATT&CK | catalogo delle tecniche con ID `Txxxx[.yyy]` raggruppate per tattica (Initial Access → Impact) |
| Pyramid of Pain | dal piu' facile da cambiare per l'attaccante (hash, IP) al piu' doloroso (TTP) |
| Cyber Kill Chain | ricognizione → armamento → consegna → sfruttamento → installazione → C2 → azioni |
| Diamond Model | avversario, capacita', infrastruttura, vittima (e i legami tra loro) |
| TLP | etichette di condivisione: RED, AMBER(+STRICT), GREEN, CLEAR |

## APT29 in sintesi (advisory dicembre 2023)
| Fase | Cosa e' successo | Pagina |
|---|---|---|
| Accesso iniziale | sfruttamento di **CVE-2023-42793** su server JetBrains TeamCity esposti (bypass autorizzazione → esecuzione codice) | [📄 p.6](../../docs/guide/APT29_SVR_TeamCity_Advisory_2023.pdf#page=6) |
| Ricognizione host | comandi nativi: `whoami /all`, `nltest -dclist`, `tasklist`, `netstat`, `wmic process … get commandline` | [📄 p.6](../../docs/guide/APT29_SVR_TeamCity_Advisory_2023.pdf#page=6) |
| Evasione | EDRSandBlast (driver vulnerabile per spegnere EDR), DLL hijacking in software legittimi | [📄 p.8](../../docs/guide/APT29_SVR_TeamCity_Advisory_2023.pdf#page=8) |
| Credenziali | Mimikatz (`sekurlsa::logonpasswords`, `lsadump::sam/secrets/cache`), modifica `NoLmHash` | [📄 p.8-9](../../docs/guide/APT29_SVR_TeamCity_Advisory_2023.pdf#page=8) |
| Persistenza | attivita' pianificate (`schtasks`), ticket Kerberos forgiati con Rubeus | [📄 p.9](../../docs/guide/APT29_SVR_TeamCity_Advisory_2023.pdf#page=9) |
| Esfiltrazione | `reg save` di SYSTEM/SAM/SECURITY, compressione con `Compress-Archive` in `C:\Windows\Temp` | [📄 p.9](../../docs/guide/APT29_SVR_TeamCity_Advisory_2023.pdf#page=9) |
| Rete | PowerSploit (`Get-NetUser -SPN`…), tunnel SOCKS inverso `rsockstun` | [📄 p.10](../../docs/guide/APT29_SVR_TeamCity_Advisory_2023.pdf#page=10) |
| Movimento laterale | `wmic /node:… process call create`, `DisableRestrictedAdmin=0` per RDP | [📄 p.11](../../docs/guide/APT29_SVR_TeamCity_Advisory_2023.pdf#page=11) |
| C2 | backdoor **GraphicalProton**: comandi e risultati scambiati via OneDrive/Dropbox dentro immagini **BMP** | [📄 p.11](../../docs/guide/APT29_SVR_TeamCity_Advisory_2023.pdf#page=11) |

GraphicalProton nasconde i dati cosi': comprime con zlib → cifra → aggiunge un marcatore → li scrive nei **bit meno significativi**
dei pixel di una BMP casuale. E' esattamente una sfida di steganografia LSB.

## Da advisory reale a sfida CTF: come si traduce
| Nell'advisory | In una CTF diventa… | Dove nel toolkit |
|---|---|---|
| hive SAM/SYSTEM esfiltrate | "ecco SAM e SYSTEM, trova la password" | percorso *Password e hash*, `secretsdump.py` |
| Mimikatz in memoria | dump RAM con `lsass.exe`, `hashdump`/`lsadump` | percorso *Dump di memoria Windows* |
| BMP con dati negli LSB + zlib | immagine "innocua" scaricata dal C2 | percorso *Immagine stego*: `zsteg -a`, poi `zlib` |
| `schtasks`, `wmic`, `reg add` | event log 4698, 4688, Sysmon 1/13 | percorso *Event log* |
| tunnel verso IP/porte note | pcap con sessioni lunghe su 443/8443 | percorso *PCAP → flag*, Zeek `conn.log` |
| CVE su server esposto | sfida web/pwn "versione vulnerabile" | `./search.sh CVE-…` nei mirror |
| tabella ATT&CK | domande "quale tecnica (ID)?" | attack.mitre.org, sezione MITRE dell'advisory ([📄 p.13](../../docs/guide/APT29_SVR_TeamCity_Advisory_2023.pdf#page=13)) |

## Lavorare con IOC in una sfida
```bash
grep -rFf ioc_hash.txt hash_dei_file.txt                  # hash noti
grepcidr -f reti_ioc.txt ip_visti.txt                      # IP in liste di reti
tshark -n -r cap.pcap -Y 'ip.addr==128.239.22.138' -T fields -e frame.time -e ip.src -e ip.dst
```
