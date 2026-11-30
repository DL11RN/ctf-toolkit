# FORENSICS — Dischi e immagini (E01, dd, NTFS, dati nascosti)

Keyword per `./search.sh`: immagine disco, E01, dd, raw, vmdk, ewfmount, mmls, fls, icat, carving, timeline, NTFS, MFT, ADS, HPA, DCO, slack, VSS, FTK Imager.
Percorsi guidati: tab **Percorsi** → *Immagine di disco* · *Dati nascosti nel disco* · *Timeline*.
Fonti: [📄 Storage media CCDCOE](../../docs/ccdcoe/Storage_media_forensics_cheat_sheet.pdf) ·
[📄 SIFT cheat sheet](../../docs/cheatsheet/SIFT-Cheatsheet.pdf) · [📄 FTK Imager 2016](../../docs/guide/FTK_Imager_User_Guide_2016.pdf) ·
[📄 ACPO](../../docs/guide/ACPO_Good_Practice_Guide_Digital_Evidence_v5.pdf) · [🔗 HPA (imateapot.dev)](https://imateapot.dev/writing-disk-hpa/)

## Formati che incontri
| Estensione | Cos'e' | Come aprirla |
|---|---|---|
| `.dd .raw .img .001` | copia bit a bit | direttamente con Sleuth Kit / `mount -o loop,offset=` |
| `.E01 .Ex01` (EnCase) | compressa, con hash e metadati interni | `ewfinfo`, `ewfverify`, `ewfmount` |
| `.AD1` (FTK) | immagine *logica* (solo file scelti) | FTK Imager (Windows) o `ad1-tools`; non e' un disco |
| `.S01` (SMART), `.aff` | formati di acquisizione | `affuse` / FTK Imager |
| `.vmdk .vdi .qcow2 .vhd(x)` | dischi di VM | `qemu-img convert -O raw`, `qemu-nbd`, o `losetup` sul `-flat.vmdk` |
| `.ova` | archivio tar di una VM | `tar xf` → dentro c'e' il `.vmdk` |

Verifica sempre l'integrita' e annota l'hash (principio 3 ACPO: un terzo deve poter ripetere e ottenere lo stesso risultato,
[📄 p.7](../../docs/guide/ACPO_Good_Practice_Guide_Digital_Evidence_v5.pdf#page=7)):
```bash
ewfverify image.E01 ; ewfinfo image.E01      # hash interno e metadati (spesso c'e' un indizio nel campo note/descrizione)
md5sum image.dd ; sha1sum image.dd
```
FTK Imager su Windows: *Verify Drive/Image* confronta l'hash calcolato con quello salvato nell'E01
([📄 p.53](../../docs/guide/FTK_Imager_User_Guide_2016.pdf#page=53)), *Image Mounting* monta in sola lettura
([📄 p.24](../../docs/guide/FTK_Imager_User_Guide_2016.pdf#page=24)).

## Montare (sempre in sola lettura)
```bash
sudo ewfmount image.E01 /mnt/ewf                  # espone /mnt/ewf/ewf1 come disco raw
mmls /mnt/ewf/ewf1                                # partizioni: annota lo "Start" (settori)
sudo mount -t ntfs-3g -o ro,loop,show_sys_files,streams_interface=windows,offset=$((2048*512)) /mnt/ewf/ewf1 /mnt/win
sudo losetup --read-only -P -f --show disk.img   # alternativa: crea /dev/loopNpM per ogni partizione
sudo qemu-nbd -r -c /dev/nbd0 disk.qcow2         # dischi VM (modprobe nbd prima)
```
`show_sys_files` mostra `$MFT`, `$LogFile`…; `streams_interface=windows` rende leggibili gli ADS come `file:stream`.

## Sleuth Kit per livello (senza montare)
| Livello | Comando | A cosa serve |
|---|---|---|
| Volume | `mmls img` | tabella partizioni e **buchi** tra partizioni |
| File system | `fsstat -o OFF img` | tipo FS, dimensione cluster, etichetta |
| Nomi file | `fls -r -p -o OFF img` | elenco ricorsivo; i cancellati hanno `*` |
| Metadati | `istat -o OFF img INODE` | timestamp, dimensione, cluster, ADS |
| Contenuto | `icat -o OFF img INODE > file` | estrae il file (anche cancellato, se i cluster non sono riusati) |
| Ricerca inversa | `ffind -o OFF img INODE` / `ifind -d BLOCCO` | nome da inode / inode da blocco |
| Blocchi | `blkls`, `blkls -s` (slack), `blkcat` | spazio non allocato e slack |
| Hash noti | `hfind` su NSRL o lista `md5sum` | escludere i file di sistema noti ([📄 appunti RDS](../../docs/ccdcoe/RDS.txt)) |

Esempio completo dagli appunti CCDCOE ([📄 p.4](../../docs/ccdcoe/Storage_media_forensics_cheat_sheet.pdf#page=4)):
```bash
fls -r -o 1026048 image.E01 | grep -i sihost.exe       # trova l'inode
istat -o 1026048 image.E01 381992                      # metadati
icat  -o 1026048 image.E01 381992 > sihost.exe && sha1sum sihost.exe
fls -o 1026048 -rp image.E01 | grep -i config/system$  # hive del registro senza montare
```

## Carving (file cancellati o "dentro" altri file)
```bash
foremost -i blob.bin -o out/          # per header/footer
photorec blob.bin                     # interattivo, molti formati
binwalk -e blob.bin                   # file incastrati (firmware, archivi)
bulk_extractor -o be_out image.raw    # email, URL, numeri, zip, JSON, chiavi AES
blkls image.dd > unalloc.raw && foremost -i unalloc.raw -o out_unalloc/
```

## Timeline
```bash
fls -r -m C: -o OFF image.dd > body.txt && mactime -b body.txt -d -z UTC > timeline.csv
log2timeline.py --storage-file case.plaso image.E01 && psort.py -o dynamic -w super.csv case.plaso
```
Con piu' shadow copy: `vshadowmount` e `fls -m` su ciascuna `vss*`, poi `sort | uniq` prima di `mactime`
([📄 SIFT](../../docs/cheatsheet/SIFT-Cheatsheet.pdf)).

## NTFS: dove si nascondono le cose
| Struttura | Contenuto | Strumento |
|---|---|---|
| `$MFT` | un record per file (anche cancellati se non sovrascritti); file < ~700 byte stanno *dentro* il record (resident) | `MFTECmd -f $MFT --csv out`, `analyzeMFT`, `istat` |
| `$UsnJrnl:$J` | cronologia di creazioni/rinomine/cancellazioni | `MFTECmd -f $J -m $MFT --csv out` |
| `$LogFile` | journal delle transazioni | `LogFileParser` |
| `$I30` (INDX) | indici delle cartelle: restano voci di file cancellati nello slack | `INDXRipper` ([📄 p.1](../../docs/ccdcoe/Storage_media_forensics_cheat_sheet.pdf#page=1)) |
| ADS `file:stream` | dati extra "attaccati" a un file, invisibili a `dir` | `dir /R`, `Get-Item -Stream *`, `fls` (mostra `file:stream`), `getfattr` su ntfs-3g |
| `$Recycle.Bin` | `$I…` (metadati: nome originale, data) + `$R…` (contenuto) | `RBCmd` |
| Volume Shadow Copy | versioni precedenti dei file | `vshadowinfo`, `vshadowmount` |
| Timestamp `$SI` vs `$FN` | se `$SI` < `$FN` o ha millisecondi a zero → **timestomping** | `istat`, `MFTECmd` |

ADS da riga di comando ([📄 appunti ADS](../../docs/ccdcoe/ADS.txt)): `echo segreto > a.txt:nascosto`, poi `more < a.txt:nascosto`
o `Get-Content a.txt -Stream nascosto`. `Zone.Identifier` e' l'ADS che dice da dove e' stato scaricato un file.

## Dati fuori dalle partizioni: HPA, DCO, slack, buchi
- **HPA (Host Protected Area)**: settori in fondo al disco nascosti al sistema operativo; sopravvivono alla formattazione.
  Rilevala con `sudo hdparm -N /dev/sdX`: se i due numeri differiscono (`max sectors = A/B`, A < B) l'HPA e' attiva.
  Per leggerla si alza temporaneamente il limite (`hdparm -N pB`, richiede riavvio del disco) oppure si legge da un'immagine fatta con un acquisitore che la include.
- **DCO (Device Configuration Overlay)**: simile, a livello di configurazione del disco: `hdparm --dco-identify /dev/sdX`.
- In una **immagine** (il caso tipico in CTF) cerca: spazio dopo l'ultima partizione o tra partizioni (`mmls` mostra `Unallocated`),
  dimensione del file immagine maggiore della somma delle partizioni, file system piu' piccolo della partizione (`fsstat`).
  ```bash
  mmls disk.img                                   # guarda le righe "Unallocated"
  dd if=disk.img bs=512 skip=<inizio_buco> count=<lunghezza> of=buco.bin && strings buco.bin | head
  blkls -s -o OFF disk.img > slack.bin            # slack dei file (FAT/NTFS)
  ```

## FTK Imager in breve (Windows)
*Create Disk Image* (E01/raw/SMART/AFF, frammenti, compressione, hash di verifica) · *Capture Memory* (RAM + opzionale pagefile) ·
*Obtain Protected Files* (SAM, SYSTEM, NTUSER… di un sistema acceso, [📄 p.30](../../docs/guide/FTK_Imager_User_Guide_2016.pdf#page=30)) ·
*Detect EFS Encryption* ([📄 p.32](../../docs/guide/FTK_Imager_User_Guide_2016.pdf#page=32)) ·
*Custom Content Image (AD1)* ([📄 p.42](../../docs/guide/FTK_Imager_User_Guide_2016.pdf#page=42)) ·
riga di comando: `/VerifyImage file.E01`, `/CreateDirListing file.E01` ([📄 p.14](../../docs/guide/FTK_Imager_User_Guide_2016.pdf#page=14)).

## Principi ACPO (per scenari "da tribunale" e domande teoriche)
1. Non alterare i dati originali. 2. Chi deve accedere agli originali dev'essere competente e saper spiegare cosa ha fatto.
3. Audit trail completo, ripetibile da terzi. 4. Il responsabile dell'indagine risponde del rispetto delle regole.
Su sistema acceso: cattura prima la RAM (si perde allo spegnimento) e annota ogni azione
([📄 p.26](../../docs/guide/ACPO_Good_Practice_Guide_Digital_Evidence_v5.pdf#page=26)).
