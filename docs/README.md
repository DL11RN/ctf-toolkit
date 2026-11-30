# Documenti di riferimento

Generato da `scripts/build-triage.py` a partire da `data/documenti.json` (non modificarlo a mano).
Nella pagina `triage.html` gli stessi documenti sono cercabili e i link aprono la pagina giusta del PDF.

## Guide e advisory

- **[Windows Memory Forensics II (LIFARS, 2020)](guide/Windows_Memory_Forensics_Guide_Part2.pdf)** — Analisi strutturata della RAM con Volatility: profilo/KDBG, pslist vs psscan vs pstree vs psxview, cmdscan e consoles, anomalie da cercare.  
  Pagine: [Fasi dell'analisi SANS p.3](guide/Windows_Memory_Forensics_Guide_Part2.pdf#page=3), [imageinfo / kdbgscan / KDBG cifrato p.4](guide/Windows_Memory_Forensics_Guide_Part2.pdf#page=4), [pslist p.6](guide/Windows_Memory_Forensics_Guide_Part2.pdf#page=6), [psscan (processi terminati/nascosti) p.8](guide/Windows_Memory_Forensics_Guide_Part2.pdf#page=8), [pstree -v (cmdline e path) p.10](guide/Windows_Memory_Forensics_Guide_Part2.pdf#page=10), [psxview -R p.12](guide/Windows_Memory_Forensics_Guide_Part2.pdf#page=12), [cmdscan / consoles p.15](guide/Windows_Memory_Forensics_Guide_Part2.pdf#page=15), [Checklist anomalie p.16](guide/Windows_Memory_Forensics_Guide_Part2.pdf#page=16)
- **[ACPO Good Practice Guide for Digital Evidence v5 (2011)](guide/ACPO_Good_Practice_Guide_Digital_Evidence_v5.pdf)** — I 4 principi della prova digitale (non alterare, competenza, audit trail, responsabilità) e le buone pratiche di acquisizione, anche live.  
  Pagine: [I 4 principi p.7](guide/ACPO_Good_Practice_Guide_Digital_Evidence_v5.pdf#page=7), [Sequestro e preparazione p.9](guide/ACPO_Good_Practice_Guide_Digital_Evidence_v5.pdf#page=9), [Reti aziendali p.25](guide/ACPO_Good_Practice_Guide_Digital_Evidence_v5.pdf#page=25), [Live forensics e RAM p.26](guide/ACPO_Good_Practice_Guide_Digital_Evidence_v5.pdf#page=26)
- **[FTK Imager User Guide (AccessData, 2016)](guide/FTK_Imager_User_Guide_2016.pdf)** — Creare e verificare immagini (E01, raw, S01, AFF, AD1), montare immagini, catturare la RAM, ottenere file di registro protetti, rilevare EFS.  
  Pagine: [Opzioni da riga di comando p.14](guide/FTK_Imager_User_Guide_2016.pdf#page=14), [Barra strumenti (Capture Memory, Obtain Protected Files) p.17](guide/FTK_Imager_User_Guide_2016.pdf#page=17), [Montare un'immagine p.24](guide/FTK_Imager_User_Guide_2016.pdf#page=24), [File di registro protetti p.30](guide/FTK_Imager_User_Guide_2016.pdf#page=30), [EFS e immagini cifrate p.32](guide/FTK_Imager_User_Guide_2016.pdf#page=32), [Creare un'immagine di disco/partizione p.35](guide/FTK_Imager_User_Guide_2016.pdf#page=35), [Immagini a contenuto personalizzato (AD1) p.42](guide/FTK_Imager_User_Guide_2016.pdf#page=42), [Esportare file e liste di hash p.47](guide/FTK_Imager_User_Guide_2016.pdf#page=47), [Verificare drive e immagini p.53](guide/FTK_Imager_User_Guide_2016.pdf#page=53), [Formati immagine supportati p.57](guide/FTK_Imager_User_Guide_2016.pdf#page=57)
- **[FTK Imager User Guide (AccessData, 2012)](guide/FTK_Imager_User_Guide_2012.pdf)** — Edizione precedente dello stesso manuale (stessi contenuti, versione 2012).
- **[APT29 / SVR — sfruttamento di JetBrains TeamCity (advisory congiunto, dic. 2023)](guide/APT29_SVR_TeamCity_Advisory_2023.pdf)** — Caso reale: CVE-2023-42793, ricognizione con comandi nativi, EDRSandBlast, Mimikatz, reg save delle hive, backdoor GraphicalProton con C2 su OneDrive/Dropbox e dati nascosti nei bit bassi di BMP, tunnel rsockstun, movimento laterale con WMIC.  
  Pagine: [Accesso iniziale (CVE-2023-42793) p.6](guide/APT29_SVR_TeamCity_Advisory_2023.pdf#page=6), [Ricognizione host p.6](guide/APT29_SVR_TeamCity_Advisory_2023.pdf#page=6), [Evasione (EDRSandBlast, BMP) p.8](guide/APT29_SVR_TeamCity_Advisory_2023.pdf#page=8), [Privilege escalation e Mimikatz p.8](guide/APT29_SVR_TeamCity_Advisory_2023.pdf#page=8), [Persistenza ed esfiltrazione hive p.9](guide/APT29_SVR_TeamCity_Advisory_2023.pdf#page=9), [Ricognizione di rete e tunnel p.10](guide/APT29_SVR_TeamCity_Advisory_2023.pdf#page=10), [Movimento laterale e GraphicalProton p.11](guide/APT29_SVR_TeamCity_Advisory_2023.pdf#page=11), [Mappatura MITRE ATT&CK p.13](guide/APT29_SVR_TeamCity_Advisory_2023.pdf#page=13), [Indicatori di compromissione p.22](guide/APT29_SVR_TeamCity_Advisory_2023.pdf#page=22)

## Poster SANS

- **[SANS Poster — Hunt Evil (Know Normal, Lateral Movement)](poster/Hunt-Evil.pdf)** — Processi Windows normali (padre, istanze, percorso, utente) e artefatti del movimento laterale (RDP, PsExec, schtasks, WMI, PowerShell) lato sorgente e destinazione.  
  Pagine: [Find Evil – Know Normal p.1](poster/Hunt-Evil.pdf#page=1), [Lateral Movement p.2](poster/Hunt-Evil.pdf#page=2)
- **[SANS Poster — Windows Forensic Analysis](poster/Windows-Forensics-Poster.pdf)** — Artefatti per categoria: esecuzione, apertura file, download, file cancellati, USB, account, rete, browser; con chiavi di registro e percorsi.  
  Pagine: [Artefatti per categoria p.1](poster/Windows-Forensics-Poster.pdf#page=1), [Browser, USB, account, timestamp NTFS p.2](poster/Windows-Forensics-Poster.pdf#page=2)
- **[SANS Poster — Eric Zimmerman Tools](poster/Zimmerman-Tools-Poster.pdf)** — Comandi dei tool EZ per MFT/UsnJrnl, Prefetch, registro, event log, LNK, JumpList, Amcache, ShimCache, SRUM, cestino, timeline.  
  Pagine: [Strumenti e comandi p.1](poster/Zimmerman-Tools-Poster.pdf#page=1), [Esempi d'uso p.2](poster/Zimmerman-Tools-Poster.pdf#page=2)
- **[SANS Poster — Network Forensics (FOR572)](poster/Network-Forensics-Poster.pdf)** — Protocolli e strumenti: tcpdump, tshark, Zeek e zeek-cut, ngrep, tcpflow, editcap/mergecap/capinfos, nfdump, jq.  
  Pagine: [Protocolli e indicatori p.1](poster/Network-Forensics-Poster.pdf#page=1), [Strumenti da riga di comando p.2](poster/Network-Forensics-Poster.pdf#page=2)
- **[SANS Poster — SIFT & REMnux](poster/SIFT-REMnux-Poster.pdf)** — Strumenti REMnux per eseguibili, documenti Office/PDF/RTF, script, shellcode, Android, .NET, Python, rete; elenco strumenti SIFT.  
  Pagine: [REMnux per categoria p.1](poster/SIFT-REMnux-Poster.pdf#page=1), [SIFT Workstation p.2](poster/SIFT-REMnux-Poster.pdf#page=2)
- **[SANS Poster — Smartphone Forensics (Android/iOS)](poster/DFIR-Smartphone-Forensics-Poster.pdf)** — Percorsi dei database e delle preferenze su Android e iOS: contatti, chiamate, SMS, account, rete, posizione, KnowledgeC.  
  Pagine: [Android p.1](poster/DFIR-Smartphone-Forensics-Poster.pdf#page=1), [iOS p.2](poster/DFIR-Smartphone-Forensics-Poster.pdf#page=2)
- **[SANS Poster — iOS Third-Party Apps](poster/iOS-3rd-Party-Apps-Poster.pdf)** — Dove salvano i dati le app iOS più comuni (messaggistica, social, cloud, fitness, meeting): database SQLite/Realm e plist.  
  Pagine: [App 1 p.1](poster/iOS-3rd-Party-Apps-Poster.pdf#page=1), [App 2 p.2](poster/iOS-3rd-Party-Apps-Poster.pdf#page=2)
- **[SANS Poster — Threat Intelligence Consumption](poster/Poster_Threat-Intelligence-Consumption.pdf)** — Come usare l'intelligence: livelli (strategico/operativo/tattico), modelli (Kill Chain, Diamond, ATT&CK), Pyramid of Pain.  
  Pagine: [Poster p.1](poster/Poster_Threat-Intelligence-Consumption.pdf#page=1)

## Cheat sheet

- **[SANS Cheat Sheet — Hex File Headers and Regex for Forensics](cheatsheet/Hex-File-Regex-Cheatsheet.pdf)** — Firme esadecimali dei file più comuni e uso forense di grep/egrep, sort, awk, sed, uniq, date, findstr.  
  Pagine: [Firme e comandi p.1](cheatsheet/Hex-File-Regex-Cheatsheet.pdf#page=1)
- **[SANS Cheat Sheet — SIFT Workstation](cheatsheet/SIFT-Cheatsheet.pdf)** — Montare immagini (dd/E01/VSS), Sleuth Kit per livello, timeline con log2timeline/mactime, bulk_extractor, RegRipper, recupero dati.  
  Pagine: [Comandi p.1](cheatsheet/SIFT-Cheatsheet.pdf#page=1)
- **[SQLite Pocket Reference](cheatsheet/SQLite-Pocket-Reference.pdf)** — Comandi della shell sqlite3 e sintassi SQL: utile per i database di app, browser e telefoni.  
  Pagine: [Riferimento p.1](cheatsheet/SQLite-Pocket-Reference.pdf#page=1)
- **[Windows to Unix Cheat Sheet](cheatsheet/Windows-to-Unix-Cheatsheet.pdf)** — Equivalenze tra comandi Windows (cmd/PowerShell) e Unix per ispezione di sistema, rete, processi, file.  
  Pagine: [Comandi p.1](cheatsheet/Windows-to-Unix-Cheatsheet.pdf#page=1)
- **[Struttura PE a 32 bit (schema SVG)](cheatsheet/PE32_Structure.svg)** — Mappa visiva degli header PE (DOS, NT, Optional, Section table, Data directories).

## CCDCOE (cheat sheet e appunti)

- **[CCDCOE — Volatility cheat sheet](ccdcoe/Volatility_cheat_sheet.pdf)** — Comandi Vol2/Vol3 a confronto: info, processi, hash/password, dump, cmdline, registro, DLL, malware.  
  Pagine: [Installazione p.1](ccdcoe/Volatility_cheat_sheet.pdf#page=1), [Processi p.2](ccdcoe/Volatility_cheat_sheet.pdf#page=2), [Hash e password p.3](ccdcoe/Volatility_cheat_sheet.pdf#page=3), [Cmdline e registro p.4](ccdcoe/Volatility_cheat_sheet.pdf#page=4), [Malware (malfind, ssdt) p.6](ccdcoe/Volatility_cheat_sheet.pdf#page=6)
- **[CCDCOE — Storage media forensics cheat sheet](ccdcoe/Storage_media_forensics_cheat_sheet.pdf)** — Montare E01 e partizioni con offset, NTFS ($INDX, $J), shadow copy, ADS, Sleuth Kit passo passo, carving, vmdk.  
  Pagine: [Montare E01 p.1](ccdcoe/Storage_media_forensics_cheat_sheet.pdf#page=1), [Shadow copy e ADS p.2](ccdcoe/Storage_media_forensics_cheat_sheet.pdf#page=2), [Sleuth Kit p.4](ccdcoe/Storage_media_forensics_cheat_sheet.pdf#page=4), [Montare vmdk p.7](ccdcoe/Storage_media_forensics_cheat_sheet.pdf#page=7)
- **[CCDCOE — Memory forensics e NTFS tools](ccdcoe/Memory_forensics_NTFS_tools.pdf)** — Caso pratico: processo malevolo con psscan, dump, filescan/dumpfiles, hive estratte dall'immagine e lette con reglookup, pagefile, timeline.  
  Pagine: [Processi e dump p.1](ccdcoe/Memory_forensics_NTFS_tools.pdf#page=1), [Hive senza montare p.2](ccdcoe/Memory_forensics_NTFS_tools.pdf#page=2), [Timeline p.3](ccdcoe/Memory_forensics_NTFS_tools.pdf#page=3)
- **[CCDCOE — Network forensics cheat sheet (Arkime, Suricata, PolarProxy)](ccdcoe/Network_forensics_cheat_sheet.pdf)** — Servizi e porte, Arkime/Suricata/PolarProxy, elaborazione offline di pcap, test con pcap di malware-traffic-analysis.  
  Pagine: [Servizi p.1](ccdcoe/Network_forensics_cheat_sheet.pdf#page=1), [PCAP offline p.3](ccdcoe/Network_forensics_cheat_sheet.pdf#page=3)
- **[CCDCOE — WinDbg cheat sheet](ccdcoe/WinDbg_cheat_sheet.pdf)** — Simboli, lista dei processi via PsActiveProcessHead, !process, !thread, !analyze.  
  Pagine: [Comandi p.1](ccdcoe/WinDbg_cheat_sheet.pdf#page=1)
- **[CCDCOE — appunti: chiavi di registro (reg query)](ccdcoe/Registry.txt)** — Le reg query utili per SYSTEM, SOFTWARE, NTUSER, USB, UsrClass.
- **[CCDCOE — appunti: tshark e Zeek (hands-on)](ccdcoe/networ_forensics_part2_cmd.txt)** — Filtri tshark per IP, finestre temporali, DNS esfiltrati, SMB, NBNS; firme Zeek.
- **[CCDCOE — appunti: analisi immagine E01 con Sleuth Kit](ccdcoe/media_analysis.txt)** — ewfmount, mmls, fsstat, fls, ffind, istat, icat, sha1sum.
- **[CCDCOE — appunti: Alternate Data Streams](ccdcoe/ADS.txt)** — Creare, elencare e leggere ADS; eseguire contenuti nascosti in uno stream.
- **[CCDCOE — appunti: NSRL/hfind](ccdcoe/RDS.txt)** — Indicizzare e interrogare NSRL o liste md5sum con hfind per escludere i file noti.

## Risorse esterne

- **[Scrivere dati nell'HPA di un disco (imateapot.dev)](https://imateapot.dev/writing-disk-hpa/)** — Host Protected Area: come rilevarla con hdparm -N, come crearla e scriverci dati che sopravvivono alla formattazione.
