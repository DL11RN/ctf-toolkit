"use strict";
/* D11-collection — logica della pagina. I dati arrivano in P (iniettati da scripts/build-triage.py). */

const $ = s => document.querySelector(s);
const $$ = s => [...document.querySelectorAll(s)];
const store = {
  get(k, d) { try { const v = localStorage.getItem("ctftk:" + k); return v == null ? d : JSON.parse(v); } catch (e) { return d; } },
  set(k, v) { try { localStorage.setItem("ctftk:" + k, JSON.stringify(v)); } catch (e) { /* storage non disponibile */ } }
};
const esc = s => String(s ?? "").replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
const norm = s => String(s || "").toLowerCase().normalize("NFD").replace(/[̀-ͯ]/g, "");
const tok = s => norm(s).match(/[a-z0-9_]+/g) || [];
const reEsc = s => s.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");

const CAT_COLOR = { meta: "#8a9bb5", web: "#5aa9ff", crypto: "#b388ff", pwn: "#ff6b81", rev: "#ffb547", for: "#3ef0b0",
  net: "#4dd0e1", osint: "#f78fb3", misc: "#ffd166", bc: "#9ccc65", mob: "#80cbc4", kali: "#7986cb", winad: "#64b5f6", ref: "#c0c8d4", util: "#d4a373" };
const TYPES = [["all", "Tutto"], ["path", "Percorsi"], ["cmd", "Comandi"], ["triage", "Triage"], ["howto", "Concetti"], ["note", "Note"], ["doc", "Documenti"], ["tpl", "Template"]];
const BADGE = { cmd: ["b-cmd", "comando"], triage: ["b-triage", "triage"], howto: ["b-howto", "concetto"], note: ["b-note", "nota"], tpl: ["b-tpl", "template"],
  path: ["b-path", "percorso"], doc: ["b-doc", "documento"] };
const STOP = new Set(("il lo la i gli le un uno una di da in con su per tra fra che come cosa ho hai ha mi ti si ci non e ed o a al allo alla ai " +
  "agli alle del dello della dei degli delle nel nello nella nei negli nelle sul sulla sui dal dalla quando dove perche questo questa quello " +
  "quella vedo trovo ottengo dice mostra chiede sono c the an of to is and or how what with my me it this that").split(" "));
const catLabel = c => (P.cats[c] || c);

/* ===================== indice ===================== */
const DOCS = [];
P.cards.forEach((c, i) => DOCS.push({ kind: "card", id: "c" + i, cat: c.cat, type: c.type, title: c.t, desc: c.d || "", cmd: c.cmd || "",
  how: c.how || "", op: c.op || null, oplabel: c.oplabel || "", tags: c.tags || [],
  body: (c.op || []).map(o => `${o.o} ${o.d} ${o.e || ""}`).join(" ") }));
P.notes.forEach((n, i) => DOCS.push({ kind: "note", id: "n" + i, cat: n.cat, type: "note", title: n.title, doc: n.doc, path: n.path,
  html: n.html, desc: "", cmd: "", how: "", tags: [], body: n.text }));
P.templates.forEach((t, i) => DOCS.push({ kind: "tpl", id: "t" + i, cat: t.cat, type: "tpl", title: t.name, path: t.path,
  desc: (t.doc.split("\n")[0] || ""), cmd: "python3 " + t.path, how: "", tags: ["template", t.name.replace(/\.\w+$/, "")],
  body: t.doc + " " + t.src, src: t.src, docfull: t.doc }));
const CHAINS = P.chains || [], DOCUMENTS = P.documents || [];
const CHBYID = Object.fromEntries(CHAINS.map(c => [c.id, c]));
const DOCBYID = Object.fromEntries(DOCUMENTS.map(d => [d.id, d]));
CHAINS.forEach(c => DOCS.push({ kind: "chain", id: "p:" + c.id, cid: c.id, cat: c.cat, type: "path", title: "Percorso: " + c.titolo, desc: c.quando,
  cmd: "", how: "", tags: c.tags || [], body: c.passi.map(x => `${x.t} ${x.d || ""} ${x.cmd || ""} ${x.card || ""}`).join(" ") + " " +
  (c.link || []).map(l => l.t).join(" ") }));
const DOC_CAT = { guide: "ref", poster: "for", cheatsheet: "ref", ccdcoe: "for" };
DOCUMENTS.forEach(d => DOCS.push({ kind: "doc", id: "d:" + d.id, did: d.id, cat: DOC_CAT[d.path.split("/")[1]] || "ref", type: "doc", title: d.titolo,
  desc: d.sintesi, cmd: "", how: "", tags: d.temi || [], path: d.path.startsWith("http") ? "" : d.path, body: Object.keys(d.pagine || {}).join(" ") }));
const BYID = Object.fromEntries(DOCS.map(d => [d.id, d]));
const CARD_BY_TITLE = Object.fromEntries(DOCS.filter(d => d.kind === "card").map(d => [d.title, d]));
const NOTE_BY_REF = Object.fromEntries(DOCS.filter(d => d.kind === "note").map(d => [d.path + "#" + d.title, d]));
// in quali percorsi compare una scheda (per i link "passo precedente / successivo")
const IN_CHAIN = {};
CHAINS.forEach(c => c.passi.forEach((p, i) => { if (p.card && CARD_BY_TITLE[p.card]) (IN_CHAIN[CARD_BY_TITLE[p.card].id] = IN_CHAIN[CARD_BY_TITLE[p.card].id] || []).push({ c, i }); }));
function docHref(ref) { // "docid#12" -> percorso del file con la pagina
  const [id, pg] = String(ref).split("#"); const d = DOCBYID[id]; if (!d) return null;
  return { href: d.path + (pg && !d.path.startsWith("http") ? "#page=" + pg : ""), label: d.titolo + (pg ? " p." + pg : ""), d };
}
function stepLabel(p) { return p.t.length > 38 ? p.t.slice(0, 36) + "…" : p.t; }

const F = { title: 1, tags: 2, desc: 4, cmd: 8, body: 16 };
const FW = [[1, 6], [2, 4], [4, 2.5], [8, 2], [16, 1]];
const fs = m => { let s = 0; for (const [b, w] of FW) if (m & b) s += w; return Math.min(s, 9); };
const VOCAB = new Set();
for (const d of DOCS) {
  const m = new Map();
  const add = (txt, f) => tok(txt).forEach(t => m.set(t, (m.get(t) || 0) | f));
  add(d.title + " " + (d.doc || ""), F.title); add(d.tags.join(" "), F.tags); add(d.desc + " " + d.how, F.desc);
  add(d.cmd, F.cmd); add(d.body, F.body);
  d.tok = m;
  d.ntext = norm([d.title, d.doc, d.desc, d.cmd, d.how, d.body, d.tags.join(" ")].join(" "));
  m.forEach((_, t) => VOCAB.add(t));
}
const VLIST = [...VOCAB];

function lev1(a, b) { // distanza di edit <= 1
  if (a === b) return true;
  const la = a.length, lb = b.length;
  if (Math.abs(la - lb) > 1) return false;
  let i = 0, j = 0, diff = 0;
  while (i < la && j < lb) {
    if (a[i] === b[j]) { i++; j++; continue; }
    if (++diff > 1) return false;
    if (la === lb && a[i] === b[j + 1] && a[i + 1] === b[j]) { i += 2; j += 2; continue; } // lettere scambiate
    if (la > lb) i++; else if (lb > la) j++; else { i++; j++; }
  }
  return diff + (la - i) + (lb - j) <= 1;
}
function variants(t) {
  const out = [[t, 1]];
  if (t.length >= 3) { let n = 0; for (const v of VLIST) if (v !== t && v.startsWith(t)) { out.push([v, .75]); if (++n >= 10) break; } }
  if (t.length >= 5) { let n = 0; for (const v of VLIST) if (v !== t && lev1(t, v)) { out.push([v, .6]); if (++n >= 6) break; } }
  return out;
}

