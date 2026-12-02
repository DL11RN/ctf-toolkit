# D11-collection

Kit di supporto **offline** per CTF Jeopardy (CINI / OliCyber.IT / CyberChallenge.IT).
Pensato per essere consultabile **completamente offline** durante la gara.

> Principio: le **fonti autorevoli** vivono in `vendor/` come submodule.
> Il valore aggiunto è in `notes/`: schemi di **triage** che, dato ciò che osservi,
> ti puntano alla tecnica giusta dentro `vendor/`. Un solo comando per cercare: `./search.sh`.

## 🖥️ Interfaccia web (consigliata)

Pagina locale, offline e autonoma (`triage.html`), con:
- **ricerca contestuale**: descrivi cosa vedi («n e c e un servizio che decifra», «password nc command not found»)
  e la pagina riconosce il contesto (RSA, oracolo, shell finta…), espande la ricerca con sinonimi e sintomi,
  tollera i refusi e ti dice *perché* mostra ogni risultato;
- schede con comandi copiabili, **tutte le sezioni delle note** e il **sorgente dei template**;
- tab **Percorsi**: sequenze guidate dei casi classici delle CTF Jeopardy (dump di RAM, immagine di disco,
  dati nascosti, registro, evtx, pcap, USB nel pcap, stego, archivi, malware, mobile, servizio nc, RSA…).
  Ogni passo ha il comando, i link a scheda/nota/pagina del PDF, e alla fine «Prosegui con» e link esterni
  per esercitarsi. Le schede che fanno parte di un percorso mostrano «◀ passo precedente · successivo ▶»;
- **documenti** in `docs/` (guide, poster SANS, cheat sheet) cercabili, con link diretti alle pagine chiave;
- tab **Strumenti** (decoder Auto a catena, Base64/32, hex, ROT, XOR brute/chiave, Morse, endianness, ricerca flag),
  **Checklist** (ricordata nel browser) e **Note**;
- tema chiaro/scuro, layout responsive, tastiera: `/` cerca, `↑↓` scorri, `↵` apri/copia, `Esc` pulisci.

```bash
xdg-open triage.html                 # apertura diretta
./scripts/serve.sh                   # oppure servita in locale su http://localhost:8000/triage.html
```

### Rigenerare la pagina
`triage.html` è **generata**: non modificarla a mano. Le fonti sono `data/cards.json` (schede),
`data/contesto.json` (concetti e sinonimi per la ricerca), `data/catene.json` (percorsi),
`data/documenti.json` (catalogo di `docs/`, da cui si genera anche `docs/README.md`), `notes/**/*.md` e `templates/`.
Il generatore segnala riferimenti rotti (schede, sezioni, pagine o file inesistenti).
Dopo aver cambiato una di queste:
```bash
source .venv/bin/activate            # opzionale: solo libreria standard
python3 scripts/build-triage.py
```

## 🔪 CyberChef (offline)

CyberChef è incluso in `vendor/cyberchef/` (scaricato da `./scripts/get-cyberchef.sh`). Aprilo con:
```bash
./scripts/cyberchef.sh
```
Comodo per encoding/decoding, XOR (anche **XOR Brute Force**), endianness (**Swap endianness**) e **Magic**.

---

## Primo uso (sul portatile, CON rete, prima della gara)

```bash
git clone --recurse-submodules git@github.com:DL11RN/ctf-toolkit.git
cd ctf-toolkit

# Se hai clonato senza --recurse-submodules:
git submodule update --init --depth 1

# Aggiungere i submodule la prima volta (solo chi costruisce il repo):
./scripts/add-submodules.sh

# Risorse non-submodule:
./scripts/get-cyberchef.sh     # CyberChef standalone HTML -> vendor/cyberchef/
./scripts/get-seclists.sh      # SecLists (solo wordlist utili) -> vendor/seclists/

# Ambiente completo in un colpo (apt + venv + pip):
./scripts/install-tools.sh

# ...oppure solo Python:
python3 -m venv .venv
source .venv/bin/activate
pip install -r tools/requirements.txt
```

## Prima della gara: aggiorna tutto

```bash
./scripts/update-vendor.sh
```

## Durante la gara: cerca

```bash
./search.sh "padding oracle"
./search.sh "jwt none"
./search.sh "format string"
```
Cerca ricorsivamente in `vendor/` + `notes/` con contesto. È il comando che apri per primo.

Ricerca **contestuale** (note + template, stessa logica della pagina web):
```bash
./search.sh -c "n e c e un servizio che decifra"
./search.sh -c "binario che stampa punti e va in crash"
./search.sh -c --percorsi            # elenco dei percorsi guidati
./search.sh -c --percorso usb        # un percorso completo, passo per passo
```

---

## Mappa del repo

| Percorso | Cosa contiene |
|---|---|
| `notes/00-first-minutes.md` | **Leggilo prima di tutto.** Strategia dei primi minuti, triage di squadra, quick-win. |
| `notes/<categoria>/00-triage.md` | **Apri questo per primo per ogni sfida.** "Se osservi X → controlla Y → apri `vendor/...`". |
| `notes/<categoria>/cheatsheet.md` | Comandi di ispezione iniziale e scorciatoie. |
| `notes/reference/` | Riferimenti rapidi: encoding, magic bytes, hash, conversioni, porte. |
| `templates/` | Scaffold di script parametrici da adattare (client remoto, debug, solver). |
| `data/` | Schede (`cards.json`), contesto della ricerca (`contesto.json`), percorsi (`catene.json`) e catalogo documenti (`documenti.json`) da cui si genera `triage.html`. |
| `docs/` | PDF e cheat sheet di riferimento (guide, poster SANS, CCDCOE). Indice in `docs/README.md`. |
| `vendor/` | Mirror offline delle fonti (submodule) + CyberChef. Non modificare a mano. |
| `scripts/` | Setup e mirror; `build-triage.py` (genera la pagina), `csearch.py`, `cyberchef.sh`, `serve.sh`. |
| `tools/requirements.txt` | Strumenti Python da installare in venv. |

## Categorie coperte
`web` · `crypto` · `pwn` · `reverse` · `forensics` · `osint-misc` · `blockchain` (in misc)

## Flusso consigliato in gara
1. Leggi il testo della sfida e identifica la **categoria**.
2. Apri `notes/<categoria>/00-triage.md` e segui lo schema di riconoscimento.
3. Il triage ti rimanda al punto preciso in `vendor/` (tecnica completa) e, dove c'è, a un writeup OliCyber.
4. Parti da uno scaffold in `templates/` e adattalo.
5. Non trovi? `./search.sh "<parola chiave>"`.
