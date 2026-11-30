#!/usr/bin/env python3
"""
Ricerca contestuale da terminale su notes/ e templates/ (stessa logica di triage.html).
Riconosce il contesto (data/contesto.json), espande la query con sinonimi/sintomi e
ordina i file per rilevanza, mostrando le righe migliori.

Uso (solo stdlib):  ./search.sh -c "n e c e un servizio che decifra"
                    python3 scripts/csearch.py "password nc command not found"
"""
import json
import os
import re
import sys
import unicodedata

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
STOP = set(("il lo la i gli le un uno una di da in con su per tra fra che come cosa ho hai ha mi ti si ci non e ed o a al "
            "allo alla ai agli alle del dello della dei degli delle nel nello nella sul sulla dal dalla quando dove perche "
            "questo questa vedo trovo ottengo dice mostra chiede sono c the an of to is and or how what with my me it").split())
C = {"g": "\033[32m", "y": "\033[33m", "c": "\033[36m", "b": "\033[1m", "d": "\033[2m", "x": "\033[0m"}
if not sys.stdout.isatty():
    C = {k: "" for k in C}


def norm(s):
    return "".join(ch for ch in unicodedata.normalize("NFD", s.lower()) if unicodedata.category(ch) != "Mn")


def toks(s):
    return re.findall(r"[a-z0-9_]+", norm(s))


def detect(raw, ctx):
    nq = " " + " ".join(norm(raw).split()) + " "
    ts = set(toks(raw))
    act = []
    for c in ctx:
        s = 0.0
        for t in map(norm, c["terms"]):
            ok = t in ts if re.fullmatch(r"[a-z0-9_]+", t) else t in nq
            if ok:
                s += 1 if (len(t) >= 4 or not re.search(r"[a-z0-9]", t)) else (0.7 if len(t) == 3 else 0.4)
        if s >= 1:
            act.append((s, c))
    return [c for _, c in sorted(act, key=lambda x: -x[0])[:3]]


def load_chains():
    p = os.path.join(ROOT, "data", "catene.json")
    return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else []


def print_chain(c, chains):
    print(f"{C['g']}{C['b']}Percorso: {c['titolo']}{C['x']}  {C['d']}({c['id']}){C['x']}")
    print(f"  {C['d']}Quando:{C['x']} {c['quando']}\n")
    for i, p in enumerate(c["passi"], 1):
        print(f"  {C['y']}{i:>2}. {p['t']}{C['x']}")
        if p.get("d"):
            print(f"      {p['d']}")
        for ln in (p.get("cmd") or "").split("\n"):
            if ln:
                print(f"      {C['c']}$ {ln}{C['x']}")
        refs = [x for x in (p.get("note"), p.get("card") and "scheda: " + p["card"], p.get("doc") and "doc: " + p["doc"]) if x]
        if refs:
            print(f"      {C['d']}→ {' · '.join(refs)}{C['x']}")
    byid = {x["id"]: x for x in chains}
    for n in c.get("poi", []):
        if n["id"] in byid:
            print(f"\n  {C['g']}➜ {byid[n['id']]['titolo']}{C['x']} se {n['se']}   {C['d']}(./search.sh -c --percorso {n['id']}){C['x']}")
    for l in c.get("link", []):
        print(f"  {C['d']}🌍 {l['t']}: {l['url']}{C['x']}")


def main():
    if len(sys.argv) < 2:
        sys.exit('uso: csearch.py "descrizione di cosa vedi"   |   csearch.py --percorso ID   |   csearch.py --percorsi')
    chains = load_chains()
    if sys.argv[1] == "--percorsi":
        for c in chains:
            print(f"  {C['y']}{c['id']:15}{C['x']} {c['titolo']}  {C['d']}— {c['quando']}{C['x']}")
        return
    if sys.argv[1] == "--percorso":
        c = next((x for x in chains if x["id"] == (sys.argv[2] if len(sys.argv) > 2 else "")), None)
        if not c:
            sys.exit("percorso sconosciuto: elenco con --percorsi")
        return print_chain(c, chains)
    raw = " ".join(sys.argv[1:])
    with open(os.path.join(ROOT, "data", "contesto.json"), encoding="utf-8") as f:
        ctx = json.load(f)
    act = detect(raw, ctx)
    q = [t for t in dict.fromkeys(toks(raw)) if t not in STOP and (len(t) > 1 or t.isdigit())]
    exp = [t for c in act for t in map(norm, c["terms"]) if re.fullmatch(r"[a-z0-9_]{3,}", t) and t not in q]
    exp = list(dict.fromkeys(exp))
    if act:
        print(f"{C['g']}{C['b']}Contesto rilevato{C['x']}")
        for c in act:
            print(f"  {C['y']}{c['label']}{C['x']}: {c['hint']}")
        print()
    if not q and not exp:
        sys.exit("Nessun termine utile nella query.")
    sugg = []
    for c in chains:
        hay = norm(" ".join([c["titolo"], c["quando"], " ".join(c.get("tags", []))]))
        sc = sum(1 for t in q if re.search(r"(?<![a-z0-9])" + re.escape(t), hay)) + 0.3 * sum(1 for t in exp if t in hay)
        if sc >= 1:
            sugg.append((sc, c))
    if sugg:
        print(f"{C['g']}{C['b']}Percorsi guidati{C['x']}")
        for sc, c in sorted(sugg, key=lambda x: -x[0])[:3]:
            print(f"  {C['y']}{c['titolo']}{C['x']}: {' → '.join(p['t'] for p in c['passi'][:4])} …   {C['d']}./search.sh -c --percorso {c['id']}{C['x']}")
        print()
    pats = {t: re.compile(r"(?<![a-z0-9])" + re.escape(t) if len(t) <= 3 else re.escape(t)) for t in q + exp}
    results = []
    for base in ("notes", "templates"):
        for dp, _, fns in os.walk(os.path.join(ROOT, base)):
            for fn in fns:
                p = os.path.join(dp, fn)
                try:
                    lines = open(p, encoding="utf-8", errors="replace").read().split("\n")
                except OSError:
                    continue
                hit_terms, scored = set(), []
                for i, ln in enumerate(lines):
                    n = norm(ln)
                    s = 0.0
                    for t in q:
                        if pats[t].search(n):
                            s += 1; hit_terms.add(t)
                    for t in exp:
                        if pats[t].search(n):
                            s += 0.3
                    if s:
                        scored.append((s, i))
                if not scored:
                    continue
                cov = len(hit_terms) / len(q) if q else 1
                total = sum(s for s, _ in scored) * (0.35 + 0.65 * cov) + (4 if q and cov == 1 and len(q) > 1 else 0)
                results.append((total, os.path.relpath(p, ROOT), lines, sorted(scored, key=lambda x: -x[0])[:3]))
    results.sort(key=lambda r: -r[0])
    if not results:
        print("Nessun risultato. Prova ./search.sh (cerca anche in vendor/).")
        return
    for total, rel, lines, best in results[:8]:
        print(f"{C['c']}{C['b']}{rel}{C['x']}  {C['d']}(punteggio {total:.1f}){C['x']}")
        for _, i in sorted(best, key=lambda x: x[1]):
            print(f"  {C['d']}{i + 1:>4}:{C['x']} {lines[i].strip()[:160]}")
        print()
    print(f"{C['d']}Approfondisci nei mirror: ./search.sh \"<termine>\" (anche vendor/){C['x']}")


if __name__ == "__main__":
    try:
        main()
    except BrokenPipeError:  # output troncato (es. | head)
        sys.stderr.close()
