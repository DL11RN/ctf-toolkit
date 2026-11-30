#!/usr/bin/env python3
"""
Rompe un cifrario affine su un byte: enc = (m*x + q) mod 256.
Se m e' dispari e' invertibile mod 256 => decifrabile. Conta solo m mod 256 (128 valori dispari).
Due modi: brute delle 128 chiavi, oppure inverso modulare con un prefisso noto.

Uso (in venv: source .venv/bin/activate ; solo stdlib):
    python3 templates/affine_break.py <hex_ciphertext> [q]
    (q default = 1, come nel caso 'key = 2*rand+1' passato come solo m)
"""
import sys

HINT = b"flag{"   # adatta (anche b"CCIT{")

def decrypt(ct: bytes, m: int, q: int) -> bytes:
    m_inv = pow(m, -1, 256)
    return bytes(((c - q) * m_inv) & 0xff for c in ct)

def brute(ct: bytes, q: int):
    for m in range(1, 256, 2):            # solo m dispari (gli altri non sono invertibili)
        pt = decrypt(ct, m, q)
        if HINT in pt or all(32 <= b < 127 for b in pt):
            print(f"m={m:#04x} q={q}: {pt!r}")

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("uso: affine_break.py <hex_ciphertext> [q]")
        sys.exit(1)
    ct = bytes.fromhex(sys.argv[1])
    q = int(sys.argv[2]) if len(sys.argv) > 2 else 1
    brute(ct, q)