/* ===================== contesto ===================== */
const CTX = P.ctx.map(c => ({ ...c, nterms: c.terms.map(norm) }));
function detect(raw) {
  const nq = " " + norm(raw).replace(/\s+/g, " ") + " ";
  const toks = new Set(tok(raw));
  const act = [];
  for (const c of CTX) {
    let s = 0; const hit = [];
    for (const t of c.nterms) {
      const ok = /^[a-z0-9_]+$/.test(t) ? toks.has(t) : nq.includes(t);
      if (ok) { s += (t.length >= 4 || !/[a-z0-9]/.test(t)) ? 1 : t.length === 3 ? .7 : .4; hit.push(t); }
    }
    if (s >= 1) act.push({ c, s, hit });
  }
  return act.sort((a, b) => b.s - a.s).slice(0, 3);
}

/* ===================== ricerca ===================== */
function search(raw) {
  const act = detect(raw);
  const qt = [...new Set(tok(raw).filter(t => !STOP.has(t) && (t.length > 1 || /\d/.test(t))))];
  const terms = qt.map(t => ({ t, vars: variants(t) }));
  const seen = new Set(qt), exp = [];
  act.forEach(a => a.c.nterms.forEach(x => { if (/^[a-z0-9_]+$/.test(x) && x.length >= 3 && !seen.has(x)) { seen.add(x); exp.push(x); } }));
  const boost = new Set(act.flatMap(a => a.c.cats));
  const nq = norm(raw).trim().replace(/\s+/g, " ");
  const res = [];
  for (const d of DOCS) {
    let sc = 0, matched = 0; const why = [];
    for (const { vars } of terms) {
      let best = 0, bv = null;
      for (const [v, q] of vars) { const m = d.tok.get(v); if (m) { const s = fs(m) * q; if (s > best) { best = s; bv = v; } } }
      if (best > 0) { sc += best; matched++; why.push(bv); }
    }
    let e = 0; const ewhy = [];
    for (const x of exp) { const m = d.tok.get(x); if (m) { e += fs(m) * .3; ewhy.push(x); } }
    if (!matched && !e) continue;
    sc += Math.min(e, 6);
    if (terms.length) { sc *= .35 + .65 * (matched / terms.length); if (matched === terms.length && terms.length > 1) sc += 4; }
    if (nq.length > 4 && nq.includes(" ")) { if (norm(d.title).includes(nq)) sc += 8; else if (d.ntext.includes(nq)) sc += 4; }
    if (boost.has(d.cat)) sc *= 1.35;
    if (d.kind === "note") sc *= .92;
    if (d.kind === "chain") sc *= 1.15;
    if (sc > 1.2) res.push({ d, sc, why, ewhy: ewhy.slice(0, 3) });
  }
  res.sort((a, b) => b.sc - a.sc);
  search._last = res;
  const hl = new Set(qt.filter(t => t.length > 1));
  res.slice(0, 60).forEach(r => r.why.forEach(w => hl.add(w)));
  return { res, act, hl: [...hl] };
}

/* ===================== evidenziazione ===================== */
let HLRE = null;
function setHL(terms) {
  const t = terms.filter(x => x.length >= 2).sort((a, b) => b.length - a.length)
    .map(x => x.length <= 3 ? `(?<![a-z0-9])${reEsc(x)}(?![a-z0-9])` : reEsc(x));
  HLRE = t.length ? new RegExp("(" + t.join("|") + ")", "gi") : null;
}
function hl(raw) {
  raw = String(raw ?? "");
  if (!HLRE) return esc(raw);
  return raw.split(HLRE).map((p, i) => i % 2 ? `<mark>${esc(p)}</mark>` : esc(p)).join("");
}
function snippet(text, n = 230) {
  if (!text) return "";
  let i = 0;
  if (HLRE) { HLRE.lastIndex = 0; const m = HLRE.exec(text); HLRE.lastIndex = 0; if (m) i = Math.max(0, m.index - 80); }
  const s = text.slice(i, i + n).replace(/\s+/g, " ");
  return (i ? "… " : "") + hl(s) + (i + n < text.length ? " …" : "");
}

/* ===================== copia ===================== */
const COPY = [];
function copyText(t, btn) {
  const done = () => { toast("Copiato"); if (btn) { btn.classList.add("ok"); btn.textContent = "✓"; setTimeout(() => { btn.classList.remove("ok"); btn.textContent = "copia"; }, 1100); } };
  const fallback = () => { const ta = document.createElement("textarea"); ta.value = t; document.body.appendChild(ta); ta.select();
    try { document.execCommand("copy"); done(); } catch (e) { toast("Copia non riuscita"); } ta.remove(); };
  if (navigator.clipboard && window.isSecureContext) navigator.clipboard.writeText(t).then(done, fallback); else fallback();
}
function copyBtn(text) { COPY.push(text); return `<button class="copy" data-copy="${COPY.length - 1}">copia</button>`; }
let toastT;
function toast(m) { const t = $("#toast"); t.textContent = m; t.classList.add("on"); clearTimeout(toastT); toastT = setTimeout(() => t.classList.remove("on"), 1300); }

/* ===================== stato & render ===================== */
const S = { q: "", cat: "", type: "all", sel: -1, limit: 80 };

function cardHTML(d, r) {
  const col = CAT_COLOR[d.cat] || "var(--acc)";
  const b = BADGE[d.type] || BADGE.cmd;
  let h = `<article class="card" data-id="${d.id}" style="--cc:${col}">`;
  h += `<div class="meta"><span class="badge ${b[0]}">${b[1]}</span><span>${esc(catLabel(d.cat))}</span>` +
       (d.path ? `<span>· ${esc(d.path)}</span>` : "") + `</div>`;
  h += `<h3>${d.kind === "note" ? `<span style="color:var(--dim);font-weight:400">${hl(d.doc)} › </span>` : ""}${hl(d.title)}</h3>`;
  if (d.desc) h += `<p class="desc">${hl(d.desc)}</p>`;
  if (d.kind === "note") h += `<p class="snip">${snippet(d.body)}</p>`;
  if (d.cmd) h += `<div class="cmd"><pre>${hl(d.cmd)}</pre>${copyBtn(d.cmd)}</div>`;
  if (d.how) h += `<div class="how">${hl(d.how)}</div>`;
  if (d.op && d.op.length) {
    h += `<details class="ops"${S.q && r && r.why.some(w => d.body.toLowerCase().includes(w)) ? " open" : ""}><summary>${esc(d.oplabel || "Opzioni utili")} (${d.op.length})</summary><table class="optab">` +
      d.op.map(o => `<tr><td>${hl(o.o)}</td><td>${hl(o.d)}${o.e ? `<div class="ex">${esc(o.e)}</div>` : ""}</td></tr>`).join("") + `</table></details>`;
  }
  if (d.kind === "chain") {
    const c = CHBYID[d.cid];
    h += `<ol class="mini">${c.passi.slice(0, 4).map(p => `<li>${hl(p.t)}</li>`).join("")}${c.passi.length > 4 ? `<li class="more">… altri ${c.passi.length - 4} passi</li>` : ""}</ol>`;
    h += `<button class="open" data-chain="${c.id}">Apri il percorso →</button>`;
  } else if (d.kind === "doc") {
    const D = DOCBYID[d.did];
    h += `<div class="pages"><a class="pg" href="${esc(D.path)}" target="_blank" rel="noopener">📄 apri</a>` +
      Object.entries(D.pagine || {}).map(([k, v]) => `<a class="pg" href="${esc(D.path)}#page=${v}" target="_blank" rel="noopener">${hl(k)} <b>p.${v}</b></a>`).join("") + `</div>`;
  } else if (d.kind !== "card") h += `<button class="open" data-open="${d.id}">${d.kind === "note" ? "Apri la sezione completa →" : "Vedi il sorgente →"}</button>`;
  if (IN_CHAIN[d.id]) h += IN_CHAIN[d.id].slice(0, 2).map(({ c, i }) => {
    const pr = c.passi[i - 1], nx = c.passi[i + 1];
    return `<div class="chainnav"><button data-chain="${c.id}" data-step="${i}" title="Apri il percorso">🧭 ${esc(c.titolo)} · ${i + 1}/${c.passi.length}</button>` +
      (pr ? `<button data-chain="${c.id}" data-step="${i - 1}">◀ ${esc(stepLabel(pr))}</button>` : "") +
      (nx ? `<button data-chain="${c.id}" data-step="${i + 1}">${esc(stepLabel(nx))} ▶</button>` : "") + `</div>`;
  }).join("");
  if (d.tags.length) h += `<div class="tags">${d.tags.slice(0, 8).map(t => `<button class="tag" data-tag="${esc(t)}">#${esc(t)}</button>`).join("")}</div>`;
  if (r && S.q) {
    const w = [...new Set(r.why)].slice(0, 3).map(x => `<span>≈ ${esc(x)}</span>`);
    const e = r.ewhy.slice(0, 1).map(x => `<span>↳ contesto: ${esc(x)}</span>`);
    if (w.length || e.length) h += `<div class="why">${w.concat(e).join("")}</div>`;
  }
  return h + `</article>`;
}

