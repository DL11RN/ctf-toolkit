#!/usr/bin/env python3
"""
mail_from_pcap.py — ricostruisce TUTTE le email in chiaro di un pcap (SMTP, IMAP, POP3)
e ne salva testo, allegati e parti incorporate.

  python3 templates/mail_from_pcap.py cap.pcapng [cartella] [--flag 'REGEX'] [--tutto]

Dove le cerca:
  SMTP  posta INVIATA       lato client, tra "DATA" e la riga "."           (porte 25/587/2525)
  IMAP  posta LETTA         lato server, nei literal di FETCH: BODY[] {N}   (143)
  IMAP  copie in "Inviati"  lato client, nei literal di APPEND ... {N}      (143)
  POP3  posta SCARICATA     lato server, dopo "+OK" fino alla riga "."       (110)
Il protocollo si riconosce dal contenuto (saluto "220", "* OK", "+OK" o dai comandi),
quindi funziona anche su porte non standard e su catture iniziate a sessione aperta.
La stessa email vista piu' volte (inviata, in Inviati, ricevuta) viene salvata una volta sola.

--tutto   salva anche i FETCH parziali (solo header o solo testo): utile se il body
          completo non e' mai stato scaricato.
--flag    regex del formato flag (default: flag|CCIT|OLICYBER{...}), cercata ovunque.

Funziona anche con tshark confinato (snap/AppArmor): il pcap viene passato su stdin
e tshark scrive solo su stdout. Solo libreria standard + tshark.
NON funziona su posta cifrata (993/995/465 o STARTTLS) senza le chiavi TLS.

Dopo: archivio protetto ->  7z x -p'PASSWORD' allegato.zip   (apici singoli!)
"""
import email
import hashlib
import mimetypes
import os
import re
import subprocess
import sys
from collections import OrderedDict
from email import policy

MAIL_PORTS = {25, 465, 587, 2525, 110, 995, 143, 993}


# ------------------------------------------------------------------ tshark -> stream TCP
def run_tshark(cap, *args):
    with open(cap, "rb") as fin:
        r = subprocess.run(["tshark", "-r", "-", *args], stdin=fin, capture_output=True, text=True)
    return r.stdout


def flag_true(v):
    return v.strip().lower() in ("1", "true")


def load_streams(cap):
    """Riassembla ogni stream TCP: {id: {'c': bytes client, 's': bytes server}} (in un solo passaggio)."""
    out = run_tshark(cap, "-Y", "tcp && !tcp.analysis.retransmission", "-T", "fields", "-E", "separator=|",
                     "-e", "tcp.stream", "-e", "ip.src", "-e", "ipv6.src", "-e", "tcp.srcport", "-e", "tcp.dstport",
                     "-e", "tcp.flags.syn", "-e", "tcp.flags.ack", "-e", "tcp.payload")
    st = OrderedDict()
    for ln in out.splitlines():
        f = ln.split("|")
        if len(f) < 8 or not f[0].isdigit():
            continue
        sid, src = int(f[0]), (f[1] or f[2]) + ":" + f[3]
        sport, dport = int(f[3] or 0), int(f[4] or 0)
        s = st.setdefault(sid, {"client": None, "first": src, "ports": (sport, dport), "c": bytearray(), "s": bytearray()})
        if s["client"] is None and flag_true(f[5]) and not flag_true(f[6]):
            s["client"] = src                      # chi manda il SYN e' il client
        pl = f[7].replace(":", "").strip()
        if pl:
            s.setdefault("chunks", []).append((src, bytes.fromhex(pl)))
    for s in st.values():
        if s["client"] is None:                    # cattura iniziata a meta': il server e' sulla porta "nota"/piu' bassa
            sp, dp = s["ports"]
            server_port = sp if (sp in MAIL_PORTS or (dp not in MAIL_PORTS and sp < dp)) else dp
            s["client"] = None if server_port == sp else s["first"]
            s["server_port"] = server_port
        for src, b in s.pop("chunks", []):
            side = "c" if (s["client"] is not None and src == s["client"]) or \
                         (s["client"] is None and not src.endswith(":" + str(s["server_port"]))) else "s"
            s[side] += b
    return {k: v for k, v in st.items() if v["c"] or v["s"]}


# ------------------------------------------------------------------ riconoscimento protocollo
def proto_of(c, s):
    head = bytes(s[:200])
    if head.startswith(b"220") or re.search(rb"(?im)^(EHLO|HELO|MAIL FROM:)", c[:2000]):
        return "SMTP"
    if head.startswith((b"* OK", b"* PREAUTH")) or re.search(rb"(?im)^\S+ (UID |)(FETCH|SELECT|LOGIN|APPEND|IDLE|NOOP)\b", c[:4000]) \
            or re.search(rb"(?m)^\* \d+ FETCH", s[:200000]):
        return "IMAP"
    if head.startswith(b"+OK") or re.search(rb"(?im)^(RETR|USER|TOP) ", c[:2000]):
        return "POP3"
    return None


def undot(b):
    return re.sub(rb"(?m)^\.\.", b".", b)


# ------------------------------------------------------------------ estrattori
def smtp_msgs(c, s):
    for m in re.finditer(rb"(?im)^DATA\r?\n(.*?)\r?\n\.\r?\n", c, flags=re.S):
        yield "SMTP inviata", undot(m.group(1)), True


IMAP_ITEM = re.compile(rb"(BODY\[([^\]]*)\](?:<\d+>)?|RFC822(\.HEADER|\.TEXT)?|BINARY\[[^\]]*\]) \{(\d+)\}\r\n", re.I)


