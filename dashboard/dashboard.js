"use strict";
const D = window.DASH;
const $ = (id) => document.getElementById(id);
const NS = "http://www.w3.org/2000/svg";
const esc = (s) =>
  String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
const num = (v) => (v == null ? "–" : Math.round(v).toLocaleString("en-US"));
const pct = (v, d = 1) => (v == null || !isFinite(v) ? "–" : (v * 100).toFixed(d) + "%");
function fmtP(p) {
  if (p === 0) return "0%";
  if (p >= 0.1) return pct(p, 1);
  if (p >= 0.01) return pct(p, 2);
  if (p >= 0.0001) return pct(p, 3);
  return p
    .toExponential(1)
    .replace("e-", "×10⁻")
    .replace(/⁻(\d+)/, (m, d) => "⁻" + [...d].map((c) => "⁰¹²³⁴⁵⁶⁷⁸⁹"[c]).join(""));
}
const css = (v) => getComputedStyle(document.documentElement).getPropertyValue(v).trim();
function el(tag, attrs = {}, parent) {
  const e = document.createElementNS(NS, tag);
  for (const k in attrs) e.setAttribute(k, attrs[k]);
  if (parent) parent.appendChild(e);
  return e;
}
function txt(parent, x, y, s, cls, anchor = "start", extra = {}) {
  const t = el("text", { x, y, class: cls, "text-anchor": anchor, ...extra }, parent);
  t.textContent = s;
  return t;
}
function niceTicks(max, count = 5) {
  const raw = max / count,
    mag = Math.pow(10, Math.floor(Math.log10(raw))),
    f = raw / mag;
  const step = (f <= 1 ? 1 : f <= 2 ? 2 : f <= 2.5 ? 2.5 : f <= 5 ? 5 : 10) * mag;
  const t = [];
  for (let v = 0; v <= max + step * 1e-9; v += step) t.push(+v.toFixed(10));
  if (t[t.length - 1] < max) t.push(+(t[t.length - 1] + step).toFixed(10));
  return t;
}
const compact = (t) => (t >= 1e6 ? t / 1e6 + "M" : t >= 1e4 ? t / 1e3 + "K" : t.toLocaleString("en-US"));
function barV(x, y, w, h, r = 4) {
  r = Math.min(r, w / 2, h);
  return `M${x},${y + h}V${y + r}Q${x},${y} ${x + r},${y}H${x + w - r}Q${x + w},${y} ${x + w},${y + r}V${y + h}Z`;
}
function barH(x, y, w, h, r = 4) {
  r = Math.min(r, h / 2, w);
  return `M${x},${y}H${x + w - r}Q${x + w},${y} ${x + w},${y + r}V${y + h - r}Q${x + w},${y + h} ${x + w - r},${y + h}H${x}Z`;
}
const logLab = (e) =>
  ({
    0: "100%",
    "-1": "10%",
    "-2": "1%",
    "-3": "0.1%",
    "-4": "0.01%",
    "-5": "10⁻⁵",
    "-6": "10⁻⁶",
    "-7": "10⁻⁷",
    "-8": "10⁻⁸",
  })[e] ?? `10^${e}`;

/* ---------- tooltip ---------- */
const tip = $("tooltip");
function showTip(evt, title, rows) {
  tip.innerHTML =
    `<div class="tt-title">${esc(title)}</div>` +
    rows
      .map(
        ([l, v, c]) =>
          `<div class="tt-row"><span>${c ? `<i style="background:${c}"></i>` : ""}${esc(l)}</span><b>${esc(v)}</b></div>`,
      )
      .join("");
  tip.style.opacity = 1;
  const w = tip.offsetWidth,
    h = tip.offsetHeight;
  let x = evt.clientX + 14,
    y = evt.clientY + 14;
  if (x + w > innerWidth - 8) x = evt.clientX - w - 14;
  if (y + h > innerHeight - 8) y = evt.clientY - h - 14;
  tip.style.left = x + "px";
  tip.style.top = y + "px";
}
const hideTip = () => {
  tip.style.opacity = 0;
};

/* ---------- table view toggles ---------- */
const TABLES = {},
  TABLE_MODE = {};
function tableHTML(t) {
  return (
    `<div class="table-wrap"><table class="data"><thead><tr>${t.cols.map((c, i) => `<th class="${i ? "num" : ""}">${esc(c)}</th>`).join("")}</tr></thead><tbody>` +
    t.rows
      .map((r) => `<tr>${r.map((v, i) => `<td class="${i ? "num" : ""}">${esc(v)}</td>`).join("")}</tr>`)
      .join("") +
    "</tbody></table></div>"
  );
}
document.querySelectorAll("[data-table]").forEach((b) =>
  b.addEventListener("click", () => {
    const k = b.dataset.table;
    TABLE_MODE[k] = !TABLE_MODE[k];
    b.textContent = TABLE_MODE[k] ? "Chart" : "Table";
    render();
  }),
);
function frame(id, key, H) {
  const host = $(id);
  host.innerHTML = "";
  if (key && TABLE_MODE[key]) {
    host.innerHTML = tableHTML(TABLES[key]);
    return null;
  }
  const W = Math.max(250, host.clientWidth);
  const svg = el(
    "svg",
    {
      width: W,
      height: H,
      viewBox: `0 0 ${W} ${H}`,
      role: "img",
      "aria-label": host.closest(".card").querySelector("h2").textContent,
    },
    host,
  );
  return { svg, W, H, g: el("g", {}, svg) };
}
function gridY(g, ticks, y, x0, x1, fmt) {
  ticks.forEach((t) => {
    el(
      "line",
      {
        x1: x0,
        x2: x1,
        y1: y(t),
        y2: y(t),
        stroke: t === 0 ? css("--axis") : css("--grid"),
        "shape-rendering": "crispEdges",
      },
      g,
    );
    txt(g, x0 - 8, y(t) + 4, fmt(t), "tick", "end");
  });
}
function hover(g, rect, onMove) {
  const h = el("rect", { ...rect, fill: "transparent" }, g);
  h.addEventListener("mousemove", onMove);
  h.addEventListener("mouseleave", hideTip);
  return h;
}

