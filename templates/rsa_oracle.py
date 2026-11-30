#!/usr/bin/env python3
"""
Oracolo RSA (decryption/signing) -> attacco di blinding.
RSA e' moltiplicativo: c' = c * r^e mod n  =>  oracolo(c') = m * r mod n  =>  m = (m*r) * r^-1 mod n.
Non si chiede mai il target, quindi l'eventuale blocco sul ciphertext originale non scatta.

Uso (in venv: source .venv/bin/activate ; pip install pwntools):
    python3 templates/rsa_oracle.py HOST PORT
Adatta: regex di parsing del banner, formato input/output dell'oracolo, e/r.
Nessuna dipendenza da pycryptodome (conversione a byte con int.to_bytes).
"""
import re
import sys
from pwn import remote

E, R = 65537, 2          # se fallisce prova E=3

def long_to_bytes(x: int) -> bytes:
    return x.to_bytes((x.bit_length() + 7) // 8, "big")

def solve(host, port):
    io = remote(host, port)
    banner = io.recvuntil(b"decrypt:", drop=False, timeout=10).decode(errors="ignore")
    # Prendi i due numeri grandi (n e flag cifrata). Adatta l'ordine se serve.
    nums = [int(x) for x in re.findall(r"\d{50,}", banner)]
    if len(nums) < 2:
        print("[!] Non ho trovato n e c nel banner, controlla il parsing:\n", banner)
        return
    n, c = nums[0], nums[1]

    blinded = (c * pow(R, E, n)) % n
    io.sendline(str(blinded).encode())        # alcuni oracoli vogliono hex: hex(blinded)[2:]

    resp = io.recvall(timeout=5).decode(errors="ignore")
    m_nums = re.findall(r"\d{50,}", resp)
    if not m_nums:
        print("[!] Risposta non numerica, adatta il parsing (hex?):\n", resp)
        return
    m_blinded = int(m_nums[0])

    m = (m_blinded * pow(R, -1, n)) % n
    print(long_to_bytes(m))

if __name__ == "__main__":
    if len(sys.argv) != 3:
        print("uso: rsa_oracle.py HOST PORT")
        sys.exit(1)
    solve(sys.argv[1], int(sys.argv[2]))