function passType(d) { return S.type === "all" || d.type === S.type; }

function render() {
  S.sel = -1;
  const out = $("#results"), ctx = $("#ctx");
  let items, act = [];
  if (S.q.trim()) {
    const r = search(S.q);
    act = r.act; setHL(r.hl);
    items = r.res.filter(x => passType(x.d) && (!S.cat || x.d.cat === S.cat));
    updateCats(r.res.filter(x => passType(x.d)).map(x => x.d));
    $("#count").textContent = `${items.length} risultati`;
    if (!items.length) {
      out.innerHTML = `<div class="empty"><b>Nessun risultato</b> per «${esc(S.q)}».<br>Prova a descrivere quello che vedi con altre parole, o usa
        <code>./search.sh</code> che cerca anche dentro <code>vendor/</code>.</div>`;
    } else {
      const shown = items.slice(0, S.limit);
      out.innerHTML = `<div class="grid">${shown.map(x => cardHTML(x.d, x)).join("")}</div>` +
        (items.length > S.limit ? `<p style="text-align:center"><button class="pill" id="more">Mostra altri ${items.length - S.limit}</button></p>` : "");
    }
  } else {
    setHL([]);
    const pool = DOCS.filter(d => passType(d) && (S.cat || S.type === "note" || d.kind !== "note"));
    updateCats(pool);
    items = pool.filter(d => !S.cat || d.cat === S.cat);
    $("#count").textContent = `${items.length} voci`;
    out.innerHTML = Object.keys(P.cats).map(c => {
      const g = items.filter(d => d.cat === c);
      if (!g.length) return "";
      return `<section class="group" style="--cc:${CAT_COLOR[c]}"><h2>${esc(catLabel(c))} <span style="font:11px var(--mono);color:var(--dim)">${g.length}</span></h2>
        <div class="grid">${g.map(d => cardHTML(d)).join("")}</div></section>`;
    }).join("") || `<div class="empty">Niente in questa combinazione di filtri.</div>`;
  }
  // banner contesto (+ percorso consigliato)
  const best = S.q.trim() ? (search._last || []).slice(0, 12).find(x => x.d.kind === "chain") : null;
  if (act.length || best) {
    const used = new Set();
    ctx.innerHTML = `<div class="lab">Contesto rilevato</div><div class="items">` + act.map(a =>
      `<div class="it"><b style="color:${CAT_COLOR[a.c.cats[0]] || "var(--acc)"}">${esc(a.c.label)}</b><span>${esc(a.c.hint)}</span>` +
      (used.has(a.c.cats[0]) ? "" : (used.add(a.c.cats[0]), `<button class="pill" data-cat="${a.c.cats[0]}">solo ${esc(catLabel(a.c.cats[0]))}</button>`)) + `</div>`).join("") +
      (best ? `<div class="it"><b style="color:var(--acc)">🧭 Percorso consigliato</b><span>${esc(CHBYID[best.d.cid].quando)}</span>` +
        `<button class="pill on" data-chain="${best.d.cid}">${esc(CHBYID[best.d.cid].titolo)} →</button></div>` : "") + `</div>`;
    ctx.classList.add("on");
  } else { ctx.classList.remove("on"); ctx.innerHTML = ""; }
  saveHash();
}

function updateCats(pool) {
  const cnt = {}; pool.forEach(d => cnt[d.cat] = (cnt[d.cat] || 0) + 1);
  const total = pool.length;
  const btn = (c, label, n) => `<button class="catbtn${S.cat === c ? " on" : ""}" data-cat="${c}" style="--cc:${CAT_COLOR[c] || "var(--acc)"}"><span>${esc(label)}</span><span>${n}</span></button>`;
  $("#cats").innerHTML = btn("", "✦ Tutte", total) + Object.keys(P.cats).filter(c => cnt[c]).map(c => btn(c, catLabel(c), cnt[c])).join("");
  $("#catbar").innerHTML = [["", "Tutte"]].concat(Object.keys(P.cats).filter(c => cnt[c]).map(c => [c, catLabel(c)]))
    .map(([c, l]) => `<button class="pill${S.cat === c ? " on" : ""}" data-cat="${c}">${esc(l)}</button>`).join("");
}

function buildTypes() {
  $("#types").innerHTML = TYPES.map(([k, l]) => `<button class="pill${S.type === k ? " on" : ""}" data-type="${k}">${l}</button>`).join("") +
    `<span class="count" id="count"></span>`;
}

/* ===================== modale ===================== */
function openDoc(id) {
  const d = BYID[id]; if (!d) return;
  if (d.kind === "note") {
    $("#mt").textContent = d.doc + " › " + d.title;
    $("#ms").textContent = d.path + "  ·  " + catLabel(d.cat);
    const sib = DOCS.filter(x => x.kind === "note" && x.path === d.path && x.id !== d.id);
    $("#mb").innerHTML = d.html + (sib.length ? `<h4>Altre sezioni di questo file</h4><div class="tags">` +
      sib.map(x => `<button class="tag" data-open="${x.id}">${esc(x.title)}</button>`).join("") + `</div>` : "");
  } else if (d.kind === "card") {
    $("#mt").textContent = d.title; $("#ms").textContent = catLabel(d.cat);
    setHL([]); $("#mb").innerHTML = `<div class="grid one">${cardHTML(d)}</div>`;
  } else if (d.kind === "chain") { return openChain(d.cid);
  } else if (d.kind === "tpl") {
    $("#mt").textContent = d.title;
    $("#ms").textContent = d.path + "  ·  " + catLabel(d.cat);
    $("#mb").innerHTML = (d.docfull ? `<pre class="code"><code>${esc(d.docfull)}</code></pre>` : "") +
      `<h4>Sorgente</h4><pre class="code"><code>${esc(d.src)}</code></pre>`;
  }
  $$("#mb pre.code").forEach(pre => {
    const b = document.createElement("button"); b.className = "copy"; b.textContent = "copia";
    b.onclick = () => copyText(pre.innerText.replace(/copia$/, "").trimEnd(), b); pre.appendChild(b);
  });
  $("#modal").classList.add("on"); $("#modal").scrollTop = 0; document.body.style.overflow = "hidden";
}
function closeModal() { $("#modal").classList.remove("on"); document.body.style.overflow = ""; }