/* =====================================================================
   CHART: horizontal bars (checks, overlap)
   ===================================================================== */
function hbars(id, key, rows, { fmt, color = "--series-1", labW = 280, max } = {}) {
  const rowH = 34,
    f = frame(id, key, rows.length * rowH + 30);
  if (!f) return;
  const lw = Math.min(labW, f.W * 0.38),
    m = { t: 4, r: 64, b: 24, l: lw + 12 },
    iw = f.W - m.l - m.r,
    ih = rows.length * rowH;
  const ticks = niceTicks(max ?? Math.max(...rows.map((r) => r.v)), 5),
    xMax = ticks[ticks.length - 1],
    x = (v) => m.l + (v / xMax) * iw;
  ticks.forEach((t) => {
    el(
      "line",
      {
        x1: x(t),
        x2: x(t),
        y1: m.t,
        y2: m.t + ih,
        stroke: t ? css("--grid") : css("--axis"),
        "shape-rendering": "crispEdges",
      },
      f.g,
    );
    txt(f.g, x(t), m.t + ih + 16, fmt(t, true), "tick", "middle");
  });
  rows.forEach((r, i) => {
    const bh = 18,
      yy = m.t + i * rowH + (rowH - bh) / 2,
      w = Math.max(1, x(r.v) - m.l);
    txt(f.g, m.l - 12, yy + bh - 5, r.name, "tick", "end", {
      style: "font-size:12px;fill:var(--text-primary)",
    });
    const p = el("path", { class: "bar-h", d: barH(m.l, yy, w, bh), fill: css(color) }, f.g);
    txt(f.g, m.l + w + 6, yy + bh - 5, fmt(r.v), "direct-label");
    hover(f.g, { x: 0, y: m.t + i * rowH, width: f.W, height: rowH }, (e) => {
      showTip(e, r.name, [[r.tipLabel || "Value", fmt(r.v), css(color)]]);
    });
  });
}

/* =====================================================================
   CHART: log-x histogram (columns)
   ===================================================================== */
function logHist(
  id,
  key,
  hist,
  { height = 300, color = "--series-1", refs = [], unit = "accounts" } = {},
) {
  const nb = hist.counts.length,
    w = (hist.hi - hist.lo) / nb;
  TABLES[key] = {
    cols: ["Probability range", unit[0].toUpperCase() + unit.slice(1)],
    rows: hist.counts
      .map((c, i) => [
        `${fmtP(10 ** (hist.lo + i * w))} – ${fmtP(10 ** (hist.lo + (i + 1) * w))}`,
        num(c),
      ])
      .filter((r) => r[1] !== "0"),
  };
  const f = frame(id, key, height);
  if (!f) return;
  const m = { t: 26, r: 23, b: 42, l: 52 },
    iw = f.W - m.l - m.r,
    ih = f.H - m.t - m.b;
  const ticks = niceTicks(Math.max(...hist.counts), 4),
    yMax = ticks[ticks.length - 1];
  const x = (lp) => m.l + ((lp - hist.lo) / (hist.hi - hist.lo)) * iw,
    y = (v) => m.t + ih - (v / yMax) * ih;
  gridY(f.g, ticks, y, m.l, m.l + iw, compact);
  const slot = iw / nb,
    bw = Math.max(2, Math.min(24, slot - 2));
  hist.counts.forEach((c, i) => {
    const bx = m.l + i * slot + (slot - bw) / 2,
      h = y(0) - y(c);
    const p = c
      ? el(
          "path",
          { class: "bar-v", d: barV(bx, y(c), bw, h, Math.min(4, bw / 2)), fill: css(color) },
          f.g,
        )
      : null;
    hover(f.g, { x: m.l + i * slot, y: m.t, width: slot, height: ih }, (e) => {
      showTip(
        e,
        TABLES[key].rows.find((r) => r[0].startsWith(fmtP(10 ** (hist.lo + i * w))))?.[0] ?? "",
        [[unit[0].toUpperCase() + unit.slice(1), num(c), css(color)]],
      );
    });
  });
  for (let e = Math.ceil(hist.lo); e <= hist.hi; e++)
    txt(f.g, x(e), m.t + ih + 16, logLab(e), "tick", "middle");
  txt(f.g, m.l + iw / 2, m.t + ih + 34, "Predicted probability (log scale)", "axis-title", "middle");
  refs.forEach(([v, label], j) => {
    const rx = x(Math.log10(v));
    el(
      "line",
      {
        x1: rx,
        x2: rx,
        y1: m.t,
        y2: m.t + ih,
        stroke: css("--text-secondary"),
        "stroke-width": 1.5,
        "stroke-dasharray": "6 4",
      },
      f.g,
    );
    if (iw < 340 && !j) return;
    txt(f.g, rx + (j % 2 ? 6 : -6), m.t - 8, label, "ref-label", j % 2 ? "start" : "end");
  });
}

