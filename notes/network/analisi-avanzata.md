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
