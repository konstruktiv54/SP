/* Читалка: страница сортаментов — вкладки ГОСТ, фильтры по столбцам, сортировка, переход к профилю по #якорю. */
(function () {
  "use strict";
  const num = (s) => parseFloat(String(s).replace(",", ".").replace(/\s/g, ""));
  const norm = (s) => s.toLowerCase().replace(/[х×*]/g, "x").replace(/\s/g, "").replace(/^l/, "");
  const secs = [...document.querySelectorAll("section.gost")];
  const tabs = [...document.querySelectorAll(".gtabs button")];

  function show(g) {
    secs.forEach((s) => (s.hidden = s.dataset.g !== g));
    tabs.forEach((b) => b.classList.toggle("on", b.dataset.g === g));
  }
  tabs.forEach((b) => b.addEventListener("click", () => show(b.dataset.g)));

  function cond(txt) {
    const t = txt.trim().replace(/,/g, ".");
    if (!t) return null;
    let m;
    if ((m = t.match(/^(>=?|≥|<=?|≤)\s*(-?[\d.]+)$/))) {
      const v = +m[2], op = m[1];
      return op[0] === ">" || op === "≥" ? (x) => x >= v : (x) => x <= v;
    }
    if ((m = t.match(/^(-?[\d.]+)\s*(?:-|–|\.\.)\s*(-?[\d.]+)$/))) { const a = +m[1], b = +m[2]; return (x) => x >= a && x <= b; }
    if ((m = t.match(/^-?[\d.]+$/))) { const v = +t; return (x) => Math.abs(x - v) <= Math.max(1e-9, Math.abs(v) * 1e-6); }
    return () => false;
  }

  secs.forEach((sec) => {
    const tb = sec.querySelector("tbody");
    const rows = [...tb.rows];
    const cnt = sec.querySelector(".cnt");
    const inputs = [...sec.querySelectorAll("input.cf")];
    const shortCb = sec.querySelector("input.cs");
    function apply() {
      const fs = inputs.map((i) => [+i.dataset.c, i.dataset.c === "0" ? norm(i.value) : cond(i.value)]).filter((f) => f[1]);
      let n = 0;
      for (const r of rows) {
        let ok = !shortCb || !shortCb.checked || r.classList.contains("sh");
        for (const [c, f] of fs) {
          if (!ok) break;
          const v = r.cells[c].textContent;
          ok = c === 0 ? norm(v).includes(f) : f(num(v));
        }
        r.hidden = !ok;
        if (ok) n++;
      }
      cnt.textContent = `Профилей: ${n} из ${rows.length}` + (n < rows.length ? " (фильтр)" : "");
    }
    inputs.forEach((i) => i.addEventListener("input", apply));
    shortCb && shortCb.addEventListener("change", apply);
    sec._reset = () => { inputs.forEach((i) => (i.value = "")); if (shortCb) shortCb.checked = false; apply(); };
    apply();

    let sortC = -1, dir = 1;
    sec.querySelectorAll("thead tr:first-child th").forEach((th) =>
      th.addEventListener("click", () => {
        const c = +th.dataset.c;
        dir = c === sortC ? -dir : 1; sortC = c;
        const key = (r) => (c === 0 ? rows.indexOf(r) : num(r.cells[c].textContent) || 0);
        [...rows].sort((a, b) => (key(a) - key(b)) * dir || rows.indexOf(a) - rows.indexOf(b)).forEach((r) => tb.appendChild(r));
        sec.querySelectorAll("thead th").forEach((x) => x.classList.remove("asc", "desc"));
        th.classList.add(dir > 0 ? "asc" : "desc");
      }));
    tb.addEventListener("click", (e) => {
      const r = e.target.closest("tr");
      if (!r) return;
      const on = !r.classList.contains("pick");
      rows.forEach((x) => x.classList.remove("pick"));
      if (on) { r.classList.add("pick"); history.replaceState(null, "", "#" + r.id); }
    });
  });

  function goRow() {
    const id = decodeURIComponent(location.hash.slice(1));
    const el = id && document.getElementById(id);
    if (!el || el.tagName !== "TR") return;
    const sec = el.closest("section.gost");
    show(sec.dataset.g);
    if (el.hidden) sec._reset();
    document.querySelectorAll("tr.pick").forEach((x) => x.classList.remove("pick"));
    el.classList.add("pick");
    requestAnimationFrame(() => el.scrollIntoView({ block: "center" }));
  }
  addEventListener("hashchange", goRow);
  goRow();
})();
