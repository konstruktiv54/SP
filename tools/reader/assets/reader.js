/* Читалка нормативов: оглавление, всплывающий просмотр ссылок, обратные ссылки, поиск. */
(function () {
  "use strict";
  const VER = (document.currentScript && document.currentScript.src.split("?v=")[1]) || "";
  const CUR = document.body.dataset.slug || "";
  const main = document.getElementById("doc");
  const esc = (s) => s.replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));

  /* ---------- тема ---------- */
  const tb = document.getElementById("theme");
  if (tb) {
    const sync = () => (tb.textContent = document.documentElement.dataset.theme === "dark" ? "☀" : "☾");
    sync();
    tb.addEventListener("click", () => {
      const dark = document.documentElement.dataset.theme !== "dark";
      if (dark) document.documentElement.dataset.theme = "dark"; else delete document.documentElement.dataset.theme;
      try { localStorage.setItem("nrTheme", dark ? "dark" : "light"); } catch (e) {}
      sync();
    });
  }

  /* ---------- боковая панель ---------- */
  document.querySelectorAll(".tabs button").forEach((b) =>
    b.addEventListener("click", () => {
      document.querySelectorAll(".tabs button").forEach((x) => x.classList.toggle("on", x === b));
      document.querySelectorAll(".side .pane").forEach((p) => (p.hidden = p.dataset.p !== b.dataset.t));
    })
  );
  if (main) {
    const links = new Map();
    document.querySelectorAll('.pane[data-p="toc"] a').forEach((a) => links.set(a.getAttribute("href").slice(1), a));
    const heads = [...main.querySelectorAll("h2[id],h3[id],h4[id]")];
    let curA = null;
    const spy = () => {
      let h = null;
      for (const x of heads) { if (x.getBoundingClientRect().top < 120) h = x; else break; }
      const a = h && links.get(h.id);
      if (a !== curA) {
        curA && curA.classList.remove("cur");
        curA = a;
        if (a) { a.classList.add("cur"); a.scrollIntoView({ block: "nearest" }); }
      }
    };
    let raf = 0;
    addEventListener("scroll", () => { if (!raf) raf = requestAnimationFrame(() => { raf = 0; spy(); }); }, { passive: true });
    spy();
  }

  /* ---------- переход к якорю ---------- */
  function topBlock(el) {
    while (el && el.parentElement && el.parentElement !== main) el = el.parentElement;
    return el;
  }
  function isStop(b) {
    return b && (b.matches("p.pt, h2, h3, h4, p.cap") );
  }
  function figureStart(cap) {
    let b = topBlock(cap), first = b;
    for (let i = 0; i < 8; i++) {
      const p = b.previousElementSibling;
      if (!p || isStop(p) || p.matches("div.tw")) break;
      b = p;
      if (p.querySelector("img")) first = p;
    }
    return first;
  }
  function goHash() {
    const id = decodeURIComponent(location.hash.slice(1));
    if (!id) return;
    const el = document.getElementById(id);
    if (!el) return;
    const tgt = id.startsWith("r-") ? figureStart(el) : el;
    tgt.scrollIntoView({ block: "start" });
    el.classList.remove("flash"); void el.offsetWidth; el.classList.add("flash");
  }
  addEventListener("hashchange", goHash);
  if (location.hash) setTimeout(goHash, 30);

  /* ---------- фрагмент для просмотра ---------- */
  function collect(id) {
    const el = document.getElementById(id);
    if (!el) return null;
    let blocks = [];
    const b0 = topBlock(el);
    if (id.startsWith("f-")) blocks = [b0];
    else if (id.startsWith("t-")) {
      blocks = [b0];
      let n = b0.nextElementSibling;
      while (n && blocks.length < 4) { blocks.push(n); if (n.matches("div.tw")) break; n = n.nextElementSibling; }
    } else if (id.startsWith("r-")) {
      let s = figureStart(el);
      while (s && s !== b0) { blocks.push(s); s = s.nextElementSibling; }
      blocks.push(b0);
    } else {
      blocks = [b0];
      let n = b0.nextElementSibling;
      while (n && blocks.length < 6 && !isStop(n)) { blocks.push(n); n = n.nextElementSibling; }
    }
    return blocks.filter((b) => !b.matches("div.pg")).map((b) => {
      const c = b.cloneNode(true);
      c.removeAttribute("id"); c.querySelectorAll("[id]").forEach((x) => x.removeAttribute("id"));
      c.querySelectorAll("button.bl").forEach((x) => x.remove());
      return c.outerHTML;
    }).join("");
  }

  /* ---------- всплывающее окно ---------- */
  const tip = document.createElement("div");
  tip.id = "tip"; tip.hidden = true;
  document.body.appendChild(tip);
  let showT = 0, hideT = 0, tipFor = null;
  function place(anchor) {
    const r = anchor.getBoundingClientRect();
    tip.style.left = "0px"; tip.style.top = "0px";
    const w = tip.offsetWidth, h = tip.offsetHeight;
    let x = Math.min(Math.max(8, r.left), innerWidth - w - 12);
    let y = r.bottom + 6;
    if (y + h > innerHeight - 8 && r.top - h - 6 > 50) y = r.top - h - 6;
    tip.style.left = x + "px"; tip.style.top = Math.max(52, y) + "px";
  }
  function showTip(anchor, head, html) {
    tip.innerHTML = `<div class="th">${head}</div>` + html;
    tip.hidden = false; tipFor = anchor; place(anchor);
  }
  function hideTip() { tip.hidden = true; tipFor = null; }
  tip.addEventListener("mouseenter", () => clearTimeout(hideT));
  tip.addEventListener("mouseleave", () => { hideT = setTimeout(hideTip, 250); });
  addEventListener("keydown", (e) => { if (e.key === "Escape") hideTip(); });
  addEventListener("scroll", () => { if (!tip.hidden && !tip.matches(":hover")) hideTip(); }, { passive: true });

  function previewFor(a) {
    const [slug, id] = (a.dataset.x || "").split("#");
    if (!id) return null;
    if (slug === CUR) return collect(id);
    return (window.NR_XPREV || {})[a.dataset.x] || null;
  }
  document.addEventListener("mouseover", (e) => {
    const a = e.target.closest && e.target.closest("a.xref");
    if (!a || a === tipFor || tip.contains(a)) return;
    clearTimeout(showT); clearTimeout(hideT);
    showT = setTimeout(() => {
      const html = previewFor(a);
      if (!html) return;
      const head = esc(a.title || "") + ` <a href="${a.getAttribute("href")}">перейти →</a>`;
      showTip(a, head, html);
    }, 280);
  });
  document.addEventListener("mouseout", (e) => {
    const a = e.target.closest && e.target.closest("a.xref");
    if (!a) return;
    clearTimeout(showT);
    hideT = setTimeout(() => { if (!tip.matches(":hover")) hideTip(); }, 250);
  });

  /* ---------- обратные ссылки ---------- */
  const BACK = window.NR_BACK || {};
  const DOCS = {};
  function docName(slug) { return DOCS[slug] || slug; }
  for (const [id, refs] of Object.entries(BACK)) {
    const el = document.getElementById(id);
    if (!el) continue;
    const b = document.createElement("button");
    b.className = "bl"; b.textContent = "↩ " + refs.length;
    b.title = "Где на это ссылаются: " + refs.length;
    const host = el.matches("span.eq") ? el : (el.querySelector("a.pn") || el.firstElementChild || el);
    if (el.matches("span.eq")) el.appendChild(b); else host.after(b);
    b.addEventListener("click", (e) => {
      e.stopPropagation();
      clearTimeout(hideT);
      const li = refs.map(([s, anc, lab]) => {
        const href = (s === CUR ? "" : s + ".html") + (anc ? "#" + anc : "");
        const where = s === CUR ? "" : `<b>${esc(docName(s))}</b>, `;
        return `<li>${where}<a href="${href}">${esc(lab)}</a></li>`;
      }).join("");
      showTip(b, "Ссылаются на это место", `<ul class="bls">${li}</ul>`);
    });
  }
  document.addEventListener("click", (e) => { if (!tip.hidden && !tip.contains(e.target)) hideTip(); });

  /* ---------- поиск ---------- */
  const q = document.getElementById("q");
  const box = document.getElementById("results");
  const only = document.getElementById("onlydoc");
  if (!q) return;
  let S = null, loading = null, sel = -1;
  function load() {
    if (S) return Promise.resolve(S);
    if (loading) return loading;
    loading = new Promise((res, rej) => {
      const sc = document.createElement("script");
      sc.src = "assets/search-index.js?v=" + VER;
      sc.onload = () => {
        S = window.NR_SEARCH;
        S.low = S.items.map((it) => (it[2] + " \u0001 " + it[4]).toLowerCase().replace(/ё/g, "е"));
        S.anchorSet = S.docs.map((d) => new Set(d.anchors));
        S.docs.forEach((d) => (DOCS[d.slug] = d.short));
        res(S);
      };
      sc.onerror = rej;
      document.head.appendChild(sc);
    });
    return loading;
  }
  load().catch(() => {});

  const ENDINGS = ["остями", "остей", "ость", "ости", "остью", "иями", "ями", "ами", "иях", "ием", "ией", "ого", "его",
    "ому", "ему", "ыми", "ими", "ая", "яя", "ое", "ее", "ые", "ие", "ый", "ий", "ой", "ей", "ую", "юю", "ов", "ев", "ам", "ям",
    "ах", "ях", "ом", "ем", "ия", "ья", "ии", "ью", "а", "я", "о", "е", "ы", "и", "у", "ю", "ь", "й"];
  function stem(w) {
    if (/\d/.test(w) || w.length < 4) return w;
    for (const e of ENDINGS) if (w.endsWith(e) && w.length - e.length >= 3) return w.slice(0, -e.length);
    return w;
  }
  const reEsc = (s) => s.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");

  function parseGoto(raw) {
    let t = raw.toLowerCase().replace(/ё/g, "е").replace(/№/g, " ").trim();
    t = t.replace(/^сп\s*/, "");
    const m = t.match(/^(?:(\d{1,3})(?:\.\d+)?\s+)?(п\.?|пункт|т\.?|табл\.?|таблица|ф\.?|формула|р\.?|рис\.?|рисунок|черт\.?|прил\.?|приложение|стр\.?)?\s*\(?([а-яa-z]?\.?\d+(?:\.\d+)*[а-я]?|[а-я])\)?$/i);
    if (!m) return null;
    let [, sp, kind, num] = m;
    num = num.replace(/^([а-я])\./, (x, l) => l.toUpperCase() + ".");
    const k = (kind || "").replace(/\.$/, "");
    const pref = { "п": ["p-", "s-"], "пункт": ["p-", "s-"], "т": ["t-"], "табл": ["t-"], "таблица": ["t-"], "ф": ["f-"],
      "формула": ["f-"], "р": ["r-"], "рис": ["r-"], "рисунок": ["r-"], "черт": ["r-"], "прил": ["app-"],
      "приложение": ["app-"], "стр": ["pg-"] }[k] || ["p-", "s-", "t-", "f-", "app-"];
    if (/^[а-я]$/i.test(num)) { num = num.toUpperCase(); if (!kind) return null; }
    if (!kind && !/\./.test(num) && !sp) return null;
    return { sp, pref, num };
  }
  const KIND = { "p-": "п.", "s-": "раздел", "t-": "таблица", "f-": "формула", "r-": "рисунок", "app-": "приложение", "pg-": "стр." };

  function gotoHits(raw) {
    const g = parseGoto(raw);
    if (!g) return [];
    const hits = [];
    S.docs.forEach((d, di) => {
      if (g.sp && d.sp !== g.sp) return;
      for (const p of g.pref) {
        const id = p + g.num;
        if (S.anchorSet[di].has(id)) {
          hits.push({ d, id, lab: `${KIND[p]} ${p === "f-" ? "(" + g.num + ")" : g.num}`, cur: d.slug === CUR });
          break;
        }
      }
    });
    hits.sort((a, b) => b.cur - a.cur);
    return hits;
  }

  function search(raw) {
    const phrases = [], words = [];
    raw.replace(/"([^"]+)"|«([^»]+)»|(\S+)/g, (m, a, b, w) => {
      if (a || b) phrases.push((a || b).toLowerCase().replace(/ё/g, "е"));
      else words.push(w.toLowerCase().replace(/ё/g, "е"));
    });
    const stems = words.map((w) => w.replace(/[^\wа-я.]/gi, "")).filter((w) => w.length > 0).map(stem);
    if (!stems.length && !phrases.length) return [];
    const res = stems.map((s) => new RegExp("(^|[^a-zа-я0-9])" + reEsc(s), "g"));
    const onlyCur = only && only.checked;
    const out = [];
    const full = raw.toLowerCase().replace(/ё/g, "е").trim();
    for (let i = 0; i < S.items.length; i++) {
      const it = S.items[i];
      if (onlyCur && S.docs[it[0]].slug !== CUR) continue;
      const t = S.low[i];
      let score = 0, ok = true;
      for (const p of phrases) { if (t.indexOf(p) < 0) { ok = false; break; } score += 5; }
      if (!ok) continue;
      for (const r of res) {
        r.lastIndex = 0;
        let c = 0;
        while (r.exec(t) && c < 6) c++;
        if (!c) { ok = false; break; }
        score += 1 + Math.log2(c);
      }
      if (!ok) continue;
      if (stems.length > 1 && t.indexOf(full) >= 0) score += 6;
      const labPart = t.slice(0, t.indexOf("\u0001"));
      for (const r of res) { r.lastIndex = 0; if (r.test(labPart)) score += 3; }
      if (S.docs[it[0]].slug === CUR) score += 1.5;
      score -= Math.min(2, it[4].length / 3000);
      out.push([score, i]);
    }
    out.sort((a, b) => b[0] - a[0]);
    return { hits: out, res, phrases };
  }

  function snippetOf(text, res, phrases) {
    const low = text.toLowerCase().replace(/ё/g, "е");
    let pos = -1;
    for (const p of phrases) { pos = low.indexOf(p); if (pos >= 0) break; }
    if (pos < 0) for (const r of res) { r.lastIndex = 0; const m = r.exec(low); if (m) { pos = m.index + m[1].length; break; } }
    const a = Math.max(0, pos - 70), b = Math.min(text.length, pos + 190);
    let s = esc(text.slice(a, b));
    const parts = phrases.map(reEsc).concat(res.map((r) => r.source.replace(/^\(\^\|\[\^a-zа-я0-9\]\)/, "")));
    if (parts.length) s = s.replace(new RegExp("(" + parts.join("|") + ")[а-яa-z]*", "gi"), "<mark>$&</mark>");
    return (a > 0 ? "… " : "") + s + (b < text.length ? " …" : "");
  }

  function href(slug, id) { return (slug === CUR ? "" : slug + ".html") + (id ? "#" + id : ""); }

  function render() {
    const raw = q.value.trim();
    sel = -1;
    if (raw.length < 2 && !/^\d/.test(raw)) { box.hidden = true; return; }
    if (!S) { box.hidden = false; box.innerHTML = '<div class="info">Загрузка индекса…</div>'; load().then(render); return; }
    let h = "";
    const go = gotoHits(raw);
    if (go.length) {
      h += '<div class="grp">Перейти</div>';
      h += go.slice(0, 12).map((g) => `<a class="r" href="${href(g.d.slug, g.id)}"><span class="lab">${esc(g.lab)}</span>${esc(g.d.short)}</a>`).join("");
    }
    const r = search(raw);
    if (r.hits && r.hits.length) {
      const byDoc = new Map();
      for (const [, i] of r.hits.slice(0, 300)) {
        const it = S.items[i];
        if (!byDoc.has(it[0])) byDoc.set(it[0], []);
        byDoc.get(it[0]).push(it);
      }
      const order = [...byDoc.keys()].sort((a, b) => (S.docs[b].slug === CUR) - (S.docs[a].slug === CUR));
      h += `<div class="info">Найдено фрагментов: ${r.hits.length}${r.hits.length > 300 ? " (показаны первые 300)" : ""}</div>`;
      for (const di of order) {
        const d = S.docs[di], list = byDoc.get(di);
        h += `<div class="grp">${esc(d.short)} — ${list.length}</div>`;
        h += list.slice(0, 60).map((it) =>
          `<a class="r" href="${href(d.slug, it[1])}"><span class="pg">${it[3] ? "стр. " + it[3] : ""}</span><span class="lab">${esc(it[2].slice(0, 80))}</span>` +
          `<span class="snip">${snippetOf(it[4], r.res, r.phrases)}</span></a>`).join("");
      }
    } else if (!go.length) h = '<div class="info">Ничего не найдено</div>';
    box.innerHTML = h;
    box.hidden = false;
    box.scrollTop = 0;
  }
  let tmr = 0;
  q.addEventListener("input", () => { clearTimeout(tmr); tmr = setTimeout(render, 160); });
  q.addEventListener("focus", () => { if (q.value.trim()) render(); });
  only && only.addEventListener("change", render);
  q.addEventListener("keydown", (e) => {
    const items = [...box.querySelectorAll("a.r")];
    if (e.key === "ArrowDown" || e.key === "ArrowUp") {
      e.preventDefault();
      sel = Math.max(0, Math.min(items.length - 1, sel + (e.key === "ArrowDown" ? 1 : -1)));
      items.forEach((x, i) => x.classList.toggle("sel", i === sel));
      items[sel] && items[sel].scrollIntoView({ block: "nearest" });
    } else if (e.key === "Enter") {
      const a = items[sel >= 0 ? sel : 0];
      if (a) { a.click(); box.hidden = true; q.blur(); }
    } else if (e.key === "Escape") { box.hidden = true; q.blur(); }
  });
  box.addEventListener("click", (e) => { if (e.target.closest("a.r")) box.hidden = true; });
  document.addEventListener("click", (e) => { if (!e.target.closest(".sbox")) box.hidden = true; });
  addEventListener("keydown", (e) => {
    if (e.key === "/" && document.activeElement !== q && !/input|textarea/i.test(document.activeElement.tagName)) {
      e.preventDefault(); q.focus(); q.select();
    }
  });
})();