/* ===================== URL hash ===================== */
function saveHash() {
  const p = new URLSearchParams();
  if (document.body.dataset.view === "paths" && S.chain) { p.set("path", S.chain); }
  if (S.q) p.set("q", S.q); if (S.cat) p.set("cat", S.cat); if (S.type !== "all") p.set("type", S.type);
  const h = p.toString();
  try { history.replaceState(null, "", h ? "#" + h : location.pathname + location.search); } catch (e) { /* file:// in alcuni browser */ }
}
function loadHash() {
  const p = new URLSearchParams(location.hash.slice(1));
  S.q = p.get("q") || ""; S.cat = p.get("cat") || ""; S.type = p.get("type") || "all";
  $("#q").value = S.q;
  if (p.get("path") && CHBYID[p.get("path")]) S.chain = p.get("path");
}

/* ===================== viste ===================== */
function showView(v) {
  $$(".tab").forEach(t => t.classList.toggle("on", t.dataset.view === v));
  $$(".view").forEach(s => s.classList.toggle("on", s.id === "v-" + v));
  const isSearch = v === "search";
  $("#searchbox").style.display = isSearch ? "" : "none";
  $("#types").style.display = isSearch ? "" : "none";
  $("#catbar").style.display = isSearch ? "" : "none";
  document.body.dataset.view = v;
  store.set("view", v);
  if (v === "paths") renderChains();
  saveHash();
}

/* ===================== percorsi ===================== */
function openChain(id, step) {
  closeModal(); S.chain = id; S.step = step == null ? -1 : step; showView("paths");
  const el = step != null && $(`#step-${step}`);
  if (el) { el.classList.add("flash"); el.scrollIntoView({ block: "center" }); } else window.scrollTo(0, 0);
}
function renderChains() {
  if (!S.chain || !CHBYID[S.chain]) S.chain = (CHAINS[0] || {}).id;
  const groups = {};
  CHAINS.forEach(c => (groups[c.cat] = groups[c.cat] || []).push(c));
  $("#chainlist").innerHTML = Object.entries(groups).map(([cat, cs]) => `<div class="cgroup"><div class="lab" style="color:${CAT_COLOR[cat]}">${esc(catLabel(cat))}</div>` +
    cs.map(c => `<button class="cbtn${c.id === S.chain ? " on" : ""}" data-chain="${c.id}" style="--cc:${CAT_COLOR[c.cat]}">${esc(c.titolo)}<small>${c.passi.length} passi</small></button>`).join("") + `</div>`).join("");
  $("#chainsel").innerHTML = Object.entries(groups).map(([cat, cs]) => `<optgroup label="${esc(catLabel(cat))}">` +
    cs.map(c => `<option value="${c.id}"${c.id === S.chain ? " selected" : ""}>${esc(c.titolo)}</option>`).join("") + `</optgroup>`).join("");
  const c = CHBYID[S.chain]; if (!c) { $("#chainview").innerHTML = `<div class="empty">Nessun percorso (data/catene.json).</div>`; return; }
  const from = CHAINS.filter(x => (x.poi || []).some(n => n.id === c.id));
  let h = `<div class="chead" style="--cc:${CAT_COLOR[c.cat]}"><div class="lab">${esc(catLabel(c.cat))} · percorso</div><h2>${esc(c.titolo)}</h2>` +
    `<p class="desc"><b>Quando:</b> ${esc(c.quando)}</p>` +
    (from.length ? `<p class="note">Ci arrivi da: ${from.map(x => `<button class="tag" data-chain="${x.id}">◀ ${esc(x.titolo)}</button>`).join(" ")}</p>` : "") + `</div><ol class="steps">`;
  c.passi.forEach((p, i) => {
    const links = [];
    if (p.card && CARD_BY_TITLE[p.card]) links.push(`<button class="lk" data-open="${CARD_BY_TITLE[p.card].id}">🗂 ${esc(p.card)}</button>`);
    if (p.note && NOTE_BY_REF[p.note]) { const n = NOTE_BY_REF[p.note]; links.push(`<button class="lk" data-open="${n.id}">📝 ${esc(n.doc)} › ${esc(n.title)}</button>`); }
    if (p.doc) { const r = docHref(p.doc); if (r) links.push(`<a class="lk" href="${esc(r.href)}" target="_blank" rel="noopener">📄 ${esc(r.label)}</a>`); }
    h += `<li class="step${i === S.step ? " flash" : ""}" id="step-${i}"><div class="num">${i + 1}</div><div class="sbody"><h3>${esc(p.t)}</h3>` +
      (p.d ? `<p>${esc(p.d)}</p>` : "") + (p.cmd ? `<div class="cmd"><pre>${esc(p.cmd)}</pre>${copyBtn(p.cmd)}</div>` : "") +
      (links.length ? `<div class="links">${links.join("")}</div>` : "") + `</div></li>`;
  });
  h += `</ol>`;
  if ((c.poi || []).length) h += `<div class="box"><h3>➜ Prosegui con</h3>` + c.poi.map(n => CHBYID[n.id] ?
    `<button class="next" data-chain="${n.id}"><b>${esc(CHBYID[n.id].titolo)}</b><span>se ${esc(n.se)}</span></button>` : "").join("") + `</div>`;
  if ((c.link || []).length) h += `<div class="box"><h3>🌍 Per esercitarti e approfondire</h3>` +
    c.link.map(l => `<a class="ext" href="${esc(l.url)}" target="_blank" rel="noopener">${esc(l.t)}<small>${esc(l.url.replace(/^https?:\/\//, ""))}</small></a>`).join("") + `</div>`;
  $("#chainview").innerHTML = h;
}

