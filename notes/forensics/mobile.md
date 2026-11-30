# FORENSICS — Mobile (Android, iOS) e database SQLite

Keyword per `./search.sh`: android, ios, backup, adb, .ab, sqlite, plist, realm, whatsapp, msgstore, sms.db, knowledgeC, ALEAPP, iLEAPP.
Percorso guidato: tab **Percorsi** → *Backup di telefono / app*.
Fonti: [📄 Smartphone Forensics poster](../../docs/poster/DFIR-Smartphone-Forensics-Poster.pdf) · [📄 iOS Third-Party Apps](../../docs/poster/iOS-3rd-Party-Apps-Poster.pdf) ·
[📄 SQLite Pocket Reference](../../docs/cheatsheet/SQLite-Pocket-Reference.pdf)

## Riconoscere cosa hai
| Hai | Cos'e' | Primo passo |
|---|---|---|
| `backup.ab` | backup adb Android (header `ANDROID BACKUP`) | `dd if=backup.ab bs=24 skip=1 \| python3 -c "import zlib,sys;sys.stdout.buffer.write(zlib.decompress(sys.stdin.buffer.read()))" > b.tar` |
| cartella con `Manifest.db`, `Info.plist` e sottocartelle di 2 caratteri esadecimali | backup iTunes/Finder iOS | iLEAPP, o `Manifest.db` per mappare hash → percorso |
| `.tar`/`.zip` con `data/data/…` | estrazione file system Android | ALEAPP |
| `.apk` | applicazione | `apktool d`, `jadx` (vedi reverse) |

```bash
sqlite3 Manifest.db "select fileID, relativePath from Files where relativePath like '%sms.db%';"   # iOS: dove sta un file
# il file e' in <prime 2 cifre del fileID>/<fileID>
```

## Database che contano
| Dato | Android | iOS |
|---|---|---|
| SMS/MMS | `com.android.providers.telephony/databases/mmssms.db` | `Library/SMS/sms.db` |
| Chiamate | `com.android.providers.contacts/databases/calllog.db` (o `contacts2.db`) | `Library/CallHistoryDB/CallHistory.storedata` |
| Contatti | `com.android.providers.contacts/databases/contacts2.db` | `Library/AddressBook/AddressBook.sqlitedb` |
| WhatsApp | `com.whatsapp/databases/msgstore.db` (`wa.db` contatti) | `ChatStorage.sqlite` nel gruppo dell'app |
| Telegram / Signal | cache e db spesso cifrati | `.realm`/sqlite cifrati |
| Account / impostazioni | `system/accounts.db`, `settings_*.xml`, `locksettings.db` | `Library/Preferences/*.plist` |
| Attivita' utente | `usagestats`, `Digital Wellbeing` | `knowledgeC.db`, `Biome` |
| Wi-Fi | `misc/wifi/WifiConfigStore.xml` | `preferences/SystemConfiguration/com.apple.wifi.plist` |
| Foto e posizione | `DCIM`, EXIF | `Photos.sqlite`, EXIF |

## SQLite in pratica
```bash
sqlite3 db.sqlite ".tables"                       # tabelle
sqlite3 db.sqlite ".schema messages"              # colonne
sqlite3 -header -csv db.sqlite "select * from messages order by date desc limit 50;" > m.csv
sqlite3 db.sqlite ".dump" | grep -i flag          # cerca ovunque
strings -n 6 db.sqlite db.sqlite-wal | grep -i flag   # record cancellati o non ancora scritti nel WAL
```
- I file `-wal` e `-shm` vanno tenuti **accanto** al database: contengono modifiche recenti (e a volte la flag cancellata).
- Record cancellati restano nelle pagine libere: `undark`, `sqlite3 db ".recover"`, o semplicemente `strings`.
- Date: iOS usa spesso secondi (o nanosecondi) dal **2001-01-01** (Mac absolute time): `datetime(col + 978307200,'unixepoch')`;
  Android spesso millisecondi Unix: `datetime(col/1000,'unixepoch')`.

## plist e Realm
```bash
plutil -p file.plist            # macOS; su Linux: python3 -c "import plistlib,sys,pprint;pprint.pprint(plistlib.load(open(sys.argv[1],'rb')))" file.plist
```
I plist binari iniziano con `bplist00`; `NSKeyedArchiver` richiede di seguire gli indici `$objects`.
Realm (`.realm`): Realm Studio.

## Strumenti automatici
`ALEAPP` (Android) e `iLEAPP` (iOS) generano un report HTML con decine di artefatti: comodo per trovare velocemente la tabella giusta.
