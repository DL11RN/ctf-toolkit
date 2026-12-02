# CRYPTO — Simmetrica: AES e i suoi modi (ECB, CBC, CTR, GCM)

Keyword per `./search.sh`: aes, ecb, cbc, ctr, gcm, padding oracle, bit flipping, iv, nonce reuse, block cipher, modes diff, ecb-mac, baby aes, cbc-mac, stream.

Prima cosa: **quale modo?** Il modo decide la debolezza. Block size AES = 16 byte.

## ECB — blocchi uguali → ciphertext uguali
- **Rivelatore**: blocchi di 16 byte ripetuti nel ciphertext = ECB (l'"immagine ECB", es. il pinguino).
- **Byte-at-a-time** (oracle che cifra `tuo_input || segreto`): allinea il segreto al bordo del blocco e recuperalo un byte alla volta confrontando i blocchi.
- **Cut-and-paste**: riordina blocchi interi (es. porta `admin` in un blocco e incollalo) per falsificare un token.

## CBC — IV e concatenazione
- **Bit-flipping**: modificando un byte del ciphertext del blocco `i` cambi in modo controllato il plaintext del blocco `i+1` (XOR). Classico per girare `admin=0`→`1`.
- **Padding oracle**: se il server distingue "padding errato" da "altro errore", decifri/forgi qualunque messaggio senza chiave.
```bash
# con il binario/endpoint che fa da oracle:
padbuster URL "$(python3 -c 'print(CIPHER_HEX)')" 16 -encoding 0
```
- **IV = key** o IV prevedibile → recuperi IV/chiave (es. "Private IV").

## CTR / stream — mai riusare il keystream
- **Nonce/IV riusato** (stesso keystream per due messaggi): `C1 xor C2 = P1 xor P2` → crib-dragging, come un many-time-pad. Vedi `cifrari-classici.md` (XOR).
- CTR non autentica: **bit-flipping** diretto sul plaintext (XOR), nessun padding.

## GCM / AEAD
- **Nonce riusato** in GCM → si recupera la chiave di autenticazione H e si forgiano tag (attacco forbidden). La riservatezza cade come CTR.
- Tag che non viene verificato → malleabilità.

## MAC (ECB-MAC / CBC-MAC)
- **CBC-MAC con chiave di cifratura condivisa** o lunghezza non fissa → length-extension / forgery concatenando messaggi.
- **ECB-MAC**: blocchi indipendenti → riordino/forgery.

## Hash
- **Length extension** (MD5/SHA1/SHA256 di `secret||msg`) → `hashpumpy`/`hash_extender` aggiunge dati e ricalcola il MAC senza il segreto.
- MD5/SHA1 collisioni (file diversi, stesso hash) → challenge "collision".

## Flusso
Identifica il modo (ripetizioni=ECB; IV presente=CBC/CTR; tag=GCM) → applica l'attacco del modo. Se c'è un **oracle** (il server cifra/decifra/dà errori), quasi sempre è padding oracle (CBC) o byte-at-a-time (ECB).
