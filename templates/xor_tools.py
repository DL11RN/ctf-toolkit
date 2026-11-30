#!/usr/bin/env python3
"""
Utility XOR (crypto facile / misc / reverse). Adatta input e criterio di 'scoring'.
Gira in venv: source .venv/bin/activate (solo stdlib, nessuna dipendenza).

Casi coperti:
- XOR a chiave singola (brute 256)
- XOR a chiave ripetuta recuperata da plaintext noto (es. 'flag{')
- helper endianness per costanti/chiavi prese come qword dal decompilato
"""
import itertools, string

PRINTABLE = set(bytes(string.printable, "ascii"))
HINT = b"flag{"   # adatta al formato flag / parola attesa (anche b"CCIT{")

def xor(data: bytes, key: bytes) -> bytes:
    return bytes(b ^ key[i % len(key)] for i, b in enumerate(data))

def single_byte(data: bytes):
    """Prova tutte le 256 chiavi a 1 byte, stampa i candidati plausibili."""
    for k in range(256):
        out = xor(data, bytes([k]))
        if HINT in out or all(b in PRINTABLE for b in out):
            print(f"key={k:#04x}: {out!r}")

def known_plaintext(cipher: bytes, known: bytes) -> bytes:
    """Recupera il segmento di chiave corrispondente a un plaintext noto (chiave = ct ^ pt)."""
    return xor(cipher[:len(known)], known)

def repeating_key_from_known(cipher: bytes, known: bytes, period: int) -> bytes:
    """
    Recupera una chiave ripetuta di 'period' byte da un prefisso noto, poi decifra tutto.
    Es.: period=8, known=b'flag{...' almeno lungo quanto il periodo.
    """
    seg = known_plaintext(cipher, known)
    if len(seg) < period:
        raise ValueError("plaintext noto piu' corto del periodo della chiave")
    key = seg[:period]
    return key, xor(cipher, key)

def qword_bytes(value: int, order: str = "little") -> bytes:
    """
    Converte un qword (es. una chiave 0x9bae8df6427e3600 letta in Ghidra) nei suoi 8 byte.
    Su x86-64 l'ordine in memoria e' 'little'. Prova anche 'big' se l'output non torna.
    """
    return value.to_bytes(8, order)

if __name__ == "__main__":
    ct = bytes.fromhex("")   # <-- metti qui il ciphertext (hex)
    if ct:
        single_byte(ct)
        # Esempi:
        # key, pt = repeating_key_from_known(ct, b"flag{the_known_start", period=8); print(key.hex(), pt)
        # print(xor(ct, qword_bytes(0x9bae8df6427e3600, "little")))
    else:
        print("Imposta 'ct' (hex) nel main.")