/* =====================================================================
   CHART: multi-line on log x (distribution share, concentration)
   ===================================================================== */
function logLines(
  id,
  key,
  series,
  { xlo, xhi, yFmt, xTitle, yMax: yFixed, height = 300, marks = [] } = {},
) {
  const f = frame(id, key, height);
  if (!f) return;
  const m = { t: 14, r: 23, b: 42, l: 48 },
    iw = f.W - m.l - m.r,
    ih = f.H - m.t - m.b;
  const ymax =
    yFixed ?? niceTicks(Math.max(...series.flatMap((s) => s.pts.map((p) => p[1]))), 4).slice(-1)[0];
  const ticks = niceTicks(ymax, 4).filter((t) => t <= ymax + 1e-9);
  const x = (v) => m.l + ((Math.log10(v) - xlo) / (xhi - xlo)) * iw,
    y = (v) => m.t + ih - (v / ymax) * ih;
  gridY(f.g, ticks, y, m.l, m.l + iw, yFmt);
  for (let e = Math.ceil(xlo); e <= xhi; e += iw < 380 && xhi - xlo > 5 ? 2 : 1)
    txt(f.g, x(10 ** e), m.t + ih + 16, logLab(e), "tick", "middle");
  txt(f.g, m.l + iw / 2, m.t + ih + 34, xTitle, "axis-title", "middle");
  marks.forEach((mk) => {
    const mx = x(mk.x);
    el(
      "line",
      {
        x1: mx,
        x2: mx,
        y1: m.t,
        y2: m.t + ih,
        stroke: css("--text-secondary"),
        "stroke-width": 1.5,
        "stroke-dasharray": "6 4",
      },
      f.g,
    );
    txt(f.g, mx + 6, m.t + 10, mk.label, "ref-label");
  });
  series.forEach((s) => {
    const pts = s.pts.filter((p) => p[0] >= 10 ** xlo && p[0] <= 10 ** xhi);
    if (s.area)
      el(
        "path",
        {
          d:
            `M${x(pts[0][0])},${y(0)}L` +
            pts.map((p) => `${x(p[0])},${y(p[1])}`).join("L") +
            `L${x(pts[pts.length - 1][0])},${y(0)}Z`,
          fill: css(s.color),
          opacity: 0.1,
        },
        f.g,
      );
    el(
      "path",
      {
        d: "M" + pts.map((p) => `${x(p[0])},${y(p[1])}`).join("L"),
        class: "line-draw",
        pathLength: 1,
        fill: "none",
        stroke: css(s.color),
        "stroke-width": s.dim ? 1.5 : 2,
        opacity: s.dim ? 0.55 : 1,
        "stroke-linejoin": "round",
        "stroke-linecap": "round",
      },
      f.g,
    );
  });
  const cross = el("line", { y1: m.t, y2: m.t + ih, stroke: css("--axis"), opacity: 0 }, f.g);
  const dots = series.map((s) =>
    el(
      "circle",
      { r: 4.5, fill: css(s.color), stroke: css("--surface-1"), "stroke-width": 2, opacity: 0 },
      f.g,
    ),
  );
  const h = el("rect", { x: m.l, y: m.t, width: iw, height: ih, fill: "transparent" }, f.g);
  h.addEventListener("mousemove", (e) => {
    const bx = f.svg.getBoundingClientRect(),
      lx = 10 ** (xlo + ((e.clientX - bx.left - m.l) / iw) * (xhi - xlo));
    const rows = [];
    let px = null;
    series.forEach((s, j) => {
      let best = s.pts[0];
      s.pts.forEach((p) => {
        if (Math.abs(Math.log10(p[0]) - Math.log10(lx)) < Math.abs(Math.log10(best[0]) - Math.log10(lx)))
          best = p;
      });
      px = best[0];
      dots[j].setAttribute("cx", x(best[0]));
      dots[j].setAttribute("cy", y(best[1]));
      dots[j].setAttribute("opacity", 1);
      rows.push([s.name, yFmt(best[1], false), css(s.color)]);
    });
    cross.setAttribute("x1", x(px));
    cross.setAttribute("x2", x(px));
    cross.setAttribute("opacity", 1);
    showTip(e, series[0].xLabel ? series[0].xLabel(px) : fmtP(px), rows);
  });
  h.addEventListener("mouseleave", () => {
    hideTip();
    cross.setAttribute("opacity", 0);
    dots.forEach((d) => d.setAttribute("opacity", 0));
  });
}

/* =====================================================================
   CHART: tiers as two small multiples sharing rows
   ===================================================================== */