/* ===================== strumenti: byte ===================== */
const TE = new TextEncoder();
const toStr = b => { try { return new TextDecoder("utf-8", { fatal: true }).decode(b); } catch (e) { return [...b].map(x => String.fromCharCode(x)).join(""); } };
const toHex = b => [...b].map(x => x.toString(16).padStart(2, "0")).join(" ");
const printable = b => b.length ? [...b].filter(x => x === 9 || x === 10 || x === 13 || (x >= 32 && x < 127)).length / b.length : 0;
let FLAGRE;
function setFlagRe(s) { try { FLAGRE = new RegExp(s, "i"); $("#flagre").style.borderColor = ""; } catch (e) { $("#flagre").style.borderColor = "var(--red)"; } }
function score(b) {
  const s = toStr(b); let sc = printable(b) * 10;
  const letters = (s.match(/[a-z ]/gi) || []).length / Math.max(1, s.length); sc += letters * 4;
  if (FLAGRE && FLAGRE.test(s)) sc += 25;
  if (/\b(the|and|flag|ciao|password|key|che|per)\b/i.test(s)) sc += 3;
  return sc;
}
const DEC = {
  "Base64": s => { s = s.replace(/\s/g, ""); if (s.length < 4 || !/^[A-Za-z0-9+/_-]+={0,2}$/.test(s)) return null;
    s = s.replace(/-/g, "+").replace(/_/g, "/"); while (s.length % 4) s += "=";
    try { return Uint8Array.from(atob(s), c => c.charCodeAt(0)); } catch (e) { return null; } },
  "Base32": s => { s = s.replace(/\s/g, "").toUpperCase().replace(/=+$/, ""); if (s.length < 8 || !/^[A-Z2-7]+$/.test(s)) return null;
    const A = "ABCDEFGHIJKLMNOPQRSTUVWXYZ234567"; let bits = 0, val = 0; const out = [];
    for (const c of s) { val = (val << 5) | A.indexOf(c); bits += 5; if (bits >= 8) { out.push((val >>> (bits - 8)) & 255); bits -= 8; } }
    return Uint8Array.from(out); },
  "Hex": s => { s = s.replace(/0x|\\x|[\s,:]/gi, ""); if (s.length < 2 || s.length % 2 || !/^[0-9a-f]+$/i.test(s)) return null;
    return Uint8Array.from(s.match(/../g).map(h => parseInt(h, 16))); },
  "Binario": s => { s = s.replace(/\s/g, ""); if (s.length < 8 || s.length % 8 || !/^[01]+$/.test(s)) return null;
    return Uint8Array.from(s.match(/.{8}/g).map(x => parseInt(x, 2))); },
  "Decimale": s => { if (!/^\s*\d{1,3}([\s,;]+\d{1,3})+\s*$/.test(s)) return null; const n = s.trim().split(/[\s,;]+/).map(Number);
    return n.every(x => x < 256) ? Uint8Array.from(n) : null; },
  "URL": s => { if (!/%[0-9a-f]{2}/i.test(s)) return null; try { return TE.encode(decodeURIComponent(s)); } catch (e) { return null; } },
  "ROT13": s => /[a-z]/i.test(s) ? TE.encode(rot(s, 13)) : null,
  "Inverti": s => s.length > 1 ? TE.encode([...s].reverse().join("")) : null,
  "Morse": s => { if (!/^[.\-\/\s]+$/.test(s) || !/[.-]/.test(s)) return null; return TE.encode(morse(s)); },
};
function rot(s, n) { return s.replace(/[a-z]/gi, c => { const b = c <= "Z" ? 65 : 97; return String.fromCharCode((c.charCodeAt(0) - b + n) % 26 + b); }); }
const MORSE = { ".-": "A", "-...": "B", "-.-.": "C", "-..": "D", ".": "E", "..-.": "F", "--.": "G", "....": "H", "..": "I", ".---": "J", "-.-": "K",
  ".-..": "L", "--": "M", "-.": "N", "---": "O", ".--.": "P", "--.-": "Q", ".-.": "R", "...": "S", "-": "T", "..-": "U", "...-": "V", ".--": "W",
  "-..-": "X", "-.--": "Y", "--..": "Z", "-----": "0", ".----": "1", "..---": "2", "...--": "3", "....-": "4", ".....": "5", "-....": "6",
  "--...": "7", "---..": "8", "----.": "9", "..--.-": "_", "-.--.": "(", "-.--.-": ")" };
function morse(s) { return s.trim().split(/\s*\/\s*|\s{3,}/).map(w => w.split(/\s+/).map(c => MORSE[c] || "?").join("")).join(" "); }

function auto(input) {
  const seen = new Set([input]); let frontier = [{ s: input, path: [] }]; const found = [];
  for (let depth = 0; depth < 3; depth++) {
    const next = [];
    for (const node of frontier) for (const [name, fn] of Object.entries(DEC)) {
      if (node.path[node.path.length - 1] === name && (name === "ROT13" || name === "Inverti")) continue;
      let b; try { b = fn(node.s); } catch (e) { b = null; }
      if (!b || !b.length) continue;
      const s = toStr(b); if (seen.has(s)) continue; seen.add(s);
      const item = { s, b, path: node.path.concat(name), sc: score(b) - node.path.length * .5 };
      found.push(item); if (printable(b) > .85) next.push(item);
    }
    frontier = next.sort((a, b) => b.sc - a.sc).slice(0, 25);
  }
  return found.sort((a, b) => b.sc - a.sc).slice(0, 8);
}
function resItem(label, b) {
  const s = toStr(b); const isFlag = FLAGRE && FLAGRE.test(s);
  let txt = esc(s);
  if (FLAGRE) { try { const g = new RegExp(FLAGRE.source, "gi"); txt = s.split(g).length > 1 ? esc(s).replace(new RegExp(FLAGRE.source, "gi"), m => `<mark>${m}</mark>`) : txt; } catch (e) { } }
  const hex = printable(b) < .9 ? `<div class="note" style="margin-top:4px">hex: ${toHex(b.slice(0, 64))}${b.length > 64 ? " …" : ""}</div>` : "";
  return `<div class="ri${isFlag ? " flag" : ""}"><div class="rl"><span>${esc(label)}${isFlag ? " · 🚩 flag" : ""}</span>${copyBtn(s)}</div><pre>${txt}</pre>${hex}</div>`;
}
function parseKey(k) {
  k = k.trim(); if (!k) return null;
  if (k.startsWith("t:")) return TE.encode(k.slice(2));
  const h = k.replace(/0x|\\x|[\s,:]/gi, "");
  if (/^[0-9a-f]+$/i.test(h) && h.length % 2 === 0) return Uint8Array.from(h.match(/../g).map(x => parseInt(x, 16)));
  return TE.encode(k);
}
function inBytes() { const s = $("#tin").value; const h = DEC.Hex(s); return { s, b: h && s.replace(/[\s0-9a-fx\\,:]/gi, "") === "" ? h : TE.encode(s) }; }
const xor = (b, k) => b.map((x, i) => x ^ k[i % k.length]);
const TOOL_OPS = [
  ["Auto", "main", () => { const r = auto($("#tin").value); return r.length ? r.map(x => resItem(x.path.join(" → "), x.b)) : [`<p class="note">Nessuna decodifica riconosciuta. Prova XOR o CyberChef.</p>`]; }],
  ["Base64 ↓", "", () => one("Base64 ↓", DEC.Base64($("#tin").value))],
  ["Base64 ↑", "", () => [resItem("Base64 ↑", TE.encode(btoa(String.fromCharCode(...inBytes().b))))]],
  ["Base32 ↓", "", () => one("Base32 ↓", DEC.Base32($("#tin").value))],
  ["Hex ↓", "", () => one("Hex ↓", DEC.Hex($("#tin").value))],
  ["Hex ↑", "", () => [resItem("Hex ↑", TE.encode(toHex(TE.encode($("#tin").value)).replace(/ /g, "")))]],
  ["Binario ↓", "", () => one("Binario ↓", DEC.Binario($("#tin").value))],
  ["Decimale ↓", "", () => one("Decimale ↓", DEC.Decimale($("#tin").value))],
  ["URL ↓", "", () => one("URL ↓", DEC.URL($("#tin").value))],
  ["Morse ↓", "", () => one("Morse ↓", DEC.Morse($("#tin").value))],
  ["ROT (tutti)", "", () => { const s = $("#tin").value; return Array.from({ length: 25 }, (_, i) => ({ n: i + 1, b: TE.encode(rot(s, i + 1)) }))
    .sort((a, b) => score(b.b) - score(a.b)).map(x => resItem("ROT" + x.n, x.b)); }],
  ["Atbash", "", () => [resItem("Atbash", TE.encode($("#tin").value.replace(/[a-z]/gi, c => { const b = c <= "Z" ? 65 : 97; return String.fromCharCode(25 - (c.charCodeAt(0) - b) + b); })))]],
  ["Inverti", "", () => [resItem("Inverti", TE.encode([...$("#tin").value].reverse().join("")))]],
  ["XOR 1 byte (brute)", "", () => { const b = inBytes().b; return Array.from({ length: 256 }, (_, k) => ({ k, o: b.map(x => x ^ k) }))
    .sort((a, c) => score(c.o) - score(a.o)).slice(0, 8).map(x => resItem("XOR 0x" + x.k.toString(16).padStart(2, "0"), x.o)); }],
  ["XOR con chiave", "", () => { const k = parseKey($("#tkey").value); if (!k) return [`<p class="note">Inserisci una chiave nel campo sotto.</p>`];
    return [resItem("XOR chiave " + toHex(k).replace(/ /g, ""), xor(inBytes().b, k))]; }],
  ["NOT (XOR ff)", "", () => [resItem("NOT", inBytes().b.map(x => x ^ 255))]],
  ["Cerca flag", "", () => { const s = $("#tin").value; const g = FLAGRE ? s.match(new RegExp(FLAGRE.source, "gi")) : null;
    return g ? g.map(x => resItem("trovata", TE.encode(x))) : [`<p class="note">Nessuna corrispondenza con il formato flag.</p>`]; }],
];
function one(label, b) { return b ? [resItem(label, b)] : [`<p class="note">L'input non sembra ${esc(label.replace(" ↓", ""))}.</p>`]; }
function runTool(i) {
  const [name, , fn] = TOOL_OPS[i];
  let html; try { html = fn().join(""); } catch (e) { html = `<p class="note">Errore: ${esc(e.message)}</p>`; }
  $("#tout").innerHTML = html; $("#tinfo").textContent = "· " + name;
}
function intTool() {
  const v = $("#iin").value.trim(); if (!v) { $("#iout").innerHTML = ""; return; }
  let n; try { n = BigInt(/^-?0x/i.test(v) ? v : v.replace(/[_\s]/g, "")); } catch (e) { $("#iout").innerHTML = `<p class="note">Numero non valido.</p>`; return; }
  if (n < 0n) { $("#iout").innerHTML = `<p class="note">Solo interi positivi.</p>`; return; }
  const be = []; let x = n; do { be.unshift(Number(x & 255n)); x >>= 8n; } while (x > 0n);
  const B = Uint8Array.from(be), L = Uint8Array.from([...be].reverse());
  const rows = [["big-endian (come scritto)", B], ["little-endian (ordine in memoria x86-64)", L]];
  $("#iout").innerHTML = rows.map(([l, b]) => `<div class="ri"><div class="rl"><span>${l}</span>${copyBtn(toHex(b).replace(/ /g, ""))}</div>` +
    `<pre>${toHex(b)}</pre><div class="note">ascii: ${esc(JSON.stringify(toStr(b)))}</div></div>`).join("") +
    `<p class="note">decimale: ${n.toString()} · hex: 0x${n.toString(16)} · ${be.length} byte</p>`;
}

