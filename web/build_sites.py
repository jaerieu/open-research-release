#!/usr/bin/env python3
"""Static dual-site generator for zerothquint.dev and gyeol.link (Open Research Release v1.0.0).

Zero external fonts, zero third-party scripts, zero tracking, zero paid APIs.
Reads only public JSON/data files from the release root and writes static assets
for both Cloudflare Workers (`zerothquint-verifier` and `gyeol-lon-site`).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
from pathlib import Path


def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def write_file(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8", newline="\n")


def load_public_data(root: Path) -> dict:
    return {
        "index": json.loads((root / "RESEARCH_INDEX.json").read_text(encoding="utf-8")),
        "ledger": json.loads((root / "CLAIM_LEDGER.json").read_text(encoding="utf-8")),
        "validation": json.loads((root / "VALIDATION_MANIFEST.json").read_text(encoding="utf-8")),
        "data": json.loads((root / "DATA_MANIFEST.json").read_text(encoding="utf-8")),
        "env": json.loads((root / "ENVIRONMENT.json").read_text(encoding="utf-8")),
        "e13_cells": json.loads((root / "epistemics/cells.json").read_text(encoding="utf-8")),
        "gyeol_sel": json.loads((root / "gyeol-web/selection.json").read_text(encoding="utf-8")),
        "codes_full": json.loads((root / "codes/full-results.json").read_text(encoding="utf-8")),
        "zq_res": json.loads((root / "zq-engine/results.json").read_text(encoding="utf-8")),
        "w4_replay": json.loads((root / "theta/w4/replay.json").read_text(encoding="utf-8")),
        "ccz_res": json.loads((root / "ccz/results.json").read_text(encoding="utf-8")),
    }


def build_zq_html(d: dict) -> str:
    payload = {
        "projects": d["index"]["projects"],
        "claims": d["ledger"]["claims"],
        "codes": {
            "total_words": 565722720,
            "histogram": [0, 18, 210, 730, 1857, 3650, 6882],
            "density_646H": "7,776,944 / 335,081,328 (2.321%)",
            "density_527": "2,662,590 / 166,686,411 (1.597%)",
            "sha256": "22ced02b62492b6e295ca080155efa2edcdb8a090dc1aabea841c5e65173ce91",
        },
        "zq": {
            "total_cases": 112,
            "win_total": 80,
            "win_speed": 31,
            "win_no_comparator": 47,
            "win_other": 2,
            "comparable": 62,
            "exec_faster": 34,
            "full_time_faster": 29,
            "speed_and_full": 22,
            "clifford_50k_exec_x": 38.944,
            "clifford_50k_full_x": 2.606,
            "q3_zq_sdk_bpw": 3.25,
            "q3_zq_ggml_bpw": 3.5625,
            "q3_zq_gws": 7.243,
            "q3_k_gws": 8.214,
            "ggml_blocks": 612,
        },
        "theta": {
            "main_pytest": 40,
            "v292_pytest": 51,
            "lean436_theorems": 66,
            "lean436_negations": 16,
            "lean437_files": 28,
            "physlib_upstream": "98/98",
            "physlib_author_bridges": "0/3 (v2.9.5 5a77dced unrecovered)",
            "w4_chi2_lcdm": 10.283725,
            "w4_chi2_coupled": 10.155143,
            "w4_chi2_uncoupled": 10.100213,
            "w4_max_r_hat": 1.01002,
            "w4_r_hat_pass": False,
        },
        "ccz": {
            "nominal_overlap": 0.999983146,
            "nominal_leakage": 0.00001236,
            "pert_minus_1pct": {"overlap": 0.99982, "leakage": 0.00017, "pass": False},
            "pert_plus_1pct": {"overlap": 0.99981, "leakage": 0.00018, "pass": False},
        },
        "pixel": {
            "rows": 515,
            "distinct_coords": 513,
            "max_residual": 1.045e-11,
        },
    }
    data_json = json.dumps(payload, ensure_ascii=False).replace("</", "<\\/")
    return f"""<!doctype html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Crect width='32' height='32' rx='8' fill='%2300665B'/%3E%3Ctext x='16' y='22' text-anchor='middle' font-family='monospace' font-size='16' font-weight='700' fill='%23fff'%3EZQ%3C/text%3E%3C/svg%3E">