function tiersChart(id, key, tiers, unit, evUnit) {
  const tot = tiers.reduce((s, t) => s + t.n, 0),
    totE = tiers.reduce((s, t) => s + t.expected, 0);
  TABLES[key] = {
    cols: ["Band", unit, "Share", evUnit, "Share"],
    rows: tiers.map((t) => [
      t.name,
      num(t.n),
      pct(t.n / tot),
      t.expected.toLocaleString("en-US", { maximumFractionDigits: 1 }),
      pct(t.expected / totE),
    ]),
  };
  if ($(id).clientWidth < 460 && !TABLE_MODE[key]) {
    $(id).innerHTML = tiers
      .map(
        (t) =>
          '<div class="tier">' +
          esc(t.name) +
          "<span>" +
          num(t.n) +
          " " +
          unit.toLowerCase() +
          '</span><meter min="0" max="1" value="' +
          t.n / tot +
          '"></meter></div>',
      )
      .join("");
    return;
  }
  const rowH = 36,
    f = frame(id, key, tiers.length * rowH + 52);
  if (!f) return;
  const labW = 84,
    gap = 16,
    pw = (f.W - labW - gap - 120) / 2,
    m = { t: 26, b: 20 };
  const panels = [
    { k: "n", title: unit, x0: labW, color: "--series-1", tot },
    { k: "expected", title: evUnit, x0: labW + pw + 60 + gap, color: "--series-2", tot: totE },
  ];
  panels.forEach((P) => {
    const max = Math.max(...tiers.map((t) => t[P.k] / P.tot)),
      x = (v) => P.x0 + (v / max) * pw;
    txt(f.g, P.x0, 14, P.title + " (share)", "axis-title");
    el(
      "line",
      {
        x1: P.x0,
        x2: P.x0,
        y1: m.t,
        y2: m.t + tiers.length * rowH,
        stroke: css("--axis"),
        "shape-rendering": "crispEdges",
      },
      f.g,
    );
    tiers.forEach((t, i) => {
      const s = t[P.k] / P.tot,
        yy = m.t + i * rowH + 9,
        w = Math.max(1, x(s) - P.x0);
      el("path", { class: "bar-h", d: barH(P.x0, yy, w, 18), fill: css(P.color) }, f.g);
      txt(f.g, P.x0 + w + 6, yy + 13, pct(s, s < 0.1 ? 1 : 0), "direct-label");
    });
  });
  tiers.forEach((t, i) => {
    txt(f.g, labW - 12, m.t + i * rowH + 22, t.name, "tick", "end", {
      style: "font-size:12px;fill:var(--text-primary)",
    });
    hover(f.g, { x: 0, y: m.t + i * rowH, width: f.W, height: rowH }, (e) =>
      showTip(e, `Score band ${t.name}`, [
        [unit, `${num(t.n)} (${pct(t.n / tot)})`, css("--series-1")],
        [
          evUnit,
          `${t.expected.toLocaleString("en-US", { maximumFractionDigits: 1 })} (${pct(t.expected / totE)})`,
          css("--series-2"),
        ],
      ]),
    );
  });
}

/* =====================================================================
   CHART: comparison heatmap
   ===================================================================== */
function seqColor(t) {
  // t in 0..1 along the blue ramp 100 -> 700
  const stops = ["#cce3fd", "#9dc8f7", "#6aabf1", "#338ced", "#2370cd", "#1757ac", "#0e3d7e"];
  const dark = document.documentElement.dataset.theme === "dark";
  const s = dark ? stops.slice().reverse() : stops;
  const p = t * (s.length - 1),
    i = Math.min(s.length - 2, Math.floor(p)),
    f = p - i;
  const a = s[i].match(/\w\w/g).map((h) => parseInt(h, 16)),
    b = s[i + 1].match(/\w\w/g).map((h) => parseInt(h, 16));
  return `rgb(${a.map((v, k) => Math.round(v + (b[k] - v) * f)).join(",")})`;
}
function heatmap(id, C, la, lb) {
  const n = C.grid.length;
  $(id).innerHTML = "";
  const host = $(id),
    W = Math.max(250, host.clientWidth),
    side = Math.min(W - 104, 380),
    H = side + 56;
  const svg = el("svg", { width: W, height: H, viewBox: `0 0 ${W} ${H}` }, host),
    g = el("g", { class: "heat" }, svg);
  const ox = (W - side) / 2 + 20,
    oy = 8,
    cs = side / n,
    maxC = Math.log10(Math.max(...C.grid.flat()) + 1);
  const pos = (e) => ((e - C.lo) / (C.hi - C.lo)) * side;
  el("rect", { x: ox, y: oy, width: side, height: side, fill: css("--surface-2"), rx: 6 }, g);
  C.grid.forEach((row, i) =>
    row.forEach((c, j) => {
      if (!c) return;
      const r = el(
        "rect",
        {
          x: ox + i * cs + 0.5,
          y: oy + side - (j + 1) * cs + 0.5,
          width: cs - 1,
          height: cs - 1,
          rx: 1.5,
          fill: seqColor(Math.log10(c + 1) / maxC),
        },
        g,
      );
      r.addEventListener("mousemove", (e) => {
        const w = (C.hi - C.lo) / n;
        showTip(e, `${c.toLocaleString("en-US")} transactions`, [
          [la, `${fmtP(10 ** (C.lo + i * w))} – ${fmtP(10 ** (C.lo + (i + 1) * w))}`],
          [lb, `${fmtP(10 ** (C.lo + j * w))} – ${fmtP(10 ** (C.lo + (j + 1) * w))}`],
        ]);
      });
      r.addEventListener("mouseleave", hideTip);
    }),
  );
  el(
    "line",
    {
      x1: ox,
      y1: oy + side,
      x2: ox + side,
      y2: oy,
      stroke: css("--text-secondary"),
      "stroke-width": 1.5,
      "stroke-dasharray": "6 4",
    },
    g,
  );

  for (let e = C.lo; e <= C.hi; e += 2) {
    txt(g, ox + pos(e), oy + side + 16, logLab(e), "tick", "middle");
    txt(g, ox - 8, oy + side - pos(e) + 4, logLab(e), "tick", "end");
  }
  txt(g, ox + side / 2, oy + side + 36, `${la} score (log)`, "axis-title", "middle");
  txt(g, ox - 52, oy + side / 2, `${lb} score (log)`, "axis-title", "middle", {
    transform: `rotate(-90 ${ox - 52} ${oy + side / 2})`,
  });
  $("heat-ramp").style.background =
    `linear-gradient(90deg, ${[0, 0.25, 0.5, 0.75, 1].map(seqColor).join(",")})`;
}

