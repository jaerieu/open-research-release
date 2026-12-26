/* Gyeol — Progressive Enhancement Script (Zero-Inline, CSP script-src 'self') */
(function () {
  "use strict";

  const dataEl = document.getElementById("site-data");
  const GDATA = dataEl ? JSON.parse(dataEl.textContent) : {};

  function getLang() {
    const params = new URLSearchParams(window.location.search);
    const q = params.get("lang");
    if (q === "ko" || q === "en") return q;
    try {
      const saved = window.localStorage.getItem("gyeol_lang");
      if (saved === "ko" || saved === "en") return saved;
    } catch (_) {}
    return "ko";
  }

  function setLang(lang) {
    document.documentElement.dataset.lang = lang;
    document.documentElement.lang = lang;
    document.querySelectorAll(".lang-switch button[data-set-lang]").forEach((btn) => {
      btn.setAttribute("aria-pressed", btn.dataset.setLang === lang ? "true" : "false");
    });
    try { window.localStorage.setItem("gyeol_lang", lang); } catch (_) {}
    renderDep();
    renderAbstain();
    renderE13();
  }

  document.querySelectorAll(".lang-switch button[data-set-lang]").forEach((btn) => {
    btn.addEventListener("click", () => setLang(btn.dataset.setLang));
  });

  function svgEl(tag, attrs, text) {
    const el = document.createElementNS("http://www.w3.org/2000/svg", tag);
    for (const [k, v] of Object.entries(attrs || {})) el.setAttribute(k, String(v));
    if (text !== undefined) el.textContent = text;
    return el;
  }

  // ------------------------------------------------------------
  // Figure 1: Premise-Revision Propagation Simulator (Exact unit scale M_USD <-> K_USD)
  // ------------------------------------------------------------
  const BASE_A_M = 773.15;
  const BASE_RATIO = 0.15;
  const BASE_C = 420;
  let simRevised = false;

  function renderDep() {
    const svg = document.getElementById("depSvg");
    const out = document.getElementById("depOut");
    const aEl = document.getElementById("pA");
    const uEl = document.getElementById("pU");
    if (!svg || !out || !aEl || !uEl) return;
    const lang = document.documentElement.dataset.lang || "ko";
    const rawA = Number(aEl.value);
    const a = Number.isFinite(rawA) && rawA > 0 ? rawA : BASE_A_M;
    const u = uEl.value === "K_USD" ? "K_USD" : "M_USD";
    const aInM = u === "K_USD" ? a / 1000 : a;
    const changed = simRevised || Math.abs(aInM - BASE_A_M) > 1e-9 || u !== "M_USD";
    const bVal = a * BASE_RATIO;
    const bInM = aInM * BASE_RATIO;
    const b0 = BASE_A_M * BASE_RATIO;
    const fmt = (v) => v.toLocaleString("en-US", { maximumFractionDigits: 4 });

    svg.textContent = "";
    // Propagated edge A -> B
    svg.appendChild(svgEl("line", {
      x1: 145, y1: 50, x2: 265, y2: 50,
      class: changed ? "edge-prop" : "edge-idle"
    }));
    // Retracted edge A -> B0 (drawn ONLY after revision!)
    if (changed) {
      svg.appendChild(svgEl("line", {
        x1: 145, y1: 58, x2: 265, y2: 120,
        class: "edge-retract"
      }));
      svg.appendChild(svgEl("rect", { x: 265, y: 98, width: 170, height: 44, class: "node-ret" }));
      svg.appendChild(svgEl("text", { x: 350, y: 117, "text-anchor": "middle", "font-size": 11 },
        lang === "ko" ? "B₀ 철회됨 (retracted)" : "B₀ retracted"));
      svg.appendChild(svgEl("text", { x: 350, y: 133, "text-anchor": "middle", "font-size": 10.5, class: "muted-txt" },
        fmt(b0) + " M_USD"));
    }
    // Independent edge C -> D(C) (double line aesthetic)
    svg.appendChild(svgEl("line", { x1: 145, y1: 186, x2: 265, y2: 186, class: "edge-inv" }));
    svg.appendChild(svgEl("line", { x1: 145, y1: 192, x2: 265, y2: 192, class: "edge-inv" }));

    // Nodes
    svg.appendChild(svgEl("rect", { x: 10, y: 26, width: 135, height: 48, class: changed ? "node-prop" : "node-bg" }));
    svg.appendChild(svgEl("text", { x: 77, y: 46, "text-anchor": "middle", "font-size": 11, "font-weight": 600 }, "A (Premise)"));
    svg.appendChild(svgEl("text", { x: 77, y: 63, "text-anchor": "middle", "font-size": 11 }, fmt(a) + " " + u));

    svg.appendChild(svgEl("rect", { x: 265, y: 26, width: 170, height: 48, class: changed ? "node-prop" : "node-bg" }));
    svg.appendChild(svgEl("text", { x: 350, y: 46, "text-anchor": "middle", "font-size": 11, "font-weight": 600 },
      changed ? (lang === "ko" ? "B₁ 갱신됨 (0.15×A)" : "B₁ updated (0.15×A)") : "B₀ (0.15×A)"));
    svg.appendChild(svgEl("text", { x: 350, y: 63, "text-anchor": "middle", "font-size": 11 }, fmt(bVal) + " " + u));

    svg.appendChild(svgEl("rect", { x: 10, y: 165, width: 135, height: 48, class: "node-inv" }));
    svg.appendChild(svgEl("text", { x: 77, y: 185, "text-anchor": "middle", "font-size": 11, "font-weight": 600 }, "C (Independent)"));
    svg.appendChild(svgEl("text", { x: 77, y: 202, "text-anchor": "middle", "font-size": 11 }, BASE_C + " staff"));

    svg.appendChild(svgEl("rect", { x: 265, y: 165, width: 170, height: 48, class: "node-inv" }));
    svg.appendChild(svgEl("text", { x: 350, y: 185, "text-anchor": "middle", "font-size": 11, "font-weight": 600 },
      lang === "ko" ? "D(C) 보존 ✓" : "D(C) invariant ✓"));
    svg.appendChild(svgEl("text", { x: 350, y: 202, "text-anchor": "middle", "font-size": 11 }, BASE_C + " staff"));

    out.textContent = "";
    const lines = lang === "ko"
      ? [
          "전제 A: " + fmt(a) + " " + u + " (= " + fmt(aInM) + " M_USD)" + (changed ? " [수정됨]" : " [초기값]"),
          "종속 B (15%): " + fmt(bVal) + " " + u + " (= " + fmt(bInM) + " M_USD)" + (changed ? " → 전파 완료" : ""),
          "이전 B₀: " + fmt(b0) + " M_USD → " + (changed ? "철회됨(점선 간선)" : "유지"),
          "독립 C · D(C): " + BASE_C + " staff → 불변 ✓",
        ]
      : [
          "Premise A: " + fmt(a) + " " + u + " (= " + fmt(aInM) + " M_USD)" + (changed ? " [REVISED]" : " [INITIAL]"),
          "Dependent B (15%): " + fmt(bVal) + " " + u + " (= " + fmt(bInM) + " M_USD)" + (changed ? " → PROPAGATED" : ""),
          "Prior B₀: " + fmt(b0) + " M_USD → " + (changed ? "RETRACTED (dashed edge)" : "ACTIVE"),
          "Independent C & D(C): " + BASE_C + " staff → INVARIANT ✓",
        ];
    for (const ln of lines) {
      const d = document.createElement("div");
      d.textContent = ln;
      out.appendChild(d);
    }
  }

  const pA = document.getElementById("pA");
  const pU = document.getElementById("pU");
  const pRevise = document.getElementById("pRevise");
  const pReset = document.getElementById("pReset");
  if (pA) pA.addEventListener("input", () => { simRevised = false; renderDep(); });
  if (pU) pU.addEventListener("change", () => {
    // Exact unit conversion: M_USD <-> K_USD by ×1000
    const cur = Number(pA.value);
    if (Number.isFinite(cur)) {
      if (pU.value === "K_USD") pA.value = String(Math.round(cur * 100000) / 100);
      else pA.value = String(cur / 1000);
    }
    simRevised = true;
    renderDep();
  });
  if (pRevise) pRevise.addEventListener("click", () => {
    const valM = Number((BASE_A_M * 1.2).toFixed(2));
    pU.value = "K_USD";
    pA.value = String(Math.round(valM * 1000));
    simRevised = true;
    renderDep();
  });
  if (pReset) pReset.addEventListener("click", () => {
    pU.value = "M_USD";
    pA.value = String(BASE_A_M);
    simRevised = false;
    renderDep();
  });

  // ------------------------------------------------------------
  // Figure 4: Exact BigInt Hypergeometric Abstention-vs-Correction Explorer (N=96, E=20, m=8)
  // ------------------------------------------------------------
  function gcd(a, b) {
    a = a < 0n ? -a : a;
    b = b < 0n ? -b : b;
    while (b !== 0n) { const t = a % b; a = b; b = t; }
    return a;
  }
  function comb(n, k) {
    if (k < 0 || k > n) return 0n;
    k = Math.min(k, n - k);
    let num = 1n, den = 1n;
    for (let i = 1; i <= k; i++) {
      num *= BigInt(n - k + i);
      den *= BigInt(i);
    }
    return num / den;
  }

  function renderAbstain() {
    const slider = document.getElementById("abK");
    const valEl = document.getElementById("abVal");
    const out = document.getElementById("abOut");
    const svg = document.getElementById("abSvg");
    if (!slider || !valEl || !out || !svg) return;
    const lang = document.documentElement.dataset.lang || "ko";
    const N = 96, E = 20, M = 8, C0 = N - E; // 76 correct
    const k = Math.max(0, Math.min(M, parseInt(slider.value, 10) || 0));
    valEl.textContent = String(k);

    const denom = comb(N, M);
    const probs = [];
    for (let i = 0; i <= M; i++) {
      const num = comb(E, i) * comb(C0, M - i);
      const p = Number(num) / Number(denom);
      probs.push({ i, num, p });
    }
    const cur = probs[k];
    const g = gcd(cur.num, denom);
    const redNum = cur.num / g;
    const redDen = denom / g;
    const tailNum = probs.slice(k).reduce((s, r) => s + r.num, 0n);
    const tailP = Number(tailNum) / Number(denom);

    const answered = N - M; // 88
    const answeredCorrect = C0 - (M - k);
    const condAcc = (answeredCorrect / answered) * 100;
    const fullAcc = (C0 / N) * 100;

    slider.setAttribute("aria-valuetext",
      lang === "ko"
        ? k + "개 오류 기권, 조건부 정답률 " + condAcc.toFixed(2) + "%, P(X=" + k + ")=" + cur.p.toExponential(2)
        : k + " errors abstained, conditional accuracy " + condAcc.toFixed(2) + "%, P(X=" + k + ")=" + cur.p.toExponential(2)
    );

    out.textContent = "";
    const lines = lang === "ko"
      ? [
          "응답 문항: " + answered + " / " + N + " (기권 " + M + "건 중 오류 " + k + "건 · 정답 " + (M - k) + "건)",
          "조건부 정답률: " + answeredCorrect + "/" + answered + " = " + condAcc.toFixed(2) + "% (전체 기준선 76/96 = " + fullAcc.toFixed(2) + "%)",
          "실제 오류 교정(genuine corrections): 0",
          "초기하 확률 P(X=" + k + ") = " + redNum.toString() + "/" + redDen.toString() + " ≈ " + cur.p.toExponential(3),
          "상측 꼬리 확률 P(X≥" + k + ") ≈ " + tailP.toExponential(3),
        ]
      : [
          "Answered: " + answered + " / " + N + " (" + k + " errors & " + (M - k) + " correct abstained)",
          "Conditional accuracy: " + answeredCorrect + "/" + answered + " = " + condAcc.toFixed(2) + "% (baseline 76/96 = " + fullAcc.toFixed(2) + "%)",
          "Genuine error corrections: 0",
          "Exact hypergeometric P(X=" + k + ") = " + redNum.toString() + "/" + redDen.toString() + " ≈ " + cur.p.toExponential(3),
          "Upper tail P(X≥" + k + ") ≈ " + tailP.toExponential(3),
        ];
    for (const ln of lines) {
      const d = document.createElement("div");
      d.textContent = ln;
      out.appendChild(d);
    }

    // Log10 PMF bar chart (from 1e-7 to 1)
    svg.textContent = "";
    const W = 520, H = 170, padL = 48, padR = 14, padT = 18, padB = 34;
    const plotW = W - padL - padR;
    const plotH = H - padT - padB;
    const minLog = -7, maxLog = 0;

    for (const lg of [-6, -4, -2, 0]) {
      const y = padT + ((maxLog - lg) / (maxLog - minLog)) * plotH;
      svg.appendChild(svgEl("line", { x1: padL, y1: y, x2: W - padR, y2: y, stroke: "#C5CAD6", "stroke-width": 0.7, "stroke-dasharray": "2 3" }));
      svg.appendChild(svgEl("text", { x: padL - 6, y: y + 3, "text-anchor": "end", "font-size": 9.5, class: "muted-txt" }, "10^" + lg));
    }
    svg.appendChild(svgEl("line", { x1: padL, y1: padT + plotH, x2: W - padR, y2: padT + plotH, class: "axis-line" }));

    const bw = plotW / (M + 1);
    for (const r of probs) {
      const lg = Math.max(minLog, Math.log10(Math.max(r.p, 1e-12)));
      const h = ((lg - minLog) / (maxLog - minLog)) * plotH;
      const x = padL + r.i * bw + bw * 0.16;
      const y = padT + plotH - h;
      const isSel = r.i === k;
      svg.appendChild(svgEl("rect", {
        x, y, width: bw * 0.68, height: h,
        class: isSel ? (r.i === 8 ? "bar-ref" : "bar-accent") : "bar-muted",
        opacity: isSel ? 1 : 0.45
      }));
      svg.appendChild(svgEl("text", { x: x + bw * 0.34, y: padT + plotH + 14, "text-anchor": "middle", "font-size": 10 }, String(r.i)));
      if (isSel) {
        svg.appendChild(svgEl("text", { x: x + bw * 0.34, y: Math.max(11, y - 4), "text-anchor": "middle", "font-size": 9, "font-weight": 600 },
          r.p < 1e-3 ? r.p.toExponential(1) : r.p.toFixed(3)));
      }
    }
    svg.appendChild(svgEl("text", { x: padL + plotW / 2, y: H - 5, "text-anchor": "middle", "font-size": 10, class: "muted-txt" },
      lang === "ko" ? "기권 8건 중 기준 오류(X) 개수 k" : "Number of baseline errors (X) among 8 abstentions"));
  }

  const abK = document.getElementById("abK");
  if (abK) abK.addEventListener("input", renderAbstain);

  // ------------------------------------------------------------
  // Figure 5: Apart Epistemics E13 6x4 Matrix
  // ------------------------------------------------------------
  let selectedCellKey = null;

  function renderE13() {
    const grid = document.getElementById("e13Grid");
    const metricEl = document.getElementById("e13Metric");
    const fmtEl = document.getElementById("e13Fmt");
    const detailEl = document.getElementById("e13Detail");
    if (!grid || !GDATA.cells) return;
    const lang = document.documentElement.dataset.lang || "ko";
    const metric = metricEl ? metricEl.value : "L";
    const hlFmt = fmtEl ? fmtEl.value : "";

    const models = [...new Set(GDATA.cells.map((c) => c.model))];
    const formats = ["json", "jsonchain", "lon", "natural"];
    const map = {};
    for (const c of GDATA.cells) map[c.model + "|" + c.format] = c;

    grid.textContent = "";
    const corner = document.createElement("div");
    corner.className = "e13-hdr left";
    corner.textContent = lang === "ko" ? "모델" : "Model";
    grid.appendChild(corner);
    for (const f of formats) {
      const h = document.createElement("div");
      h.className = "e13-hdr";
      h.textContent = f;
      grid.appendChild(h);
    }

    for (const m of models) {
      const rl = document.createElement("div");
      rl.className = "e13-rowlbl";
      rl.textContent = m;
      grid.appendChild(rl);
      for (const f of formats) {
        const key = m + "|" + f;
        const c = map[key];
        const btn = document.createElement("button");
        btn.type = "button";
        btn.className = "e13-cell"
          + (c && c.broken > 0 ? " inc" : "")
          + (hlFmt && hlFmt !== f ? " dim" : "")
          + (selectedCellKey === key ? " sel" : "");
        if (c) {
          const val = Number(c[metric]);
          const top = document.createElement("div");
          top.textContent = Number.isFinite(val) ? val.toFixed(3) : "—";
          const sub = document.createElement("div");
          sub.className = "muted";
          sub.textContent = c.complete + "/" + c.settled;
          btn.appendChild(top);
          btn.appendChild(sub);
          btn.addEventListener("click", () => {
            selectedCellKey = key;
            renderE13();
          });
        }
        grid.appendChild(btn);
      }
    }

    if (detailEl) {
      const c = selectedCellKey ? map[selectedCellKey] : null;
      if (!c) {
        detailEl.textContent = lang === "ko"
          ? "셀을 클릭하면 L · L_strict · V · readerCur · 완료/중단 건수를 표시합니다."
          : "Click any cell to inspect L, L_strict, V, readerCur, and complete/broken counts.";
      } else {
        detailEl.textContent = lang === "ko"
          ? c.model + " × " + c.format + " — 정산 " + c.settled + " · 완료 " + c.complete + " · 중단 " + c.broken
            + " | L=" + c.L.toFixed(6) + " · L_strict=" + c.L_strict.toFixed(6) + " · V=" + c.V.toFixed(4) + " · readerCur=" + c.readerCur.toFixed(4)
          : c.model + " × " + c.format + " — settled " + c.settled + " · complete " + c.complete + " · broken " + c.broken
            + " | L=" + c.L.toFixed(6) + " · L_strict=" + c.L_strict.toFixed(6) + " · V=" + c.V.toFixed(4) + " · readerCur=" + c.readerCur.toFixed(4);
      }
    }
  }

  const e13Metric = document.getElementById("e13Metric");
  const e13Fmt = document.getElementById("e13Fmt");
  if (e13Metric) e13Metric.addEventListener("change", renderE13);
  if (e13Fmt) e13Fmt.addEventListener("change", renderE13);

  // BibTeX copy
  const copyBtn = document.getElementById("copyBibtex");
  const bibPre = document.getElementById("bibtexText");
  const copyStatus = document.getElementById("copyStatus");
  if (copyBtn && bibPre) {
    copyBtn.addEventListener("click", async () => {
      try {
        await navigator.clipboard.writeText(bibPre.textContent);
        if (copyStatus) copyStatus.textContent = document.documentElement.dataset.lang === "ko" ? "복사됨" : "Copied";
      } catch (_) {
        if (copyStatus) copyStatus.textContent = "Select & copy";
      }
    });
  }

  setLang(getLang());
})();