<title>ZerothQuint · Open Research Release v1.0.0</title>
<meta name="description" content="Open Research Release v1.0.0 — 14 bundles, 90 scoped claims (including 14 refutations), interactive offline verifiers, and AI-readable manifests.">
<style>
:root{{--bg:#F6F7F2;--panel:#FFFFFF;--ink:#102C30;--muted:#466064;--accent:#00665B;--accent-soft:#E4F1EE;--border:#D4DDD9;--refuted:#A62626;--refuted-bg:#FDF0F0;--warn:#8A5A00;--warn-bg:#FCF6E8;--ok:#0E6B45;--ok-bg:#E8F6EE;--mono:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;--sans:system-ui,-apple-system,"Noto Sans KR","Apple SD Gothic Neo",sans-serif}}
*{{box-sizing:border-box}}
body{{margin:0;background:var(--bg);color:var(--ink);font-family:var(--sans);line-height:1.6}}
.wrap{{max-width:1200px;margin:0 auto;padding:0 16px 64px}}
header{{position:sticky;top:0;z-index:20;background:rgba(246,247,242,.95);backdrop-filter:blur(6px);border-bottom:1px solid var(--border)}}
.nav{{max-width:1200px;margin:0 auto;padding:12px 16px;display:flex;flex-wrap:wrap;gap:12px;align-items:center;justify-content:space-between}}
.brand{{display:flex;align-items:center;gap:10px;font-weight:700;text-decoration:none;color:var(--ink)}}
.badge-ver{{font-family:var(--mono);font-size:12px;padding:2px 8px;border-radius:999px;background:var(--accent-soft);color:var(--accent);border:1px solid #B8D9D3}}
.nav-links{{display:flex;flex-wrap:wrap;gap:12px;align-items:center;font-size:14px}}
.nav-links a{{color:var(--ink);text-decoration:none;padding:6px 8px;border-radius:6px}}
.nav-links a:hover{{background:var(--accent-soft);color:var(--accent)}}
.btn{{font-family:var(--sans);font-size:13px;font-weight:600;padding:8px 14px;border-radius:8px;border:1px solid var(--accent);background:var(--accent);color:#fff;cursor:pointer;min-height:40px}}
.btn.ghost{{background:transparent;color:var(--accent)}}
.hero{{padding:40px 0 24px;border-bottom:1px solid var(--border)}}
.hero h1{{margin:0 0 12px;font-size:clamp(24px,4vw,38px);line-height:1.2;max-width:24ch}}
.hero p{{margin:0 0 16px;max-width:68ch;color:var(--muted)}}
.callout{{background:var(--refuted-bg);border:1px solid #EAC7C7;border-left:4px solid var(--refuted);border-radius:10px;padding:16px 20px;margin:20px 0}}
.callout h2{{margin:0 0 8px;font-size:16px;color:var(--refuted)}}
.callout ul{{margin:0;padding-left:20px;font-size:14px}}
.grid{{display:grid;grid-template-columns:repeat(12,minmax(0,1fr));gap:16px;margin-top:24px}}
.card{{background:var(--panel);border:1px solid var(--border);border-radius:12px;padding:20px;min-width:0}}
.span-12{{grid-column:span 12;min-width:0}}
.span-6{{grid-column:span 6;min-width:0}}
.span-4{{grid-column:span 4;min-width:0}}
@media(max-width:900px){{.span-6,.span-4{{grid-column:span 12}}}}
h2.sec{{margin:40px 0 8px;font-size:22px;border-bottom:2px solid var(--accent);padding-bottom:6px;display:inline-block;max-width:100%}}
.sub{{color:var(--muted);font-size:14px;margin:0 0 16px;max-width:68ch}}
.kpi-row{{display:grid;grid-template-columns:repeat(auto-fit,minmax(140px,1fr));gap:12px;margin:16px 0}}
.kpi{{background:var(--bg);border:1px solid var(--border);border-radius:10px;padding:12px 14px;min-width:0;overflow-wrap:anywhere}}
.kpi .val{{font-family:var(--mono);font-size:22px;font-weight:700;font-variant-numeric:tabular-nums}}
.kpi .lbl{{font-size:12px;color:var(--muted)}}
.controls{{display:flex;flex-wrap:wrap;gap:10px;margin-bottom:14px;align-items:center}}
input,select{{font-family:var(--sans);font-size:14px;padding:8px 10px;border:1px solid var(--border);border-radius:8px;background:#fff;color:var(--ink);min-height:40px;max-width:100%}}
.table-wrap{{overflow-x:auto;-webkit-overflow-scrolling:touch;border:1px solid var(--border);border-radius:10px;max-width:100%}}
table{{width:100%;border-collapse:collapse;font-size:13px;background:#fff}}
th,td{{text-align:left;padding:10px 12px;border-bottom:1px solid var(--border);vertical-align:top}}
th{{background:#EEF2EF;font-weight:600;white-space:nowrap}}
.mono{{font-family:var(--mono);font-variant-numeric:tabular-nums;overflow-wrap:anywhere}}
.st{{display:inline-flex;align-items:center;gap:4px;font-family:var(--mono);font-size:11px;font-weight:700;padding:3px 8px;border-radius:999px;border:1px solid;white-space:nowrap}}
.st-VERIFIED,.st-REPRODUCED{{background:var(--ok-bg);color:var(--ok);border-color:#A8DFC1}}
.st-FORMALLY_PROVEN{{background:#E8F1FC;color:#1849A9;border-color:#B2CCFA}}
.st-REFUTED,.st-DEPRECATED{{background:var(--refuted-bg);color:var(--refuted);border-color:#E7B5B5}}
.st-PARTIALLY_VERIFIED,.st-UNVERIFIED,.st-HYPOTHESIS{{background:var(--warn-bg);color:var(--warn);border-color:#E5CE9A}}
.bar-row{{display:flex;align-items:center;gap:10px;margin:6px 0;font-family:var(--mono);font-size:13px}}
.bar-track{{flex:1;background:#E6ECE9;height:18px;border-radius:4px;overflow:hidden}}
.bar-fill{{height:100%;background:var(--accent)}}
.bar-fill.ref{{background:var(--refuted)}}
pre{{background:#102C30;color:#EEF4F2;padding:14px;border-radius:10px;overflow-x:auto;font-family:var(--mono);font-size:12px}}
details{{border:1px solid var(--border);border-radius:8px;padding:10px 14px;background:var(--bg);margin-top:10px}}
summary{{cursor:pointer;font-weight:600;font-size:14px}}
footer{{margin-top:48px;padding-top:24px;border-top:1px solid var(--border);font-size:13px;color:var(--muted)}}
</style>
</head>
<body>
<header>
  <nav class="nav" aria-label="Main navigation">
    <a class="brand" href="#top">
      <span>ZerothQuint · Open Research</span>
      <span class="badge-ver">v1.0.0</span>
    </a>
    <div class="nav-links">
      <a href="#claims" data-ko="90개 주장 원장" data-en="90-Claim Ledger">90개 주장 원장</a>
      <a href="#codes" data-ko="A(32,12,15)" data-en="A(32,12,15)">A(32,12,15)</a>
      <a href="#zq" data-ko="ZQ6T · Q3_ZQ" data-en="ZQ6T · Q3_ZQ">ZQ6T · Q3_ZQ</a>
      <a href="#theta" data-ko="0 = Θ · W4" data-en="0 = Θ · W4">0 = Θ · W4</a>
      <a href="#pixel" data-ko="Pixel · CCZ" data-en="Pixel · CCZ">Pixel · CCZ</a>
      <a href="#bundles" data-ko="14개 묶음" data-en="14 Bundles">14개 묶음</a>
      <a href="https://gyeol.link/">gyeol.link ↗</a>
      <button id="langBtn" class="btn ghost" type="button">EN / 한국어</button>
    </div>
  </nav>
</header>

<main id="top" class="wrap">
  <section class="hero">
    <h1 data-ko="검증 범위와 반례를 함께 공개하는 통합 연구 아카이브" data-en="Unified Open Research Archive with Bounded Claims &amp; Counterexamples">검증 범위와 반례를 함께 공개하는 통합 연구 아카이브</h1>
    <p data-ko="14개 연구 묶음과 90개 판정 문장을 오프라인 재현 코드·해시·한계와 함께 공개합니다. 반박된 주장 14건과 미검증 항목 15건을 성과보다 먼저 제시합니다." data-en="14 research bundles and 90 scoped claims published with offline verifiers, SHA-256 manifests, and explicit limitations. 14 refutations and 15 unverified items are surfaced before headline metrics.">14개 연구 묶음과 90개 판정 문장을 오프라인 재현 코드·해시·한계와 함께 공개합니다. 반박된 주장 14건과 미검증 항목 15건을 성과보다 먼저 제시합니다.</p>
    <div class="controls">
      <a class="btn" href="https://github.com/jaerieu/open-research-release/releases/tag/v1.0.0">GitHub Release v1.0.0 ↗</a>
      <a class="btn ghost" href="https://gyeol.link/" data-ko="Gyeol 전용 포털 (gyeol.link) ↗" data-en="Gyeol Portal (gyeol.link) ↗">Gyeol 전용 포털 (gyeol.link) ↗</a>
      <a class="btn ghost" href="/CLAIM_LEDGER.json">CLAIM_LEDGER.json</a>
      <a class="btn ghost" href="/llms.txt">llms.txt</a>
      <a class="btn ghost" href="/AGENTS.md">AGENTS.md</a>
    </div>

    <div class="callout" role="region" aria-label="Critical limitations and refutations">
      <h2 data-ko="먼저 읽어야 할 반례·한계 (Refutations &amp; Boundaries First)" data-en="Read First: Key Refutations &amp; Boundaries">먼저 읽어야 할 반례·한계 (Refutations &amp; Boundaries First)</h2>
      <ul>
        <li data-ko="✗ A(32,12,15) 전체 충돌 밀도는 646H 2.321% 대 527 1.597%로, 기존 646H 희소성 해석을 철회합니다. 0–6 제거 단일 교환 불가는 646H에 한정되며 전역 최적은 미해결입니다." data-en="✗ A(32,12,15) total conflict density is 2.321% (646H) vs 1.597% (527), retracting the earlier sparsity claim. Bounded 0–6 exchange impossibility applies only to 646H; global optimum remains open.">✗ A(32,12,15) 전체 충돌 밀도는 646H 2.321% 대 527 1.597%로, 기존 646H 희소성 해석을 철회합니다. 0–6 제거 단일 교환 불가는 646H에 한정되며 전역 최적은 미해결입니다.</li>
        <li data-ko="? 0 = Θ의 Physlib 저자 고유 브리지 3건은 원본 커밋 5a77dced 미회수로 0/3 미검증입니다. W4 BAO는 비결합 대조(χ²=10.100213)가 결합 후보(10.155143)보다 낮고 max R-hat=1.01002로 엄격 기준(<1.01) 미달입니다." data-en="? 0 = Θ author-specific Physlib bridges remain 0/3 unverified (commit 5a77dced unrecovered). W4 BAO uncoupled control (χ²=10.100213) beats coupled (10.155143) and max R-hat=1.01002 fails strict <1.01.">? 0 = Θ의 Physlib 저자 고유 브리지 3건은 원본 커밋 5a77dced 미회수로 0/3 미검증입니다. W4 BAO는 비결합 대조(χ²=10.100213)가 결합 후보(10.155143)보다 낮고 max R-hat=1.01002로 엄격 기준(&lt;1.01) 미달입니다.</li>
        <li data-ko="✗ ZQ6T 과거 WIN 80건 중 47건은 비교 상대가 없었습니다. Qutrit CCZ는 ±1% 진폭 오차에서 겹침≥0.9999 및 누설≤0.0001 조건이 모두 깨집니다. Qudit Pixel은 리만 가설 증명이 아닙니다." data-en="✗ 47 of 80 historical ZQ6T WINs had no external comparator. Qutrit CCZ fails overlap≥0.9999 and leakage≤0.0001 under ±1% amplitude error. Qudit Pixel is not an RH proof.">✗ ZQ6T 과거 WIN 80건 중 47건은 비교 상대가 없었습니다. Qutrit CCZ는 ±1% 진폭 오차에서 겹침≥0.9999 및 누설≤0.0001 조건이 모두 깨집니다. Qudit Pixel은 리만 가설 증명이 아닙니다.</li>
      </ul>
    </div>

    <div class="kpi-row">
      <div class="kpi"><div class="val">14</div><div class="lbl" data-ko="공개 연구 묶음" data-en="Public Bundles">공개 연구 묶음</div></div>
      <div class="kpi"><div class="val">90</div><div class="lbl" data-ko="판정 ID (검증 40 · 증명 2 · 재현 9)" data-en="Scoped Claims (40 Ver · 2 Prov · 9 Repr)">판정 ID (검증 40 · 증명 2 · 재현 9)</div></div>
      <div class="kpi"><div class="val">14</div><div class="lbl" data-ko="명시적 반박 (REFUTED)" data-en="Explicit Refutations">명시적 반박 (REFUTED)</div></div>
      <div class="kpi"><div class="val">15</div><div class="lbl" data-ko="미검증 (UNVERIFIED)" data-en="Unverified Items">미검증 (UNVERIFIED)</div></div>
      <div class="kpi"><div class="val">A$0</div><div class="lbl" data-ko="무료 정적 배포 · 로그인/추적 없음" data-en="Free Static · No Login/Tracking">무료 정적 배포 · 로그인/추적 없음</div></div>
    </div>
  </section>

  <!-- 1. 90-Claim Ledger Explorer -->
  <section id="claims">
    <h2 class="sec" data-ko="1. 90개 연구 주장 원장 탐색기" data-en="1. 90-Claim Ledger Explorer">1. 90개 연구 주장 원장 탐색기</h2>
    <p class="sub" data-ko="모든 주장은 텍스트와 기호로 상태를 표기합니다(✓ VERIFIED, ∀ FORMALLY_PROVEN, ↻ REPRODUCED, ◐ PARTIALLY_VERIFIED, ? UNVERIFIED, ◆ HYPOTHESIS, ✗ REFUTED, ↺ DEPRECATED)." data-en="Every claim uses text + distinct icon (never color alone): ✓ VERIFIED, ∀ FORMALLY_PROVEN, ↻ REPRODUCED, ◐ PARTIALLY_VERIFIED, ? UNVERIFIED, ◆ HYPOTHESIS, ✗ REFUTED, ↺ DEPRECATED.">모든 주장은 텍스트와 기호로 상태를 표기합니다(✓ VERIFIED, ∀ FORMALLY_PROVEN, ↻ REPRODUCED, ◐ PARTIALLY_VERIFIED, ? UNVERIFIED, ◆ HYPOTHESIS, ✗ REFUTED, ↺ DEPRECATED).</p>
    <div class="card">
      <div class="controls">
        <input id="qClaim" type="search" placeholder="Search ID / keyword (e.g. CWC-08, TH-09, TAI-02, REFUTED)..." aria-label="Search claims" style="flex:1;min-width:220px">
        <select id="fProj" aria-label="Filter by project"><option value="">All 14 Projects</option></select>
        <select id="fStat" aria-label="Filter by status">
          <option value="">All Statuses</option>
          <option value="REFUTED">✗ REFUTED (14)</option>
          <option value="UNVERIFIED">? UNVERIFIED (15)</option>
          <option value="VERIFIED">✓ VERIFIED (40)</option>
          <option value="FORMALLY_PROVEN">∀ FORMALLY_PROVEN (2)</option>
          <option value="REPRODUCED">↻ REPRODUCED (9)</option>
          <option value="PARTIALLY_VERIFIED">◐ PARTIALLY_VERIFIED (8)</option>
          <option value="HYPOTHESIS">◆ HYPOTHESIS (1)</option>
          <option value="DEPRECATED">↺ DEPRECATED (1)</option>
        </select>
        <span id="claimCount" class="mono" style="font-size:13px;color:var(--muted)">90 / 90</span>
      </div>
      <div class="table-wrap" style="max-height:460px;overflow-y:auto">
        <table>
          <thead><tr><th>ID</th><th>Project</th><th>Status</th><th data-ko="주장 및 범위" data-en="Statement &amp; Scope">주장 및 범위</th><th data-ko="한계" data-en="Limitations">한계</th></tr></thead>
          <tbody id="claimTbody"></tbody>
        </table>
      </div>
    </div>
  </section>

  <!-- 2. A(32,12,15) Conflict & Exchange Inspector -->
  <section id="codes">
    <h2 class="sec" data-ko="2. A(32,12,15) 충돌 분포 및 단일 교환 검사기" data-en="2. A(32,12,15) Conflict &amp; Bounded-Exchange Inspector">2. A(32,12,15) 충돌 분포 및 단일 교환 검사기</h2>
    <p class="sub" data-ko="길이 32, 중량 15인 전체 565,722,720개 이진 단어에 대해 Brouwer 공개 646H에서 0–6개 단어를 제거하며 개선하는 단일 교환이 없음을 전수 검증했습니다." data-en="Exhaustive check over all 565,722,720 binary words of length 32, weight 15 confirms zero single improving exchanges removing 0–6 words from Brouwer's public 646H.">길이 32, 중량 15인 전체 565,722,720개 이진 단어에 대해 Brouwer 공개 646H에서 0–6개 단어를 제거하며 개선하는 단일 교환이 없음을 전수 검증했습니다.</p>
    <div class="grid">
      <div class="card span-6">
        <h3 style="margin-top:0" data-ko="646H 바깥 단어의 충돌 수 분포 (k = 0..6)" data-en="646H External Word Conflict Histogram (k = 0..6)">646H 바깥 단어의 충돌 수 분포 (k = 0..6)</h3>
        <div id="codesHist"></div>
        <p class="mono" style="font-size:12px;color:var(--muted);margin-top:12px">SHA-256 (2T &amp; 4T): 22ced02b62492b6e295ca080155efa2edcdb8a090dc1aabea841c5e65173ce91</p>
      </div>
      <div class="card span-6">
        <h3 style="margin-top:0" data-ko="충돌 밀도 역전 정정 (646H vs 527)" data-en="Conflict Density Correction (646H vs 527)">충돌 밀도 역전 정정 (646H vs 527)</h3>
        <div class="table-wrap"><table>
          <thead><tr><th>Code</th><th>Distance-8 Only</th><th>Total Conflicts (d &lt; 12)</th><th>Density</th></tr></thead>
          <tbody>
            <tr><td class="mono">646H (Brouwer)</td><td class="mono">465</td><td class="mono">7,776,944 / 335,081,328</td><td class="mono"><strong>2.321%</strong></td></tr>
            <tr><td class="mono">527 (Independent)</td><td class="mono">620</td><td class="mono">2,662,590 / 166,686,411</td><td class="mono"><strong>1.597%</strong></td></tr>
          </tbody>
        </table></div>
        <details>
          <summary data-ko="재현 명령 (C++20 OpenMP)" data-en="Reproduction command (C++20 OpenMP)">재현 명령 (C++20 OpenMP)</summary>
          <pre>cd codes
python3 -B -m unittest -v test_codes test_full
g++ -std=c++20 -O3 -mpopcnt -fopenmp -Wall -Wextra -Werror scan.cpp -o scan
OMP_NUM_THREADS=4 python3 -B full.py ./scan /path/to/a32.12.15.646H | cmp - full-results.json</pre>
        </details>
      </div>
    </div>
  </section>

  <!-- 3. ZQ6T & Qudit State-Space / Q3_ZQ Explorer -->
  <section id="zq">
    <h2 class="sec" data-ko="3. ZQ6T · Qudit 상태공간 계산기 &amp; Q3_ZQ 커널 비교" data-en="3. ZQ6T · Qudit State-Space Calculator &amp; Q3_ZQ Kernel">3. ZQ6T · Qudit 상태공간 계산기 &amp; Q3_ZQ 커널 비교</h2>
    <div class="grid">
      <div class="card span-6">
        <h3 style="margin-top:0" data-ko="인터랙티브 Qudit 상태공간 계산기" data-en="Interactive Qudit State-Space Calculator">인터랙티브 Qudit 상태공간 계산기</h3>
        <div class="controls">
          <label>d = <input id="qD" type="number" value="7" min="2" max="100" style="width:80px"></label>
          <label>N = <input id="qN" type="number" value="100000" min="1" max="10000000" style="width:120px"></label>
          <button id="qPreset7" class="btn ghost" type="button">d=7, N=100k</button>
          <button id="qPreset3" class="btn ghost" type="button">d=3, N=14</button>
        </div>
        <div id="quditOut" class="kpi-row"></div>
        <p style="font-size:13px;color:var(--muted)" data-ko="주의: 개별 이진 레지스터 비트 수(N⌈log₂d⌉)와 로그 힐베르트 차원(N log₂d)은 임의 양자 회로의 밀집 상태벡터 처리 능력을 뜻하지 않습니다." data-en="Note: Individual binary register bits (N⌈log₂d⌉) and log2 Hilbert dimension (N log₂d) do not imply general dense statevector simulation capacity.">주의: 개별 이진 레지스터 비트 수(N⌈log₂d⌉)와 로그 힐베르트 차원(N log₂d)은 임의 양자 회로의 밀집 상태벡터 처리 능력을 뜻하지 않습니다.</p>
      </div>
      <div class="card span-6">
        <h3 style="margin-top:0" data-ko="ZQ6T 112건 분해 &amp; Q3_ZQ vs Q3_K" data-en="ZQ6T 112-Case Breakdown &amp; Q3_ZQ vs Q3_K">ZQ6T 112건 분해 &amp; Q3_ZQ vs Q3_K</h3>
        <div class="table-wrap"><table>
          <thead><tr><th>Metric</th><th>Observed Value</th><th>Caveat</th></tr></thead>
          <tbody>
            <tr><td>ZQ6T WIN 80 / 112</td><td class="mono">Speed 31 · No-comp 47 · Other 2</td><td>47 had no external comparator</td></tr>
            <tr><td>Comparable 62 cases</td><td class="mono">Exec 34 · Full-time 29 · Both 22</td><td>50k Clifford: 38.944× exec → 2.606× full</td></tr>
            <tr><td>Q3_ZQ bit-packing</td><td class="mono">3.25 SDK vs 3.5625 ggml bpw</td><td>612/612 differential blocks match</td></tr>
            <tr><td>Q3_ZQ vs Q3_K (16,384 blk)</td><td class="mono">7.243 vs 8.214 GW/s median</td><td>Q3_K faster on Ryzen 5 3500U; ARM uncompiled</td></tr>
          </tbody>
        </table></div>
      </div>
    </div>
  </section>

  <!-- 4. 0 = Theta Lean Audit & W4 Cosmology -->
  <section id="theta">
    <h2 class="sec" data-ko="4. 0 = Θ 형식 검증(Lean) &amp; W4 우주론 대조" data-en="4. 0 = Θ Lean Audit &amp; W4 Cosmology Comparison">4. 0 = Θ 형식 검증(Lean) &amp; W4 우주론 대조</h2>
    <div class="grid">
      <div class="card span-6">
        <h3 style="margin-top:0" data-ko="브랜치 및 Lean/Physlib 감사 경계" data-en="Branch &amp; Lean/Physlib Audit Boundaries">브랜치 및 Lean/Physlib 감사 경계</h3>
        <div class="table-wrap"><table>
          <thead><tr><th>Artifact</th><th>Observed</th><th>Status</th></tr></thead>
          <tbody>
            <tr><td>Public main (<code>90eb6a81</code>)</td><td class="mono">40 / 40 pytest</td><td><span class="st st-VERIFIED">✓ VERIFIED</span></td></tr>
            <tr><td>Recovered v292 (<code>a04ec49</code>)</td><td class="mono">51 / 51 pytest</td><td><span class="st st-VERIFIED">✓ VERIFIED</span></td></tr>
            <tr><td>Lean 4.36.0 (v292)</td><td class="mono">66 thms + 16 negations</td><td><span class="st st-FORMALLY_PROVEN">∀ FORMALLY_PROVEN</span></td></tr>
            <tr><td>Lean 4.37.1 (late)</td><td class="mono">28 / 28 files</td><td><span class="st st-VERIFIED">✓ VERIFIED</span></td></tr>
            <tr><td>Physlib upstream (<code>7d983883</code>)</td><td class="mono">98/98 .olean match</td><td><span class="st st-REPRODUCED">↻ REPRODUCED</span></td></tr>
            <tr><td>Author Physlib bridges (<code>5a77dced</code>)</td><td class="mono">0 / 3 verified</td><td><span class="st st-UNVERIFIED">? UNVERIFIED</span></td></tr>
          </tbody>
        </table></div>
      </div>
      <div class="card span-6">
        <h3 style="margin-top:0" data-ko="W4 BAO 13점 χ² 대조 &amp; MCMC 수렴 실패" data-en="W4 BAO 13-Point χ² &amp; MCMC Convergence Failure">W4 BAO 13점 χ² 대조 &amp; MCMC 수렴 실패</h3>
        <div class="bar-row"><span style="width:140px">ΛCDM baseline</span><div class="bar-track"><div class="bar-fill" style="width:94%"></div></div><span class="mono">10.283725</span></div>
        <div class="bar-row"><span style="width:140px">Coupled W4</span><div class="bar-track"><div class="bar-fill" style="width:92%"></div></div><span class="mono">10.155143</span></div>
        <div class="bar-row"><span style="width:140px">Uncoupled ctrl</span><div class="bar-track"><div class="bar-fill ref" style="width:91%"></div></div><span class="mono"><strong>10.100213 (lowest)</strong></span></div>
        <p style="font-size:13px;margin-top:12px" data-ko="동일 퍼텐셜의 비결합 대조가 결합 후보보다 낮은 χ²를 기록해 결합항의 필요성을 뒷받침하지 않습니다. 또한 emcee max R-hat = 1.01002로 엄격 기준(< 1.01)을 통과하지 못했습니다(r_hat_pass_lt_1p01 = false)." data-en="The uncoupled same-potential control achieves lower χ² than the coupled candidate, refuting necessity of the coupling term. Original emcee certificate records max R-hat = 1.01002 (r_hat_pass_lt_1p01 = false).">동일 퍼텐셜의 비결합 대조가 결합 후보보다 낮은 χ²를 기록해 결합항의 필요성을 뒷받침하지 않습니다. 또한 emcee max R-hat = 1.01002로 엄격 기준(&lt; 1.01)을 통과하지 못했습니다(r_hat_pass_lt_1p01 = false).</p>
      </div>
    </div>
  </section>

  <!-- 5. Qudit Pixel Phase-Cancellation & Qutrit CCZ -->
  <section id="pixel">
    <h2 class="sec" data-ko="5. Qudit Pixel 위상 소거 시각화 &amp; Qutrit CCZ 민감도" data-en="5. Qudit Pixel Phase Cancellation &amp; Qutrit CCZ Sensitivity">5. Qudit Pixel 위상 소거 시각화 &amp; Qutrit CCZ 민감도</h2>
    <div class="grid">
      <div class="card span-6">
        <h3 style="margin-top:0" data-ko="단위근 기하급수 합 시각화 (∑ zᵏ)" data-en="Root-of-Unity Geometric Sum Visualizer (∑ zᵏ)">단위근 기하급수 합 시각화 (∑ zᵏ)</h3>
        <div class="controls">
          <label>d = <input id="pxD" type="number" value="5" min="2" max="16" style="width:70px"></label>
          <label>m = <input id="pxM" type="number" value="1" min="0" max="15" style="width:70px"></label>
          <button id="pxZero" class="btn ghost" type="button">Set z = 0 (ζ(s)=0)</button>
        </div>
        <div style="display:flex;gap:16px;align-items:center;flex-wrap:wrap">
          <svg id="pxSvg" width="180" height="180" viewBox="-110 -110 220 220" role="img" aria-label="Unit circle phase vector sum"></svg>
          <div id="pxInfo" class="mono" style="font-size:13px;flex:1;min-width:180px"></div>
        </div>
      </div>
      <div class="card span-6">
        <h3 style="margin-top:0" data-ko="Qutrit CCZ 500×9 펄스 진폭 민감도" data-en="Qutrit CCZ 500×9 Pulse Amplitude Sensitivity">Qutrit CCZ 500×9 펄스 진폭 민감도</h3>
        <div class="table-wrap"><table>
          <thead><tr><th>Scale</th><th>Overlap (≥ 0.9999)</th><th>Leakage (≤ 0.0001)</th><th>Gate</th></tr></thead>
          <tbody>
            <tr><td class="mono">0.99 (−1%)</td><td class="mono">&lt; 0.9999</td><td class="mono">&gt; 0.0001</td><td><span class="st st-REFUTED">✗ FAIL</span></td></tr>
            <tr><td class="mono">1.00 (Nominal)</td><td class="mono">0.999983146</td><td class="mono">0.00001236</td><td><span class="st st-VERIFIED">✓ PASS</span></td></tr>
            <tr><td class="mono">1.01 (+1%)</td><td class="mono">&lt; 0.9999</td><td class="mono">&gt; 0.0001</td><td><span class="st st-REFUTED">✗ FAIL</span></td></tr>
          </tbody>
        </table></div>
        <p style="font-size:13px;color:var(--muted);margin-top:10px" data-ko="공칭 점에서는 통과하지만 공통 구동 진폭이 ±1%만 벗어나도 두 조건이 모두 깨집니다. 실기기 검증은 미수행입니다." data-en="Passes at nominal amplitude but fails both overlap and leakage thresholds under ±1% common amplitude drift. Hardware unverified.">공칭 점에서는 통과하지만 공통 구동 진폭이 ±1%만 벗어나도 두 조건이 모두 깨집니다. 실기기 검증은 미수행입니다.</p>
      </div>
    </div>
  </section>

  <!-- 6. 14 Bundles & AI-Readable Root Endpoints -->
  <section id="bundles">
    <h2 class="sec" data-ko="6. 전체 14개 연구 묶음 및 기계 판독 엔드포인트" data-en="6. All 14 Research Bundles &amp; Machine-Readable Endpoints">6. 전체 14개 연구 묶음 및 기계 판독 엔드포인트</h2>
    <div id="bundleGrid" class="grid"></div>
    <div class="card" style="margin-top:20px">
      <h3 style="margin-top:0" data-ko="AI 및 자동화 검증기용 루트 엔드포인트 (8종)" data-en="Root Machine-Readable Endpoints (8 Files)">AI 및 자동화 검증기용 루트 엔드포인트 (8종)</h3>
      <div class="controls">
        <a class="btn ghost" href="/llms.txt">/llms.txt</a>
        <a class="btn ghost" href="/AGENTS.md">/AGENTS.md</a>
        <a class="btn ghost" href="/RESEARCH_INDEX.json">/RESEARCH_INDEX.json</a>
        <a class="btn ghost" href="/CLAIM_LEDGER.json">/CLAIM_LEDGER.json</a>
        <a class="btn ghost" href="/VALIDATION_MANIFEST.json">/VALIDATION_MANIFEST.json</a>
        <a class="btn ghost" href="/DATA_MANIFEST.json">/DATA_MANIFEST.json</a>
        <a class="btn ghost" href="/SHA256SUMS.txt">/SHA256SUMS.txt</a>
        <a class="btn ghost" href="/sitemap.xml">/sitemap.xml</a>
        <a class="btn ghost" href="/api/health">/api/health</a>
      </div>
    </div>
  </section>

  <footer>
    <p>Open Research Release <code>v1.0.0</code> · Curated by Jaehoon Rieu · AI-assisted audit &amp; verification with OpenAI Codex (Astra 6.3) &amp; Antigravity Neon Orchestrator. Local reproduction does not imply external peer review.</p>
    <p>Related public repos: <a href="https://github.com/jaerieu/open-research-release">open-research-release</a> · <a href="https://github.com/jaerieu/zero_eq_theta">zero_eq_theta</a> · <a href="https://github.com/jaerieu/gyeol-bench">gyeol-bench</a> · <a href="https://github.com/jaerieu/Gyeol_Public">Gyeol_Public</a> · Zenodo Concept DOI: <a href="https://doi.org/10.5281/zenodo.24689365">10.5281/zenodo.24689365</a></p>
  </footer>
</main>

<script>
const DATA = {data_json};
const ICONS = {{VERIFIED:'✓',FORMALLY_PROVEN:'∀',REPRODUCED:'↻',PARTIALLY_VERIFIED:'◐',UNVERIFIED:'?',HYPOTHESIS:'◆',REFUTED:'✗',DEPRECATED:'↺'}};
function esc(s) {{ return String(s ?? '').replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;'); }}
let LANG = 'ko';

function applyLang() {{
  document.documentElement.lang = LANG;
  document.querySelectorAll('[data-ko]').forEach(el => {{
    el.textContent = el.getAttribute('data-' + LANG);
  }});
  renderClaims();
  renderBundles();
}}
document.getElementById('langBtn').addEventListener('click', () => {{ LANG = LANG === 'ko' ? 'en' : 'ko'; applyLang(); }});

// Populate project filter
const fProj = document.getElementById('fProj');
DATA.projects.forEach(p => {{
  const o = document.createElement('option');
  o.value = p.id; o.textContent = p.id + ' (' + p.claims.length + ')';
  fProj.appendChild(o);
}});

function renderClaims() {{
  const q = document.getElementById('qClaim').value.trim().toLowerCase();
  const fp = fProj.value;
  const fs = document.getElementById('fStat').value;
  const rows = DATA.claims.filter(c => {{
    if (fp && c.project !== fp) return false;
    if (fs && c.status !== fs) return false;
    if (q) {{
      const hay = (c.id + ' ' + c.project + ' ' + c.status + ' ' + c.statement_ko + ' ' + c.statement_en + ' ' + c.limitations).toLowerCase();
      if (!hay.includes(q)) return false;
    }}
    return true;
  }});
  document.getElementById('claimCount').textContent = rows.length + ' / ' + DATA.claims.length;
  const tb = document.getElementById('claimTbody');
  tb.innerHTML = rows.map(c => {{
    const st = c.status;
    const stmt = LANG === 'ko' ? c.statement_ko : c.statement_en;
    return `<tr><td class="mono"><strong>${{esc(c.id)}}</strong></td><td class="mono">${{esc(c.project)}}</td><td><span class="st st-${{esc(st)}}">${{ICONS[st]||''}} ${{esc(st)}}</span></td><td>${{esc(stmt)}}</td><td style="color:var(--muted)">${{esc(c.limitations)}}</td></tr>`;
  }}).join('');
}}
['qClaim','fProj','fStat'].forEach(id => document.getElementById(id).addEventListener('input', renderClaims));

// Codes histogram
const maxH = Math.max(...DATA.codes.histogram);
document.getElementById('codesHist').innerHTML = DATA.codes.histogram.map((v, k) => {{
  const pct = Math.max(2, Math.round(v / maxH * 100));
  return `<div class="bar-row"><span style="width:60px">k = ${{k}}</span><div class="bar-track"><div class="bar-fill" style="width:${{pct}}%"></div></div><span style="width:70px;text-align:right">${{v.toLocaleString()}}</span></div>`;
}}).join('');

// Qudit calculator
function calcQudit() {{
  const d = Math.max(2, parseInt(document.getElementById('qD').value || '7', 10));
  const n = Math.max(1, parseInt(document.getElementById('qN').value || '100000', 10));
  const binBits = n * Math.ceil(Math.log2(d));
  const logDim = n * Math.log2(d);
  document.getElementById('quditOut').innerHTML = `
    <div class="kpi"><div class="val">${{binBits.toLocaleString()}}</div><div class="lbl">Binary register bits N⌈log₂d⌉</div></div>
    <div class="kpi"><div class="val">${{logDim.toLocaleString(undefined,{{maximumFractionDigits:2}})}}</div><div class="lbl">log₂(d^N) Hilbert qubits</div></div>
    <div class="kpi"><div class="val">${{d}} ^ ${{n.toLocaleString()}}</div><div class="lbl">State-space dimension</div></div>`;
}}
['qD','qN'].forEach(id => document.getElementById(id).addEventListener('input', calcQudit));
document.getElementById('qPreset7').onclick = () => {{ document.getElementById('qD').value = 7; document.getElementById('qN').value = 100000; calcQudit(); }};
document.getElementById('qPreset3').onclick = () => {{ document.getElementById('qD').value = 3; document.getElementById('qN').value = 14; calcQudit(); }};
calcQudit();

// Pixel phase visualizer
function drawPixel(forceZero) {{
  const d = Math.max(2, parseInt(document.getElementById('pxD').value || '5', 10));
  const m = Math.max(0, parseInt(document.getElementById('pxM').value || '1', 10));
  const svg = document.getElementById('pxSvg');
  let re = 0, im = 0, pts = [];
  if (forceZero) {{
    re = 1; im = 0;
    pts.push([1, 0]);
  }} else {{
    for (let k = 0; k < d; k++) {{
      const ang = 2 * Math.PI * k * m / d;
      const x = Math.cos(ang), y = Math.sin(ang);
      re += x; im += y; pts.push([x, y]);
    }}
  }}
  const mag = Math.hypot(re, im);
  let h = `<circle cx="0" cy="0" r="85" fill="none" stroke="#CBD5D1" stroke-width="1.5"/>`;
  h += `<line x1="-95" y1="0" x2="95" y2="0" stroke="#E0E6E3"/><line x1="0" y1="-95" x2="0" y2="95" stroke="#E0E6E3"/>`;
  pts.forEach(([x, y]) => {{
    h += `<line x1="0" y1="0" x2="${{(x*85).toFixed(1)}}" y2="${{(-y*85).toFixed(1)}}" stroke="#00665B" stroke-width="2" opacity="0.8"/>`;
    h += `<circle cx="${{(x*85).toFixed(1)}}" cy="${{(-y*85).toFixed(1)}}" r="3.5" fill="#00665B"/>`;
  }});
  svg.innerHTML = h;
  document.getElementById('pxInfo').innerHTML = forceZero
    ? `z = 0 (ζ(s)=0)<br>∑ z^k = <strong>1.000000</strong><br><span style="color:var(--refuted)">No cancellation at ζ(s)=0!</span>`
    : `z = exp(2πi·${{m}}/${{d}})<br>|∑ z^k| = <strong>${{mag.toFixed(6)}}</strong><br>${{mag < 1e-9 ? '<span style="color:var(--ok)">Exact root-of-unity cancellation</span>' : '<span style="color:var(--warn)">Non-zero sum (m ≡ 0 mod d)</span>'}}<br><br>Dataset: 515 rows, 513 coords, max res 1.045e-11`;
}}
['pxD','pxM'].forEach(id => document.getElementById(id).addEventListener('input', () => drawPixel(false)));
document.getElementById('pxZero').onclick = () => drawPixel(true);
drawPixel(false);

// Bundles grid
function renderBundles() {{
  document.getElementById('bundleGrid').innerHTML = DATA.projects.map(p => {{
    const url = 'https://github.com/jaerieu/open-research-release/tree/v1.0.0/' + p.id + '/README.md';
    const counts = Object.entries(p.status_counts || {{}}).map(([k,v]) => `<span class="st st-${{k}}">${{ICONS[k]||''}} ${{k}}:${{v}}</span>`).join(' ');
    return `<div class="card span-4"><div style="display:flex;justify-content:space-between;align-items:center"><strong class="mono">${{esc(p.id)}}</strong><a href="${{esc(url)}}" style="font-size:12px;color:var(--accent)">README ↗</a></div><div style="font-size:14px;font-weight:600;margin:4px 0">${{esc(p.title||p.id)}}</div><p style="font-size:13px;color:var(--muted);margin:6px 0">${{esc(p.question||'')}}</p><div style="display:flex;flex-wrap:wrap;gap:4px;margin-top:8px">${{counts}}</div></div>`;
  }}).join('');
}}
applyLang();
</script>
</body>
</html>
"""


def build_gyeol_html(d: dict) -> str:
    gyeol_claims = [c for c in d["ledger"]["claims"] if c["project"] in ("gyeol-web", "epistemics")]
    payload = {
        "claims": gyeol_claims,
        "cells": d["e13_cells"],
        "selection": d["gyeol_sel"],
    }
    data_json = json.dumps(payload, ensure_ascii=False).replace("</", "<\\/")
    return f"""<!doctype html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Crect width='32' height='32' rx='8' fill='%233D48A5'/%3E%3Ctext x='16' y='22' text-anchor='middle' font-family='sans-serif' font-size='16' font-weight='700' fill='%23fff'%3E결%3C/text%3E%3C/svg%3E">
<title>Gyeol · Premise Revision &amp; Epistemic Verification Portal (v1.0.0)</title>
<meta name="description" content="Gyeol Open Research Portal — Premise-revision dependency propagation, Gyeol-Bench unit-bias &amp; abstention counterexamples, and Apart Epistemics E13.">
<style>
:root{{--bg:#F4F6FC;--panel:#FFFFFF;--ink:#192345;--muted:#4B587C;--accent:#3D48A5;--accent-soft:#E9ECFA;--border:#D4DBEE;--refuted:#A62626;--refuted-bg:#FDF0F0;--ok:#0E6B45;--ok-bg:#E8F6EE;--warn:#8A5A00;--warn-bg:#FCF6E8;--mono:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;--sans:system-ui,-apple-system,"Noto Sans KR","Apple SD Gothic Neo",sans-serif}}
*{{box-sizing:border-box}}
body{{margin:0;background:var(--bg);color:var(--ink);font-family:var(--sans);line-height:1.6}}
.wrap{{max-width:1200px;margin:0 auto;padding:0 16px 64px}}
header{{position:sticky;top:0;z-index:20;background:rgba(244,246,252,.95);backdrop-filter:blur(6px);border-bottom:1px solid var(--border)}}
.nav{{max-width:1200px;margin:0 auto;padding:12px 16px;display:flex;flex-wrap:wrap;gap:12px;align-items:center;justify-content:space-between}}
.brand{{display:flex;align-items:center;gap:10px;font-weight:700;text-decoration:none;color:var(--ink)}}
.badge{{font-family:var(--mono);font-size:12px;padding:2px 8px;border-radius:999px;background:var(--accent-soft);color:var(--accent);border:1px solid #C5CCF0}}
.nav-links{{display:flex;flex-wrap:wrap;gap:10px;align-items:center;font-size:14px}}
.nav-links a{{color:var(--ink);text-decoration:none;padding:6px 8px;border-radius:6px}}
.nav-links a:hover{{background:var(--accent-soft);color:var(--accent)}}
.btn{{font-family:var(--sans);font-size:13px;font-weight:600;padding:8px 14px;border-radius:8px;border:1px solid var(--accent);background:var(--accent);color:#fff;cursor:pointer;min-height:40px}}
.btn.ghost{{background:transparent;color:var(--accent)}}
.hero{{padding:40px 0 24px;border-bottom:1px solid var(--border)}}
.hero h1{{margin:0 0 12px;font-size:clamp(24px,4vw,38px);line-height:1.2;max-width:26ch}}
.hero p{{margin:0 0 16px;max-width:68ch;color:var(--muted)}}
.grid{{display:grid;grid-template-columns:repeat(12,minmax(0,1fr));gap:16px;margin-top:24px}}
.card{{background:var(--panel);border:1px solid var(--border);border-radius:12px;padding:20px;min-width:0}}
.span-12{{grid-column:span 12;min-width:0}}.span-6{{grid-column:span 6;min-width:0}}.span-4{{grid-column:span 4;min-width:0}}
@media(max-width:900px){{.span-6,.span-4{{grid-column:span 12}}}}
h2.sec{{margin:40px 0 8px;font-size:22px;border-bottom:2px solid var(--accent);padding-bottom:6px;display:inline-block;max-width:100%}}
.sub{{color:var(--muted);font-size:14px;margin:0 0 16px;max-width:68ch}}
.controls{{display:flex;flex-wrap:wrap;gap:10px;margin-bottom:14px;align-items:center}}
input,select{{font-family:var(--sans);font-size:14px;padding:8px 10px;border:1px solid var(--border);border-radius:8px;background:#fff;color:var(--ink);min-height:40px;max-width:100%}}
.table-wrap{{overflow-x:auto;-webkit-overflow-scrolling:touch;border:1px solid var(--border);border-radius:10px;max-width:100%}}
table{{width:100%;border-collapse:collapse;font-size:13px;background:#fff}}
th,td{{text-align:left;padding:10px 12px;border-bottom:1px solid var(--border);vertical-align:top}}
th{{background:#ECEFF9;font-weight:600;white-space:nowrap}}
.mono{{font-family:var(--mono);font-variant-numeric:tabular-nums;overflow-wrap:anywhere}}
.st{{display:inline-flex;align-items:center;gap:4px;font-family:var(--mono);font-size:11px;font-weight:700;padding:3px 8px;border-radius:999px;border:1px solid;white-space:nowrap}}
.st-VERIFIED,.st-REPRODUCED{{background:var(--ok-bg);color:var(--ok);border-color:#A8DFC1}}
.st-REFUTED{{background:var(--refuted-bg);color:var(--refuted);border-color:#E7B5B5}}
.st-PARTIALLY_VERIFIED,.st-UNVERIFIED{{background:var(--warn-bg);color:var(--warn);border-color:#E5CE9A}}
footer{{margin-top:48px;padding-top:24px;border-top:1px solid var(--border);font-size:13px;color:var(--muted)}}
</style>
</head>
<body>
<header>
  <nav class="nav" aria-label="Gyeol navigation">
    <a class="brand" href="#top"><span>Gyeol · 결</span><span class="badge">v1.0.0</span></a>
    <div class="nav-links">
      <a href="#sim" data-ko="전제 전파 시뮬레이터" data-en="Premise Simulator">전제 전파 시뮬레이터</a>
      <a href="#unit" data-ko="단위 편향 반례" data-en="Unit-Bias Audit">단위 편향 반례</a>
      <a href="#abstain" data-ko="기권 vs 교정" data-en="Abstention vs Fix">기권 vs 교정</a>
      <a href="#e13" data-ko="Epistemics E13" data-en="Epistemics E13">Epistemics E13</a>
      <a href="https://zerothquint.dev/">zerothquint.dev ↗</a>
      <button id="langBtn" class="btn ghost" type="button">EN / 한국어</button>
    </div>
  </nav>
</header>

<main id="top" class="wrap">
  <section class="hero">
    <h1 data-ko="전제 수정에 따른 종속 수량 갱신과 평가 반례 연구" data-en="Premise-Revision Dependency Propagation &amp; Evaluation Counterexamples">전제 수정에 따른 종속 수량 갱신과 평가 반례 연구</h1>
    <p data-ko="Gyeol은 수치 전제가 바뀔 때 의존 수량만 정확히 갱신하고 독립 수량은 보존하는지 검증합니다. 동시에 기권(abstention)과 실제 오류 교정(correction)을 분리하는 평가 반례를 공개합니다." data-en="Gyeol tests whether systems update dependent quantities when a numeric premise changes while preserving independent values — and separates selective abstention from genuine error correction.">Gyeol은 수치 전제가 바뀔 때 의존 수량만 정확히 갱신하고 독립 수량은 보존하는지 검증합니다. 동시에 기권(abstention)과 실제 오류 교정(correction)을 분리하는 평가 반례를 공개합니다.</p>
    <div class="controls">
      <a class="btn" href="https://github.com/jaerieu/open-research-release/tree/v1.0.0/gyeol-web">gyeol-web Source (v1.0.0) ↗</a>
      <a class="btn ghost" href="https://github.com/jaerieu/gyeol-bench">gyeol-bench ↗</a>
      <a class="btn ghost" href="https://github.com/jaerieu/Gyeol_Public">Gyeol_Public ↗</a>
      <a class="btn ghost" href="https://zerothquint.dev/" data-ko="통합 연구 포털 (zerothquint.dev) ↗" data-en="Unified Research Portal ↗">통합 연구 포털 (zerothquint.dev) ↗</a>
    </div>
  </section>

  <!-- 1. Premise-Revision Dependency Simulator -->
  <section id="sim">
    <h2 class="sec" data-ko="1. 전제 변경 및 의존성 전파 시뮬레이터" data-en="1. Premise-Revision Dependency Propagation Simulator">1. 전제 변경 및 의존성 전파 시뮬레이터</h2>
    <p class="sub" data-ko="실선 간선은 갱신된 의존 경로, 점선 간선은 철회된 결론을 뜻합니다. 독립 수량(C)은 전제 A가 바뀌어도 변하지 않아야 합니다." data-en="Solid edges denote updated dependent propagation; dashed edges denote retracted conclusions. Independent quantity C must remain invariant when Premise A changes.">실선 간선은 갱신된 의존 경로, 점선 간선은 철회된 결론을 뜻합니다. 독립 수량(C)은 전제 A가 바뀌어도 변하지 않아야 합니다.</p>
    <div class="grid">
      <div class="card span-4">
        <h3 style="margin-top:0" data-ko="전제 타임라인" data-en="Premise Timeline">전제 타임라인</h3>
        <div class="controls" style="flex-direction:column;align-items:stretch">
          <label>Premise A (Base Revenue, M): <input id="pA" type="number" value="773.15" step="10"></label>
          <label>Unit: <select id="pU"><option value="USD">USD</option><option value="EUR">EUR</option><option value="GBP">GBP</option><option value="JPY">JPY</option></select></label>
          <label>Independent Premise C (Headcount): <input id="pC" type="number" value="420" readonly></label>
          <button id="pRevise" class="btn" type="button" data-ko="전제 A 수정 (+20% &amp; 단위 변경)" data-en="Revise Premise A (+20% &amp; Unit)">전제 A 수정 (+20% &amp; 단위 변경)</button>
          <button id="pReset" class="btn ghost" type="button" data-ko="초기화" data-en="Reset">초기화</button>
        </div>
      </div>
      <div class="card span-4">
        <h3 style="margin-top:0" data-ko="의존 그래프" data-en="Dependency Graph">의존 그래프</h3>
        <svg id="depSvg" width="100%" height="220" viewBox="0 0 320 220" role="img" aria-label="Dependency propagation graph"></svg>
      </div>
      <div class="card span-4">
        <h3 style="margin-top:0" data-ko="갱신 vs 보존 결과" data-en="Updated vs Preserved">갱신 vs 보존 결과</h3>
        <div id="depOut" class="mono" style="font-size:13px"></div>
      </div>
    </div>
  </section>

  <!-- 2. Unit-Bias & Precision Patch Explorer -->
  <section id="unit">
    <h2 class="sec" data-ko="2. Gyeol-Bench 단위 편향 &amp; 정밀도 반례" data-en="2. Gyeol-Bench Unit-Bias &amp; Precision Counterexamples">2. Gyeol-Bench 단위 편향 &amp; 정밀도 반례</h2>
    <div class="grid">
      <div class="card span-6">
        <h3 style="margin-top:0" data-ko="Condition D 통화 단위 배정 비교" data-en="Condition D Currency Unit Allocation">Condition D 통화 단위 배정 비교</h3>
        <div class="table-wrap"><table>
          <thead><tr><th>Version</th><th>USD</th><th>EUR</th><th>GBP</th><th>JPY</th><th>Balance</th></tr></thead>
          <tbody>
            <tr><td>Bench main (<code>0b265935</code>)</td><td class="mono">100</td><td class="mono">0</td><td class="mono">0</td><td class="mono">0</td><td><span class="st st-REFUTED">✗ BIASED</span></td></tr>
            <tr><td>Patched (<code>balanced-units.patch</code>)</td><td class="mono">25</td><td class="mono">25</td><td class="mono">25</td><td class="mono">25</td><td><span class="st st-VERIFIED">✓ BALANCED</span></td></tr>
          </tbody>
        </table></div>
      </div>
      <div class="card span-6">
        <h3 style="margin-top:0" data-ko="정확 p-값 언더플로 패치 (29 vs 0)" data-en="Exact p-Value Underflow Patch (29 vs 0)">정확 p-값 언더플로 패치 (29 vs 0)</h3>
        <div class="table-wrap"><table>
          <thead><tr><th>Implementation</th><th>Reported p</th><th>Exact 2⁻²⁸</th><th>Status</th></tr></thead>
          <tbody>
            <tr><td>Unpatched rounding</td><td class="mono">0.0</td><td class="mono">3.725290e-9</td><td><span class="st st-REFUTED">✗ ZEROED</span></td></tr>
            <tr><td><code>retain-precision.patch</code></td><td class="mono">3.725290298461914e-9</td><td class="mono">3.725290298461914e-9</td><td><span class="st st-VERIFIED">✓ EXACT</span></td></tr>
          </tbody>
        </table></div>
      </div>
    </div>
  </section>

  <!-- 3. Abstention vs Error Correction -->
  <section id="abstain">
    <h2 class="sec" data-ko="3. 기권(Abstention)과 실제 오류 교정의 분리" data-en="3. Separating Abstention from Genuine Error Correction">3. 기권(Abstention)과 실제 오류 교정의 분리</h2>
    <div class="card">
      <p class="sub" data-ko="슬라이더로 어려운 문항의 기권 수를 바꾸어 보십시오. 틀린 답을 하나도 고치지 않아도 조건부 정답률이 상승하는 착시(selection effect)를 확인할 수 있습니다." data-en="Adjust abstained wrong items below: conditional accuracy rises even when zero wrong answers are actually corrected.">슬라이더로 어려운 문항의 기권 수를 바꾸어 보십시오. 틀린 답을 하나도 고치지 않아도 조건부 정답률이 상승하는 착시(selection effect)를 확인할 수 있습니다.</p>
      <div class="controls">
        <label>Total N = 20 | Correct = 12 | Wrong = 8 | Abstained on wrong: <input id="abN" type="range" min="0" max="8" value="8"> <strong id="abVal" class="mono">8</strong></label>
      </div>
      <div id="abOut" class="mono" style="font-size:14px"></div>
    </div>
  </section>

  <!-- 4. Apart Epistemics E13 Explorer -->
  <section id="e13">
    <h2 class="sec" data-ko="4. Apart Epistemics E13 (24셀 · 240건 정산 · 228건 완료)" data-en="4. Apart Epistemics E13 (24 Cells · 240 Settled · 228 Complete)">4. Apart Epistemics E13 (24셀 · 240건 정산 · 228건 완료)</h2>
    <p class="sub" data-ko="30단계 의존 사슬, 6개 모델 × 4개 형식(json, jsonchain, lon, natural). 미완료 12건을 별도 표기하며 비공개 대화 원문은 제외합니다." data-en="30-step dependency chain, 6 models × 4 formats. 12 incomplete runs explicitly reported; private raw turns excluded.">30단계 의존 사슬, 6개 모델 × 4개 형식(json, jsonchain, lon, natural). 미완료 12건을 별도 표기하며 비공개 대화 원문은 제외합니다.</p>
    <div class="card">
      <div class="controls">
        <select id="e13Fmt" aria-label="Filter format"><option value="">All Formats (4)</option><option value="json">json</option><option value="jsonchain">jsonchain</option><option value="lon">lon</option><option value="natural">natural</option></select>
        <span id="e13Summary" class="mono" style="font-size:13px;color:var(--muted)"></span>
      </div>
      <div class="table-wrap">
        <table>
          <thead><tr><th>Model</th><th>Format</th><th>Settled</th><th>Complete</th><th>Broken</th><th>L</th><th>L_strict</th></tr></thead>
          <tbody id="e13Tbody"></tbody>
        </table>
      </div>
    </div>
  </section>

  <footer>
    <p>Gyeol Portal (<code>gyeol.link</code>) · Part of Open Research Release <code>v1.0.0</code> · <a href="/llms.txt">/llms.txt</a> · <a href="/AGENTS.md">/AGENTS.md</a> · <a href="/CLAIM_LEDGER.json">/CLAIM_LEDGER.json</a> · <a href="/api/health">/api/health</a></p>
  </footer>
</main>

<script>
const GDATA = {data_json};
function esc(s) {{ return String(s ?? '').replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;'); }}
let LANG = 'ko';
function applyLang() {{
  document.documentElement.lang = LANG;
  document.querySelectorAll('[data-ko]').forEach(el => {{ el.textContent = el.getAttribute('data-' + LANG); }});
}}
document.getElementById('langBtn').addEventListener('click', () => {{ LANG = LANG === 'ko' ? 'en' : 'ko'; applyLang(); }});

// 1. Dependency simulator
const BASE_A = 773.15, BASE_U = 'USD';
function renderDep() {{
  const a = parseFloat(document.getElementById('pA').value || '773.15');
  const u = document.getElementById('pU').value;
  const c = 420;
  const changed = (Math.abs(a - BASE_A) > 1e-6) || (u !== BASE_U);
  const b = (a * 0.15).toFixed(2);
  const svg = document.getElementById('depSvg');
  svg.innerHTML = `
    <line x1="80" y1="50" x2="230" y2="50" stroke="${{changed ? '#3D48A5' : '#8A96B8'}}" stroke-width="${{changed ? 3 : 2}}"/>
    <line x1="80" y1="50" x2="230" y2="115" stroke="#A62626" stroke-width="2" stroke-dasharray="6,4"/>
    <line x1="80" y1="175" x2="230" y2="175" stroke="#0E6B45" stroke-width="2"/>
    <rect x="10" y="28" width="90" height="44" rx="8" fill="${{changed ? '#E9ECFA' : '#fff'}}" stroke="#3D48A5"/><text x="55" y="55" text-anchor="middle" font-size="12" fill="#192345">A: ${{a}} ${{u}}</text>
    <rect x="210" y="28" width="100" height="44" rx="8" fill="${{changed ? '#E9ECFA' : '#fff'}}" stroke="#3D48A5"/><text x="260" y="55" text-anchor="middle" font-size="12" fill="#192345">B: ${{b}} ${{u}}</text>
    <rect x="210" y="93" width="100" height="44" rx="8" fill="#FDF0F0" stroke="#A62626" stroke-dasharray="4,3"/><text x="260" y="119" text-anchor="middle" font-size="11" fill="#A62626">${{changed ? 'Old B retracted' : 'Prior baseline'}}</text>
    <rect x="10" y="153" width="90" height="44" rx="8" fill="#E8F6EE" stroke="#0E6B45"/><text x="55" y="179" text-anchor="middle" font-size="12" fill="#0E6B45">C: ${{c}}</text>
    <rect x="210" y="153" width="100" height="44" rx="8" fill="#E8F6EE" stroke="#0E6B45"/><text x="260" y="179" text-anchor="middle" font-size="12" fill="#0E6B45">D(C): ${{c}} ✓</text>
  `;
  document.getElementById('depOut').innerHTML = `
    <div>Premise A: <strong>${{a}} ${{u}}</strong> ${{changed ? '(REVISED)' : '(INITIAL)'}}</div>
    <div>Dependent B (15% of A): <strong>${{b}} ${{u}}</strong> ${{changed ? '→ PROPAGATED' : ''}}</div>
    <div>Prior Claim B₀ (115.97 USD): <strong style="color:${{changed ? 'var(--refuted)' : 'var(--muted)'}}">${{changed ? 'RETRACTED (dashed)' : 'ACTIVE'}}</strong></div>
    <div>Independent C &amp; D(C): <strong style="color:var(--ok)">${{c}} (INVARIANT)</strong></div>`;
}}
['pA','pU'].forEach(id => document.getElementById(id).addEventListener('input', renderDep));
document.getElementById('pRevise').onclick = () => {{ document.getElementById('pA').value = (BASE_A * 1.2).toFixed(2); document.getElementById('pU').value = 'EUR'; renderDep(); }};
document.getElementById('pReset').onclick = () => {{ document.getElementById('pA').value = BASE_A; document.getElementById('pU').value = BASE_U; renderDep(); }};
renderDep();

// 3. Abstention vs correction
function renderAbstain() {{
  const ab = parseInt(document.getElementById('abN').value, 10);
  document.getElementById('abVal').textContent = ab;
  const answered = 20 - ab;
  const condAcc = (12 / answered * 100).toFixed(1);
  const fullAcc = (12 / 20 * 100).toFixed(1);
  document.getElementById('abOut').innerHTML = `Answered: <strong>${{answered}} / 20</strong> | Conditional accuracy: <strong>${{condAcc}}%</strong> | Full-set accuracy: <strong>${{fullAcc}}%</strong> | Genuine fixes: <strong>0</strong>`;
}}
document.getElementById('abN').addEventListener('input', renderAbstain);
renderAbstain();

// 4. E13 table
function renderE13() {{
  const f = document.getElementById('e13Fmt').value;
  const rows = GDATA.cells.filter(r => !f || r.format === f);
  const settled = rows.reduce((s, r) => s + r.settled, 0);
  const complete = rows.reduce((s, r) => s + r.complete, 0);
  const broken = rows.reduce((s, r) => s + r.broken, 0);
  document.getElementById('e13Summary').textContent = `Cells: ${{rows.length}} | Settled: ${{settled}} | Complete: ${{complete}} | Broken: ${{broken}}`;
  document.getElementById('e13Tbody').innerHTML = rows.map(r => `<tr><td class="mono">${{esc(r.model)}}</td><td class="mono">${{esc(r.format)}}</td><td class="mono">${{r.settled}}</td><td class="mono">${{r.complete}}</td><td class="mono">${{r.broken}}</td><td class="mono">${{r.L.toFixed(6)}}</td><td class="mono">${{r.L_strict.toFixed(6)}}</td></tr>`).join('');
}}
document.getElementById('e13Fmt').addEventListener('change', renderE13);
renderE13();
</script>
</body>
</html>
"""


def main() -> int:
    ap = argparse.ArgumentParser(description="Build zerothquint.dev and gyeol.link static sites.")
    ap.add_argument("--root", default=str(Path(__file__).resolve().parents[1]), help="Public release root")
    ap.add_argument("--out", required=True, help="Output directory (creates zq/public and gyeol/public)")
    args = ap.parse_args()

    root = Path(args.root).resolve()
    out = Path(args.out).resolve()
    data = load_public_data(root)

    zq_pub = out / "zq" / "public"
    gy_pub = out / "gyeol" / "public"
    for d in (zq_pub, gy_pub):
        if d.exists():
            shutil.rmtree(d)
        d.mkdir(parents=True, exist_ok=True)

    # Write HTML
    zq_html = build_zq_html(data)
    gy_html = build_gyeol_html(data)
    write_file(zq_pub / "index.html", zq_html)
    write_file(gy_pub / "index.html", gy_html)

    # Copy AI-readable root files to zerothquint.dev (all 8)
    for fname in (
        "llms.txt", "AGENTS.md", "RESEARCH_INDEX.json", "CLAIM_LEDGER.json",
        "VALIDATION_MANIFEST.json", "DATA_MANIFEST.json", "SHA256SUMS.txt", "sitemap.xml",
    ):
        shutil.copy2(root / fname, zq_pub / fname)

    # Copy AI-readable files to gyeol.link
    for fname in ("llms.txt", "AGENTS.md", "CLAIM_LEDGER.json"):
        shutil.copy2(root / fname, gy_pub / fname)

    # Cloudflare Workers Static Assets security headers (_headers)
    # Note: /api/health is intentionally NOT written as a static file so worker.js serves it with application/json; charset=utf-8.
    headers_txt = (
        "/*\n"
        "  X-Content-Type-Options: nosniff\n"
        "  Referrer-Policy: no-referrer\n"
        "  X-Frame-Options: DENY\n"
        "  Permissions-Policy: camera=(), microphone=(), geolocation=()\n"
        "  Content-Security-Policy: default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; img-src 'self' data:; connect-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'\n"
        "/\n"
        "  Content-Type: text/html; charset=utf-8\n"
        "/index.html\n"
        "  Content-Type: text/html; charset=utf-8\n"
    )
    write_file(zq_pub / "_headers", headers_txt)
    write_file(gy_pub / "_headers", headers_txt)

    print(f"BUILT zq/public ({len(list(zq_pub.rglob('*')))} items) and gyeol/public ({len(list(gy_pub.rglob('*')))} items)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