/* =====================================================================
   PAGES
   ===================================================================== */
const SERIES = ["--series-1", "--series-2", "--series-3"];
let pick = D?.fraud.findIndex((f) => f.key === "revised");
if (pick == null || pick < 0) pick = 0;
function kpi(label, value, sub) {
  return `<div class="card kpi"><div class="accent"></div><div class="label">${label}</div><div class="value">${value}</div>${sub ? `<div class="delta" style="color:var(--text-secondary)">${sub}</div>` : ""}</div>`;
}
const unitPct = (s) => s.replace("%", '<span class="unit">%</span>');

/* ---------- cut-off explorer ---------- */
const THR = { credit: 0.1, fraud: 0.1 };
function explorer(id, item, key, o) {
  const sw = item.sweep,
    S = item.summary,
    host = $(id);
  if (!sw) {
    host.hidden = true;
    return;
  }
  const nearest = (v) =>
    sw.t.reduce((b, t, i) => (Math.abs(Math.log(t / v)) < Math.abs(Math.log(sw.t[b] / v)) ? i : b), 0);
  const presets = [0.01, 0.05, 0.1, 0.25, 0.5, 0.75, 0.9];
  host.innerHTML = `<div class="card-head"><div><h2>Cut-off explorer${o.name ? " · " + esc(o.name) : ""}</h2><p>Drag the slider to see what a decision cut-off would flag. ${key === "credit" ? "Default probabilities are simulated." : "A priority score of 50% represents KWD 50 of review value."}</p></div></div>
  <div class="ex"><div><div class="ex-thr"><span class="lab">Flag at or above</span><b data-k="t"></b></div>
    <input type="range" min="0" max="${sw.t.length - 1}" step="1" aria-label="Cut-off">
    <div class="chips">${presets.map((p) => `<button data-p="${p}">${pct(p, 0)}</button>`).join("")}</div></div>
   <div class="ex-stats"><div><div class="lab">${o.Unit} flagged</div><div class="v" data-k="n"></div></div><div><div class="lab">${o.Ev}</div><div class="v" data-k="s"></div></div>
    <div><div class="lab">${key === "credit" ? "Mean flagged PD" : "Mean value per flag (KWD)"}</div><div class="v" data-k="avg"></div></div><div><div class="lab">${o.Unit} left unflagged</div><div class="v" data-k="rest"></div></div></div>
   <div><div class="meter"><div class="top"><span>Share of ${o.unit} flagged</span><b data-k="pn"></b></div><div class="track"><div class="fill" data-k="bn" style="background:var(--series-1)"></div></div></div>
    <div class="meter" style="margin:0"><div class="top"><span>Share of ${o.ev} covered</span><b data-k="ps"></b></div><div class="track"><div class="fill" data-k="bs" style="background:var(--series-2)"></div></div></div></div>
   <div class="ex-say" data-k="say"></div></div>`;
  const q = (k) => host.querySelector(`[data-k="${k}"]`),
    slider = host.querySelector("input");
  const upd = (i) => {
    const t = sw.t[i],
      n = sw.n[i],
      s = sw.s[i];
    THR[key] = t;
    const tl =
      t >= 0.1 ? pct(t, t >= 0.995 || Math.abs(t * 100 - Math.round(t * 100)) < 1e-6 ? 0 : 1) : fmtP(t);
    q("t").textContent = tl;
    q("n").textContent = num(n);
    q("s").textContent = num(s);
    q("avg").textContent = n ? (key === "credit" ? pct(s / n, 1) : (s / n).toFixed(2)) : "–";
    q("rest").textContent = num(S.n - n);
    const pn = n / S.n,
      ps = s / S.sum;
    q("pn").textContent = pct(pn, pn < 0.1 ? 2 : 1);
    q("ps").textContent = pct(ps, 1);
    q("bn").style.width = pn * 100 + "%";
    q("bs").style.width = ps * 100 + "%";
    q("say").innerHTML =
      `At a cut-off of <b>${tl}</b>, <b>${num(n)}</b> ${o.unit} (${pct(pn, pn < 0.1 ? 2 : 1)}) are flagged. They represent <b>${pct(ps, 1)}</b> of ${o.ev} in this simulation.`;
    host
      .querySelectorAll(".chips button")
      .forEach((b) => b.setAttribute("aria-pressed", nearest(+b.dataset.p) === i));
  };
  slider.value = nearest(THR[key]);
  upd(+slider.value);
  slider.oninput = () => upd(+slider.value);
  host.querySelectorAll(".chips button").forEach(
    (b) =>
      (b.onclick = () => {
        slider.value = nearest(+b.dataset.p);
        upd(+slider.value);
      }),
  );
}