/* ===================== deinterleave / passo fisso ===================== */
function deintPhase(s, step, off) { let o = ""; for (let i = off; i < s.length; i += step) o += s[i]; return o; }
function renderDeint() {
  const raw = $("#dein").value.replace(/\s+/g, "");   // ignora spazi e a-capo
  const out = $("#deout");
  if (!raw) { out.innerHTML = `<p class="note">Prende 1 carattere ogni X. Con passo fisso mostra le X fasi (offset 0..X-1); con <b>auto</b> prova i passi 2..16 e mette in alto quelli con la flag o più leggibili.</p>`; return; }
  const stepRaw = $("#destep").value.trim().toLowerCase();
  const offRaw = $("#deoff").value.trim();
  const off = offRaw === "" ? null : parseInt(offRaw, 10);
  if (offRaw !== "" && !(off >= 0)) { out.innerHTML = `<p class="note">Offset non valido: numero ≥ 0, oppure vuoto.</p>`; return; }
  const phasesFor = step => {
    const which = (off !== null && off < step) ? [off] : Array.from({ length: step }, (_, p) => p);
    const res = [];
    for (const p of which) { const t = deintPhase(raw, step, p); if (t) res.push([`passo ${step} · offset ${p}`, t]); }
    return res;
  };
  let blocks;
  if (stepRaw === "" || stepRaw === "auto") {
    let all = [];
    for (let step = 2; step <= 16; step++) all = all.concat(phasesFor(step));
    all.sort((a, b) => {
      const fa = FLAGRE && FLAGRE.test(a[1]) ? 1 : 0, fb = FLAGRE && FLAGRE.test(b[1]) ? 1 : 0;
      return fb - fa || score(TE.encode(b[1])) - score(TE.encode(a[1]));
    });
    blocks = all.slice(0, 20);
  } else {
    const step = parseInt(stepRaw, 10);
    if (!(step >= 1)) { out.innerHTML = `<p class="note">Passo non valido: un numero ≥ 1, vuoto o 'auto'.</p>`; return; }
    blocks = phasesFor(step);
    if (!blocks.length) { out.innerHTML = `<p class="note">Offset ${off} fuori range per passo ${step}.</p>`; return; }
  }
  out.innerHTML = blocks.length ? blocks.map(([l, t]) => resItem(l, TE.encode(t))).join("")
    : `<p class="note">Niente da mostrare.</p>`;
}

