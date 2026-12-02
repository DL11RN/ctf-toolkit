#!/usr/bin/env python3
"""
Genera triage.html (pagina offline e autonoma) a partire da:
  - data/cards.json      schede curate (comandi, triage, concetti)
  - data/contesto.json   concetti -> sinonimi/sintomi per la ricerca contestuale
  - notes/**/*.md        ogni sezione '##' diventa un risultato cercabile
  - data/catene.json     percorsi guidati (passo -> passo successivo, link esterni)
  - data/documenti.json  catalogo dei PDF/poster in docs/ (con pagine chiave)
  - templates/*          script pronti (sorgente incluso, copiabile)
  - scripts/triage_template.html   grafica + logica della pagina

Uso (dalla radice del repo; solo libreria standard):
    python3 -m venv .venv && source .venv/bin/activate   # opzionale, nessuna dipendenza
    python3 scripts/build-triage.py
"""
import glob
import html
import json
import os
import re
import sys
from datetime import datetime

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))

CATS = {
    "meta": "🧭 Metodologia", "web": "🌐 Web", "crypto": "🔐 Crypto", "pwn": "💥 Pwn",
    "rev": "🔎 Reverse", "for": "🧪 Forensics & Stego", "net": "📡 Network & PCAP",
    "osint": "🕵 OSINT", "misc": "🎲 Misc", "bc": "⛓ Blockchain", "mob": "📱 Mobile",
    "kali": "🐉 Kali & Tool", "winad": "🪟 Windows / AD", "ref": "📑 Riferimenti", "util": "🛠 Utilità",
}

NOTE_CAT = {
    "web": "web", "crypto": "crypto", "pwn": "pwn", "reverse": "rev", "forensics": "for",
    "network": "net", "osint-misc": "osint", "blockchain": "bc", "_training": "meta",
    "reference": "ref", "": "meta",
}

TPL_CAT = [
    (r"^http_", "web"), (r"rsa|affine|xor|transpos", "crypto"), (r"z3|angr", "rev"),
    (r"pwn", "pwn"), (r"nc_", "misc"), (r"usb|mail|pcap", "net"), (r"pow", "misc"),
]


# ------------------------------------------------------------------ markdown
def _inline(text):
    """Markdown inline minimale: `code`, **bold**, [link](url). Input gia' escapato."""
    codes = []

    def keep(m):
        codes.append(m.group(1))
        return f"\x00{len(codes) - 1}\x00"

    text = re.sub(r"`([^`]+)`", keep, text)
    text = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", text)
    text = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", r'<a href="\2" target="_blank" rel="noopener">\1</a>', text)
    return re.sub(r"\x00(\d+)\x00", lambda m: f"<code>{codes[int(m.group(1))]}</code>", text)


def _cells(row):
    row = row.strip()
    if row.startswith("|"):
        row = row[1:]
    if row.endswith("|"):
        row = row[:-1]
    # rispetta i pipe escapati \|
    parts = re.split(r"(?<!\\)\|", row)
    return [p.replace("\\|", "|").strip() for p in parts]


def md_to_html(md):
    lines = md.split("\n")
    out, i = [], 0
    para, lst, lst_kind = [], [], None

    def flush_para():
        nonlocal para
        if para:
            out.append("<p>" + _inline(html.escape(" ".join(para), quote=False)) + "</p>")
            para = []

    def flush_list():
        nonlocal lst, lst_kind
        if lst:
            tag = "ol" if lst_kind == "ol" else "ul"
            out.append(f"<{tag}>" + "".join(f"<li>{_inline(html.escape(x, quote=False))}</li>" for x in lst) + f"</{tag}>")
            lst, lst_kind = [], None

    while i < len(lines):
        ln = lines[i]
        s = ln.strip()
        if s.startswith("```"):
            flush_para(); flush_list()
            lang = s[3:].strip()
            buf = []
            i += 1
            while i < len(lines) and not lines[i].strip().startswith("```"):
                buf.append(lines[i])
                i += 1
            code = html.escape("\n".join(buf), quote=False)
            out.append(f'<pre class="code" data-lang="{html.escape(lang)}"><code>{code}</code></pre>')
            i += 1
            continue
        if s.startswith("|") and i + 1 < len(lines) and re.match(r"^\s*\|?\s*:?-{2,}", lines[i + 1]):
            flush_para(); flush_list()
            head = _cells(s)
            i += 2
            rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                rows.append(_cells(lines[i]))
                i += 1
            th = "".join(f"<th>{_inline(html.escape(c, quote=False))}</th>" for c in head)
            trs = "".join("<tr>" + "".join(f"<td>{_inline(html.escape(c, quote=False))}</td>" for c in r) + "</tr>" for r in rows)
            out.append(f'<div class="tablewrap"><table><thead><tr>{th}</tr></thead><tbody>{trs}</tbody></table></div>')
            continue
        m = re.match(r"^(#{3,6})\s+(.*)", s)
        if m:
            flush_para(); flush_list()
            out.append(f"<h4>{_inline(html.escape(m.group(2), quote=False))}</h4>")
            i += 1
            continue
        if s.startswith(">"):
            flush_para(); flush_list()
            out.append("<blockquote>" + _inline(html.escape(s.lstrip("> "), quote=False)) + "</blockquote>")
            i += 1
            continue
        m = re.match(r"^\s*([-*]|\d+\.)\s+(.*)", ln)
        if m:
            flush_para()
            kind = "ol" if m.group(1)[0].isdigit() else "ul"
            if lst and kind != lst_kind:
                flush_list()
            lst_kind = kind
            lst.append(m.group(2))
            i += 1
            continue
        if not s:
            flush_para(); flush_list()
            i += 1
            continue
        if lst and ln.startswith("  "):
            lst[-1] += " " + s
        else:
            flush_list()
            para.append(s)
        i += 1
    flush_para(); flush_list()
    return "\n".join(out)