function concNote(conc, k, noun, evNoun) {
  const p = conc.reduce((b, q) => (Math.abs(q[0] - k) < Math.abs(b[0] - k) ? q : b));
  return `The riskiest <b>${pct(p[0], p[0] < 0.01 ? 1 : 0)}</b> of ${noun} hold <b>${pct(p[1], 0)}</b> of ${evNoun}.`;
}

function renderCredit() {
  const C = D.credit,
    s = C.summary;
  $("c-kpis").innerHTML =
    kpi("Accounts scored", num(s.n)) +
    kpi("Mean predicted PD", unitPct(pct(s.mean, 2)), `median ${fmtP(s.median)}`) +
    kpi("Expected defaults", num(s.sum), "sum of predicted PD") +
    kpi("Accounts with PD ≥ 50%", num(s.over["0.5"]), `${num(s.over["0.9"])} at PD ≥ 90%`);
  explorer("c-explorer", C, "credit", {
    Unit: "Accounts",
    unit: "accounts",
    Ev: "Expected defaults",
    ev: "expected defaults",
  });
  logHist("chart-c-hist", "c-hist", C.hist, {
    refs: [
      [s.median, `Median ${fmtP(s.median)}`],
      [s.mean, `Mean ${fmtP(s.mean)}`],
    ],
    unit: "accounts",
  });
  TABLES["c-conc"] = {
    cols: ["Riskiest share of accounts", "Share of expected defaults"],
    rows: C.concentration
      .filter((p, i) => i % 3 === 0 || p[0] >= 0.1)
      .map((p) => [pct(p[0], 2), pct(p[1], 1)]),
  };
  logLines(
    "chart-c-conc",
    "c-conc",
    [
      {
        name: "Expected defaults",
        color: "--series-1",
        pts: C.concentration,
        area: true,
        xLabel: (v) => `Riskiest ${pct(v, v < 0.01 ? 2 : 1)} of accounts`,
      },
    ],
    {
      xlo: -4,
      xhi: 0,
      yMax: 1,
      yFmt: (v) => pct(v, 0),
      xTitle: "Riskiest share of accounts (log)",
      height: 260,
      marks: [{ x: 0.02, label: "2%" }],
    },
  );
  $("c-conc-note").innerHTML = concNote(C.concentration, 0.02, "accounts", "expected defaults");
  tiersChart("chart-c-tiers", "c-tiers", C.tiers, "Accounts", "Expected defaults");
  $("c-top").innerHTML =
    `<table class="data"><thead><tr><th>#</th><th>Account</th><th class="num">PD</th></tr></thead><tbody>` +
    C.top
      .map(
        (r, i) =>
          `<tr><td class="rank">${i + 1}</td><td class="mono">${esc(r[0])}</td><td class="num"><span class="score-bar"><span style="width:${(r[1] * 100).toFixed(0)}%;background:var(--series-1)"></span></span>${pct(r[1], 1)}</td></tr>`,
      )
      .join("") +
    "</tbody></table>";
}

