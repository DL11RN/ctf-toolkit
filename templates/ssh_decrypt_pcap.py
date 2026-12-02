#!/usr/bin/env python3
"""
ssh_decrypt_pcap.py — decifra una sessione SSH da un pcap usando le chiavi di
sessione estratte da un dump di memoria del processo ssh (client o server).

Idea: SSH non si decifra con la chiave privata RSA (serve solo all'auth). La
sessione usa chiavi simmetriche derivate dal key exchange: se hai un dump della
RAM del processo le trovi nella struct sshenc di OpenSSH (nome cifrario,
key_len/iv_len, puntatori a key e iv). Qui si gestisce aes128/192/256-ctr con
MAC in modalità ETM (umac/hmac -etm@openssh.com): la lunghezza del pacchetto è
in chiaro, il MAC va escluso, e il contatore CTR avanza solo sui corpi cifrati.

  python3 templates/ssh_decrypt_pcap.py keys dump.json
      cerca ed elenca le chiavi di sessione candidate (sshenc) nel dump.
  python3 templates/ssh_decrypt_pcap.py run  cap.pcapng dump.json
      estrae le chiavi, abbina i versi e stampa tasti digitati + output del terminale.

Il dump è nel formato JSON "a regioni": [{"base_address":"..","data":"<base64>"}].
Dipendenza: cryptography   ->   python3 -m venv .venv && source .venv/bin/activate && pip install cryptography
Nota: chacha20-poly1305 e aes-gcm NON sono gestiti qui (derivazione diversa).
"""
import sys, json, base64, struct
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes

CTR_CIPHERS = {b"aes128-ctr": 16, b"aes192-ctr": 24, b"aes256-ctr": 32}

# ------------------------------------------------------------- dump di memoria
def load_mem(path):
    regs = json.load(open(path, encoding="utf-8"))
    return sorted((int(r["base_address"], 16), base64.b64decode(r["data"])) for r in regs)

def read(mem, addr, n):
    for base, data in mem:
        if base <= addr < base + len(data):
            off = addr - base
            return data[off:off + n]
    return None

def cstr(mem, addr, maxlen=64):
    b = read(mem, addr, maxlen)
    if not b:
        return None
    return b.split(b"\x00", 1)[0]

def extract_keys(mem):
    """
    Trova le struct sshenc risalendo dai puntatori alla stringa del cifrario.
    sshenc (64-bit): name*(8) cipher*(8) enabled(4) key_len(4) iv_len(4)
                     block_size(4) key*(8) iv*(8)
    """
    straddr = {}
    for name in CTR_CIPHERS:
        tgt = name + b"\x00"
        for base, data in mem:
            s = 0
            while (i := data.find(tgt, s)) >= 0:
                straddr[base + i] = name
                s = i + 1
    out = []
    seen = set()
    for base, data in mem:
        for i in range(0, len(data) - 8, 8):
            val = struct.unpack_from("<Q", data, i)[0]
            if val not in straddr:
                continue
            hdr = read(mem, base + i, 48)
            if not hdr or len(hdr) < 48:
                continue
            key_len, iv_len = struct.unpack_from("<II", hdr, 20)
            key_ptr, iv_ptr = struct.unpack_from("<QQ", hdr, 32)
            name = straddr[val]
            if key_len == CTR_CIPHERS[name] and iv_len == 16:
                k = read(mem, key_ptr, key_len)
                iv = read(mem, iv_ptr, 16)
                if k and iv and (k, iv) not in seen:
                    seen.add((k, iv))
                    out.append((name.decode(), k, iv))
    return out

# -------------------------------------------------------------------- pcapng
def load_flows(path):
    data = open(path, "rb").read()
    off = 0; pkts = []
    while off + 8 <= len(data):
        bt, bl = struct.unpack_from("<II", data, off)
        if bl < 12 or off + bl > len(data):
            break
        body = data[off + 8:off + bl - 4]
        if bt == 6:  # Enhanced Packet Block
            _, _, _, cap, _ = struct.unpack_from("<IIIII", body, 0)
            pkts.append(body[20:20 + cap])
        off += bl
    flows = {}
    for p in pkts:
        if len(p) < 14 or p[12:14] != b"\x08\x00":          # solo IPv4
            continue
        ip = p[14:]; ihl = (ip[0] & 0x0f) * 4
        if ip[9] != 6:                                        # solo TCP
            continue
        tcp = ip[ihl:]; sp, dp = struct.unpack_from(">HH", tcp, 0)
        seq = struct.unpack_from(">I", tcp, 4)[0]; doff = (tcp[12] >> 4) * 4
        pay = tcp[doff:]
        if pay:
            flows.setdefault((sp, dp), []).append((seq, pay))
    return {k: b"".join(p for _, p in sorted(set(v))) for k, v in flows.items()}

