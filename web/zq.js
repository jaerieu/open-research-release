/* ZerothQuint — Progressive Enhancement Script (Zero-Inline, CSP script-src 'self') */
(function () {
  "use strict";

  const dataEl = document.getElementById("site-data");
  const DATA = dataEl ? JSON.parse(dataEl.textContent) : {};

  function getLang() {
    const params = new URLSearchParams(window.location.search);
    const q = params.get("lang");
    if (q === "ko" || q === "en") return q;
    try {
      const saved = window.localStorage.getItem("zq_lang");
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
    const qInput = document.getElementById("qClaim");
    if (qInput) {
      qInput.placeholder = lang === "ko"
        ? "ID / 프로젝트 / 키워드 검색 (예: CWC-08, TH-09, REFUTED)..."
        : "Search ID / project / keyword (e.g. CWC-08, TH-09, REFUTED)...";
    }
    try { window.localStorage.setItem("zq_lang", lang); } catch (_) {}
    calcQudit();
    drawPixel(lastPixelForceZero);
    filterClaims();
  }

  document.querySelectorAll(".lang-switch button[data-set-lang]").forEach((btn) => {
    btn.addEventListener("click", () => setLang(btn.dataset.setLang));
  });

  // Claim Ledger filtering (operates on server-rendered rows — works even if JS disabled)
  const qClaim = document.getElementById("qClaim");
  const fProj = document.getElementById("fProj");
  const fStat = document.getElementById("fStat");
  const claimCount = document.getElementById("claimCount");
  const claimRows = Array.from(document.querySelectorAll("#claimTbody tr"));

  function filterClaims() {
    if (!claimRows.length) return;
    const q = qClaim ? qClaim.value.trim().toLowerCase() : "";
    const fp = fProj ? fProj.value : "";
    const fs = fStat ? fStat.value : "";
    let shown = 0;
    for (const tr of claimRows) {
      const okP = !fp || tr.dataset.proj === fp;
      const okS = !fs || tr.dataset.status === fs;
      const okQ = !q || (tr.dataset.search || "").includes(q);
      const vis = okP && okS && okQ;
      tr.classList.toggle("row-hidden", !vis);
      if (vis) shown++;
    }
    if (claimCount) {
      claimCount.textContent = shown + " / " + claimRows.length;
    }
  }
  if (qClaim) qClaim.addEventListener("input", filterClaims);
  if (fProj) fProj.addEventListener("change", filterClaims);
  if (fStat) fStat.addEventListener("change", filterClaims);

  // Qudit State-Space Calculator (relabeled to log2 bit-dimension, never "qubits")
  function calcQudit() {
    const out = document.getElementById("quditOut");
    const dEl = document.getElementById("qD");
    const nEl = document.getElementById("qN");
    if (!out || !dEl || !nEl) return;
    const lang = document.documentElement.dataset.lang || "ko";
    const d = Math.max(2, Math.min(1000, parseInt(dEl.value || "7", 10) || 7));
    const n = Math.max(1, Math.min(10000000, parseInt(nEl.value || "100000", 10) || 100000));
    const binBits = n * Math.ceil(Math.log2(d));
    const logDim = n * Math.log2(d);
    const lblBits = lang === "ko" ? "이진 레지스터 비트 N⌈log₂d⌉" : "Binary register bits N⌈log₂d⌉";
    const lblDim = lang === "ko" ? "log₂(d^N) 비트 차원" : "log₂(d^N) bit-dimension";
    const lblSpace = lang === "ko" ? "상태공간 크기 d^N" : "State-space size d^N";
    out.textContent = "";
    const items = [
      [binBits.toLocaleString("en-US"), lblBits],
      [logDim.toLocaleString("en-US", { maximumFractionDigits: 2 }), lblDim],
      [d + "^" + n.toLocaleString("en-US"), lblSpace],
    ];
    for (const [val, lbl] of items) {
      const box = document.createElement("div");
      const v = document.createElement("div");
      v.className = "val";
      v.textContent = val;
      const l = document.createElement("div");
      l.className = "lbl";
      l.textContent = lbl;
      box.appendChild(v);
      box.appendChild(l);
      out.appendChild(box);
    }
  }
  const qD = document.getElementById("qD");
  const qN = document.getElementById("qN");
  if (qD) qD.addEventListener("input", calcQudit);
  if (qN) qN.addEventListener("input", calcQudit);
  const p7 = document.getElementById("qPreset7");
  if (p7) p7.addEventListener("click", () => { qD.value = "7"; qN.value = "100000"; calcQudit(); });
  const p3 = document.getElementById("qPreset3");
  if (p3) p3.addEventListener("click", () => { qD.value = "3"; qN.value = "14"; calcQudit(); });

  // Qudit Pixel Root-of-Unity Geometric Sum (analytic m % d cancellation + numerical residual)
  let lastPixelForceZero = false;
  function svgEl(tag, attrs) {
    const el = document.createElementNS("http://www.w3.org/2000/svg", tag);
    for (const [k, v] of Object.entries(attrs)) el.setAttribute(k, String(v));
    return el;
  }

  function drawPixel(forceZero) {
    lastPixelForceZero = Boolean(forceZero);
    const svg = document.getElementById("pxSvg");
    const info = document.getElementById("pxInfo");
    const dEl = document.getElementById("pxD");
    const mEl = document.getElementById("pxM");
    if (!svg || !info || !dEl || !mEl) return;
    const lang = document.documentElement.dataset.lang || "ko";
    const d = Math.max(2, Math.min(32, parseInt(dEl.value || "5", 10) || 5));
    const m = Math.max(0, Math.min(64, parseInt(mEl.value || "1", 10) || 0));

    svg.textContent = "";
    svg.appendChild(svgEl("circle", { cx: 0, cy: 0, r: 80, fill: "none", stroke: "#B8B2A4", "stroke-width": 1.2 }));
    svg.appendChild(svgEl("line", { x1: -92, y1: 0, x2: 92, y2: 0, stroke: "#CFC8B6", "stroke-width": 0.8 }));
    svg.appendChild(svgEl("line", { x1: 0, y1: -92, x2: 0, y2: 92, stroke: "#CFC8B6", "stroke-width": 0.8 }));

    let re = 0;
    let im = 0;
    const pts = [];
    if (forceZero) {
      re = 1; im = 0;
      pts.push([1, 0]);
    } else {
      for (let k = 0; k < d; k++) {
        const ang = (2 * Math.PI * k * m) / d;
        const x = Math.cos(ang);
        const y = Math.sin(ang);
        re += x;
        im += y;
        pts.push([x, y]);
      }
    }
    for (const [x, y] of pts) {
      const cx = (x * 80).toFixed(2);
      const cy = (-y * 80).toFixed(2);
      svg.appendChild(svgEl("line", {
        x1: 0, y1: 0, x2: cx, y2: cy,
        stroke: forceZero ? "#8E1B1B" : "#0F5A4F",
        "stroke-width": 1.8, opacity: 0.85
      }));
      svg.appendChild(svgEl("circle", {
        cx, cy, r: 3.2,
        fill: forceZero ? "#8E1B1B" : "#0F5A4F"
      }));
    }
    const mag = Math.hypot(re, im);
    const exactCancel = !forceZero && (m % d !== 0);
    info.textContent = "";
    const lines = forceZero
      ? (lang === "ko"
          ? [
              "w = ζ(s) = 0",
              "해석적 합: ∑_{k=0}^{d-1} 0^k = 1 (영점 아님)",
              "정규화 0번 확률: 1/" + d + " = " + (1 / d).toFixed(6),
              "결론: ζ(s)=0에서는 소거되지 않습니다.",
            ]
          : [
              "w = ζ(s) = 0",
              "Analytic sum: ∑_{k=0}^{d-1} 0^k = 1 (no cancellation)",
              "Normalized index-0 prob: 1/" + d + " = " + (1 / d).toFixed(6),
              "Conclusion: ζ(s)=0 never cancels the sum.",
            ])
      : (lang === "ko"
          ? [
              "w = exp(2πi·" + m + "/" + d + ")",
              "해석적 판정: " + (exactCancel ? "m mod d ≠ 0 → 정확 소거 (= 0)" : "m mod d = 0 → 비소거 (= " + d + ")"),
              "부동소수점 잔차 |∑w^k|: " + mag.toExponential(3),
              "데이터셋: " + DATA.pixel.rows + "행 · " + DATA.pixel.distinct_coordinates + " 고유좌표 · 최대 잔차 " + DATA.pixel.max_abs_residual.toExponential(3),
            ]
          : [
              "w = exp(2πi·" + m + "/" + d + ")",
              "Analytic test: " + (exactCancel ? "m mod d ≠ 0 → exact cancellation (= 0)" : "m mod d = 0 → non-zero (= " + d + ")"),
              "Float residual |∑w^k|: " + mag.toExponential(3),
              "Dataset: " + DATA.pixel.rows + " rows · " + DATA.pixel.distinct_coordinates + " coords · max res " + DATA.pixel.max_abs_residual.toExponential(3),
            ]);
    for (const ln of lines) {
      const div = document.createElement("div");
      div.textContent = ln;
      info.appendChild(div);
    }
  }
  const pxD = document.getElementById("pxD");
  const pxM = document.getElementById("pxM");
  const pxZero = document.getElementById("pxZero");
  if (pxD) pxD.addEventListener("input", () => drawPixel(false));
  if (pxM) pxM.addEventListener("input", () => drawPixel(false));
  if (pxZero) pxZero.addEventListener("click", () => drawPixel(true));

  // BibTeX copy button (CSP-safe)
  const copyBtn = document.getElementById("copyBibtex");
  const bibPre = document.getElementById("bibtexText");
  const copyStatus = document.getElementById("copyStatus");
  if (copyBtn && bibPre) {
    copyBtn.addEventListener("click", async () => {
      try {
        await navigator.clipboard.writeText(bibPre.textContent);
        if (copyStatus) {
          copyStatus.textContent = (document.documentElement.dataset.lang === "ko") ? "복사됨" : "Copied";
        }
      } catch (_) {
        if (copyStatus) copyStatus.textContent = "Select & copy";
      }
    });
  }

  setLang(getLang());
})();