function renderFraud() {
  const F = D.fraud,
    cur = F[pick],
    s = cur.summary;
  $("f-pick").innerHTML = F.map(
    (f, i) =>
      `<button aria-pressed="${i === pick}" data-i="${i}"><i style="background:var(${SERIES[i]})"></i>${esc(f.label)}</button>`,
  ).join("");
  $("f-pick")
    .querySelectorAll("button")
    .forEach(
      (b) =>
        (b.onclick = () => {
          pick = +b.dataset.i;
          render();
        }),
    );
  $("f-kpis").innerHTML =
    kpi("Transactions scored", num(s.n), esc(cur.label)) +
    kpi("Mean priority score", unitPct(pct(s.mean, 3)), `median ${fmtP(s.median)}`) +
    kpi("Review value (KWD)", num(s.sum), "before review costs") +
    kpi(
      "Priority ≥ 50%",
      num(s.over["0.5"]),
      `${num(s.over["0.1"])} at ≥ 10% · ${num(s.over["0.9"])} at ≥ 90%`,
    );
  explorer("f-explorer", cur, "fraud", {
    name: cur.label,
    Unit: "Transactions",
    unit: "transactions",
    Ev: "Review value (KWD)",
    ev: "estimated review value",
  });
  const leg = F.map(
    (f, i) => `<span><i style="background:var(${SERIES[i]})"></i>${esc(f.label)}</span>`,
  ).join("");
  $("f-legend").innerHTML = leg;
  $("f-legend2").innerHTML = leg;
  // distribution as share per log bin, plotted at bin centres
  const dist = F.map((f, i) => {
    const h = f.hist,
      w = (h.hi - h.lo) / h.counts.length;
    return {
      name: f.label,
      color: SERIES[i],
      dim: i !== pick,
      pts: h.counts.map((c, k) => [10 ** (h.lo + (k + 0.5) * w), c / f.summary.n]),
      xLabel: (v) => `Around ${fmtP(v)}`,
    };
  });
  TABLES["f-dist"] = {
    cols: ["Priority (bin centre)", ...F.map((f) => f.label)],
    rows: dist[0].pts.map((p, k) => [fmtP(p[0]), ...dist.map((d) => pct(d.pts[k][1], 2))]),
  };
  logLines("chart-f-dist", "f-dist", dist, {
    xlo: -8,
    xhi: 0,
    yFmt: (v) => pct(v, 0),
    xTitle: "Priority score (log scale)",
    height: 300,
  });
  const conc = F.map((f, i) => ({
    name: f.label,
    color: SERIES[i],
    dim: i !== pick,
    pts: f.concentration,
    xLabel: (v) => `Top ${pct(v, v < 0.01 ? 2 : 1)} of transactions`,
  }));
  TABLES["f-conc"] = {
    cols: ["Top share of transactions", ...F.map((f) => f.label)],
    rows: F[0].concentration
      .filter((p, i) => i % 3 === 0 || p[0] >= 0.1)
      .map((p) => [
        pct(p[0], 2),
        ...F.map((f) =>
          pct(
            f.concentration.reduce((b, q) => (Math.abs(q[0] - p[0]) < Math.abs(b[0] - p[0]) ? q : b))[1],
            1,
          ),
        ),
      ]),
  };
  logLines("chart-f-conc", "f-conc", conc, {
    xlo: -4,
    xhi: 0,
    yMax: 1,
    yFmt: (v) => pct(v, 0),
    xTitle: "Top share of transactions (log)",
    height: 300,
  });
  // tiers + top for picked
  $("f-tiers-sub").textContent = `${cur.label}: transactions and estimated value per priority band`;
  tiersChart("chart-f-tiers", "f-tiers", cur.tiers, "Transactions", "Review value (KWD)");
  $("f-top-sub").textContent = `Top 25 · ${cur.label}`;
  $("f-top").innerHTML =
    `<table class="data"><thead><tr><th>#</th><th>Transaction</th><th class="num">Priority score</th></tr></thead><tbody>` +
    cur.top
      .map(
        (r, i) =>
          `<tr><td class="rank">${i + 1}</td><td class="mono">${esc(r[0])}</td><td class="num"><span class="score-bar"><span style="width:${(r[1] * 100).toFixed(0)}%;background:var(${SERIES[pick]})"></span></span>${pct(r[1], 1)}</td></tr>`,
      )
      .join("") +
    "</tbody></table>";
  // comparison
  const C = D.compare;
  if (C) {
    const la = F.find((f) => f.key === C.a).label,
      lb = F.find((f) => f.key === C.b).label;
    $("cmp-title").textContent = `${la} vs ${lb}`;
    $("cmp-sub").textContent =
      `Each of ${num(C.n)} transactions placed by its score in both scenarios. Cells on the diagonal scored the same.`;
    heatmap("chart-f-heat", C, la, lb);
    $("cmp-stats").innerHTML = [
      ["Rank correlation", C.spearman.toFixed(3), "Spearman, all transactions"],
      [
        "Flagged by both at ≥ 50%",
        num(C.flagged.both),
        `${num(C.flagged.a)} ${la} · ${num(C.flagged.b)} ${lb}`,
      ],
    ]
      .map(
        ([l, v, s]) =>
          `<div><div class="label">${l}</div><div class="v">${v}</div><div class="s">${s}</div></div>`,
      )
      .join("");
    TABLES["f-overlap"] = {
      cols: ["Top-k", "Shared by both"],
      rows: C.overlap.map((o) => [`Top ${num(o.k)}`, pct(o.share, 1)]),
    };
    hbars(
      "chart-f-overlap",
      "f-overlap",
      C.overlap.map((o) => ({ name: `Top ${num(o.k)}`, v: o.share, tipLabel: "Shared" })),
      { fmt: (v) => pct(v, 0), labW: 90, max: 1 },
    );
    $("movers-sub").textContent =
      `Transactions scored ≥ 1% in either scenario whose score moved the most from ${la} to ${lb}`;
    $("f-movers").innerHTML =
      `<table class="data"><thead><tr><th>Transaction</th><th class="num">${esc(la)}</th><th class="num">${esc(lb)}</th><th class="num">Change</th></tr></thead><tbody>` +
      C.movers
        .map((r) => {
          const up = r[2] > r[1];
          return `<tr><td class="mono">${esc(r[0])}</td><td class="num">${fmtP(r[1])}</td><td class="num">${fmtP(r[2])}</td><td class="num" style="font-weight:600">${up ? "▲" : "▼"} ${(Math.abs(r[2] - r[1]) * 100).toFixed(2)} pts</td></tr>`;
        })
        .join("") +
      "</tbody></table>";
  }
}