def md_to_text(md):
    t = re.sub(r"```[^\n]*\n", "\n", md)
    t = t.replace("```", "")
    t = re.sub(r"^\s*\|?[\s:|-]{3,}\|?\s*$", "", t, flags=re.M)
    t = t.replace("|", " ").replace("**", "").replace("`", "")
    return re.sub(r"[ \t]+", " ", t).strip()


# ------------------------------------------------------------------ link relativi
def rewrite_links(md, note_dir):
    """[x](../../docs/a.pdf#page=3) -> [x](docs/a.pdf#page=3): triage.html sta nella radice del repo."""
    def fix(m):
        url = m.group(2)
        if re.match(r"^[a-z]+:|^#", url):
            return m.group(0)
        path, _, frag = url.partition("#")
        rel = os.path.relpath(os.path.normpath(os.path.join(note_dir, path)), ROOT).replace(os.sep, "/")
        if not os.path.exists(os.path.join(ROOT, rel)):
            WARN.append(f"link rotto in {os.path.relpath(note_dir, ROOT)}: {url}")
        return f"[{m.group(1)}]({rel}{'#' + frag if frag else ''})"
    return re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", fix, md)


WARN = []


# ------------------------------------------------------------------ sorgenti
def load_notes():
    sections = []
    for path in sorted(glob.glob(os.path.join(ROOT, "notes", "**", "*.md"), recursive=True)):
        rel = os.path.relpath(path, ROOT)
        folder = os.path.relpath(os.path.dirname(path), os.path.join(ROOT, "notes"))
        folder = "" if folder == "." else folder.split(os.sep)[0]
        cat = NOTE_CAT.get(folder, "misc")
        with open(path, encoding="utf-8") as f:
            md = rewrite_links(f.read(), os.path.dirname(path))
        m = re.search(r"^#\s+(.+)$", md, flags=re.M)
        doc = m.group(1).strip() if m else os.path.basename(path)
        body = md[m.end():] if m else md
        parts = re.split(r"^##\s+(.+)$", body, flags=re.M)
        chunks = []
        if parts[0].strip():
            chunks.append(("Introduzione", parts[0]))
        for k in range(1, len(parts), 2):
            chunks.append((parts[k].strip(), parts[k + 1]))
        for n, (title, content) in enumerate(chunks):
            if not content.strip():
                continue
            sections.append({
                "id": f"{rel}#{n}", "cat": cat, "doc": doc, "title": title, "path": rel,
                "html": md_to_html(content), "text": md_to_text(content),
            })
    return sections


def load_templates():
    tpls = []
    for path in sorted(glob.glob(os.path.join(ROOT, "templates", "*"))):
        if not os.path.isfile(path):
            continue
        name = os.path.basename(path)
        with open(path, encoding="utf-8", errors="replace") as f:
            src = f.read()
        m = re.search(r'"""(.*?)"""', src, flags=re.S)
        doc = m.group(1).strip() if m else ""
        cat = "util"
        for pat, c in TPL_CAT:
            if re.search(pat, name):
                cat = c
                break
        tpls.append({"name": name, "path": f"templates/{name}", "cat": cat, "doc": doc, "src": src})
    return tpls


