# NETWORK — Analisi avanzata di PCAP (tshark, Zeek, esfiltrazione)

Keyword per `./search.sh`: tshark fields, display filter, zeek, zeek-cut, jq, ngrep, tcpflow, editcap, mergecap, suricata, arkime, dns exfiltration, base32, beacon, TLS keylog.
Percorso guidato: tab **Percorsi** → *PCAP → flag*.
Fonti: [📄 Network Forensics poster](../../docs/poster/Network-Forensics-Poster.pdf) · [📄 appunti tshark/Zeek CCDCOE](../../docs/ccdcoe/networ_forensics_part2_cmd.txt) ·
[📄 Arkime/Suricata CCDCOE](../../docs/ccdcoe/Network_forensics_cheat_sheet.pdf)

## Ridurre e affettare il pcap
```bash
capinfos -A cap.pcap                                    # durata, pacchetti, primi/ultimi timestamp
editcap -A '2014-11-09 22:11:08' -B '2014-11-09 22:20:08' cap.pcap finestra.pcap   # finestra temporale
editcap -d cap.pcap dedup.pcap                          # toglie duplicati
mergecap -w tutto.pcap a.pcap b.pcap                    # unisce
tcpdump -n -r cap.pcap -w piccolo.pcap 'not port 443 and not arp and not net 224.0.0.0/4'
```

## tshark: campi invece di pacchetti
L'idea: `-Y` filtra, `-T fields -e …` estrae colonne, poi `sort | uniq -c | sort -rn` per contare.
```bash
tshark -n -r cap.pcap -T fields -e ip.src -e ip.dst | sort | uniq -c | sort -rn | head    # chi parla con chi
tshark -n -r cap.pcap -Y "ip.src==10.0.0.0/8" -T fields -e ip.src -e _ws.col.Protocol | sort -u   # host interni e protocolli
tshark -n -r cap.pcap -Y "nbns" -T fields -e nbns.name | sort -u                             # nomi NetBIOS
tshark -n -r cap.pcap -Y "smb2.host" -T fields -e ip.src -e smb2.host | sort -u                # host SMB
tshark -n -r cap.pcap -Y "http.request" -T fields -e ip.src -e http.host -e http.request.uri -e http.user_agent
tshark -n -r cap.pcap -T fields -e ip.src -e http.cookie | sort | uniq -c                      # beacon con cookie fisso
tshark -n -r cap.pcap -Y "dns.qry.type==16" -T fields -e dns.qry.name                          # query TXT (tipico C2/esfiltrazione)
tshark -n -r cap.pcap -Y 'dns.qry.name matches "^init"' -T fields -e ip.src -e dns.qry.name
tshark -r cap.pcap -q -z follow,tcp,ascii,3                                                    # stream TCP numero 3
tshark -r cap.pcap --export-objects http,out_http                                              # file scaricati
```