# ----------------------------------------------------------------------- SSH
def enc_start(stream):
    """offset dove inizia il traffico cifrato (subito dopo il NEWKEYS di quel verso)."""
    o = stream.find(b"\r\n") + 2
    while o + 5 <= len(stream):
        L = struct.unpack_from(">I", stream, o)[0]
        if L <= 0 or L > 35000 or o + 4 + L > len(stream):
            return None
        if stream[o + 5] == 21:                              # SSH_MSG_NEWKEYS
            return o + 4 + L
        o += 4 + L
    return None

def decrypt_dir(stream, key, iv, mac_len=8):
    """aes-ctr + ETM: lunghezza in chiaro, MAC escluso, CTR solo sui corpi."""
    st = enc_start(stream)
    if st is None:
        return None, 0, 0
    enc = stream[st:]; bodies = []; frames = []; o = 0
    while o + 4 <= len(enc):
        L = struct.unpack_from(">I", enc, o)[0]
        if L <= 0 or L > 35000 or o + 4 + L + mac_len > len(enc):
            break
        bodies.append(enc[o + 4:o + 4 + L]); frames.append(L); o += 4 + L + mac_len
    pt = Cipher(algorithms.AES(key), modes.CTR(iv)).decryptor().update(b"".join(bodies))
    out = []; p = 0; valid = 0
    for L in frames:
        blk = pt[p:p + L]; p += L
        padlen = blk[0] if blk else 0
        if 4 <= padlen < L:
            valid += 1
        out.append(blk[1:L - padlen])
    return out, valid, len(frames)

def best_decrypt(stream, keys):
    """prova tutte le chiavi, tiene quella con 100% pacchetti validi."""
    for name, k, iv in keys:
        out, valid, tot = decrypt_dir(stream, k, iv)
        if tot and valid == tot:
            return out, (name, k, iv)
    return None, None

# ---------------------------------------------------------- parsing messaggi
def rd_str(b, o):
    n = struct.unpack_from(">I", b, o)[0]
    return b[o + 4:o + 4 + n], o + 4 + n

def channel_bytes(payloads):
    out = b""
    for pay in payloads:
        if pay and pay[0] == 94:                             # CHANNEL_DATA
            d, _ = rd_str(pay, 5); out += d
    return out

def exec_commands(payloads):
    cmds = []
    for pay in payloads:
        if pay and pay[0] == 98:                             # CHANNEL_REQUEST
            try:
                rt, o = rd_str(pay, 5)
                if rt in (b"exec", b"subsystem"):
                    o += 1; cmd, _ = rd_str(pay, o); cmds.append(cmd.decode("utf-8", "replace"))
            except Exception:
                pass
    return cmds

# ----------------------------------------------------------------------- main
def main():
    if len(sys.argv) < 3:
        print(__doc__); return
    cmd = sys.argv[1]
    keys = extract_keys(load_mem(sys.argv[2] if cmd == "keys" else sys.argv[3]))

    if cmd == "keys":
        print(f"[+] chiavi di sessione candidate: {len(keys)}")
        for name, k, iv in keys:
            print(f"    {name}  key={k.hex()}  iv={iv.hex()}")
        return

    if cmd != "run":
        print(__doc__); return

    flows = load_flows(sys.argv[2])
    streams = sorted((s for s in flows.values() if s.startswith(b"SSH-")), key=len)
    if len(streams) < 2:
        print("[-] non trovo i due versi SSH nel pcap"); return
    print(f"[+] chiavi trovate: {len(keys)}")
    for st in streams:
        banner = st[:st.find(b"\r\n")].decode("ascii", "replace")
        payloads, used = best_decrypt(st, keys)
        print(f"\n######## {banner} ########")
        if not payloads:
            print("  [-] nessuna chiave valida per questo verso"); continue
        print(f"  [chiave {used[0]} key={used[1].hex()[:16]}...]")
        for c in exec_commands(payloads):
            print(f"  >>> exec: {c}")
        term = channel_bytes(payloads)
        if term:
            sys.stdout.flush()
            sys.stdout.buffer.write(term)
            sys.stdout.buffer.write(b"\n")


if __name__ == "__main__":
    main()