def load_json(name, default):
    path = os.path.join(ROOT, "data", name)
    if not os.path.exists(path):
        return default
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def check_refs(chains, docs, cards, notes):
    """Ogni riferimento nei percorsi deve esistere: altrimenti il link nella pagina sarebbe morto."""
    titles = {c["t"] for c in cards}
    secs = {(n["path"], n["title"]) for n in notes}
    dids = {d["id"] for d in docs}
    cids = {c["id"] for c in chains}
    for c in chains:
        for i, p in enumerate(c["passi"], 1):
            where = f"percorso {c['id']} passo {i}"
            if p.get("card") and p["card"] not in titles:
                WARN.append(f"{where}: scheda inesistente '{p['card']}'")
            if p.get("note"):
                path, _, sec = p["note"].partition("#")
                if (path, sec) not in secs:
                    WARN.append(f"{where}: sezione inesistente '{p['note']}'")
            if p.get("doc") and p["doc"].split("#")[0] not in dids:
                WARN.append(f"{where}: documento inesistente '{p['doc']}'")
        for n in c.get("poi", []):
            if n["id"] not in cids:
                WARN.append(f"percorso {c['id']}: 'poi' verso percorso inesistente '{n['id']}'")
    for d in docs:
        if not d["path"].startswith("http") and not os.path.exists(os.path.join(ROOT, d["path"])):
            WARN.append(f"documento {d['id']}: file mancante {d['path']}")


def write_docs_index(docs):
    """docs/README.md generato dal catalogo: si legge anche su GitHub e da terminale."""
    lab = {"guide": "Guide e advisory", "poster": "Poster SANS", "cheatsheet": "Cheat sheet", "ccdcoe": "CCDCOE (cheat sheet e appunti)", "web": "Risorse esterne"}
    out = ["# Documenti di riferimento", "",
           "Generato da `scripts/build-triage.py` a partire da `data/documenti.json` (non modificarlo a mano).",
           "Nella pagina `triage.html` gli stessi documenti sono cercabili e i link aprono la pagina giusta del PDF.", ""]
    groups = {}
    for d in docs:
        g = "web" if d["path"].startswith("http") else d["path"].split("/")[1]
        groups.setdefault(g, []).append(d)
    for g, ds in groups.items():
        out += [f"## {lab.get(g, g)}", ""]
        for d in ds:
            link = d["path"] if d["path"].startswith("http") else d["path"][len("docs/"):]
            pages = ", ".join(f"[{k} p.{v}]({link}#page={v})" for k, v in d.get("pagine", {}).items())
            out.append(f"- **[{d['titolo']}]({link})** — {d['sintesi']}" + (f"  \n  Pagine: {pages}" if pages else ""))
        out.append("")
    with open(os.path.join(ROOT, "docs", "README.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(out))


def find_cyberchef():
    hits = sorted(glob.glob(os.path.join(ROOT, "vendor", "cyberchef", "CyberChef_v*.html")))
    return os.path.relpath(hits[-1], ROOT) if hits else ""


def main():
    with open(os.path.join(ROOT, "data", "cards.json"), encoding="utf-8") as f:
        cards = json.load(f)
    with open(os.path.join(ROOT, "data", "contesto.json"), encoding="utf-8") as f:
        ctx = json.load(f)
    chains = load_json("catene.json", [])
    docs = load_json("documenti.json", [])
    notes = load_notes()
    tpls = load_templates()
    check_refs(chains, docs, cards, notes)
    if docs and os.path.isdir(os.path.join(ROOT, "docs")):
        write_docs_index(docs)
    payload = {
        "cards": cards, "ctx": ctx, "notes": notes, "templates": tpls, "cats": CATS,
        "chains": chains, "documents": docs,
        "cyberchef": find_cyberchef(), "built": datetime.now().strftime("%Y-%m-%d %H:%M"),
    }
    data = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    with open(os.path.join(ROOT, "scripts", "triage_template.html"), encoding="utf-8") as f:
        tpl = f.read()
    with open(os.path.join(ROOT, "scripts", "triage_app.js"), encoding="utf-8") as f:
        app = f.read().replace("</script", "<\\/script")
    for mark in ("/*__PAYLOAD__*/null", "/*__APP__*/"):
        if mark not in tpl:
            sys.exit(f"[!] segnaposto {mark} non trovato nel template")
    out = tpl.replace("/*__APP__*/", app).replace("/*__PAYLOAD__*/null", data)
    with open(os.path.join(ROOT, "triage.html"), "w", encoding="utf-8") as f:
        f.write(out)
    print(f"[+] triage.html: {len(cards)} schede, {len(notes)} sezioni di note, "
          f"{len(tpls)} template, {len(ctx)} concetti, {len(chains)} percorsi, {len(docs)} documenti, {len(out)//1024} KB")
    for w in WARN:
        print("[!]", w)
    if not payload["cyberchef"]:
        print("[i] CyberChef non trovato in vendor/cyberchef (./scripts/get-cyberchef.sh)")


if __name__ == "__main__":
    main()