/* ===================== proof of work ===================== */
const POW_SPEED = 1.5e6;   // hash/s per core in Python (indicativo: misura con `pow_solver.py bench`)
function b64int(s) { try { return [...atob(s)].reduce((a, c) => a * 256 + c.charCodeAt(0), 0); } catch (e) { return NaN; } }
function powDetect(text) {
  const t = text.trim();
  let m = t.match(/\bs\.([A-Za-z0-9+/]+=*)\.([A-Za-z0-9+/]+=*)/);
  if (m && /pow|solve|proof|kctf|pwn\.red|solution/i.test(t)) {
    const d = b64int(m[1]);
    return { type: "kCTF / redpwn (sloth)", kctf: m[0], diff: d, secs: d / 1337, note: "Radice modulare ripetuta: NON parallelizzabile. Con gmpy2 è ~10x più veloce." };
  }
  m = t.match(/hashcash\s+(?:-m\s*)?-m?b\s*=?\s*(\d+)\s+(\S+)/);
  if (m) return { type: "hashcash (SHA-1)", bits: +m[1], hashcash: [m[1], m[2]] };
  const am = t.match(/\b(md5|sha1|sha224|sha256|sha384|sha512|sha3_\w+|blake2[bs])\s*\(/i);
  if (!am) return null;
  const r = { type: am[1].toLowerCase(), bits: null, fixed: /fromhex|unhex/i.test(t) };
  const xs = t.match(/\b(X{2,}|\*{2,})\s*(?:\+|\))/);
  if ((m = t.match(/==\s*0+\s*\(\s*(\d+)\s*\)/))) { r.bits = +m[1]; r.cond = m[1] + " bit a zero iniziali"; }
  else if ((m = t.match(/(\d+)\s+(leading\s+|trailing\s+)?(?:zero|0)\w*\s*(?:bits?|in binary)/i)) || (m = t.match(/ends?\s+with\s+(\d+)\s+zero\s*bits?/i)))
    { r.bits = +m[1]; r.cond = m[1] + " bit a zero"; }
  else if ((m = t.match(/\[\s*-?\s*\d*\s*:\s*-?\d*\s*\]\s*={1,2}\s*['"]?([0-9a-f]+)/i))) { r.bits = 4 * m[1].length; r.cond = "prefisso/suffisso hex " + m[1]; }
  else if ((m = t.match(/(?:starts?|begins?)\s+with\s+(\d+)\s+zero/i))) { r.bits = 4 * +m[1]; r.cond = m[1] + " zeri esadecimali"; }
  else if ((m = t.match(/(?:starts?|begins?|ends?)\s+with\s+['"]?([0-9a-f]+)/i))) { r.bits = 4 * m[1].length; r.cond = "hex " + m[1]; }
  else if ((m = t.match(/==\s*['"]?([0-9a-f]{32,128})/i))) {
    const L = xs ? xs[1].length : 4; r.bits = Math.log2(62 ** L); r.cond = `hash completo, incognita di ${L} caratteri`;
    r.note = "Se non trova con lettere e cifre, il solver riprova con tutti i caratteri stampabili.";
  }
  if (r.bits == null) return null;
  r.salted = !!xs || /\+/.test((t.match(/\(([^)]*)\)/) || [, ""])[1]) && !r.fixed;
  return r;
}
const shq = s => "'" + s.replace(/'/g, "'\\''") + "'";
function renderPow() {
  const raw = $("#powin").value, host = $("#powhost").value.trim(), port = $("#powport").value.trim();
  const out = $("#powout");
  if (!raw.trim()) { out.innerHTML = `<p class="note">Riconosce il formato, stima il tempo sui core di questo PC e prepara i comandi per <code>templates/pow_solver.py</code>.</p>`; return; }
  const line = (raw.split("\n").find(l => /(md5|sha\d|sha3|blake2|hashcash|\bs\.[A-Za-z0-9+/])/i.test(l)) || raw).trim().replace(/\s+/g, " ");
  const r = powDetect(raw);
  const S = "python3 templates/pow_solver.py";
  const hostOk = !host || /^(?:[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?\.?)+$|^\d{1,3}(?:\.\d{1,3}){3}$|^\[?[0-9A-Fa-f:]+\]?$/.test(host);
  const portOk = !port || (/^\d+$/.test(port) && +port >= 1 && +port <= 65535);
  const net = host && port && hostOk && portOk ? `${S} remote ${host} ${port}` : null;
  const cmds = [];
  let warn = "";
  if (!hostOk) warn += `<div class="ri" style="border-color:var(--red)"><b style="color:var(--red)">⚠ Host non valido:</b> «${esc(host)}» non sembra un indirizzo (es. <code>pow.challs.olicyber.it</code>). Comandi di rete non generati.</div>`;
  if (!portOk) warn += `<div class="ri" style="border-color:var(--red)"><b style="color:var(--red)">⚠ Porta non valida:</b> «${esc(port)}» (serve un numero tra 1 e 65535).</div>`;
  let head;
  if (!r) {
    head = `<b>Formato non riconosciuto qui.</b> Il parser Python è più completo: prova comunque <code>estimate</code>, altrimenti descrivi la sfida a mano con <code>solve</code> o usa <code>remote --match</code>.`;
    cmds.push(["stima / riconoscimento", `${S} estimate ${shq(line)}`]);
    cmds.push(["descrizione manuale (esempio)", `${S} solve --algo sha256 --prefix-hex ab12 --lzbits 24 --answer hex`]);
    if (net) cmds.push(["con regex sui campi variabili", `${net} --match 'with (?P<target>[0-9a-f]+)' --counter --startswith 0`]);
  } else if (r.kctf) {
    head = `<b>${esc(r.type)}</b> · difficoltà ${r.diff} · ~${r.secs.toFixed(1)} s con gmpy2 (~${(r.secs * 10).toFixed(0)} s senza). ${esc(r.note)}`;
    cmds.push(["velocizza (consigliato)", "pip install gmpy2"]);
    cmds.push(net ? ["tutto automatico", net] : ["risolvi", `${S} kctf ${r.kctf}`]);
  } else {
    const cores = navigator.hardwareConcurrency || 4;
    const tries = 2 ** r.bits, t1 = tries / POW_SPEED, tn = t1 / cores;
    const fmt = s => s < 1 ? "<1 s" : s < 120 ? s.toFixed(0) + " s" : (s / 60).toFixed(1) + " min";
    const tableOk = !r.salted && /hex|zero/.test(r.cond || "") && r.bits <= 28;
    const advice = tn < 1 ? "Basta il brute force: il solver va dritto." :
      tn < 30 ? "Parallelo su tutti i core: il solver lo fa da solo." :
      tableOk ? "Pesante: precalcola una tabella prima di collegarti (round istantanei)." :
      "Pesante e con sale variabile: niente tabella. Parallelo, poi C/hashcat se serve.";
    const multi = tableOk && r.fixed && tn >= 1 && tn < 30 ? " Se i round sono tanti (come OliCyber) la tabella toglie il rischio di «Too slow»." : "";
    head = `<b>${esc(r.type)}</b>${r.cond ? " · " + esc(r.cond) : ""} · ~2<sup>${r.bits.toFixed(1)}</sup> ≈ ${Math.round(tries).toLocaleString("it-IT")} tentativi ·
      stima ${fmt(t1)} su 1 core, <b>${fmt(tn)}</b> su ${cores} core.<br>${esc(advice + multi)} ${r.note ? esc(r.note) : ""}
      <br><span class="note">È una media: alcuni round costano 3-4 volte di più. Stima indicativa, misura con <code>bench</code>.</span>`;
    if (r.hashcash) cmds.push(["timbro hashcash", `${S} hashcash ${r.hashcash[0]} ${r.hashcash[1]}`]);
    cmds.push(["stima precisa sulla tua macchina", `${S} estimate ${shq(line)}`]);
    if (tableOk && tn >= 1 && r.fixed) cmds.push(["tabella (una volta, serve numpy)", `pip install numpy && ${S} table build --counter`]);
    if (net) cmds.push(["tutti i round, poi stampa la flag", net + (tableOk && tn >= 1 && r.fixed ? " --table pow_table.npy" : "")]);
    else cmds.push(["risolvi questa riga", `${S} parse ${shq(line)}`]);
    if (net) cmds.push(["PoW come cancello: dopo giochi tu", net + " --interactive"]);
  }
  out.innerHTML = warn + `<div class="ri"><div style="font-size:13px">${head}</div></div>` + cmds.map(([l, c]) =>
    `<div class="ri"><div class="rl"><span>${esc(l)}</span>${copyBtn(c)}</div><pre>${esc(c)}</pre></div>`).join("");
}

/* ===================== checklist ===================== */
const CHECKS = [
  ["🧭 Primi 10 minuti", ["Regole di gara lette (strumenti ammessi)", "Formato del flag chiaro (impostalo in Strumenti)", "Come si sottomette / penalità", "Aperte tutte le sfide e scaricati gli allegati", "Sfide taggate: facile / media / rognosa"]],
  ["📦 Qualsiasi file", ["file", "exiftool", "binwalk (estrai in cartella dedicata)", "strings | grep formato flag", "xxd | head (magic bytes)"]],
  ["🌐 Web", ["Sorgente HTML e commenti", "robots.txt / sitemap.xml", "Header e cookie della risposta", "Prova HEAD / OPTIONS / verbi strani", "Parametri GET/POST e sorgente se fornito"]],
  ["🔐 Crypto", ["Che primitiva è? (RSA, XOR, AES, affine…)", "Cosa è noto e cosa controllo?", "C'è un oracolo?", "Parametri sospetti (e piccolo, nonce ripetuto, chiave corta)", "Prefisso noto flag{ per ricavare la chiave"]],
  ["🔎 Reverse", ["file + strings (password/flag in chiaro?)", "getenv(\"FLAG\")? la flag vera è remota", "Ghidra: main e la funzione di check/print", "Operatore ^ nel loop? → XOR statico", "print_flag irraggiungibile? call in gdb / LD_PRELOAD"]],
  ["🔌 Servizio nc", ["PoW all'ingresso? Strumenti > Proof of Work", "Comportamento a mano con nc", "Comandi accettati (match esatto?)", "Prompt senza newline → recvuntil", "Automatizza con templates/nc_client.py"]],
];
function renderChecks() {
  const st = store.get("checks", {});
  $("#checks").innerHTML = CHECKS.map(([t, items], gi) => `<div class="box"><h3>${esc(t)}</h3>` + items.map((it, ii) => {
    const k = gi + ":" + ii, on = !!st[k];
    return `<label class="${on ? "done" : ""}"><input type="checkbox" data-ck="${k}"${on ? " checked" : ""}><span>${esc(it)}</span></label>`;
  }).join("") + `</div>`).join("") + `<div class="box"><h3>↺ Nuova sfida</h3><p class="note">Azzera tutte le spunte.</p><button class="op" id="ckreset">Azzera</button></div>`;
}

/* ===================== note ===================== */
function renderDocs() {
  const byPath = {};
  DOCS.filter(d => d.kind === "note").forEach(d => (byPath[d.path] = byPath[d.path] || []).push(d));
  $("#docs").innerHTML = Object.entries(byPath).map(([p, ds]) => `<div class="box" style="box-shadow:inset 3px 0 0 ${CAT_COLOR[ds[0].cat]}">` +
    `<h3>${esc(ds[0].doc)}</h3><div class="note" style="margin:-6px 0 8px">${esc(p)}</div>` +
    ds.map(d => `<button data-open="${d.id}">${esc(d.title)}</button>`).join("") + `</div>`).join("") +
    (DOCUMENTS.length ? `<div class="box" style="box-shadow:inset 3px 0 0 var(--acc)"><h3>📚 Documenti (docs/)</h3>` +
      DOCUMENTS.map(d => `<a class="docl" href="${esc(d.path)}" target="_blank" rel="noopener">${esc(d.titolo)} <span class="note">— ${esc(d.sintesi)}</span></a>`).join("") + `</div>` : "") +
    `<div class="box" style="box-shadow:inset 3px 0 0 var(--red)"><h3>Template pronti</h3>` +
    DOCS.filter(d => d.kind === "tpl").map(d => `<button data-open="${d.id}">${esc(d.title)} <span class="note">— ${esc(d.desc)}</span></button>`).join("") + `</div>`;
}

/* ===================== avvio & eventi ===================== */
function init() {
  document.documentElement.dataset.theme = store.get("theme", matchMedia("(prefers-color-scheme: light)").matches ? "light" : "dark");
  $("#built").textContent = `offline · generato ${P.built}`;
  $("#foot").textContent = `${P.cards.length} schede · ${P.notes.length} sezioni di note · ${P.templates.length} template · ${P.ctx.length} concetti · ${CHAINS.length} percorsi · ${DOCUMENTS.length} documenti · generato ${P.built} con scripts/build-triage.py`;
  const cc = $("#ccLink");
  if (P.cyberchef) cc.href = P.cyberchef; else { cc.removeAttribute("href"); cc.textContent = "CyberChef non trovato (./scripts/get-cyberchef.sh)"; }
  $("#tops").innerHTML = TOOL_OPS.map(([n, cls], i) => `<button class="op ${cls}" data-op="${i}">${esc(n)}</button>`).join("");
  ["#tin", "#tkey", "#iin", "#powin", "#powhost", "#powport", "#dein", "#destep", "#deoff"].forEach(s => { $(s).value = ""; });  // niente valori "ripristinati" dal browser
  const fr = store.get("flagre", "(flag|CCIT|OLICYBER)\\{[^}]*\\}"); $("#flagre").value = fr; setFlagRe(fr);
  buildTypes(); loadHash(); buildTypes(); renderChecks(); renderDocs();
  render();
  showView(new URLSearchParams(location.hash.slice(1)).get("path") ? "paths" : store.get("view", "search"));
}

let deb;
$("#q").addEventListener("input", e => { clearTimeout(deb); deb = setTimeout(() => { S.q = e.target.value; S.limit = 80; render(); }, 110); });
$("#theme").onclick = () => { const t = document.documentElement.dataset.theme === "dark" ? "light" : "dark"; document.documentElement.dataset.theme = t; store.set("theme", t); };
$("#mclose").onclick = closeModal;
$("#modal").addEventListener("click", e => { if (e.target.id === "modal") closeModal(); });
$("#flagre").addEventListener("input", e => { setFlagRe(e.target.value); store.set("flagre", e.target.value); });
$("#iin").addEventListener("input", intTool);
$("#chainsel").addEventListener("change", e => openChain(e.target.value));
let powDeb;
["#powin", "#powhost", "#powport"].forEach(s => $(s).addEventListener("input", () => { clearTimeout(powDeb); powDeb = setTimeout(renderPow, 150); }));
let deintDeb;
["#dein", "#destep", "#deoff"].forEach(s => $(s).addEventListener("input", () => { clearTimeout(deintDeb); deintDeb = setTimeout(renderDeint, 150); }));

document.addEventListener("click", e => {
  const t = e.target.closest("[data-copy],[data-open],[data-chain],[data-tag],[data-cat],[data-type],[data-view],[data-op],#more,#ckreset");
  if (!t) return;
  if (t.dataset.chain) { e.preventDefault(); return openChain(t.dataset.chain, t.dataset.step != null ? +t.dataset.step : null); }
  if (t.dataset.copy !== undefined) return copyText(COPY[+t.dataset.copy], t);
  if (t.dataset.open) return openDoc(t.dataset.open);
  if (t.dataset.tag) { $("#q").value = S.q = t.dataset.tag; S.cat = ""; showView("search"); render(); window.scrollTo(0, 0); return; }
  if (t.dataset.cat !== undefined) { S.cat = S.cat === t.dataset.cat ? "" : t.dataset.cat; render(); return; }
  if (t.dataset.type) { S.type = t.dataset.type; buildTypes(); render(); return; }
  if (t.dataset.view) return showView(t.dataset.view);
  if (t.dataset.op !== undefined) return runTool(+t.dataset.op);
  if (t.id === "more") { S.limit += 80; render(); return; }
  if (t.id === "ckreset") { store.set("checks", {}); renderChecks(); }
});
document.addEventListener("change", e => {
  const k = e.target.dataset && e.target.dataset.ck; if (!k) return;
  const st = store.get("checks", {}); st[k] = e.target.checked; store.set("checks", st);
  e.target.closest("label").classList.toggle("done", e.target.checked);
});
document.addEventListener("keydown", e => {
  const inField = /^(INPUT|TEXTAREA)$/.test(document.activeElement.tagName) && document.activeElement.id !== "q";
  if (e.key === "Escape") {
    if ($("#modal").classList.contains("on")) return closeModal();
    if (document.activeElement.id === "q" && S.q) { $("#q").value = S.q = ""; render(); }
    return;
  }
  if (inField) return;
  if ((e.key === "/" && document.activeElement.id !== "q") || ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k")) {
    e.preventDefault(); showView("search"); $("#q").focus(); $("#q").select(); return;
  }
  if (!$("#v-search").classList.contains("on") || $("#modal").classList.contains("on")) return;
  const cards = $$("#results .card"); if (!cards.length) return;
  if (e.key === "ArrowDown" || e.key === "ArrowUp") {
    e.preventDefault();
    S.sel = Math.max(0, Math.min(cards.length - 1, S.sel + (e.key === "ArrowDown" ? 1 : -1)));
    cards.forEach((c, i) => c.classList.toggle("sel", i === S.sel));
    cards[S.sel].scrollIntoView({ block: "nearest", behavior: "smooth" });
  } else if (e.key === "Enter" && S.sel >= 0) {
    e.preventDefault();
    const d = BYID[cards[S.sel].dataset.id];
    if (d.kind !== "card") openDoc(d.id); else if (d.cmd) copyText(d.cmd, cards[S.sel].querySelector(".copy"));
  }
});
window.addEventListener("hashchange", () => { loadHash(); buildTypes(); render(); });

init();