// Published competition figures remain separate from the generated examples.
function scoreCard(id, name, icon, main, robustness) {
  const panel = $(id);
  panel.innerHTML =
    '<h2><svg viewBox="0 0 24 24" aria-hidden="true"><path d="' + icon + '"/></svg>' + name + "</h2>";
  for (const [label, value] of [
    ["Public score", main],
    ["Robustness", robustness],
  ]) {
    const metric = document.createElement("div");
    metric.innerHTML =
      "<span>" +
      label +
      "</span><b>" +
      value.toFixed(3) +
      '</b><div class="scale"><i style="width:' +
      100 * value +
      '%"></i></div>';
    panel.appendChild(metric);
  }
}

function renderOverview() {
  scoreCard("credit-result", "Credit risk", "M3 5h18v14H3zM3 10h18M7 15h3", 0.659, 0.61);
  scoreCard(
    "fraud-result",
    "Fraud triage",
    "M12 2l8 3v6q0 6-8 11-8-5-8-11V5zM8 11l3 3 5-5",
    0.97,
    0.889,
  );
  $("credit-sample").textContent =
    num(D.credit.summary.n) + " accounts grouped by six-month default probability";
  logHist("overview-pd", "overview-pd", D.credit.hist, { height: 227 });
  const series = D.fraud.map((d, i) => ({
    name: d.label,
    color: SERIES[i],
    pts: d.concentration,
    area: i === 1,
    xLabel: (v) => "Top " + pct(v, 2) + " of payments",
  }));
  TABLES["overview-queue"] = {
    cols: ["Share reviewed", ...series.map((s) => s.name)],
    rows: series[0].pts.map(([x], i) => [pct(x, 2), ...series.map((s) => pct(s.pts[i][1], 2))]),
  };
  logLines("overview-queue", "overview-queue", series, {
    xlo: -4,
    xhi: 0,
    yMax: 1,
    yFmt: (v) => pct(v, 0),
    xTitle: "Share reviewed (log scale)",
    height: 195,
    marks: [{ x: 0.005, label: "0.5% budget" }],
  });
  $("overview-legend").innerHTML = series
    .map((s) => '<span><i style="background:var(' + s.color + ')"></i>' + esc(s.name) + "</span>")
    .join("");
}

const pages = {
  overview: ["Competition results", "Gulf Bank Datathon 2026", renderOverview],
  credit: ["Credit early warning", "Synthetic demo  /  Six-month risk", renderCredit],
  fraud: ["Fraud triage", "Synthetic demo  /  Review priority", renderFraud],
};
const tabs = [...document.querySelectorAll("[data-tab]")];
const panels = [...document.querySelectorAll("[data-view]")];
const theme = $("btn-theme");

function render() {
  if (!D?.synthetic) {
    document.querySelector("main").textContent =
      "Demo data missing. Run python dashboard/build_data.py and refresh.";
    return;
  }
  const key = tabs.find((t) => t.dataset.tab === location.hash.slice(1))?.dataset.tab || "overview";
  for (const tab of tabs) {
    const active = tab.dataset.tab === key;
    tab.setAttribute("aria-selected", active);
    tab.tabIndex = active ? 0 : -1;
  }
  panels.forEach((p) => p.classList.toggle("active", p.dataset.view === key));
  $("page-title").textContent = pages[key][0];
  $("subtitle").textContent = pages[key][1];
  $("pick-wrap").hidden = key !== "fraud";
  $("event-info").hidden = key !== "overview";
  theme.setAttribute("aria-pressed", document.documentElement.dataset.theme === "dark");
  pages[key][2]();
  document.querySelectorAll(".active [data-table]").forEach((button) => {
    const title = button.closest(".card").querySelector("h2").textContent;
    button.setAttribute("aria-label", button.textContent + " · " + title);
  });
  hideTip();
}

tabs.forEach((tab, i) => {
  const panel = panels[i];
  panel.id = "panel-" + tab.dataset.tab;
  panel.setAttribute("role", "tabpanel");
  panel.setAttribute("aria-labelledby", tab.id);
  tab.setAttribute("aria-controls", panel.id);
  tab.onclick = () => {
    location.hash = tab.dataset.tab;
  };
  tab.onkeydown = (e) => {
    const index = { ArrowLeft: (i + 2) % 3, ArrowRight: (i + 1) % 3, Home: 0, End: 2 }[e.key];
    if (index === undefined) return;
    e.preventDefault();
    tabs[index].focus();
    tabs[index].click();
  };
});
theme.onclick = () => {
  const root = document.documentElement;
  root.dataset.theme = root.dataset.theme === "dark" ? "light" : "dark";
  try {
    localStorage.setItem("byteme-theme", root.dataset.theme);
  } catch {}
  render();
};
try {
  document.documentElement.dataset.theme = localStorage.getItem("byteme-theme") || "light";
} catch {}
let resize;
addEventListener("resize", () => {
  clearTimeout(resize);
  resize = setTimeout(render, 100);
});
addEventListener("hashchange", () => {
  render();
  scrollTo(0, 0);
});
render();