## Esfiltrazione via DNS: decodifica
I dati stanno nei sottodomini, spezzati in pezzi. Estrai la parte variabile, rimetti in ordine, togli i separatori, decodifica.
```bash
tshark -n -r cap.pcap -Y "dns.flags.response==0" -T fields -e dns.qry.name | grep evil.com | cut -d. -f1 | uniq | tr -d '\n' > dati.txt
```
Riconosci la codifica: solo `A-Z2-7` → **Base32**. Esempio dagli appunti: `ONYGK3TDMVZC46DMON6DCNZW` non e' base64
(`base64 -d` da' spazzatura) ma base32 → `spencer.xls|176` (`echo … | base32 -d`);
`0-9a-f` → hex; `A-Za-z0-9-_` → base64url. Tab **Strumenti** → Decoder → *Auto*.

## Zeek: da pcap a log leggibili
```bash
zeek -r cap.pcap                                         # crea conn.log, dns.log, http.log, files.log, ssl.log, x509.log...
cat conn.log | zeek-cut id.orig_h id.resp_h id.resp_p proto service duration orig_bytes resp_bytes | sort -k8 -rn | head
cat dns.log  | zeek-cut query qtype_name answers | sort | uniq -c | sort -rn | head
cat http.log | zeek-cut host uri user_agent | sort -u
zeek -r cap.pcap -s firme.sig                            # firme personalizzate -> signatures.log / notice.log
```
Firma Zeek d'esempio (appunti CCDCOE):
```
signature ip-sospetti { dst-ip == 46.16.16.0/24, 194.177.251.0/24  event "IP sospetto" }
```
Log in JSON: `jq 'select(.host=="example.com") | .uri'`.

## Altri strumenti rapidi
| Strumento | Uso |
|---|---|
| `ngrep -I cap.pcap -i 'pass\|flag' 'tcp port 21'` | grep sui payload |
| `tcpflow -r cap.pcap -o flows/` | ricompone ogni flusso TCP in un file |
| `NetworkMiner` | estrae file, immagini, credenziali in automatico (GUI) |
| `suricata -r cap.pcap -l out/` | alert con regole ET Open (`suricata-update --etopen`) |
| `grepcidr -f reti.txt ip.txt` | quali IP cadono in una lista di reti (IOC) |
| Arkime (`capture -r cap.pcap`) | indicizza sessioni per ricerche veloci |

## TLS
Senza chiavi non si legge. Se la sfida fornisce `sslkeylog.txt` o la chiave RSA del server:
Wireshark → Preferences → Protocols → TLS → *(Pre)-Master-Secret log filename*, oppure
`tshark -r cap.pcap -o tls.keylog_file:sslkeylog.txt -Y http -T fields -e http.file_data`.
Dai certificati (`ssl.log`/`x509.log` di Zeek) ricavi comunque nomi e organizzazioni.

## Beacon e C2
Intervalli regolari tra connessioni allo stesso IP, stessa dimensione, stesso URI/cookie/User-Agent: e' un beacon.
```bash
tshark -n -r cap.pcap -Y "ip.dst==1.2.3.4 && tcp.flags.syn==1 && tcp.flags.ack==0" -T fields -e frame.time_relative | awk 'NR>1{print $1-p}{p=$1}'
```
Pcap di esercitazione reali: malware-traffic-analysis.net (citato negli appunti CCDCOE).

## Email nel pcap: SMTP, IMAP, POP3

Script pronto: `python3 templates/mail_from_pcap.py cap.pcapng` ricostruisce tutte le email in chiaro, le salva come `.eml` con allegati e parti, toglie i duplicati e cerca la flag. Funziona anche con tshark confinato (snap), perché il pcap passa su stdin.

| Protocollo | Cosa vedi | Lato | Dove sta la mail |
|---|---|---|---|
| SMTP (25/587) | posta **inviata** | client | tra `DATA` e la riga con un solo `.` |
| IMAP (143) | posta **letta** | server | `* N FETCH (… BODY[] {1012}` → i 1012 byte dopo `{N}` |
| IMAP (143) | copia in **Inviati/Bozze** | client | `APPEND "Sent" (\Seen) {2152+}` → i 2152 byte seguenti |
| POP3 (110) | posta **scaricata** | server | dopo `+OK` alla `RETR`, fino alla riga `.` |
| 465 / 993 / 995, STARTTLS | cifrato | — | servono le chiavi TLS (`SSLKEYLOGFILE`) |

Come ragiona (vale per qualunque protocollo testuale):
1. riassembla i byte di ogni stream TCP, separando client e server (chi manda il SYN è il client);
2. riconosce il protocollo dal contenuto (`220` = SMTP, `* OK` = IMAP, `+OK` = POP3) e non dalla porta;
3. taglia secondo la regola del protocollo (tabella sopra); in SMTP/POP3 le righe che iniziano con `.` sono spedite come `..` (dot-stuffing) e vanno ripulite;
4. passa il messaggio alla libreria `email` di Python: le parti multipart con `filename` sono gli allegati, in base64.

Indizi da non perdere:
- `AUTH PLAIN <base64>` / `authenticate PLAIN` → `\0utente\0password` in chiaro dopo base64;
- `BODY.PEEK[HEADER.FIELDS …]` scarica solo gli header: il body completo è in un altro FETCH (`BODY[]`);
- la stessa email compare più volte (SMTP + APPEND in Inviati + FETCH del destinatario): se una copia è cifrata, cercane un'altra.

In Wireshark a mano: *File → Export Objects → IMF*, oppure *Follow TCP Stream* sullo stream giusto.

## Flag sparsa: 1 carattere per pacchetto (interceptor) + deinterleave

Sintomo: il pcap ha **tantissime connessioni identiche** (stessa porta destinazione, stessa dimensione, pochi byte di payload), spesso una per carattere. In `Statistics → Conversations → TCP` vedi centinaia/migliaia di righe uguali. Il payload di ognuna è minuscolo (es. `63 0a` = `c\n`): è il classico "interceptor", dove la flag è frammentata e l'ordine è **nascosto**, non temporale.

Prima domanda: ricomponi i dati e guarda quanti byte porta ogni connessione. Se è **1 carattere**, l'ordine non sta nel payload. A quel punto ci sono due schemi diversi — distinguili guardando gli **IP sorgente** (`info` li elenca):

**Caso A — tanti IP sorgente, ognuno manda una stringa (il più comune).** Ogni IP apre molte connessioni da 1 carattere; messe in **ordine di cattura** per quell'IP formano una stringa. Gli IP esca mandano spazzatura, **un solo IP** manda `flag{...}`. Nessun riordino serve: raggruppi per `ip.src` e concateni.
```bash
python3 templates/data_from_pcap.py byip cap.pcap 5555     # raggruppa per IP, evidenzia il gruppo che è una flag
python3 templates/data_from_pcap.py byip cap.pcap --by dst # raggruppa per IP destinatario, se la direzione è l'altra
```
A mano: `tshark -r cap.pcap -Y 'tcp.len>0' -T fields -e ip.src -e data` → per ogni `ip.src` concatena i byte (togliendo il `\n` di ogni pacchetto) e cerca quello che inizia con `flag{`.

**Caso B — pacchetti mescolati con un indice nascosto in un header.** L'ordine temporale dà spazzatura e gli IP non raggruppano niente di sensato: l'indice è in un campo header. Cerca il campo che è una **permutazione pulita 0…N** (valori unici, range contiguo): `ip.id`, `tcp.seq`, `tcp.window_size`, `ip.ttl`, `tcp.srcport`.
```bash
python3 templates/data_from_pcap.py order cap.pcap auto 5555    # trova il campo-indice e stampa la flag
python3 templates/data_from_pcap.py order cap.pcap ip.id 5555   # oppure forzi il campo
```

Tutti i comandi: `info` (panoramica + IP coinvolti), `streams` (ogni stream TCP intero), `global` (tutto in ordine temporale). Filtri per IP validi ovunque: `--src IP`, `--dst IP`, `--ip IP` — utili per isolare una direzione o un host.

Variante "ogni X pacchetti": se invece i caratteri sono **interlacciati a passo fisso** (la flag è l'unione di un carattere ogni X, con più messaggi mescolati), usa il tab **Strumenti → Deinterleave / passo fisso**: incolli il testo, metti il passo X (o `auto`) e ti mostra le fasi, con in alto quella che contiene la flag.


## SSH: decifrare un pcap con le chiavi dalla memoria
SSH non si decifra con la chiave privata RSA (serve solo all'autenticazione): la sessione usa chiavi simmetriche derivate dal key exchange, e Wireshark da solo non basta. Se però hai un **dump di memoria** del processo `ssh`/`sshd` (client o server) preso durante la sessione, le chiavi sono lì dentro.

1. **Cifrario negoziato** dal KEXINIT nel pcap (decide tutto il resto):
```bash
tshark -r cap.pcapng -O ssh -Y 'ssh.message_code==20' | grep -i -A1 encryption_algorithms
```
Vince il primo cifrario in comune nell'ordine del **client**. `aes128/192/256-ctr` -> gestibile a mano; `chacha20-poly1305` / `aes-gcm` -> derivazione diversa, più complessa.

2. **Chiavi dalla memoria**: nel dump c'è la struct `sshenc` di OpenSSH (nome cifrario, `key_len`/`iv_len`, puntatori a `key` e `iv`). Si risale dalla stringa del cifrario ai puntatori; due struct = i due versi.
```bash
python3 templates/ssh_decrypt_pcap.py keys dump.json
```

3. **Decifra**. Il dettaglio che frega tutti è la modalità **ETM** (MAC `*-etm@openssh.com`): la lunghezza del pacchetto (4 byte) è **in chiaro**, il MAC (8 byte per umac-64) va **escluso**, e il contatore AES-CTR avanza **solo sui corpi cifrati** concatenati. L'abbinamento chiave<->verso è quello che produce padding e codici-messaggio SSH sensati.
```bash
python3 templates/ssh_decrypt_pcap.py run cap.pcapng dump.json
```
Output: i tasti digitati (CHANNEL_DATA dal client) e l'output del terminale (CHANNEL_DATA dal server), dove di solito sta la flag. Per sessioni non interattive guarda i `CHANNEL_REQUEST exec`. In alternativa, con le chiavi in mano, c'è `OpenSSH-Network-Parser` di fox-it.