def imap_msgs(c, s):
    # lato server: literal dentro le risposte FETCH
    for m in IMAP_ITEM.finditer(s):
        n = int(m.group(4))
        data = bytes(s[m.end():m.end() + n])
        sect = (m.group(2) or b"").upper()
        full = (m.group(1).upper().startswith(b"BODY[") and sect == b"") or m.group(1).upper() == b"RFC822"
        yield ("IMAP FETCH" if full else "IMAP FETCH parziale " + m.group(1).decode(errors="replace")), data, full
    # lato client: APPEND (copie salvate in Inviati/Bozze)
    for m in re.finditer(rb"(?i)APPEND \"?([^\" ]+)\"?[^\r\n{]*\{(\d+)\+?\}\r\n", c):
        n = int(m.group(2))
        rest = c[m.end():]
        if rest.startswith(b"\r\n"):              # alcuni client mandano una riga vuota prima del literal
            rest = rest[2:]
        yield f"IMAP APPEND in {m.group(1).decode(errors='replace')}", bytes(rest[:n]), True


def pop_msgs(c, s):
    for m in re.finditer(rb"(?m)^\+OK[^\r\n]*\r?\n((?:[A-Za-z0-9-]+:[^\r\n]*\r?\n).*?)\r?\n\.\r?\n", s, flags=re.S):
        yield "POP3 RETR", undot(m.group(1)), True


EXTRACT = {"SMTP": smtp_msgs, "IMAP": imap_msgs, "POP3": pop_msgs}


# ------------------------------------------------------------------ salvataggio
def safe(name):
    return re.sub(r"[^\w.\-]+", "_", name).strip("._") or "file"


def main():
    args = [a for a in sys.argv[1:]]
    if not args or args[0] in ("-h", "--help"):
        sys.exit(__doc__)
    flagre = re.compile(r"(flag|CCIT|OLICYBER)\{[^}]*\}", re.I)
    if "--flag" in args:
        i = args.index("--flag")
        flagre = re.compile(args[i + 1], re.I)
        del args[i:i + 2]
    tutto = "--tutto" in args
    args = [a for a in args if a != "--tutto"]
    cap = args[0]
    dest = args[1] if len(args) > 1 else "mail_estratte"
    if not os.path.isfile(cap):
        sys.exit(f"[!] file non trovato: {cap}")
    streams = load_streams(cap)
    if not streams:
        sys.exit("[!] nessun dato TCP letto: tshark e' installato? (prova: cat FILE | tshark -r - | head)")
    os.makedirs(dest, exist_ok=True)

    seen, flags, n_mail, n_att, cifrati = {}, set(), 0, 0, []
    for sid, st in streams.items():
        c, s = bytes(st["c"]), bytes(st["s"])
        proto = proto_of(c, s)
        if not proto:
            if any(p in (465, 993, 995) for p in st["ports"]) or b"STARTTLS" in c.upper()[:3000]:
                cifrati.append(sid)
            continue
        if re.search(rb"(?im)^(STARTTLS|\S+ STARTTLS|STLS)\r?$", c[:3000]):
            cifrati.append(sid)
        for fonte, raw, full in EXTRACT[proto](c, s):
            for fm in flagre.finditer(raw.decode("latin-1")):
                flags.add(fm.group(0))
            if not full and not tutto:
                continue
            key = hashlib.sha1(raw.strip()).hexdigest()[:10]
            msg = email.message_from_bytes(raw, policy=policy.default)
            mid = (msg.get("Message-ID") or "").strip()
            ukey = mid + "|" + str(full) if mid else key
            if ukey in seen:
                print(f"    (stream {sid} {fonte}: stessa email di {seen[ukey]})")
                continue
            n_mail += 1
            base = f"{n_mail:02d}_stream{sid}_{fonte.split()[0].lower()}"
            seen[ukey] = base
            with open(os.path.join(dest, base + ".eml"), "wb") as f:
                f.write(raw)
            print(f"[+] {base}.eml  [{fonte}]")
            for h in ("From", "To", "Subject", "Date"):
                if msg.get(h):
                    print(f"    {h:8} {msg.get(h)}")
            k = 0
            for part in msg.walk():
                if part.is_multipart():
                    continue
                ctype = part.get_content_type()
                name = part.get_filename()
                try:
                    payload = part.get_payload(decode=True) or b""
                except Exception:
                    payload = part.get_payload().encode(errors="replace") if isinstance(part.get_payload(), str) else b""
                txt = payload.decode(part.get_content_charset() or "utf-8", errors="replace")
                for fm in flagre.finditer(txt):
                    flags.add(fm.group(0))
                if ctype == "text/plain" and not name:
                    righe = [x.strip() for x in txt.splitlines() if x.strip() and not x.startswith(">")]
                    if righe:
                        print("    testo    " + " / ".join(righe[:5])[:300])
                    continue
                if ctype == "text/html" and not name:
                    nome = f"{base}_corpo.html"
                elif name:
                    nome = f"{base}_{safe(name)}"
                else:
                    k += 1
                    nome = f"{base}_parte{k}{mimetypes.guess_extension(ctype) or '.bin'}"
                with open(os.path.join(dest, nome), "wb") as f:
                    f.write(payload)
                n_att += 1
                print(f"    📎 {nome}  ({ctype}, {len(payload)} byte)")
    print(f"\n[i] {n_mail} email, {n_att} file salvati in {dest}/")
    if flags:
        print("[!] FLAG trovate: " + ", ".join(sorted(flags)))
    if cifrati:
        print(f"[i] stream probabilmente cifrati (TLS/STARTTLS): {cifrati} — servono le chiavi (SSLKEYLOGFILE)")
    if not n_mail:
        print("[i] nessuna email: prova --tutto, oppure controlla i protocolli con:  cat FILE | tshark -r - -q -z io,phs")


if __name__ == "__main__":
    main()
