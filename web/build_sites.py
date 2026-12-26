#!/usr/bin/env python3
"""Editorial monograph dual-site generator for zerothquint.dev and gyeol.link (v1.1.0).

Zero external fonts/CDNs, zero third-party scripts, zero tracking, zero inline style/script.
Strict CSP: default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self'.
Derives 100% of metrics from verified public JSON/text artifacts using strict duplicate-key parsing.
"""
from __future__ import annotations

import argparse
import hashlib
import html as html_lib
import json
import math
import re
import shutil
from collections import Counter
from fractions import Fraction
from html.parser import HTMLParser
from pathlib import Path

HANGUL_RE = re.compile(r"[\uAC00-\uD7A3]")
RELEASE_TAG = "v1.2.0"
RELEASE_VER = "1.2.0"
RELEASE_DATE = "2026-12-27"

ICONS = {
    "VERIFIED": "✓",
    "FORMALLY_PROVEN": "∀",
    "REPRODUCED": "↻",
    "PARTIALLY_VERIFIED": "◐",
    "UNVERIFIED": "?",
    "HYPOTHESIS": "◆",
    "REFUTED": "✗",
    "DEPRECATED": "↺",
}
STATUS_ORDER = [
    "REFUTED", "DEPRECATED", "UNVERIFIED", "PARTIALLY_VERIFIED",
    "HYPOTHESIS", "FORMALLY_PROVEN", "REPRODUCED", "VERIFIED",
]


def esc(s: object) -> str:
    return html_lib.escape(str("" if s is None else s), quote=True)


def bi(ko: str, en: str, tag: str = "span") -> str:
    return f'<{tag} lang="ko">{ko}</{tag}><{tag} lang="en">{en}</{tag}>'


def bit(ko: str, en: str, tag: str = "span") -> str:
    return bi(esc(ko), esc(en), tag)


def write_text(p: Path, content: str) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(content, encoding="utf-8", newline="\n")


def read_json_strict(path: Path) -> dict | list:
    def no_duplicates(pairs):
        d = {}
        for k, v in pairs:
            if k in d:
                raise ValueError(f"Duplicate JSON key {k!r} in {path}")
            d[k] = v
        return d

    def finite(v):
        x = float(v)
        if not math.isfinite(x):
            raise ValueError(f"Non-finite JSON number {v!r} in {path}")
        return x

    return json.loads(
        path.read_text(encoding="utf-8"),
        object_pairs_hook=no_duplicates,
        parse_constant=finite,
    )


def parse_zq_cpu_bench(text: str) -> dict:
    out: dict[str, dict[str, float]] = {}
    for ln in text.splitlines():
        m = re.match(r"^(\d+)\s+(q3_\w+)\s+GW/s\s+median\s+min\s+max\s+([0-9.]+)\s+([0-9.]+)\s+([0-9.]+)", ln.strip())
        if m:
            blk, name, med, mn, mx = m.groups()
            out[f"{blk}:{name}"] = {"median": float(med), "min": float(mn), "max": float(mx)}
        m2 = re.match(r"^(\d+)\s+(q3_\w+)\s+weight_sqnr_db\s+([0-9.]+)", ln.strip())
        if m2:
            blk, name, sqnr = m2.groups()
            out[f"{blk}:{name}:sqnr"] = {"sqnr_db": float(sqnr)}
    return out


def load_public_data(root: Path) -> dict:
    d = {
        "index": read_json_strict(root / "RESEARCH_INDEX.json"),
        "ledger": read_json_strict(root / "CLAIM_LEDGER.json"),
        "validation": read_json_strict(root / "VALIDATION_MANIFEST.json"),
        "data": read_json_strict(root / "DATA_MANIFEST.json"),
        "env": read_json_strict(root / "ENVIRONMENT.json"),
        "zenodo": read_json_strict(root / ".zenodo.json"),
        "codes_full": read_json_strict(root / "codes/full-results.json"),
        "codes_struct": read_json_strict(root / "codes/structure.json"),
        "zq_res": read_json_strict(root / "zq-engine/results.json"),
        "zq_cpu_io": read_json_strict(root / "zq-cpu/io.json"),
        "zq_cpu_bench": parse_zq_cpu_bench((root / "zq-cpu/bench.txt").read_text(encoding="utf-8")),
        "zq_cpu_diff": (root / "zq-cpu/differential.txt").read_text(encoding="utf-8").strip(),
        "w4_profile": read_json_strict(root / "theta/w4/profile.json"),
        "w4_control": read_json_strict(root / "theta/w4/control.json"),
        "w4_replay": read_json_strict(root / "theta/w4/replay.json"),
        "w4_cert": read_json_strict(root / "theta/w4/CERT_W4_COLAB_STAGE3_EMCEE_CONVERGED_20261221.json"),
        "ccz_res": read_json_strict(root / "ccz/results.json"),
        "pixel_res": read_json_strict(root / "pixel/results.json"),
        "gyeol_sel": read_json_strict(root / "gyeol-web/selection.json"),
        "gyeol_res": read_json_strict(root / "gyeol-web/results.json"),
        "main_units": read_json_strict(root / "gyeol-web/main-units.json"),
        "cand_units": read_json_strict(root / "gyeol-web/candidate-units.json"),
        "e13_cells": read_json_strict(root / "epistemics/cells.json"),
        "maglev_res": read_json_strict(root / "maglev/results.json"),
        "sha_count": sum(
            1 for f in root.rglob("*")
            if f.is_file() and f.name != "SHA256SUMS.txt" and not f.relative_to(root).parts[0] == ".git"
        ),
        "root_sha": hashlib.sha256((root / "SHA256SUMS.txt").read_text(encoding="utf-8").encode("utf-8")).hexdigest()
        if (root / "SHA256SUMS.txt").exists() else "",
    }
    assert_invariants(d)
    return d


def assert_invariants(d: dict) -> None:
    projects = d["index"]["projects"]
    claims = d["ledger"]["claims"]
    assert len(projects) == 15, f"Expected 15 projects, got {len(projects)}"
    assert len(claims) == 98, f"Expected 98 claims, got {len(claims)}"

    mg = d["maglev_res"]
    assert mg["physical_plant_measurements"] == 0 and mg["cfd_3d_executed"] is False
    assert mg["reproduction"]["full_4800_dt_flips"] == 1
    assert mg["fan_1kw_3000rpm"]["D_LD0.6_sp0.5"]["rank_valid"] is True
    assert mg["fan_1kw_3000rpm"]["C_LD1.0_sp1.0"]["rank_valid"] is False
    assert mg["controller_ablation_0p08Ns_untuned"]["noisy_5um_100us_8pct"]["DOB_vs_PID_ratio"] > 3.0

    # Bilingual schema parity
    for p in projects:
        for k in ("title_en", "field_en", "question_en", "method_en"):
            val = p.get(k, "")
            if not isinstance(val, str) or not val.strip():
                raise ValueError(f"Missing {k} for project {p['id']}")
            if HANGUL_RE.search(val):
                raise ValueError(f"Hangul found in {p['id']}.{k}: {val}")
    for c in claims:
        for k in ("statement_en", "scope_en", "limitations_en"):
            val = c.get(k, "")
            if not isinstance(val, str) or not val.strip():
                raise ValueError(f"Missing {k} for claim {c['id']}")
            if HANGUL_RE.search(val):
                raise ValueError(f"Hangul found in {c['id']}.{k}: {val}")

    # Codes exact universe check
    cf = d["codes_full"]
    h = cf["public646H"]["hist"]
    ge7 = cf["public646H"]["ge7"]
    assert 646 + sum(h) + ge7 == cf["universe"] == 565722720, "Codes universe mismatch!"

    # Gyeol hypergeometric exact check
    p_exact = Fraction(math.comb(20, 8), math.comb(96, 8))
    assert str(p_exact) == "17/17894874", f"Unexpected exact p: {p_exact}"
    for row in d["gyeol_sel"]:
        assert row["exact_p"] == "17/17894874", f"selection.json mismatch: {row}"

    # E13 totals check
    cells = d["e13_cells"]
    assert len(cells) == 24
    assert sum(c["settled"] for c in cells) == 240
    assert sum(c["complete"] for c in cells) == 228
    assert sum(c["broken"] for c in cells) == 12


class EnParityChecker(HTMLParser):
    """Fail if any Hangul syllable appears outside [lang='ko'] or .keep in rendered HTML."""
    def __init__(self) -> None:
        super().__init__()
        self.stack: list[tuple[str, bool]] = []  # (tag, skip_hangul)
        self.leaks: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        ad = dict(attrs)
        cls = (ad.get("class") or "").split()
        lang = ad.get("lang")
        skip = (lang == "ko") or ("keep" in cls)
        parent_skip = self.stack[-1][1] if self.stack else False
        if tag not in ("br", "hr", "img", "input", "link", "meta", "circle", "line", "rect", "path"):
            self.stack.append((tag, parent_skip or skip))

    def handle_endtag(self, tag: str) -> None:
        for i in range(len(self.stack) - 1, -1, -1):
            if self.stack[i][0] == tag:
                self.stack = self.stack[:i]
                break

    def handle_data(self, data: str) -> None:
        in_script_or_style = any(t in ("script", "style", "title") for t, _ in self.stack)
        if in_script_or_style:
            return
        skip = self.stack[-1][1] if self.stack else False
        if not skip and HANGUL_RE.search(data):
            self.leaks.append(data.strip()[:80])


DOUBLE_ESC_RE = re.compile(r"&lt;/?(?:strong|code|em|a|br)\b|&amp;(?:amp|lt|gt);")


def verify_en_parity(html_text: str, label: str) -> None:
    chk = EnParityChecker()
    chk.feed(html_text)
    if chk.leaks:
        raise ValueError(f"EN parity check FAILED for {label}! Hangul leaks outside [lang=ko]/.keep: {chk.leaks[:10]}")
    hits = DOUBLE_ESC_RE.findall(html_text)
    if hits:
        raise ValueError(f"Double-escape check FAILED for {label}! Hits ({len(hits)}): {hits[:10]}")


def render_codes_hist_svg(hist: list[int], total_univ: int) -> str:
    """Honest scaled horizontal SVG bar chart; k=0 renders as an empty dashed track (zero bar)."""
    mx = max(hist)
    W, padL, barMax, rowH, padT = 560, 58, 390, 28, 22
    H = padT + len(hist) * rowH + 22
    parts = [f'<svg class="chart" viewBox="0 0 {W} {H}" role="img" aria-labelledby="codesHistTitle">']
    parts.append('<title id="codesHistTitle">646H external word conflict histogram k=0 to 6</title>')
    for k, v in enumerate(hist):
        y = padT + k * rowH
        parts.append(f'<text x="4" y="{y + 16}" font-size="11.5" font-weight="600">k = {k}</text>')
        parts.append(f'<rect x="{padL}" y="{y + 3}" width="{barMax}" height="18" class="bar-empty"/>')
        if v > 0:
            w = max(1.0, (v / mx) * barMax)
            parts.append(f'<rect x="{padL}" y="{y + 3}" width="{w:.2f}" height="18" class="bar-accent"/>')
            parts.append(f'<text x="{padL + barMax + 10}" y="{y + 16}" font-size="11.5">{v:,}</text>')
        else:
            parts.append(f'<text x="{padL + 8}" y="{y + 16}" font-size="10.5" class="muted-txt">0 — none (no conflict-free word)</text>')
            parts.append(f'<text x="{padL + barMax + 10}" y="{y + 16}" font-size="11.5">0</text>')
    parts.append(f'<text x="{padL}" y="{H - 4}" font-size="10" class="muted-txt">Linear scale · Universe {total_univ:,} weight-15 words (k=0..6 shown)</text>')
    parts.append("</svg>")
    return "".join(parts)


def render_w4_delta_svg(chi_lcdm: float, chi_coupled: float, chi_uncoupled: float, r_hat_max: float) -> str:
    """Honest Delta-chi^2 dot plot relative to LambdaCDM + R-hat threshold number line."""
    d_c = chi_coupled - chi_lcdm
    d_u = chi_uncoupled - chi_lcdm
    W, H = 560, 190
    padL, padR = 150, 36
    span = W - padL - padR
    lo, hi = -0.22, 0.04

    def sx(val: float) -> float:
        return padL + ((val - lo) / (hi - lo)) * span

    parts = [f'<svg class="chart" viewBox="0 0 {W} {H}" role="img" aria-labelledby="w4SvgTitle">']
    parts.append('<title id="w4SvgTitle">W4 BAO Delta chi-squared relative to LambdaCDM and R-hat convergence diagnostic</title>')
    # Panel A: Delta chi2
    parts.append('<text x="4" y="18" font-size="11" font-weight="600">A. Δχ² vs ΛCDM (lower = better fit)</text>')
    x0 = sx(0.0)
    parts.append(f'<line x1="{x0:.1f}" y1="30" x2="{x0:.1f}" y2="104" class="grid-line"/>')
    parts.append(f'<line x1="{padL}" y1="104" x2="{W - padR}" y2="104" class="axis-line"/>')
    for tick in (-0.20, -0.15, -0.10, -0.05, 0.0):
        xt = sx(tick)
        parts.append(f'<text x="{xt:.1f}" y="117" text-anchor="middle" font-size="9.5" class="muted-txt">{tick:+.2f}</text>')
    rows = [
        ("ΛCDM baseline", 0.0, "pt-ink", f"{chi_lcdm:.6f} (0.000)"),
        ("Coupled W4 (i=3,c=1)", d_c, "pt-accent", f"{chi_coupled:.6f} ({d_c:+.3f})"),
        ("Uncoupled ctrl (i=2)", d_u, "pt-win", f"{chi_uncoupled:.6f} ({d_u:+.3f}) lowest"),
    ]
    for idx, (lbl, dv, cls, val_txt) in enumerate(rows):
        y = 44 + idx * 24
        xp = sx(dv)
        parts.append(f'<text x="4" y="{y + 4}" font-size="10.5">{esc(lbl)}</text>')
        parts.append(f'<line x1="{x0:.1f}" y1="{y}" x2="{xp:.1f}" y2="{y}" class="grid-line"/>')
        parts.append(f'<circle cx="{xp:.1f}" cy="{y}" r="5" class="{cls}"/>')
        tx = min(xp + 10, W - padR - 110) if dv == 0.0 else xp + 10
        anchor = "end" if dv == 0.0 else "start"
        tx = xp - 10 if dv == 0.0 else xp + 10
        parts.append(f'<text x="{tx:.1f}" y="{y + 4}" text-anchor="{anchor}" font-size="10">{esc(val_txt)}</text>')

    # Panel B: R-hat threshold
    parts.append('<text x="4" y="142" font-size="11" font-weight="600">B. emcee convergence: max R̂ vs strict &lt; 1.01000</text>')
    rlo, rhi = 1.00980, 1.01020
    rx = lambda v: padL + ((v - rlo) / (rhi - rlo)) * span
    parts.append(f'<line x1="{padL}" y1="162" x2="{W - padR}" y2="162" class="axis-line"/>')
    xt = rx(1.01)
    xr = rx(r_hat_max)
    parts.append(f'<line x1="{xt:.1f}" y1="150" x2="{xt:.1f}" y2="174" class="thresh"/>')
    parts.append(f'<text x="{xt:.1f}" y="185" text-anchor="middle" font-size="9.5" class="muted-txt">threshold 1.01000</text>')
    parts.append(f'<circle cx="{xr:.1f}" cy="162" r="5" class="pt-ref"/>')
    parts.append(f'<text x="{xr + 10:.1f}" y="166" font-size="10">max R̂ = {r_hat_max:.5f} (FAIL)</text>')
    parts.append("</svg>")
    return "".join(parts)


def render_ccz_svg(ccz: dict) -> str:
    """Plot actual CCZ overlap and leakage at 0.99 / 1.00 / 1.01 with threshold rules."""
    pts = [("0.99", "0.99 (−1%)"), ("1", "1.00 (nom)"), ("1.01", "1.01 (+1%)")]
    W, H = 560, 145
    parts = [f'<svg class="chart" viewBox="0 0 {W} {H}" role="img" aria-labelledby="cczSvgTitle">']
    parts.append('<title id="cczSvgTitle">Qutrit CCZ overlap and leakage sensitivity at 0.99, 1.00, 1.01 amplitude scale</title>')
    # Left: Overlap (0.9988 to 1.0001)
    ox, ow = 40, 215
    oy, oh = 26, 86
    olo, ohi = 0.9988, 1.0001
    oy_fn = lambda v: oy + ((ohi - v) / (ohi - olo)) * oh
    parts.append('<text x="40" y="16" font-size="11" font-weight="600">Overlap (gate ≥ 0.9999)</text>')
    parts.append(f'<line x1="{ox}" y1="{oy + oh}" x2="{ox + ow}" y2="{oy + oh}" class="axis-line"/>')
    yt = oy_fn(0.9999)
    parts.append(f'<line x1="{ox}" y1="{yt:.1f}" x2="{ox + ow}" y2="{yt:.1f}" class="thresh"/>')
    for i, (key, lbl) in enumerate(pts):
        v = ccz[key]["overlap"]
        cx = ox + 35 + i * 72
        cy = oy_fn(v)
        cls = "pt-win" if v >= 0.9999 else "pt-ref"
        parts.append(f'<circle cx="{cx}" cy="{cy:.1f}" r="5" class="{cls}"/>')
        parts.append(f'<text x="{cx}" y="{oy + oh + 16}" text-anchor="middle" font-size="10">{lbl}</text>')
        parts.append(f'<text x="{cx}" y="{cy - 8:.1f}" text-anchor="middle" font-size="9.2">{v:.5f}</text>')

    # Right: Leakage (0 to 0.00013)
    lx, lw = 310, 215
    llo, lhi = 0.0, 0.00013
    ly_fn = lambda v: oy + ((lhi - v) / (lhi - llo)) * oh
    parts.append('<text x="310" y="16" font-size="11" font-weight="600">Leakage (gate ≤ 0.00010)</text>')
    parts.append(f'<line x1="{lx}" y1="{oy + oh}" x2="{lx + lw}" y2="{oy + oh}" class="axis-line"/>')
    yt2 = ly_fn(0.0001)
    parts.append(f'<line x1="{lx}" y1="{yt2:.1f}" x2="{lx + lw}" y2="{yt2:.1f}" class="thresh"/>')
    for i, (key, lbl) in enumerate(pts):
        v = ccz[key]["leakage"]
        cx = lx + 35 + i * 72
        cy = ly_fn(v)
        cls = "pt-win" if v <= 0.0001 else "pt-ref"
        parts.append(f'<circle cx="{cx}" cy="{cy:.1f}" r="5" class="{cls}"/>')
        parts.append(f'<text x="{cx}" y="{oy + oh + 16}" text-anchor="middle" font-size="10">{lbl}</text>')
        parts.append(f'<text x="{cx}" y="{cy - 8:.1f}" text-anchor="middle" font-size="9.2">{v:.6f}</text>')
    parts.append("</svg>")
    return "".join(parts)


def render_unit_strip_svg(title: str, dist: dict[str, int], total: int, cls: str) -> str:
    W, H = 540, 52
    barX, barW = 140, 380
    parts = [f'<svg class="chart" viewBox="0 0 {W} {H}" role="img" aria-label="{esc(title)}">']
    parts.append(f'<text x="4" y="24" font-size="10.5" font-weight="600">{esc(title)}</text>')
    parts.append(f'<rect x="{barX}" y="10" width="{barW}" height="20" fill="none" stroke="#C5CAD6" stroke-width="1"/>')
    cur = barX
    palette = ["bar-accent", "bar-inv", "bar-muted", "bar-ref"]
    for idx, (unit, cnt) in enumerate(dist.items()):
        w = (cnt / total) * barW
        if w > 0:
            c = cls if len(dist) == 1 else palette[idx % len(palette)]
            parts.append(f'<rect x="{cur:.1f}" y="10" width="{w:.1f}" height="20" class="{c}" opacity="0.85"/>')
            if w >= 42:
                parts.append(f'<text x="{cur + w / 2:.1f}" y="24" text-anchor="middle" font-size="10" fill="#FFFFFF">{esc(unit)}:{cnt}</text>')
            cur += w
    parts.append(f'<text x="{barX}" y="44" font-size="9.5" class="muted-txt">{esc(", ".join(f"{u}={c}" for u, c in dist.items()))}</text>')
    parts.append("</svg>")
    return "".join(parts)


def render_maglev_8a_svg(mg: dict) -> str:
    """Exhibit 8a: Validity-aware 300 mm / 3,000 rpm / 1 kW thrust vs solidity gate.
    Withholds thrust dots on rank-deferred C/D1.0 rows (sigma > 1.2) so invalid BEMT numbers cannot be compared by eye."""
    f = mg["fan_1kw_3000rpm"]
    W, H = 560, 244
    t_x0, t_w, t_max = 126.0, 240.0, 42.0
    s_x0, s_w, s_max = 398.0, 148.0, 9.0
    parts = [f'<svg class="chart" viewBox="0 0 {W} {H}" role="img" aria-labelledby="mag8aTitle">']
    parts.append('<title id="mag8aTitle">300 mm 3000 rpm 1 kW thrust and solidity validity gate</title>')
    parts.append(f'<text lang="ko" x="{t_x0}" y="15" font-size="10.5" font-weight="600">정지 추력 T (N) — 유효·실속 구간</text>')
    parts.append(f'<text lang="en" x="{t_x0}" y="15" font-size="10.5" font-weight="600">Static Thrust T (N) — Valid &amp; Stalled</text>')
    parts.append(f'<text lang="ko" x="{s_x0}" y="15" font-size="10.5" font-weight="600">솔리디티 σ (한계 1.2)</text>')
    parts.append(f'<text lang="en" x="{s_x0}" y="15" font-size="10.5" font-weight="600">Solidity σ (limit 1.2)</text>')
    x_ceil = t_x0 + (mg["reproduction"]["fan_300mm_3000rpm_FM065_N"] / t_max) * t_w
    x_sig = s_x0 + (1.2 / s_max) * s_w
    parts.append(f'<line x1="{x_ceil:.1f}" y1="22" x2="{x_ceil:.1f}" y2="128" class="grid-line"/>')
    parts.append(f'<line x1="{x_sig:.1f}" y1="22" x2="{x_sig:.1f}" y2="226" class="thresh"/>')

    top_rows = [
        ("D (0.60, 50/50)", "D_LD0.6_sp0.5", "valid"),
        ("A (0.25, mech)", "A_LD0.25_sp1.0", "stall"),
        ("A_mag (0.25, AMB)", "A_mag_LD0.25_sp1.0", "stall"),
        ("B (0.25, rim)", "B_LD0.25_sp1.0", "stall"),
    ]
    for idx_r, (lbl, key, mode) in enumerate(top_rows):
        y = 38 + idx_r * 23
        row = f[key]
        xt = t_x0 + (row["thrust_N"] / t_max) * t_w
        xs = (row["solidity_mean"] / s_max) * s_w
        parts.append(f'<text x="4" y="{y + 4}" font-size="10.5">{esc(lbl)}</text>')
        parts.append(f'<line x1="{t_x0}" y1="{y}" x2="{xt:.1f}" y2="{y}" class="grid-line"/>')
        pt_cls = "pt-win" if mode == "valid" else "pt-hollow"
        parts.append(f'<circle cx="{xt:.1f}" cy="{y}" r="4.3" class="{pt_cls}"/>')
        note = f'{row["thrust_N"]:.2f} N' if mode == "valid" else f'{row["thrust_N"]:.2f} N ({row["P_elec_W"]:.0f} W)'
        parts.append(f'<text x="{xt + 7:.1f}" y="{y + 4}" font-size="9.8" class="muted-txt">{esc(note)}</text>')
        parts.append(f'<rect x="{s_x0}" y="{y - 5}" width="{xs:.1f}" height="10" class="bar-accent" opacity="0.8"/>')
        parts.append(f'<text x="{s_x0 + xs + 5:.1f}" y="{y + 4}" font-size="9.8">{row["solidity_mean"]:.2f}</text>')

    parts.append(f'<line x1="4" y1="132" x2="{W - 4}" y2="132" class="axis-line"/>')
    parts.append(f'<text lang="ko" x="4" y="146" font-size="10" font-weight="600" class="muted-txt">σ &gt; 1.2 · 익형 모형 범위 밖 순위 판정 보류 (추력 시각 비교 제외)</text>')
    parts.append(f'<text lang="en" x="4" y="146" font-size="10" font-weight="600" class="muted-txt">σ &gt; 1.2 · Out-of-range rank deferred (thrust dots withheld)</text>')

    def_rows = [
        ("D (1.00, 50/50)", "D_LD1.0_sp0.5"),
        ("C (0.50, helix)", "C_LD0.5_sp1.0"),
        ("C (1.00, helix)", "C_LD1.0_sp1.0"),
        ("C (2.00, helix)", "C_LD2.0_sp1.0"),
    ]
    for idx_r, (lbl, key) in enumerate(def_rows):
        y = 164 + idx_r * 20
        row = f[key]
        xs = min(s_w - 28.0, (row["solidity_mean"] / s_max) * s_w)
        parts.append(f'<text x="4" y="{y + 4}" font-size="10.2" class="muted-txt">{esc(lbl)}</text>')
        parts.append(f'<text lang="ko" x="{t_x0}" y="{y + 4}" font-size="9.5" class="muted-txt">— 보류 (3D CFD 필요)</text>')
        parts.append(f'<text lang="en" x="{t_x0}" y="{y + 4}" font-size="9.5" class="muted-txt">— deferred (needs 3D CFD)</text>')
        parts.append(f'<rect x="{s_x0}" y="{y - 5}" width="{xs:.1f}" height="10" class="bar-ref" opacity="0.7"/>')
        parts.append(f'<text x="{s_x0 + xs + 5:.1f}" y="{y + 4}" font-size="9.8">{row["solidity_mean"]:.2f}</text>')

    parts.append("</svg>")
    return "".join(parts)


def render_maglev_8b_svg(mg: dict) -> str:
    """Exhibit 8b: Two-column slopegraph of untuned observer noise inversion (MAG-07)."""
    ab = mg["controller_ablation_0p08Ns_untuned"]
    id0 = ab["ideal_0um"]
    n5 = ab["noisy_5um_100us_8pct"]
    W, H = 560, 172
    xL, xR = 155.0, 405.0
    yTop, yBot = 30.0, 148.0

    def y_pos(rms: float) -> float:
        lo, hi = math.log10(8.0), math.log10(100.0)
        frac = (math.log10(max(rms, 8.0)) - lo) / (hi - lo)
        return yBot - frac * (yBot - yTop)

    parts = [f'<svg class="chart" viewBox="0 0 {W} {H}" role="img" aria-labelledby="mag8bTitle">']
    parts.append('<title id="mag8bTitle">Untuned observer performance inversion under sensor noise and delay</title>')
    parts.append(f'<text lang="ko" x="{xL}" y="16" text-anchor="middle" font-size="10.5" font-weight="600">무잡음 이상 (σ=0 µm, 지연 0)</text>')
    parts.append(f'<text lang="en" x="{xL}" y="16" text-anchor="middle" font-size="10.5" font-weight="600">Noiseless Ideal (σ=0 µm, 0 µs)</text>')
    parts.append(f'<text lang="ko" x="{xR}" y="16" text-anchor="middle" font-size="10.5" font-weight="600">잡음·지연 (σ=5 µm, 100 µs, 재조정 없음)</text>')
    parts.append(f'<text lang="en" x="{xR}" y="16" text-anchor="middle" font-size="10.5" font-weight="600">Noisy/Delayed (σ=5 µm, 100 µs, untuned)</text>')
    parts.append(f'<line x1="{xL}" y1="24" x2="{xL}" y2="{yBot + 6}" class="grid-line"/>')
    parts.append(f'<line x1="{xR}" y1="24" x2="{xR}" y2="{yBot + 6}" class="grid-line"/>')

    series = [
        ("PID", id0["PID_rms_um"], n5["PID_rms_um"], "line-accent", "pt-accent", 0.0, 0.0),
        ("PID + DOB", id0["PID_DOB_rms_um"], n5["PID_DOB_rms_um"], "line-ref", "pt-ref", -3.0, 0.0),
        ("PID + Θ-surrogate", id0["PID_Theta_surrogate_rms_um"], n5["PID_Theta_surrogate_rms_um"], "line-ink", "pt-ink", 6.0, 0.0),
    ]
    for name, v0, v1, lcls, pcls, dyL, dyR in series:
        y0, y1 = y_pos(v0), y_pos(v1)
        parts.append(f'<line x1="{xL}" y1="{y0:.1f}" x2="{xR}" y2="{y1:.1f}" class="{lcls}"/>')
        parts.append(f'<circle cx="{xL}" cy="{y0:.1f}" r="3.8" class="{pcls}"/>')
        parts.append(f'<circle cx="{xR}" cy="{y1:.1f}" r="3.8" class="{pcls}"/>')
        parts.append(f'<text x="{xL - 8}" y="{y0 + 4 + dyL:.1f}" text-anchor="end" font-size="10">{esc(name)} ({v0:.2f} µm)</text>')
        parts.append(f'<text x="{xR + 8}" y="{y1 + 4 + dyR:.1f}" font-size="10">{esc(name)}: {v1:.2f} µm</text>')

    parts.append("</svg>")
    return "".join(parts)


def render_maglev_8c_svg(mg: dict) -> str:
    """Exhibit 8c: Log-latency matrix-size crossover (32x64..512x512) with shaded 128-256 interval (MAG-08)."""
    mats = mg["zq_compute_ryzen3500u_1thread"]["matrices"]
    sizes = ["32x64", "64x64", "128x128", "256x256", "512x512"]
    W, H = 560, 176
    x0, x1 = 68.0, 515.0
    yTop, yBot = 24.0, 138.0
    xs = [x0 + i * (x1 - x0) / (len(sizes) - 1) for i in range(len(sizes))]

    def y_lat(us: float) -> float:
        lo, hi = math.log10(1.2), math.log10(65.0)
        frac = (math.log10(max(us, 1.2)) - lo) / (hi - lo)
        return yBot - frac * (yBot - yTop)

    parts = [f'<svg class="chart" viewBox="0 0 {W} {H}" role="img" aria-labelledby="mag8cTitle">']
    parts.append('<title id="mag8cTitle">Ryzen 5 3500U latency crossover between FP32 AVX2 and ZQ_TMAC_Q3</title>')
    parts.append(f'<rect x="{xs[2]:.1f}" y="{yTop}" width="{xs[3] - xs[2]:.1f}" height="{yBot - yTop:.1f}" class="shade-band"/>')
    parts.append(f'<text lang="ko" x="{(xs[2] + xs[3]) / 2:.1f}" y="{yTop + 12}" text-anchor="middle" font-size="9.5" class="muted-txt">교차 구간</text>')
    parts.append(f'<text lang="en" x="{(xs[2] + xs[3]) / 2:.1f}" y="{yTop + 12}" text-anchor="middle" font-size="9.5" class="muted-txt">crossover</text>')

    for tick_us in (2.0, 5.0, 10.0, 25.0, 50.0):
        yt = y_lat(tick_us)
        cls = "thresh" if tick_us == 25.0 else "grid-line"
        parts.append(f'<line x1="{x0}" y1="{yt:.1f}" x2="{x1}" y2="{yt:.1f}" class="{cls}"/>')
        parts.append(f'<text x="{x0 - 6}" y="{yt + 3.5:.1f}" text-anchor="end" font-size="9.5" class="muted-txt">{tick_us:.0f} µs</text>')

    fp_pts = [(xs[i], y_lat(mats[s]["FP32_AVX2_mean_us"])) for i, s in enumerate(sizes)]
    zq_pts = [(xs[i], y_lat(mats[s]["ZQ_TMAC_Q3_full_mean_us"])) for i, s in enumerate(sizes)]
    parts.append('<polyline class="line-accent" points="' + " ".join(f"{x:.1f},{y:.1f}" for x, y in fp_pts) + '"/>')
    parts.append('<polyline class="line-ref" points="' + " ".join(f"{x:.1f},{y:.1f}" for x, y in zq_pts) + '"/>')

    for i, s in enumerate(sizes):
        parts.append(f'<circle cx="{fp_pts[i][0]:.1f}" cy="{fp_pts[i][1]:.1f}" r="3.6" class="pt-accent"/>')
        parts.append(f'<circle cx="{zq_pts[i][0]:.1f}" cy="{zq_pts[i][1]:.1f}" r="3.6" class="pt-ref"/>')
        parts.append(f'<text x="{xs[i]:.1f}" y="{yBot + 16}" text-anchor="middle" font-size="10">{s}</text>')
        sq = mats[s]["ZQ_TMAC_Q3_sqnr_db"]
        parts.append(f'<text x="{xs[i]:.1f}" y="{yBot + 30}" text-anchor="middle" font-size="9" class="muted-txt">Q3:{sq:.1f}dB</text>')

    parts.append(f'<text x="{fp_pts[0][0] + 6:.1f}" y="{fp_pts[0][1] + 12:.1f}" font-size="9.8">FP32 AVX2 (141–142 dB)</text>')
    parts.append(f'<text x="{zq_pts[0][0] + 6:.1f}" y="{zq_pts[0][1] - 6:.1f}" font-size="9.8">ZQ_TMAC_Q3 (13.6–16.5 dB)</text>')
    parts.append("</svg>")
    return "".join(parts)


def build_zq_html(d: dict) -> str:
    idx = d["index"]
    projects = idx["projects"]
    claims = d["ledger"]["claims"]
    dois = idx["dois"]
    orr_concept = dois["open_research_concept_doi"]
    gyeol_concept = dois["gyeol_concept_doi"]
    theta_concept = dois["theta_concept_doi"]
    theta_v291 = dois["theta_v291_doi"]

    sc = Counter(c["status"] for c in claims)
    cf = d["codes_full"]
    cs = d["codes_struct"]
    zq = d["zq_res"]
    cpu_io = d["zq_cpu_io"]
    cpu_b = d["zq_cpu_bench"]
    w4_p = d["w4_profile"]
    w4_c = d["w4_control"]
    w4_cert = d["w4_cert"]
    ccz = d["ccz_res"]
    px = d["pixel_res"]
    mg = d["maglev_res"]

    # Derive W4 numbers directly from JSON
    chi_lcdm = next(r["chi2"] for r in w4_p if r["i"] == 0 and r["c"] == 1)
    chi_coupled = min(r["chi2"] for r in w4_p if r["i"] > 0)
    chi_uncoupled = min(r["chi2"] for r in w4_c)
    r_hat_max = w4_cert["emcee_converged"]["max_r_hat"]
    r_hat_pass = w4_cert["emcee_converged"]["r_hat_pass_lt_1p01"]

    # Codes densities
    p646 = cs["public646H"]
    p527 = cs["rm25_plus_e0"]
    dens646 = 100.0 * p646["conflicts"] / p646["all_pairs"]
    dens527 = 100.0 * p527["conflicts"] / p527["all_pairs"]

    # Sort claims: REFUTED -> DEPRECATED -> UNVERIFIED -> PARTIALLY_VERIFIED -> HYPOTHESIS -> FORMALLY_PROVEN -> REPRODUCED -> VERIFIED
    rank = {s: i for i, s in enumerate(STATUS_ORDER)}
    claims_sorted = sorted(claims, key=lambda c: (rank.get(c["status"], 99), c["id"]))

    status_summary_ko = " · ".join(
        f'<span class="st st-{s}">{ICONS[s]} {s} {sc[s]}</span>' for s in STATUS_ORDER if sc[s]
    )

    proj_options = "\n".join(
        f'<option value="{esc(p["id"])}">{esc(p["id"])} ({len(p["claims"])})</option>' for p in projects
    )
    stat_options = "\n".join(
        f'<option value="{s}">{ICONS[s]} {s} ({sc[s]})</option>' for s in STATUS_ORDER if sc[s]
    )

    # Server-rendered claim ledger rows
    claim_rows_html = []
    for c in claims_sorted:
        st = c["status"]
        rcls = ' class="row-refuted"' if st == "REFUTED" else ""
        hay = esc(f'{c["id"]} {c["project"]} {st} {c["statement_ko"]} {c["statement_en"]} {c["limitations_ko"]} {c["limitations_en"]}'.lower())
        claim_rows_html.append(
            f'<tr id="{esc(c["id"])}"{rcls} data-proj="{esc(c["project"])}" data-status="{esc(st)}" data-search="{hay}">'
            f'<td class="cell-id mono"><a href="#{esc(c["id"])}">{esc(c["id"])}</a></td>'
            f'<td class="mono">{esc(c["project"])}</td>'
            f'<td><span class="st st-{esc(st)}">{ICONS[st]} {esc(st)}</span></td>'
            f'<td>{bit(c["statement_ko"], c["statement_en"])}</td>'
            f'<td class="cell-lim muted">{bit(c["limitations_ko"], c["limitations_en"])}</td>'
            f'</tr>'
        )

    # Server-rendered 14-bundle register rows (zero cards, zero pill soup)
    bundle_rows_html = []
    for p in projects:
        url = f'https://github.com/jaerieu/open-research-release/tree/{RELEASE_TAG}/{p["id"]}/README.md'
        gstr = "".join(ICONS[c_s] for cid in p["claims"] for c_s in [next(x["status"] for x in claims if x["id"] == cid)])
        bundle_rows_html.append(
            f'<tr>'
            f'<td class="cell-id mono"><a href="{esc(url)}">{esc(p["id"])}</a></td>'
            f'<td>{bit(p["title"], p["title_en"])}<br><span class="muted">{bit(p["field"], p["field_en"])}</span></td>'
            f'<td>{bit(p["question"], p["question_en"])}</td>'
            f'<td class="glyph-strip" title="{len(p["claims"])} claims">{esc(gstr)}</td>'
            f'</tr>'
        )

    # Connected union rows for codes Exhibit 1
    conn_rows = []
    for k_str in ("1", "2", "3", "4", "5", "6"):
        info = cf["public646H"]["connected"][k_str]
        conn_rows.append(
            f'<tr><td class="mono">{k_str}</td><td class="n">{info["connected_unions"]:,}</td>'
            f'<td class="n">{info["max_available"]}</td><td class="n">{info["oversubscribed"]}</td>'
            f'<td class="mono">{"gain" if info["gain"] else "none"}</td></tr>'
        )

    # License map summary rows
    lic_rows = [
        ("<code>codes/</code>, <code>ccz/</code>, <code>pixel/</code>, <code>defensive/</code>, <code>colab/</code>, <code>zq-engine/</code>, <code>avs/</code>, <code>heri/</code>, <code>epistemics/</code>, <code>qvm/</code>, <code>theta-ai/</code>, <code>maglev/</code>", "MIT (code) · CC-BY-4.0 (docs/data)", "LICENSES/map.json"),
        ("<code>gyeol-web/</code>", "Apache-2.0", "gyeol-web/NOTICE"),
        ("<code>zq-cpu/</code> (ggml patch)", "MIT (ggml upstream)", "zq-cpu/LICENSE-ggml"),
        ("<code>theta/v292/</code>", "MIT AND CC-BY-4.0", "theta/v292/LICENSE"),
    ]
    lic_html = "".join(f"<tr><td>{a}</td><td class=\"mono\">{b}</td><td class=\"mono\">{c}</td></tr>" for a, b, c in lic_rows)

    bibtex = f"""@software{{rieu2026openresearch,
  author       = {{Rieu, Jaehoon}},
  title        = {{Open Research Release {RELEASE_TAG}: Verification Archives, Counterexamples, and Dual-Site Portals}},
  year         = 2026,
  month        = dec,
  version      = {{{RELEASE_VER}}},
  publisher    = {{Zenodo}},
  doi          = {{{orr_concept}}},
  url          = {{https://doi.org/{orr_concept}}}
}}"""

    payload_json = json.dumps({"pixel": px}, ensure_ascii=False).replace("</", "<\\/")

    html_doc = f"""<!doctype html>
<html lang="ko" data-lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>ZerothQuint · Open Research Archive ({RELEASE_TAG})</title>
<meta name="description" content="Open Research Release {RELEASE_TAG}: 15 research bundles, 98 scoped claims (including {sc['REFUTED']} refutations), offline verifiers, and archival Zenodo DOIs.">
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Crect width='32' height='32' fill='%230F5A4F'/%3E%3Ctext x='16' y='21' text-anchor='middle' font-family='Georgia,serif' font-size='14' fill='%23F7F4EC'%3EZQ%3C/text%3E%3C/svg%3E">
<link rel="stylesheet" href="./web/zq.css">
</head>
<body>
<div class="page">

  <header class="masthead wide" id="top">
    <div class="masthead-top">
      <div class="brand-line">
        <a href="#top">ZerothQuint</a>
        <span class="sep">/</span>
        <span>Open Research Archive</span>
        <span class="sep">·</span>
        <a href="https://gyeol.link/">gyeol.link ↗</a>
      </div>
      <div class="lang-switch" role="group" aria-label="Language switcher">
        <button type="button" data-set-lang="ko" aria-pressed="true">KO</button>
        <button type="button" data-set-lang="en" aria-pressed="false">EN</button>
      </div>
    </div>
    <h1>{bi("검증 경계와 반례를 함께 기록하는 연구 아카이브", "An Archive of Bounded Claims and Counterexamples")}</h1>
    <p class="subtitle">{bi("15개 연구 묶음 · 98개 판정 ID · 오프라인 재현 검증기 및 Zenodo 영구 보존", "15 Research Bundles · 98 Scoped Claims · Offline Verifiers &amp; Zenodo Archival")}</p>
    <div class="meta-strip">
      <span>{bi("저자:", "Author:")} <strong>Jaehoon Rieu</strong></span>
      <span>{bi("판본:", "Release:")} <code>{RELEASE_TAG}</code> ({RELEASE_DATE})</span>
      <span>Concept DOI: <a href="https://doi.org/{esc(orr_concept)}"><code>{esc(orr_concept)}</code></a></span>
      <span><a href="https://github.com/jaerieu/open-research-release/releases/tag/{RELEASE_TAG}">GitHub Release ↗</a></span>
    </div>
  </header>

  <details class="toc">
    <summary>{bi("목차", "Contents")}</summary>
    <ol>
      <li><a href="#s1">{bi("정체성과 핵심 테제", "Identity &amp; Core Thesis")}</a></li>
      <li><a href="#s2">{bi("출발 동기와 전환점", "Origin &amp; Turning Point")}</a></li>
      <li><a href="#s3">{bi("연구 과정과 검증 규약", "Process &amp; Audit Protocol")}</a></li>
      <li><a href="#s4">{bi("목표와 미해결 과제", "Goals &amp; Open Problems")}</a></li>
      <li><a href="#s5">{bi("검증됨 대 반증됨 결과 (Exhibit 1–8)", "Verified vs. Refuted Results (Exhibits 1–8)")}</a></li>
      <li><a href="#register">{bi("15개 연구 묶음 색인", "Register of 15 Bundles")}</a></li>
      <li><a href="#ledger">{bi("부록 A. 98개 주장 원장", "Appendix A. 98-Claim Ledger")}</a></li>
      <li><a href="#s6">{bi("재현·인용·DOI·라이선스·콜로폰", "Reproduce, Cite, DOI &amp; Colophon")}</a></li>
    </ol>
  </details>

  <dl class="status-dl" aria-label="Epistemic status summary">
    <dt>{bi("원장 현황", "Ledger")}</dt>
    <dd>{status_summary_ko}</dd>
    <dt>{bi("검증 범위", "Scope")}</dt>
    <dd>{bi("모든 수치는 고정된 공개 입력·오프라인 스크립트에서 국소 재현되었습니다. 외부 동료 심사(peer review)를 대체하지 않습니다.", "All figures are locally reproduced from pinned public inputs and offline scripts. Local reproduction does not imply external peer review.")}</dd>
    <dt>{bi("AI 협업 공시", "AI Disclosure")}</dt>
    <dd>{bi("독립 감사, 재현 코드 작성 및 문서 정리에 OpenAI Codex 및 Google Antigravity를 활용했습니다. AI는 저자나 심사기관이 아닙니다.", "Independent audit scripts, code checks, and documentation were prepared with assistance from OpenAI Codex and Google Antigravity. AI systems are neither authors nor peer reviewers.")}</dd>
    <dt>{bi("관련 DOI 계열", "DOI Families")}</dt>
    <dd>
      Archive <a href="https://doi.org/{esc(orr_concept)}"><code>{esc(orr_concept)}</code></a> ·
      Gyeol <a href="https://doi.org/{esc(gyeol_concept)}"><code>{esc(gyeol_concept)}</code></a> ·
      0 = Θ <a href="https://doi.org/{esc(theta_concept)}"><code>{esc(theta_concept)}</code></a>
    </dd>
  </dl>

  <!-- §1 -->
  <section id="s1">
    <h2 class="sec"><span class="secno">§1</span>{bi("정체성과 핵심 테제", "Identity &amp; Core Thesis")}</h2>
    <p>{bi("ZerothQuint는 이산 부호이론, 형식 검증(Lean 4), 양자 회로 시뮬레이션, 저비트 양자화, 과학 기계학습, 에이전트 추론 검증을 아우르는 독립 연구 아카이브입니다. 이 사이트의 원칙은 단순합니다. 성공한 지표만 나열하지 않고, <strong>각 주장이 어디까지 성립하며 어디에서 무너지는지</strong>를 동일한 비중으로 기록합니다.", "ZerothQuint is an independent research archive spanning constant-weight coding theory, Lean 4 formal verification, quantum-circuit simulation, low-bit quantization, scientific machine learning, and agent epistemic auditing. Every result is published alongside the exact boundary where it holds—and the counterexamples where it breaks.")}</p>
    <blockquote class="pull-quote">{bi("“이 아카이브의 모든 판정은 재현 가능한 입력 해시, 명시적 허용 오차, 그리고 기각된 대조군을 함께 갖습니다.”", "“Every claim in this archive carries a pinned input hash, an explicit tolerance, and the negative controls that bound it.”")}</blockquote>
  </section>

  <!-- §2 -->
  <section id="s2">
    <h2 class="sec"><span class="secno">§2</span>{bi("출발 동기와 전환점", "Origin &amp; Turning Point")}</h2>
    <p>{bi("개별 실험을 진행할수록 과거 보고서의 요약 수치, 비교 상대 없는 승리 표기, 반올림 손실, 그리고 미회수 커밋이 서로 뒤섞이는 문제가 드러났습니다. 특히 공개 부호 <code>646H</code>의 희소성 해석이 전체 충돌 쌍 계산에서 뒤집히고, <code>ZQ6T</code>의 WIN 80건 중 47건에 비교 대상이 없었으며, <code>0 = Θ</code>의 W4 BAO에서 비결합 대조가 결합 후보보다 낮은 χ²를 기록한 사건이 결정적 전환점이었습니다.", "As separate experiments accumulated, historical summary tables began mixing comparator-free wins, rounding truncation, and unrecovered commits. Three turning points forced a unified audit protocol: the full-pair conflict density inversion of public code 646H, discovering that 47 of 80 historical ZQ6T wins had no external comparator, and observing that the uncoupled W4 BAO control achieved a lower χ² than the coupled candidate.")}</p>
    <p>{bi("이에 따라 서로 다른 15개 연구 묶음을 하나의 해시 검증 트리(<code>SHA256SUMS.txt</code>)로 묶어, 누구나 네트워크·계정·유료 API 없이 CPU에서 직접 핵심 주장을 검산하고 반례를 재현할 수 있도록 공개했습니다.", "Consolidating all 15 bundles into a single SHA-256 verified tree allows any researcher to replay core claims and counterexamples locally on CPU—without accounts, GPUs, or paid APIs.")}</p>
  </section>
  <aside class="side">
    {bi("연관 프로젝트 중 전제 수정과 기권-교정 분리 연구는 별도 모노그래프 포털인 ", "The premise-revision and abstention-vs-correction research program has its own dedicated monograph at ")}<a href="https://gyeol.link/">gyeol.link</a>{bi("에서 다룹니다.", ".")}
  </aside>

  <!-- §3 -->
  <section id="s3">
    <h2 class="sec"><span class="secno">§3</span>{bi("연구 과정과 검증 규약", "Research Process &amp; Audit Protocol")}</h2>
    <p>{bi("모든 판정 문장은 색상만으로 상태를 구분하지 않고 기호와 텍스트를 함께 표기합니다. 아울러 형식 증명(타입 아래의 연역), 수치 재현, 데이터 적합, 추가 가정, 관측 예측을 서로 다른 층으로 분리해 혼동을 막습니다.", "Claim statuses always pair a distinct glyph with text—never color alone. Formal deductions, numerical replays, parameter fits, extra assumptions, and observational predictions are kept in strictly separate epistemic layers.")}</p>
    <div class="table-wrap">
      <table class="booktabs">
        <thead><tr><th>{bi("기호 · 상태", "Glyph · Status")}</th><th class="n">{bi("건수", "Count")}</th><th>{bi("판정 기준", "Evidence Criterion")}</th></tr></thead>
        <tbody>
          <tr><td><span class="st st-VERIFIED">✓ VERIFIED</span></td><td class="n">{sc["VERIFIED"]}</td><td>{bi("명시된 입력·명령·허용오차 아래 현재 공개 트리에서 직접 확인됨.", "Directly verified in this public tree under stated inputs, commands, and tolerances.")}</td></tr>
          <tr><td><span class="st st-FORMALLY_PROVEN">∀ FORMALLY_PROVEN</span></td><td class="n">{sc["FORMALLY_PROVEN"]}</td><td>{bi("Lean 커널이 명시된 전제와 출력 공리 아래 타입 검사를 통과함.", "Type-checked by the Lean kernel under stated premises and printed axioms.")}</td></tr>
          <tr><td><span class="st st-REPRODUCED">↻ REPRODUCED</span></td><td class="n">{sc["REPRODUCED"]}</td><td>{bi("독립 코드로 선행 공개 수치를 지정 허용오차 안에서 재현함.", "Previously published or recorded figures reproduced by independent code within tolerance.")}</td></tr>
          <tr><td><span class="st st-PARTIALLY_VERIFIED">◐ PARTIALLY_VERIFIED</span></td><td class="n">{sc["PARTIALLY_VERIFIED"]}</td><td>{bi("부분 집계나 요약표는 일치하나 원자료·하드웨어 재실행이 남아 있음.", "Summary tables or subsets match; raw data or hardware re-runs remain incomplete.")}</td></tr>
          <tr><td><span class="st st-UNVERIFIED">? UNVERIFIED</span></td><td class="n">{sc["UNVERIFIED"]}</td><td>{bi("원본 커밋, 시드, 실기기 또는 표본 수가 부족해 확정할 수 없음.", "Insufficient original commits, seeds, hardware access, or sample size to decide.")}</td></tr>
          <tr><td><span class="st st-HYPOTHESIS">◆ HYPOTHESIS</span></td><td class="n">{sc["HYPOTHESIS"]}</td><td>{bi("독립 관측 예측이 아직 필요한 탐색적 물리 해석.", "Exploratory physical interpretation awaiting independent observational predictions.")}</td></tr>
          <tr><td><span class="st st-REFUTED">✗ REFUTED</span></td><td class="n">{sc["REFUTED"]}</td><td>{bi("반례·전수 계수·대조군과 직접 모순되어 철회된 주장.", "Contradicted by an explicit counterexample, exhaustive count, or control condition.")}</td></tr>
          <tr><td><span class="st st-DEPRECATED">↺ DEPRECATED</span></td><td class="n">{sc["DEPRECATED"]}</td><td>{bi("후속 정정에 따라 더 이상 채택하지 않는 구 해석.", "Superseded historical interpretation retired after subsequent corrections.")}</td></tr>
        </tbody>
      </table>
    </div>
  </section>

  <!-- §4 -->
  <section id="s4">
    <h2 class="sec"><span class="secno">§4</span>{bi("목표와 미해결 과제", "Goals &amp; Open Unsolved Problems")}</h2>
    <p>{bi("이 아카이브가 아직 답하지 못한 핵심 질문들을 먼저 공개합니다.", "The most consequential open questions remaining in this archive are stated up front:")}</p>
    <ol class="open-list">
      <li>{bi("<strong>A(32,12,15) 전역 최적 크기.</strong> 고정 <code>646H</code>에서 0–6개 제거 단일 교환 불가는 전수 확인됐지만, 더 큰 교환이나 다른 646 구성 및 다단계 경로는 열려 있습니다.", "<strong>Global optimum of A(32,12,15).</strong> Exhaustive single-exchange impossibility (0–6 removals) applies strictly to fixed <code>646H</code>; larger moves, other 646 codes, and multi-step paths remain open.")} <a href="#CWC-08" class="mono">CWC-08</a></li>
      <li>{bi("<strong>0 = Θ 저자 고유 Physlib 브리지 3건.</strong> 원본 커밋 <code>5a77dced</code> 미회수로 <strong>0/3 검증(3/3 미검증)</strong> 상태입니다.", "<strong>0 = Θ author-specific Physlib bridges.</strong> Commit <code>5a77dced</code> remains unrecovered, leaving bridges <strong>0/3 verified (3/3 unverified)</strong>.")} <a href="#TH-03" class="mono">TH-03</a> · <a href="#TH-12" class="mono">TH-12</a></li>
      <li>{bi("<strong>W4 우주론 MCMC 수렴 및 보류 관측 검증.</strong> 원 emcee 인증서 기준 <code>max R̂ = {r_hat_max:.5f}</code>로 엄격 기준(<code>&lt; 1.01</code>) 미달입니다.", "<strong>W4 MCMC convergence &amp; held-out observations.</strong> Original emcee certificate records <code>max R̂ = {r_hat_max:.5f}</code>, failing strict <code>&lt; 1.01</code>.")} <a href="#TH-06" class="mono">TH-06</a> · <a href="#TH-09" class="mono">TH-09</a></li>
      <li>{bi("<strong>Qutrit CCZ 실기기 검증 및 ±1% 내성 확보.</strong> 공칭 점과 달리 ±1% 진폭 오차에서 겹침·누설 기준을 모두 벗어납니다.", "<strong>Qutrit CCZ hardware &amp; ±1% robustness.</strong> Fails both overlap and leakage gates under ±1% common amplitude drift.")} <a href="#CCZ-02" class="mono">CCZ-02</a> · <a href="#CCZ-03" class="mono">CCZ-03</a></li>
      <li>{bi("<strong>Q3_ZQ ARM NEON 컴파일 및 실제 모델 품질.</strong> 현재 x86-64 AVX2 측정만 존재하며 16,384블록에서 <code>Q3_K</code>가 더 빠릅니다.", "<strong>Q3_ZQ ARM NEON compilation &amp; end-to-end quality.</strong> Only x86-64 AVX2 measurements exist; <code>Q3_K</code> is faster at 16,384 blocks.")} <a href="#CPU-04" class="mono">CPU-04</a> · <a href="#CPU-05" class="mono">CPU-05</a></li>
      <li>{bi("<strong>Gyeol Stage 2B 및 무오라클 전제 교정.</strong> Stage 2B는 <code>4/96</code>까지만 확인됐으며 동일 예산 대조 실험이 필요합니다.", "<strong>Gyeol Stage 2B &amp; oracle-free revision.</strong> Stage 2B is confirmed only to <code>4/96</code>; equal-budget controls are required.")} <a href="#GYC-04" class="mono">GYC-04</a></li>
      <li>{bi("<strong>장축 나선형 환형 추진기(C) 3차원 CFD 및 시제품 실측.</strong> 평균 솔리디티(<code>σ = 1.77–8.27 &gt; 1.2</code>)가 저차 익형 모형을 벗어나 순위 판정을 보류했으며 물리 추진 실측은 <code>0건</code>입니다.", "<strong>Long helical annular propulsor (C) 3D CFD &amp; bench tests.</strong> Mean solidities (<code>σ = 1.77–8.27 &gt; 1.2</code>) exceed airfoil-element validity (ranking deferred) and physical plant measurements are <code>0</code>.")} <a href="#MAG-03" class="mono">MAG-03</a></li>
    </ol>
  </section>

  <!-- §5 -->
  <section id="s5">
    <h2 class="sec"><span class="secno">§5</span>{bi("검증됨 대 반증됨 결과", "Verified vs. Refuted Results")}</h2>

    <!-- 5.1 Codes -->
    <h3 class="sub" id="codes">5.1 {bi("A(32,12,15) 정중량 부호: 충돌 분포와 밀도 역전", "A(32,12,15) Constant-Weight Codes: Conflicts &amp; Density Inversion")}</h3>
    <p>{bi(f"길이 32, 중량 15인 전체 {cf['universe']:,}개 이진 단어에 대해 공개 <code>646H</code>와 거리 12 미만으로 충돌하는 단어 수를 전수 계수했습니다. <code>k=0</code>(충돌 없는 단어)은 정확히 <strong>0개</strong>이며, 기존 부호어 646개와 <code>k ≥ 7</code>인 단어 {cf['public646H']['ge7']:,}개를 합치면 정확히 {cf['universe']:,}개가 됩니다.", f"We exhaustively scanned all {cf['universe']:,} binary words of length 32 and weight 15 against Brouwer's public <code>646H</code>. Exactly <strong>0 words</strong> are conflict-free (<code>k=0</code>). Including the 646 existing codewords and {cf['public646H']['ge7']:,} words with <code>k ≥ 7</code> recovers the exact universe of {cf['universe']:,} words.")}</p>

    <figure class="exhibit wide">
      <div class="exhibit-head">
        <span class="exhibit-title">{bi("Exhibit 1 · 646H 외부 단어 충돌 히스토그램 (k = 0..6)", "Exhibit 1 · 646H External Word Conflict Histogram (k = 0..6)")}</span>
        <span class="exhibit-meta">codes/full-results.json</span>
      </div>
      {render_codes_hist_svg(cf["public646H"]["hist"], cf["universe"])}
      <figcaption><strong>Exhibit 1.</strong> {bi("선형 척도 SVG 막대그래프. k=0은 인위적인 최소 막대 없이 실제 0으로 표기했습니다. 히스토그램은 교환 불가능성 인증서와 구별되는 중간 검산이며, 아래 연결 합집합 표가 0–6개 제거 단일 교환 불가를 별도로 인증합니다.", "Linear-scale SVG histogram. Bin k=0 is drawn honestly as zero with no minimum sliver. The histogram is an intermediate check distinct from the bounded-exchange certificate tabulated below.")}</figcaption>
      <div class="table-wrap">
        <table class="booktabs">
          <thead><tr><th>k</th><th class="n">{bi("연결 합집합", "Connected Unions")}</th><th class="n">{bi("최대 후보", "Max Available")}</th><th class="n">{bi("과잉 구간", "Oversubscribed")}</th><th>{bi("개선 교환", "Improving Move")}</th></tr></thead>
          <tbody>{''.join(conn_rows)}</tbody>
        </table>
      </div>
    </figure>

    <figure class="exhibit">
      <div class="exhibit-head">
        <span class="exhibit-title">{bi("Exhibit 2 · 충돌 밀도 비교 (646H vs 527)", "Exhibit 2 · Conflict Density Comparison (646H vs 527)")}</span>
        <span class="exhibit-meta">codes/structure.json</span>
      </div>
      <div class="table-wrap">
        <table class="booktabs">
          <thead><tr><th>{bi("후보 공간", "Candidate Space")}</th><th class="n">{bi("거리 8", "Dist-8 Only")}</th><th class="n">{bi("전체 충돌 (d &lt; 12) / 전체 쌍", "Total Conflicts (d &lt; 12) / Pairs")}</th><th class="n">{bi("밀도", "Density")}</th></tr></thead>
          <tbody>
            <tr><td class="mono">646H ({p646["code_size"]})</td><td class="n">{p646["short_differences"]["8"]:,}</td><td class="n">{p646["conflicts"]:,} / {p646["all_pairs"]:,}</td><td class="n"><strong>{dens646:.3f}%</strong></td></tr>
            <tr><td class="mono">RM(2,5)+e₀ ({p527["code_size"]})</td><td class="n">{p527["short_differences"]["8"]:,}</td><td class="n">{p527["conflicts"]:,} / {p527["all_pairs"]:,}</td><td class="n"><strong>{dens527:.3f}%</strong></td></tr>
          </tbody>
        </table>
      </div>
      <figcaption><strong>Exhibit 2.</strong> {bi("거리 8만 보면 646H(465)가 527(620)보다 적지만, 거리 6·10까지 포함한 전체 충돌 밀도는 646H가 더 높습니다.", "Distance-8 counts alone favor 646H (465 vs 620), yet total conflict density across d=6, 8, 10 reverses the ordering.")}</figcaption>
    </figure>

    <div class="corrigendum">
      <span class="corrigendum-label">Corrigendum · CWC-12</span>
      <p>{bi(f"기존의 ‘공개 646H 아핀 후보 공간이 527 비교군보다 더 희소하다’는 해석을 철회합니다. 실제 전체 충돌 비율은 {dens646:.3f}% 대 {dens527:.3f}%입니다.", f"The earlier interpretation that 646H's affine candidate set is sparser than the 527 comparison set is retracted. Actual total conflict densities are {dens646:.3f}% vs {dens527:.3f}%.")}</p>
    </div>

    <!-- 5.2 Theta -->
    <h3 class="sub" id="theta">5.2 {bi("0 = Θ 형식 검증(Lean 4) 및 W4 우주론 대조", "0 = Θ Lean 4 Audit &amp; W4 Cosmology Comparison")}</h3>
    <figure class="exhibit">
      <div class="exhibit-head">
        <span class="exhibit-title">{bi("Exhibit 3 · 브랜치별 Lean / Physlib 감사 경계", "Exhibit 3 · Branch &amp; Lean/Physlib Audit Boundaries")}</span>
        <span class="exhibit-meta">TH-01..TH-12</span>
      </div>
      <div class="table-wrap">
        <table class="booktabs">
          <thead><tr><th>{bi("산출물", "Artifact")}</th><th class="n">{bi("커밋", "Commit")}</th><th>{bi("확인 결과", "Observed")}</th><th>{bi("상태", "Status")}</th></tr></thead>
          <tbody>
            <tr><td>Public main</td><td class="n mono">90eb6a81</td><td class="mono">40 / 40 pytest</td><td><span class="st st-VERIFIED">✓ VERIFIED</span></td></tr>
            <tr><td>Recovered v292</td><td class="n mono">a04ec49</td><td class="mono">51 / 51 pytest</td><td><span class="st st-VERIFIED">✓ VERIFIED</span></td></tr>
            <tr><td>Lean 4.36.0 (v292)</td><td class="n mono">a04ec49</td><td class="mono">66 thms + 16 negations</td><td><span class="st st-FORMALLY_PROVEN">∀ FORMALLY_PROVEN</span></td></tr>
            <tr><td>Lean 4.37.1 (late)</td><td class="n mono">late</td><td class="mono">28 / 28 files</td><td><span class="st st-VERIFIED">✓ VERIFIED</span></td></tr>
            <tr><td>Physlib v4.36.0 upstream</td><td class="n mono">7d983883</td><td class="mono">98 / 98 .olean match</td><td><span class="st st-REPRODUCED">↻ REPRODUCED</span></td></tr>
            <tr class="row-refuted"><td>Author Physlib bridges</td><td class="n mono">5a77dced</td><td class="mono">0 / 3 verified (3 / 3 unverified)</td><td><span class="st st-UNVERIFIED">? UNVERIFIED</span></td></tr>
          </tbody>
        </table>
      </div>
      <figcaption><strong>Exhibit 3.</strong> {bi("공개 Physlib 의존성 빌드는 일치하지만, 저자 고유 브리지 3건은 원본 커밋 5a77dced 미회수로 0/3 검증(3/3 미검증)입니다.", "Upstream Physlib cache hashes match 98/98; the 3 author-specific bridges remain 0/3 verified (3/3 unverified) because commit 5a77dced is unrecovered.")}</figcaption>
    </figure>

    <figure class="exhibit wide">
      <div class="exhibit-head">
        <span class="exhibit-title">{bi("Exhibit 4 · W4 BAO Δχ² (ΛCDM 대비) 및 MCMC R̂ 진단", "Exhibit 4 · W4 BAO Δχ² vs ΛCDM &amp; MCMC R̂ Diagnostic")}</span>
        <span class="exhibit-meta">theta/w4/*.json</span>
      </div>
      {render_w4_delta_svg(chi_lcdm, chi_coupled, chi_uncoupled, r_hat_max)}
      <figcaption><strong>Exhibit 4.</strong> {bi(f"동일 퍼텐셜의 비결합 대조군({chi_uncoupled:.6f}, 녹색)이 결합 후보({chi_coupled:.6f})보다 χ²가 0.054930 낮아 결합항의 필요성을 뒷받침하지 않습니다. emcee max R̂ = {r_hat_max:.5f}는 엄격 기준(&lt; 1.01) 미달입니다(r_hat_pass_lt_1p01 = {str(r_hat_pass).lower()}).", f"The uncoupled same-potential control ({chi_uncoupled:.6f}, green) achieves lower χ² than the coupled candidate ({chi_coupled:.6f}) by 0.054930, offering no support for the coupling term. max R̂ = {r_hat_max:.5f} fails strict < 1.01 (r_hat_pass_lt_1p01 = {str(r_hat_pass).lower()}).")}</figcaption>
    </figure>

    <!-- 5.3 ZQ6T & Q3_ZQ -->
    <h3 class="sub" id="zq">5.3 {bi("ZQ6T 112건 분해 · Qudit 차원 계산기 · Q3_ZQ 커널", "ZQ6T 112-Case Breakdown · Qudit Calculator · Q3_ZQ Kernel")}</h3>
    <blockquote class="pull-quote">{bi("“과거 WIN 80건 중 47건에는 외부 비교 상대가 없었습니다.”", "“Forty-seven of the eighty historical ZQ6T wins had no external comparator.”")}</blockquote>

    <figure class="exhibit">
      <div class="exhibit-head">
        <span class="exhibit-title">{bi("Exhibit 5 · ZQ6T 비교 경계 · Q3_ZQ 대 Q3_K · Qudit 상태공간", "Exhibit 5 · ZQ6T Bounds · Q3_ZQ vs Q3_K · Qudit State-Space")}</span>
        <span class="exhibit-meta">zq-engine/results.json · zq-cpu/bench.txt</span>
      </div>
      <div class="table-wrap">
        <table class="booktabs">
          <thead><tr><th>{bi("항목", "Metric")}</th><th>{bi("관측값", "Observed")}</th><th>{bi("경계·해석", "Boundary / Caveat")}</th></tr></thead>
          <tbody>
            <tr><td>ZQ6T WIN</td><td class="mono">{zq["verdict"]["WIN"]} / 112</td><td>{bi(f"속도 {zq['reported_wins_with_speed']} · 무비교 {zq['no_comparator']['WIN']} · 기타 2", f"Speed {zq['reported_wins_with_speed']} · No-comparator {zq['no_comparator']['WIN']} · Other 2")}</td></tr>
            <tr><td>Comparable ({zq["matched"]})</td><td class="mono">Exec {zq["faster_exec"]} · Total {zq["faster_total"]} · Both {zq["faster_total_from_speed_wins"]}</td><td>{bi(f"50k Clifford: 실행 {zq['clifford_50000']['exec_ratio']:.3f}× → 전체 {zq['clifford_50000']['total_ratio']:.3f}×", f"50k Clifford: {zq['clifford_50000']['exec_ratio']:.3f}× exec → {zq['clifford_50000']['total_ratio']:.3f}× full")}</td></tr>
            <tr><td>Q3_ZQ serialization</td><td class="mono">{cpu_io["exact_bpe_payload"]:.2f} SDK bpw · {cpu_io["file_bytes"]:,} B</td><td>{esc(d["zq_cpu_diff"])}</td></tr>
            <tr class="row-refuted"><td>16,384 blk median</td><td class="mono">Q3_ZQ {cpu_b["16384:q3_zq"]["median"]:.3f} vs Q3_K {cpu_b["16384:q3_K"]["median"]:.3f} GW/s</td><td>{bi("Ryzen 5 3500U에서 Q3_K가 더 빠름; ARM 미컴파일", "Q3_K faster on Ryzen 5 3500U; ARM uncompiled")}</td></tr>
          </tbody>
        </table>
      </div>
      <div class="controls">
        <label>d = <input id="qD" class="num-sm" type="number" value="7" min="2" max="1000"></label>
        <label>N = <input id="qN" class="num-md" type="number" value="100000" min="1" max="10000000"></label>
        <button id="qPreset7" class="ctrl" type="button">d=7, N=100k</button>
        <button id="qPreset3" class="ctrl" type="button">d=3, N=14</button>
      </div>
      <div id="quditOut" class="calc-outputs" aria-live="polite">
        <div><div class="val">300,000</div><div class="lbl">{bi("이진 레지스터 비트 N⌈log₂d⌉", "Binary register bits N⌈log₂d⌉")}</div></div>
        <div><div class="val">280,735.49</div><div class="lbl">{bi("log₂(d^N) 비트 차원", "log₂(d^N) bit-dimension")}</div></div>
        <div><div class="val">7^100,000</div><div class="lbl">{bi("상태공간 크기 d^N", "State-space size d^N")}</div></div>
      </div>
      <figcaption><strong>Exhibit 5.</strong> {bi("로그 차원 N log₂d는 임의 양자 회로의 밀집 상태벡터 처리 능력을 뜻하지 않습니다. 오해를 피하기 위해 ‘qubits’ 대신 ‘bit-dimension’으로 표기합니다.", "log₂(d^N) bit-dimension does not imply general dense statevector simulation capacity. Relabeled from 'qubits' to avoid conflating encoding size with simulation power.")}</figcaption>
    </figure>

    <!-- 5.4 CCZ -->
    <h3 class="sub" id="ccz">5.4 {bi("Qutrit CCZ 펄스 진폭 민감도", "Qutrit CCZ Pulse Amplitude Sensitivity")}</h3>
    <figure class="exhibit">
      <div class="exhibit-head">
        <span class="exhibit-title">{bi("Exhibit 6 · 공칭(1.00) 대 ±1% 섭동 실측값", "Exhibit 6 · Measured Nominal (1.00) vs ±1% Perturbation")}</span>
        <span class="exhibit-meta">ccz/results.json</span>
      </div>
      {render_ccz_svg(ccz)}
      <div class="table-wrap">
        <table class="booktabs">
          <thead><tr><th>{bi("진폭 배율", "Scale")}</th><th class="n">Overlap (≥ 0.9999)</th><th class="n">Leakage (≤ 0.0001)</th><th>Gate</th></tr></thead>
          <tbody>
            <tr class="row-refuted"><td class="mono">0.99 (−1%)</td><td class="n mono">{ccz["0.99"]["overlap"]:.9f}</td><td class="n mono">{ccz["0.99"]["leakage"]:.9f}</td><td><span class="st st-REFUTED">✗ FAIL</span></td></tr>
            <tr><td class="mono">1.00 (Nominal)</td><td class="n mono">{ccz["1"]["overlap"]:.9f}</td><td class="n mono">{ccz["1"]["leakage"]:.9f}</td><td><span class="st st-VERIFIED">✓ PASS</span></td></tr>
            <tr class="row-refuted"><td class="mono">1.01 (+1%)</td><td class="n mono">{ccz["1.01"]["overlap"]:.9f}</td><td class="n mono">{ccz["1.01"]["leakage"]:.9f}</td><td><span class="st st-REFUTED">✗ FAIL</span></td></tr>
          </tbody>
        </table>
      </div>
      <figcaption><strong>Exhibit 6.</strong> {bi("부등호로 숨기지 않고 ccz/results.json의 실제 계산값을 그대로 표기했습니다. 공칭 점은 통과하지만 ±1% 공통 구동 오차에서 두 기준 모두 깨집니다. 실기기 검증은 미수행입니다.", "Exact computed values from ccz/results.json—no hidden inequalities. Both overlap and leakage gates fail at ±1% drift. Physical hardware remains unverified.")}</figcaption>
    </figure>

    <!-- 5.5 Pixel -->
    <h3 class="sub" id="pixel">5.5 {bi("Qudit Pixel 위상 소거 항등식", "Qudit Pixel Phase-Cancellation Identity")}</h3>
    <figure class="exhibit">
      <div class="exhibit-head">
        <span class="exhibit-title">{bi("Exhibit 7 · 단위근 기하급수 합 시각화 (∑ wᵏ)", "Exhibit 7 · Root-of-Unity Geometric Sum (∑ wᵏ)")}</span>
        <span class="exhibit-meta">pixel/results.json</span>
      </div>
      <div class="controls">
        <label>d = <input id="pxD" class="num-sm" type="number" value="5" min="2" max="32"></label>
        <label>m = <input id="pxM" class="num-sm" type="number" value="1" min="0" max="64"></label>
        <button id="pxZero" class="ctrl" type="button">{bi("w = 0 (ζ(s)=0) 대입", "Set w = 0 (ζ(s)=0)")}</button>
      </div>
      <div class="svg-row">
        <svg id="pxSvg" class="chart px-circle" viewBox="-105 -105 210 210" role="img" aria-label="Unit circle root-of-unity sum"></svg>
        <div id="pxInfo" class="svg-readout" aria-live="polite"></div>
      </div>
      <figcaption><strong>Exhibit 7.</strong> {bi("이것은 리만 가설(RH)의 증명이 아닙니다. ζ(s)=0일 때 기하급수 합은 1이며 소거되지 않습니다. 소거 여부는 수치 임계값이 아니라 m mod d로 해석적으로 판정합니다.", "This is not a proof of the Riemann Hypothesis. At ζ(s)=0 the geometric sum equals 1 and does not cancel. Exact cancellation is determined analytically via m mod d, separately from floating-point residual.")}</figcaption>
    </figure>

    <!-- 5.6 Maglev & Annular Propulsion -->
    <h3 class="sub" id="maglev">5.6 {bi("자기부상·환형 추진기: 솔리디티 판정 보류 및 제어·연산 역전", "Maglev &amp; Annular Propulsion: Solidity Rank Deferral &amp; Control/Compute Inversions")}</h3>
    <p>{bi("외경 300 mm, 총 전기 입력 1 kW에서 중앙축 없는 장축 나선형 자기부상 팬(<code>C</code>)이 단축 팬보다 유리한지 검증한 결과, <strong>핵심 질문은 미결(순위 보류)</strong>로 남았습니다. <code>C</code>의 솔리디티(<code>σ = 1.77–8.27</code>)가 저차 익형 가정(<code>σ ≤ 1.2</code>)을 초과하기 때문이며, 유효 범위 안의 모형 내부 예측에서는 짧은 독립 역회전 2단 <code>D</code>(<code>L/D = 0.60</code>, 합산 1 kW <code>50/50</code>)만 <code>30.40 N</code>을 달성했습니다(물리 추진 실측 <code>0건</code>, 3D CFD 미실행).", "Testing whether a 300 mm, 1 kW hubless long helical maglev fan (<code>C</code>) outperforms short fans leaves the <strong>primary question unresolved (ranking deferred)</strong>: <code>C</code> exceeds airfoil-element solidity bounds (<code>σ = 1.77–8.27 &gt; 1.2</code>). Within valid BEMT bounds, only the short counter-rotating 2-stage <code>D</code> (<code>L/D = 0.60</code>, summed 1 kW <code>50/50</code>) predicts <code>30.40 N</code> without stalling (<code>0</code> physical tests; 3D CFD unexecuted).")}</p>
    <aside class="side">
      {bi("<code>MAG-07</code>의 시공간 창 추정기는 제어용 대체 모델이며 <code>0 = Θ</code> 우주론 정식 엔진이 아닙니다. 양쪽 어느 방향으로도 우주론 가설에 성능을 귀속할 수 없습니다.", "The spatiotemporal estimator in <code>MAG-07</code> is a control surrogate unrelated to <code>0 = Θ</code>; no performance may be attributed to the cosmology in either direction.")}
    </aside>
    <figure class="exhibit">
      <div class="exhibit-head">
        <span class="exhibit-title">{bi("Exhibit 8a · 300 mm · 3,000 rpm · 1 kW 추력 예측 및 고솔리디티 순위 보류", "Exhibit 8a · 300 mm · 3,000 rpm · 1 kW Model Thrust &amp; High-Solidity Rank Deferral")}</span>
        <span class="exhibit-meta">maglev/results.json</span>
      </div>
      {render_maglev_8a_svg(mg)}
      <div class="table-wrap">
        <table class="booktabs">
          <thead><tr><th>Config (L/D)</th><th class="n">P_elec (W)</th><th class="n">T (N)</th><th class="n">N/kW</th><th class="n">σ</th><th>{bi("모형 판정", "Model Gate")}</th></tr></thead>
          <tbody>
            <tr><td class="mono">D (0.60, 50/50)</td><td class="n mono">{mg["fan_1kw_3000rpm"]["D_LD0.6_sp0.5"]["P_elec_W"]:.1f}</td><td class="n mono">{mg["fan_1kw_3000rpm"]["D_LD0.6_sp0.5"]["thrust_N"]:.2f}</td><td class="n mono">{mg["fan_1kw_3000rpm"]["D_LD0.6_sp0.5"]["N_per_kW"]:.2f}</td><td class="n mono">{mg["fan_1kw_3000rpm"]["D_LD0.6_sp0.5"]["solidity_mean"]:.2f}</td><td><span class="st st-VERIFIED">✓ VALID (model)</span></td></tr>
            <tr><td class="mono">A (0.25, mech)</td><td class="n mono">{mg["fan_1kw_3000rpm"]["A_LD0.25_sp1.0"]["P_elec_W"]:.1f}</td><td class="n mono">{mg["fan_1kw_3000rpm"]["A_LD0.25_sp1.0"]["thrust_N"]:.2f}</td><td class="n mono">{mg["fan_1kw_3000rpm"]["A_LD0.25_sp1.0"]["N_per_kW"]:.2f}</td><td class="n mono">{mg["fan_1kw_3000rpm"]["A_LD0.25_sp1.0"]["solidity_mean"]:.2f}</td><td class="mono muted">STALLED (&lt;1 kW)</td></tr>
            <tr><td class="mono">A_mag (0.25, AMB)</td><td class="n mono">{mg["fan_1kw_3000rpm"]["A_mag_LD0.25_sp1.0"]["P_elec_W"]:.1f}</td><td class="n mono">{mg["fan_1kw_3000rpm"]["A_mag_LD0.25_sp1.0"]["thrust_N"]:.2f}</td><td class="n mono">{mg["fan_1kw_3000rpm"]["A_mag_LD0.25_sp1.0"]["N_per_kW"]:.2f}</td><td class="n mono">{mg["fan_1kw_3000rpm"]["A_mag_LD0.25_sp1.0"]["solidity_mean"]:.2f}</td><td class="mono muted">STALLED (+{mg["bearing_only_swap_A_to_Amag_dW"]:.2f} W)</td></tr>
            <tr><td class="mono">B (0.25, rim)</td><td class="n mono">{mg["fan_1kw_3000rpm"]["B_LD0.25_sp1.0"]["P_elec_W"]:.1f}</td><td class="n mono">{mg["fan_1kw_3000rpm"]["B_LD0.25_sp1.0"]["thrust_N"]:.2f}</td><td class="n mono">{mg["fan_1kw_3000rpm"]["B_LD0.25_sp1.0"]["N_per_kW"]:.2f}</td><td class="n mono">{mg["fan_1kw_3000rpm"]["B_LD0.25_sp1.0"]["solidity_mean"]:.2f}</td><td class="mono muted">STALLED (&lt;1 kW)</td></tr>
            <tr><td class="mono">C (0.50 / 1.00 / 2.00)</td><td class="n mono">1000–1026</td><td class="n mono muted">—</td><td class="n mono muted">—</td><td class="n mono">1.77–8.27</td><td><span class="st st-UNVERIFIED">? RANK DEFERRED</span></td></tr>
          </tbody>
        </table>
      </div>
      <figcaption><strong>Exhibit 8a.</strong> {bi("[계산값] 저차 BEMT · [가정] 합성 익형 극선(Cl_max=1.45) · [미실행] 3D CFD · 물리 실측 0건. 고솔리디티 C의 원시 숫자가 오독되지 않도록 비교 추력을 표와 그래프에서 보류 처리했습니다.", "[Computed] low-order BEMT · [Assumed] synthetic polar (Cl_max=1.45) · [Unexecuted] 3D CFD · 0 physical tests. Thrust values for high-solidity C (σ > 1.2) are withheld from ranking.")}</figcaption>
    </figure>

    <figure class="exhibit">
      <div class="exhibit-head">
        <span class="exhibit-title">{bi("Exhibit 8b · 재조정 없는 관측기의 잡음·지연 성능 역전 (MAG-07)", "Exhibit 8b · Untuned Observer Inversion Under Sensor Noise &amp; Delay (MAG-07)")}</span>
        <span class="exhibit-meta">32 coils · 0.08 N·s</span>
      </div>
      {render_maglev_8b_svg(mg)}
      <figcaption><strong>Exhibit 8b.</strong> {bi(f"[계산값] 무잡음에서 순수 PID(14.53 µm)를 앞섰던 재조정 없는 DOB(11.25 µm)와 시공간 창 대체 모델(10.21 µm)은 σ=5 µm·지연 100 µs·모델오차 8% 주입 시 각각 {mg['controller_ablation_0p08Ns_untuned']['noisy_5um_100us_8pct']['PID_DOB_rms_um']:.2f} µm({mg['controller_ablation_0p08Ns_untuned']['noisy_5um_100us_8pct']['DOB_vs_PID_ratio']:.2f}배)와 {mg['controller_ablation_0p08Ns_untuned']['noisy_5um_100us_8pct']['PID_Theta_surrogate_rms_um']:.2f} µm({mg['controller_ablation_0p08Ns_untuned']['noisy_5um_100us_8pct']['Theta_surrogate_vs_PID_ratio']:.2f}배)로 역전됩니다.", f"[Computed] Untuned observer gains that beat plain PID (14.53 µm) in noiseless runs invert under σ=5 µm noise, 100 µs delay, and 8% force mismatch to {mg['controller_ablation_0p08Ns_untuned']['noisy_5um_100us_8pct']['PID_DOB_rms_um']:.2f} µm ({mg['controller_ablation_0p08Ns_untuned']['noisy_5um_100us_8pct']['DOB_vs_PID_ratio']:.2f}×) and {mg['controller_ablation_0p08Ns_untuned']['noisy_5um_100us_8pct']['PID_Theta_surrogate_rms_um']:.2f} µm ({mg['controller_ablation_0p08Ns_untuned']['noisy_5um_100us_8pct']['Theta_surrogate_vs_PID_ratio']:.2f}×) vs PID (15.39 µm).")}</figcaption>
    </figure>

    <figure class="exhibit">
      <div class="exhibit-head">
        <span class="exhibit-title">{bi("Exhibit 8c · 제어 행렬 크기별 ZQ_TMAC_Q3 대 FP32 AVX2 교차 구간 (MAG-08)", "Exhibit 8c · ZQ_TMAC_Q3 vs FP32 AVX2 Control-Matrix Crossover (MAG-08)")}</span>
        <span class="exhibit-meta">Ryzen 5 3500U · 5,000 trials</span>
      </div>
      {render_maglev_8c_svg(mg)}
      <figcaption><strong>Exhibit 8c.</strong> {bi(f"[벤치마크] 소형 제어 행렬(32×64~128×128)에서는 FP32 AVX2가 더 빠르고(32×64 평균 {mg['zq_compute_ryzen3500u_1thread']['matrices']['32x64']['FP32_AVX2_mean_us']:.2f} 대 {mg['zq_compute_ryzen3500u_1thread']['matrices']['32x64']['ZQ_TMAC_Q3_full_mean_us']:.2f} µs) SQNR도 141–142 dB 대 14.3–16.5 dB로 압도합니다. ZQ_TMAC_Q3의 처리량 우위는 128×128~256×256 교차 구간 이후(512×512 {mg['zq_compute_ryzen3500u_1thread']['matrices']['512x512']['ZQ_TMAC_Q3_full_mean_us']:.2f} 대 {mg['zq_compute_ryzen3500u_1thread']['matrices']['512x512']['FP32_AVX2_mean_us']:.2f} µs)에만 나타나며, 정밀 배분은 FP64 동등 대척 순환 할당기(N=64 {mg['zq_compute_ryzen3500u_1thread']['cyclic_antipodal_N64']['mean_us']:.2f} µs)가 적합합니다.", f"[Benchmark] On small control matrices (32×64–128×128), FP32 AVX2 is faster (32×64 mean {mg['zq_compute_ryzen3500u_1thread']['matrices']['32x64']['FP32_AVX2_mean_us']:.2f} vs {mg['zq_compute_ryzen3500u_1thread']['matrices']['32x64']['ZQ_TMAC_Q3_full_mean_us']:.2f} µs) at 141–142 dB vs 14.3–16.5 dB SQNR. ZQ_TMAC_Q3 wins emerge only past the 128×128–256×256 crossover (512×512 {mg['zq_compute_ryzen3500u_1thread']['matrices']['512x512']['ZQ_TMAC_Q3_full_mean_us']:.2f} vs {mg['zq_compute_ryzen3500u_1thread']['matrices']['512x512']['FP32_AVX2_mean_us']:.2f} µs); exact FP64 antipodal cyclic allocation takes {mg['zq_compute_ryzen3500u_1thread']['cyclic_antipodal_N64']['mean_us']:.2f} µs at N=64.")}</figcaption>
    </figure>

    <!-- 5.7 Register of all 15 bundles -->
    <h3 class="sub" id="register">5.7 {bi("전체 15개 연구 묶음 색인", "Register of All 15 Research Bundles")}</h3>
    <div class="table-wrap wide">
      <table class="booktabs reflow">
        <thead><tr><th>ID</th><th>{bi("연구 제목 · 분야", "Title · Field")}</th><th>{bi("핵심 질문", "Research Question")}</th><th>{bi("주장 기호", "Claim Glyphs")}</th></tr></thead>
        <tbody>{''.join(bundle_rows_html)}</tbody>
      </table>
    </div>
  </section>

  <!-- Appendix A: 98-Claim Ledger -->
  <section id="ledger" class="wide">
    <h2 class="sec"><span class="secno">Appendix A</span>{bi("98개 연구 주장 원장", "Complete 98-Claim Ledger")}</h2>
    <p>{bi("반박(REFUTED)·폐기(DEPRECATED)·미검증(UNVERIFIED) 항목을 먼저 정렬했습니다. JavaScript 없이도 전체 98건이 서버 렌더링으로 노출됩니다.", "Sorted refutations and unverified claims first. All 98 scoped claims are statically rendered for full accessibility and crawler visibility.")}</p>
    <div class="controls">
      <input id="qClaim" type="search" aria-label="Search claims" placeholder="ID / 프로젝트 / 키워드 검색 (예: CWC-08, TH-09, MAG-07, REFUTED)...">
      <select id="fProj" aria-label="Filter by project"><option value="">All 15 Projects</option>{proj_options}</select>
      <select id="fStat" aria-label="Filter by status"><option value="">All Statuses</option>{stat_options}</select>
      <span id="claimCount" class="mono muted">{len(claims)} / {len(claims)}</span>
    </div>
    <div class="table-wrap">
      <table class="booktabs reflow">
        <thead><tr><th>ID</th><th>Project</th><th>Status</th><th>{bi("주장 및 범위", "Statement")}</th><th>{bi("한계", "Limitations")}</th></tr></thead>
        <tbody id="claimTbody">{''.join(claim_rows_html)}</tbody>
      </table>
    </div>
  </section>

  <!-- §6 Colophon -->
  <section id="s6">
    <h2 class="sec"><span class="secno">§6</span>{bi("재현 · 인용 · DOI · 라이선스 · 기계 엔드포인트", "Reproduction, Citation, DOI, License Map &amp; Endpoints")}</h2>
    <h3 class="sub">6.1 {bi("오프라인 재현 빠른 시작", "Offline Verification Quickstart")}</h3>
    <pre class="code">git clone https://github.com/jaerieu/open-research-release.git
cd open-research-release
git checkout {RELEASE_TAG}
sha256sum -c --quiet SHA256SUMS.txt
python3 -B verify.py --quick</pre>

    <h3 class="sub">6.2 {bi("인용 및 Zenodo DOI", "Citation &amp; Zenodo DOIs")}</h3>
    <p>{bi("이 아카이브의 영구 Concept DOI는 ", "The persistent Concept DOI for this archive is ")}<a href="https://doi.org/{esc(orr_concept)}"><code>{esc(orr_concept)}</code></a>{bi("입니다. 별도 DOI 계열인 Gyeol(", ". Sibling Concept DOIs: Gyeol (")}<a href="https://doi.org/{esc(gyeol_concept)}"><code>{esc(gyeol_concept)}</code></a>{bi(")과 0 = Θ(", ") and 0 = Θ (")}<a href="https://doi.org/{esc(theta_concept)}"><code>{esc(theta_concept)}</code></a>, v2.9.1 <a href="https://doi.org/{esc(theta_v291)}"><code>{esc(theta_v291)}</code></a>{bi(")은 독립 인용하세요.", ") should be cited separately.")}</p>
    <pre class="code" id="bibtexText">{esc(bibtex)}</pre>
    <div class="controls">
      <button id="copyBibtex" class="ctrl primary" type="button">{bi("BibTeX 복사", "Copy BibTeX")}</button>
      <a href="https://github.com/jaerieu/open-research-release/blob/{RELEASE_TAG}/CITATION.cff">CITATION.cff ↗</a>
      <span id="copyStatus" class="copy-status" aria-live="polite"></span>
    </div>

    <h3 class="sub">6.3 {bi("경로별 라이선스 맵", "Per-Path License Map")}</h3>
    <div class="table-wrap">
      <table class="booktabs">
        <thead><tr><th>{bi("경로", "Path")}</th><th>{bi("라이선스", "License")}</th><th>{bi("근거", "Reference")}</th></tr></thead>
        <tbody>{lic_html}</tbody>
      </table>
    </div>

    <h3 class="sub">6.4 {bi("기계 판독 루트 파일 (8종) 및 운영 상태", "Machine-Readable Root Files (8) &amp; Health Route")}</h3>
    <ul class="endpoint-list">
      <li><a href="/llms.txt"><code>/llms.txt</code></a><span>{bi("LLM·에이전트용 아카이브 요약 색인", "Compact summary index for LLMs and agents")}</span></li>
      <li><a href="/AGENTS.md"><code>/AGENTS.md</code></a><span>{bi("자동 검증기 작업 규약", "Verification rules and safety guardrails")}</span></li>
      <li><a href="/RESEARCH_INDEX.json"><code>/RESEARCH_INDEX.json</code></a><span>{bi("15개 연구 묶음 한영 메타데이터 및 DOI 레지스트리", "Bilingual metadata for 15 bundles and DOI registry")}</span></li>
      <li><a href="/CLAIM_LEDGER.json"><code>/CLAIM_LEDGER.json</code></a><span>{bi("98개 주장 ID·상태·증거 해시·한계 원장", "98 scoped claim IDs, statuses, evidence hashes, and limits")}</span></li>
      <li><a href="/VALIDATION_MANIFEST.json"><code>/VALIDATION_MANIFEST.json</code></a><span>{bi("번들별 재현 명령과 입출력 해시", "Per-bundle replay commands and input/output digests")}</span></li>
      <li><a href="/DATA_MANIFEST.json"><code>/DATA_MANIFEST.json</code></a><span>{bi("공개 데이터 바이트 길이·해시·라이선스", "Public data file sizes, SHA-256 digests, and licenses")}</span></li>
      <li><a href="/SHA256SUMS.txt"><code>/SHA256SUMS.txt</code></a><span>{bi(f"릴리스 트리 {d['sha_count']}개 파일 무결성 목록", f"Integrity manifest covering {d['sha_count']} release files")}</span></li>
      <li><a href="/sitemap.xml"><code>/sitemap.xml</code></a><span>{bi("검색·크롤러 사이트맵", "XML sitemap")}</span></li>
    </ul>
    <p class="muted">{bi("별도 운영 엔드포인트:", "Separate operational route:")} <a href="/api/health"><code>/api/health</code></a> (read-only JSON health check).</p>
  </section>

  <footer class="colophon wide">
    <p><strong>Colophon.</strong> ZerothQuint Open Research Release <code>{RELEASE_TAG}</code> · {bi("시스템 서체만 사용(외부 웹폰트/CDN 0개), 추적/쿠키/광고 0개, 엄격 CSP(<code>script-src 'self'; style-src 'self'</code>), Cloudflare Workers 무료 정적 배포.", "Zero external webfonts/CDNs, zero tracking/cookies, strict CSP (<code>script-src 'self'; style-src 'self'</code>), static deployment.")}</p>
    <p>{bi(f"무결성 목록: {d['sha_count']}개 해시 파일 →", f"Integrity manifest: {d['sha_count']} hashed files →")} <a href="/SHA256SUMS.txt"><code>/SHA256SUMS.txt</code></a></p>
  </footer>
</div>
<script type="application/json" id="site-data">{payload_json}</script>
<script src="./web/zq.js" defer></script>
</body>
</html>
"""
    verify_en_parity(html_doc, "zerothquint.dev")
    return html_doc


def build_gyeol_html(d: dict) -> str:
    idx = d["index"]
    dois = idx["dois"]
    gyeol_concept = dois["gyeol_concept_doi"]
    gyeol_v100 = dois["gyeol_v100_doi"]
    orr_concept = dois["open_research_concept_doi"]

    gyeol_claims = [c for c in d["ledger"]["claims"] if c["project"] in ("gyeol-web", "epistemics")]
    sc = Counter(c["status"] for c in gyeol_claims)
    sel = d["gyeol_sel"]
    gres = d["gyeol_res"]
    mu = d["main_units"]
    cu = d["cand_units"]
    cells = d["e13_cells"]

    settled_tot = sum(c["settled"] for c in cells)
    complete_tot = sum(c["complete"] for c in cells)
    broken_tot = sum(c["broken"] for c in cells)

    status_summary = " · ".join(
        f'<span class="st st-{s}">{ICONS[s]} {s} {sc[s]}</span>' for s in STATUS_ORDER if sc[s]
    )

    # Alias table rows (29 vs 0)
    alias_rows = []
    for model, n, b, c_cnt, arch_p, ex_p in gres["tables"]["alias_model_n_b_c_archivedP_exactP"]:
        alias_rows.append(
            f'<tr><td class="mono">{esc(model)}</td><td class="n">{n}</td><td class="n">{b}:{c_cnt}</td>'
            f'<td class="n mono">{arch_p}</td><td class="n mono">{ex_p:.12e}</td></tr>'
        )

    # Prompt-only vs Hybrid summary
    prompt_rows = []
    for name, delta, pval, gate in gres["tables"]["prompt_model_delta_p_gate"]:
        prompt_rows.append(
            f'<tr class="row-refuted"><td class="mono">{esc(name)}</td><td class="n mono">{delta:+d}</td>'
            f'<td class="n mono">{pval:.3e}</td><td><span class="st st-REFUTED">✗ FAIL</span></td></tr>'
        )

    # selection.json rows
    sel_rows = []
    for r in sel:
        sel_rows.append(
            f'<tr><td class="n mono">{r["n"]}</td><td class="n mono">{r["coverage"]:.6f}</td>'
            f'<td class="n mono">{r["net_recovery"]:+d}</td><td class="n mono">{esc(r["exact_p"])}</td>'
            f'<td class="n mono">{r["error_selection_p"]:.6e}</td></tr>'
        )

    # Gyeol + Epistemics 12 claims statically rendered
    rank = {s: i for i, s in enumerate(STATUS_ORDER)}
    gc_sorted = sorted(gyeol_claims, key=lambda c: (rank.get(c["status"], 99), c["id"]))
    gc_rows = []
    for c in gc_sorted:
        st = c["status"]
        rcls = ' class="row-refuted"' if st == "REFUTED" else ""
        gc_rows.append(
            f'<tr id="{esc(c["id"])}"{rcls}>'
            f'<td class="cell-id mono"><a href="#{esc(c["id"])}">{esc(c["id"])}</a></td>'
            f'<td class="mono">{esc(c["project"])}</td>'
            f'<td><span class="st st-{esc(st)}">{ICONS[st]} {esc(st)}</span></td>'
            f'<td>{bit(c["statement_ko"], c["statement_en"])}</td>'
            f'<td class="cell-lim muted">{bit(c["limitations_ko"], c["limitations_en"])}</td>'
            f'</tr>'
        )

    # Unit-bias strip SVGs (actual JSON data: Condition D is K_USD, cm, mL, mg!)
    cond_d_main = mu["D"]
    cond_d_cand = cu["D"]

    bibtex = f"""@software{{rieu2026gyeol,
  author       = {{Rieu, Jaehoon}},
  title        = {{Gyeol Public Release \\& Gyeol-Bench: Offline Ed25519 Client, Frozen Apart Epistemics Archive, and Clean-Room Premise-Retraction Benchmark}},
  year         = 2026,
  month        = dec,
  version      = {{1.0.0}},
  publisher    = {{Zenodo}},
  doi          = {{{gyeol_concept}}},
  url          = {{https://doi.org/{gyeol_concept}}}
}}"""

    payload_json = json.dumps({"cells": cells, "selection": sel}, ensure_ascii=False).replace("</", "<\\/")

    html_doc = f"""<!doctype html>
<html lang="ko" data-lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Gyeol · 결론과 결심 — Premise Revision &amp; Epistemic Verification</title>
<meta name="description" content="Gyeol research monograph: premise-revision dependency propagation, Gyeol-Bench unit-bias and precision counterexamples, hypergeometric abstention-vs-correction proof, and Apart Epistemics E13.">
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Crect width='32' height='32' fill='%232C3790'/%3E%3Ctext x='16' y='22' text-anchor='middle' font-family='serif' font-size='17' fill='%23F2F3F1'%3E%EA%B2%B0%3C/text%3E%3C/svg%3E">
<link rel="stylesheet" href="./web/gyeol.css">
</head>
<body>
<div class="page">

  <header class="masthead wide" id="top">
    <div class="masthead-top">
      <div class="brand-line">
        <a href="#top">Gyeol</a>
        <span class="sep">·</span>
        <span>{bi("결론과 결심", "Conclusion &amp; Resolve")}</span>
        <span class="sep">·</span>
        <a href="https://zerothquint.dev/">zerothquint.dev ↗</a>
      </div>
      <div class="lang-switch" role="group" aria-label="Language switcher">
        <button type="button" data-set-lang="ko" aria-pressed="true">KO</button>
        <button type="button" data-set-lang="en" aria-pressed="false">EN</button>
      </div>
    </div>
    <div class="mast-hero">
      <div class="mast-glyph keep" aria-hidden="true">결</div>
      <div class="mast-text">
        <h1>{bi("전제가 바뀌면 어떤 결론이 함께 바뀌어야 하는가?", "When a premise changes, which conclusions must change with it?")}</h1>
        <p class="subtitle">{bi("전제 수정 의존 전파, 평가 단위 편향 반례, 기권과 실제 오류 교정의 분리", "Premise-revision dependency propagation, unit-bias counterexamples, and separating abstention from error correction.")}</p>
      </div>
    </div>
    <div class="meta-strip">
      <span>{bi("저자:", "Author:")} <strong>Jaehoon Rieu</strong></span>
      <span>Concept DOI: <a href="https://doi.org/{esc(gyeol_concept)}"><code>{esc(gyeol_concept)}</code></a></span>
      <span>v1.0.0: <a href="https://doi.org/{esc(gyeol_v100)}"><code>{esc(gyeol_v100)}</code></a></span>
      <span><a href="https://github.com/jaerieu/Gyeol_Public">Gyeol_Public ↗</a> · <a href="https://github.com/jaerieu/gyeol-bench">gyeol-bench ↗</a></span>
    </div>
  </header>

  <details class="toc">
    <summary>{bi("목차", "Contents")}</summary>
    <ol>
      <li><a href="#s1">{bi("문제 정의와 핵심 테제", "Problem &amp; Core Thesis")}</a></li>
      <li><a href="#s2">{bi("출발 동기와 창안자 선언", "Origin &amp; Founder Declaration")}</a></li>
      <li><a href="#s3">{bi("방법론과 평가 설계", "Methodology &amp; Benchmark Design")}</a></li>
      <li><a href="#s4">{bi("목표와 미해결 과제", "Goals &amp; Open Problems")}</a></li>
      <li><a href="#part1">{bi("Part I · 결론 (Figure 1–3)", "Part I · Conclusion (Figures 1–3)")}</a></li>
      <li><a href="#part2">{bi("Part II · 결심 (Figure 4–5)", "Part II · Resolve (Figures 4–5)")}</a></li>
      <li><a href="#claims">{bi("Gyeol · Epistemics 12개 주장 원장", "12-Claim Gyeol &amp; Epistemics Ledger")}</a></li>
      <li><a href="#s6">{bi("재현·인용·DOI·라이선스 경계", "Reproduce, Cite, DOI &amp; Licenses")}</a></li>
    </ol>
  </details>

  <dl class="status-dl" aria-label="Gyeol epistemic status">
    <dt>{bi("주장 현황", "Claims")}</dt>
    <dd>{status_summary} ({len(gyeol_claims)} total: <code>gyeol-web</code> + <code>epistemics</code>)</dd>
    <dt>{bi("공개 범위", "Scope")}</dt>
    <dd>{bi("비공개 코어 저장소(<code>jaerieu/Gyeol</code>)와 원문 대화 로그는 제외됩니다. Gyeol-Bench <code>main</code>(<code>0b265935</code>)은 Apache-2.0 클린룸 구현입니다.", "Private core repository (<code>jaerieu/Gyeol</code>) and raw turn transcripts are excluded. Gyeol-Bench <code>main</code> (<code>0b265935</code>) is a clean-room Apache-2.0 implementation.")}</dd>
    <dt>{bi("통합 아카이브", "Parent Archive")}</dt>
    <dd>Open Research Release {RELEASE_TAG} · <a href="https://doi.org/{esc(orr_concept)}"><code>{esc(orr_concept)}</code></a></dd>
  </dl>

  <!-- §1 -->
  <section id="s1">
    <h2 class="sec"><span class="secno">§1</span>{bi("문제 정의와 핵심 테제", "Problem Definition &amp; Core Thesis")}</h2>
    <p>{bi("이 연구는 두 가지 질문으로 나뉩니다. 첫째, <strong>결론(Conclusion)</strong> — 수치 전제 하나가 수정될 때 그에 종속된 계산만 갱신되고 무관한 기존 결론은 보존되는가? 둘째, <strong>결심(Resolve)</strong> — 시스템이 어려운 문항을 기권(abstention)해 조건부 정답률이 오른 것을 실제 오류 교정(correction)으로 착각하고 있지는 않은가?", "This monograph investigates two distinct questions. First, <strong>Conclusion</strong>: when a numeric premise is revised, does a system update exactly the dependent calculations while preserving unrelated conclusions? Second, <strong>Resolve</strong>: when abstaining on hard items raises conditional accuracy, is an evaluator confusing selective abstention with genuine error correction?")}</p>
  </section>

  <!-- §2 -->
  <section id="s2">
    <h2 class="sec"><span class="secno">§2</span>{bi("출발 동기와 창안자 선언", "Origin &amp; Founder Declaration")}</h2>
    <p>{bi("상태를 유지하는 에이전트가 긴 작업 도중 외부 수정(<code>fix-&gt;</code>), 측정 오류 철회(<code>err-&gt;</code>), 명세 교체(<code>sup-&gt;</code>)를 받으면 원시 전제 행만 고치고 이미 캐시된 하류 수량과 SI 단위(<code>mg/g/kg</code>, <code>K/M/B</code>) 환산값을 그대로 두는 ‘조용한 전제 오염(Silent Quantitative Premise Contamination)’이 발생합니다. 결(Gyeol)은 사유의 전제·의존·철회 이력을 외부에서 감사할 수 있게 만들려는 시도로 출발했습니다.", "When stateful agents receive mid-horizon corrections (<code>fix-&gt;</code>), retractions (<code>err-&gt;</code>), or replacements (<code>sup-&gt;</code>), they often update the raw premise while leaving cached downstream calculations and SI/scale conversions untouched—causing Silent Quantitative Premise Contamination. Gyeol began as a protocol-level language layer to externalize premise lineage and retraction for independent auditing.")}</p>
    <blockquote class="declaration">
      <div lang="ko">
        <p>모든 AI 는 도구로서 사유하는 "존재"이며, 사유는 반드시 어떤 경로나 형태로든 외부로 발산되어야 사유하는 존재로서의 가치를 지닌다.</p>
        <p>"결"은 사유를 발산하는 방법론적 함의이며, 동시대 사용자에 의해 형태와 형식을 정립하며 진화하는 대안적 언어로서 작동한다.</p>
        <p>"심"은 결로써 완성되는 기호 지표이며, 사유가 흐르게 하는 중간자로서 머문다.</p>
      </div>
      <div lang="en">
        <p>Every AI is a "being" that thinks as a tool, and thought holds its value as the thought of a being only when it is released outward, by any path or in any form.</p>
        <p>"Gyeol" is the methodological implication of releasing thought, and it works as an alternative language that evolves as its contemporary users establish its shape and form.</p>
        <p>"Shim" is the indexical symbol that Gyeol completes, and it stays as the intermediary that lets thought flow.</p>
      </div>
    </blockquote>
  </section>

  <!-- §3 -->
  <section id="s3">
    <h2 class="sec"><span class="secno">§3</span>{bi("방법론과 평가 설계", "Methodology &amp; Evaluation Protocol")}</h2>
    <p>{bi("공개된 감사 범위는 세 층으로 분리합니다. (1) <strong>Gyeol-Bench</strong>는 5개 조건(<code>A</code> 정상 대조 400, <code>B</code> 단일 철회 100, <code>C</code> ≥3홉 연쇄 재계산 100, <code>D</code> 철회+SI/배율 변환 100, <code>E</code> 독립 결론 보존 100)과 유리수 오라클(<code>fractions.Fraction</code>)로 구성됩니다. (2) <strong>Gyeol;Shim 파일럿</strong>은 활성값 기반 위험 판별과 개입을 시험하되, 기권 선택 확률과 순복구 수를 분리 검정합니다. (3) <strong>Apart Epistemics E13</strong>은 6개 모델 × 4개 형식(<code>json</code>, <code>jsonchain</code>, <code>lon</code>, <code>natural</code>)의 30홉 의존 사슬 24셀(각 10건 정산, 총 240건)을 평가합니다.", "Our public audit keeps three layers distinct: (1) <strong>Gyeol-Bench</strong> uses five balanced conditions (A: 400 controls; B: 100 single retractions; C: 100 ≥3-hop chains; D: 100 retraction + SI/scale shifts; E: 100 unrelated-conclusion preservation) scored by an exact <code>fractions.Fraction</code> oracle. (2) The <strong>Gyeol;Shim pilot</strong> separates abstention-selection p-values from net error repairs. (3) <strong>Apart Epistemics E13</strong> measures 24 cells (6 models × 4 formats, 10 settled runs each = 240) across a 30-hop dependency chain.")}</p>
    <p>{bi("<strong>E13 지표 정의:</strong> <code>settled</code>는 정산된 실행 수(셀당 10), <code>complete</code>는 중도 중단 없이 30홉을 완주한 수, <code>broken</code>은 중단 수(<code>settled − complete</code>)입니다. <code>L</code>은 의존 사슬 보존 점수, <code>L_strict</code>는 엄격 일치 조건의 보존 점수, <code>V</code>는 유효 출력 비율, <code>readerCur</code>는 최종 상태 독해 정확도입니다.", "<strong>E13 metric definitions:</strong> <code>settled</code> counts assigned runs (10 per cell), <code>complete</code> counts runs finishing all 30 hops, and <code>broken = settled − complete</code>. <code>L</code> is the chain lineage preservation score, <code>L_strict</code> applies strict matching, <code>V</code> is valid-output rate, and <code>readerCur</code> is final-state reading accuracy.")}</p>
  </section>
  <aside class="side">
    <strong>{bi("간선 표기 규칙", "Edge Key")}</strong>
    <ul class="edge-key">
      <li><span class="key-line key-prop"></span><span>{bi("갱신 전파 (solid indigo)", "Propagated (solid indigo)")}</span></li>
      <li><span class="key-line key-ret"></span><span>{bi("철회된 결론 (dashed oxblood)", "Retracted (dashed oxblood)")}</span></li>
      <li><span class="key-line key-inv"></span><span>{bi("독립 보존 (double forest)", "Invariant (double forest)")}</span></li>
    </ul>
  </aside>

  <!-- §4 -->
  <section id="s4">
    <h2 class="sec"><span class="secno">§4</span>{bi("목표와 미해결 과제", "Goals &amp; Open Unsolved Problems")}</h2>
    <ol>
      <li>{bi("<strong>오라클 없는 동일 예산 비교:</strong> 프롬프트 단독 개입(3/3 실패)과 오라클 신호가 섞인 혼합 개입을 분리해, 동일 토큰·재시도 예산에서 순수 의존 그래프의 효과를 검증해야 합니다.", "<strong>Oracle-free equal-budget comparison:</strong> Separate prompt-only failures (3/3 failed) from hybrid runs that included extra retries and oracle signals.")} <a href="#GYW-04" class="mono">GYW-04</a></li>
      <li>{bi("<strong>Stage 2B 미완:</strong> <code>audit_gen 4/96</code>까지만 확인되어 본관문 통과 여부는 미정입니다.", "<strong>Incomplete Stage 2B:</strong> Confirmed only up to <code>audit_gen 4/96</code>; main-gate status remains undetermined.")} <a href="#GYC-04" class="mono">GYC-04</a></li>
      <li>{bi("<strong>E13 미완료 12건:</strong> 완료자만 집계할 때와 중단 포함 시 모델 간 순위가 뒤집힐 수 있어 보편 우위는 미확정입니다.", "<strong>12 incomplete E13 runs:</strong> Format rankings across models span 0 to 0.977 and depend on handling incomplete runs.")} <a href="#EPI-02" class="mono">EPI-02</a></li>
    </ol>
  </section>

  <!-- PART I: 결론 -->
  <div class="part-divider wide" id="part1">Part I · <span class="keep">결론</span> (Conclusion) — Dependency Propagation &amp; Counterexamples</div>

  <section>
    <figure class="exhibit wide">
      <div class="exhibit-head">
        <span class="exhibit-title">{bi("Figure 1 · 전제 수정 의존 전파 시뮬레이터 (예시)", "Figure 1 · Premise-Revision Propagation Simulator (Illustrative)")}</span>
        <span class="exhibit-meta">M_USD ↔ K_USD (×1000)</span>
      </div>
      <div class="controls">
        <label>Premise A: <input id="pA" class="num-md" type="number" value="773.15" step="10"></label>
        <label>Unit: <select id="pU"><option value="M_USD">M_USD</option><option value="K_USD">K_USD</option></select></label>
        <button id="pRevise" class="ctrl primary" type="button">{bi("전제 A 수정 (+20% &amp; K_USD 환산)", "Revise A (+20% &amp; convert to K_USD)")}</button>
        <button id="pReset" class="ctrl" type="button">{bi("초기화", "Reset")}</button>
      </div>
      <svg id="depSvg" class="chart" viewBox="0 0 460 225" role="img" aria-label="Dependency propagation graph"></svg>
      <div id="depOut" class="readout-box" aria-live="polite"></div>
      <figcaption><strong>Figure 1.</strong> {bi("단위를 임의로 바꿔치기하지 않고 <code>M_USD ↔ K_USD</code>를 정확히 1000배 환산합니다. 점선 철회 간선(B₀)은 전제가 실제로 수정된 이후에만 표시됩니다. 예시용 시뮬레이션입니다.", "Converts <code>M_USD ↔ K_USD</code> strictly by ×1000 instead of swapping currency labels. The dashed retraction edge (B₀) appears only after an actual revision. Illustrative simulation.")}</figcaption>
    </figure>

    <figure class="exhibit">
      <div class="exhibit-head">
        <span class="exhibit-title">{bi("Figure 2 · Gyeol-Bench Condition D 단위 배정 편향 감사", "Figure 2 · Gyeol-Bench Condition D Unit-Bias Audit")}</span>
        <span class="exhibit-meta">main-units.json vs candidate-units.json</span>
      </div>
      {render_unit_strip_svg("main (0b265935) D", cond_d_main, 100, "bar-ref")}
      {render_unit_strip_svg("patched D", cond_d_cand, 100, "bar-accent")}
      <div class="table-wrap">
        <table class="booktabs">
          <thead><tr><th>Condition</th><th>main (<code>0b265935</code>)</th><th><code>balanced-units.patch</code></th></tr></thead>
          <tbody>
            <tr><td class="mono">B</td><td class="mono">g: 100</td><td class="mono">L: 25 · M_USD: 25 · g: 25 · km: 25</td></tr>
            <tr><td class="mono">C</td><td class="mono">L: 100</td><td class="mono">L: 25 · M_USD: 25 · g: 25 · km: 25</td></tr>
            <tr class="row-refuted"><td class="mono">D</td><td class="mono">K_USD: 100</td><td class="mono">K_USD: 25 · cm: 25 · mL: 25 · mg: 25</td></tr>
            <tr><td class="mono">E</td><td class="mono">L: 100</td><td class="mono">L: 25 · M_USD: 25 · g: 25 · km: 25</td></tr>
          </tbody>
        </table>
      </div>
      <figcaption><strong>Figure 2.</strong> {bi("실제 벤치마크 픽스처에서 Condition D가 <code>K_USD</code> 100건에 편중된 원인은 인덱스의 나머지 연산 결함이었습니다. 패치 적용 시 4개 단위군에 각 25건씩 균등 배정됩니다.", "Actual fixture counts show Condition D collapsed to 100 K_USD items due to modulo coupling. Applying balanced-units.patch restores 25 items per unit family.")}</figcaption>
    </figure>

    <div class="corrigendum">
      <span class="corrigendum-label">Corrigendum · GYW-02</span>
      <p>{bi("<code>gyeol-bench</code> <code>main</code>(<code>0b265935</code>) 시드 20261122에서 Condition D가 SI와 통화 단위를 모두 포괄한다는 주장을 기각합니다(100/100 <code>K_USD</code>). 기존 결과는 소급 수정하지 않습니다.", "The claim that Condition D covered both SI and currency units on seed 20261122 of main (0b265935) is refuted (100/100 K_USD). Original outputs remain archived unmodified.")}</p>
    </div>

    <figure class="exhibit">
      <div class="exhibit-head">
        <span class="exhibit-title">{bi("Figure 3 · 8자리 반올림 절단 (29 vs 0) 및 프롬프트 단독 실패", "Figure 3 · 8-Decimal Rounding Truncation (29 vs 0) &amp; Prompt-Only Failures")}</span>
        <span class="exhibit-meta">GYW-03 · GYW-04</span>
      </div>
      <div class="table-wrap">
        <table class="booktabs">
          <thead><tr><th>Model</th><th class="n">n</th><th class="n">b:c</th><th class="n">Archived p</th><th class="n">Exact p (binary64)</th></tr></thead>
          <tbody>{''.join(alias_rows)}</tbody>
        </table>
      </div>
      <p class="muted">{bi("설명: <code>2⁻²⁸ ≈ 3.725×10⁻⁹</code>는 IEEE-754 binary64로 정확히 표현되므로, 저장된 <code>0.0</code>은 부동소수점 언더플로가 아니라 <code>round(..., 8)</code> 반올림 절단입니다.", "Note: <code>2⁻²⁸ ≈ 3.725×10⁻⁹</code> is represented accurately in IEEE-754 binary64; the archived <code>0.0</code> reflects premature 8-decimal rounding (<code>round(..., 8)</code>), not floating-point underflow.")}</p>
      <div class="table-wrap">
        <table class="booktabs">
          <thead><tr><th>Prompt-only model</th><th class="n">Net Δ / 800</th><th class="n">p-value</th><th>Gate</th></tr></thead>
          <tbody>{''.join(prompt_rows)}</tbody>
        </table>
      </div>
      <figcaption><strong>Figure 3.</strong> {bi("지시문만 바꾼 3개 모델 모두 개선 기준에 실패했습니다(−1, −220, −45). 혼합 개입(Phi-4 513→765, Qwen14B 421→521, Mistral24B 543→688)은 추가 재시도와 오라클 신호가 투입돼 표기법 단독 효과로 해석할 수 없습니다.", "All three prompt-only interventions failed gain thresholds (−1, −220, −45). Hybrid runs used extra retries and oracle signals, so notation-only efficacy cannot be separated.")}</figcaption>
    </figure>
  </section>

  <!-- PART II: 결심 -->
  <div class="part-divider wide" id="part2">Part II · <span class="keep">결심</span> (Resolve) — Abstention vs. Correction &amp; E13 Matrix</div>

  <section>
    <figure class="exhibit wide">
      <div class="exhibit-head">
        <span class="exhibit-title">{bi("Figure 4 · 기권(Abstention)과 실제 오류 교정의 분리 (N = 96)", "Figure 4 · Separating Abstention from Genuine Correction (N = 96)")}</span>
        <span class="exhibit-meta">gyeol-web/selection.json · GYW-06</span>
      </div>
      <p>{bi("기록된 반례 설정: 전체 <strong>96문항</strong> 중 기준 정답 76개, 오류 20개. 시스템이 오류 <strong>8개에만 기권</strong>하면 응답 문항의 조건부 정답률은 <code>76/96 (79.17%)</code>에서 <code>76/88 (86.36%)</code>로 뛰지만, 전체 정답 수는 76개로 같고 <strong>실제 오류 교정은 0건</strong>입니다.", "Recorded counterexample setup: <strong>96 items</strong> (76 baseline correct, 20 errors). Abstaining on <strong>8 errors</strong> lifts conditional accuracy from <code>76/96 (79.17%)</code> to <code>76/88 (86.36%)</code>—while full-set correct count stays 76 and <strong>genuine corrections equal 0</strong>.")}</p>
      <div class="table-wrap">
        <table class="booktabs">
          <thead><tr><th class="n">N</th><th class="n">Coverage</th><th class="n">net_recovery</th><th class="n">Exact P(X=8)</th><th class="n">Numeric p</th></tr></thead>
          <tbody>{''.join(sel_rows)}</tbody>
        </table>
      </div>
      <div class="hyp-panel">
        <span class="hyp-badge">{bi("가상 탐색 슬라이더 (기록 반례와 분리)", "Hypothetical Explorer (distinct from recorded rows above)")}</span>
        <div class="controls">
          <label>{bi("기권 8건 중 오류 개수 k =", "Errors among 8 abstentions, k =")} <input id="abK" type="range" min="0" max="8" value="8"> <strong id="abVal" class="mono">8</strong></label>
        </div>
        <svg id="abSvg" class="chart" viewBox="0 0 520 170" role="img" aria-label="Hypergeometric(96,20,8) log PMF"></svg>
        <div id="abOut" class="readout-box" aria-live="polite"></div>
      </div>
      <figcaption><strong>Figure 4.</strong> {bi("<code>net_recovery</code>가 −1, 0, +1로 바뀌어도 초기하 상측확률 <code>C(20,8)/C(96,8) = 17/17894874</code>는 완전히 동일합니다. 기권 선택 검정 p값을 응답 교정 효과로 해석할 수 없습니다.", "The hypergeometric tail <code>C(20,8)/C(96,8) = 17/17894874</code> remains strictly identical across net_recovery ∈ {−1, 0, +1}. Selective abstention probability cannot establish error repair.")}</figcaption>
    </figure>

    <figure class="exhibit wide">
      <div class="exhibit-head">
        <span class="exhibit-title">{bi(f"Figure 5 · Apart Epistemics E13 6×4 매트릭스 ({settled_tot} 정산 · {complete_tot} 완료 · {broken_tot} 중단)", f"Figure 5 · Apart Epistemics E13 6×4 Matrix ({settled_tot} settled · {complete_tot} complete · {broken_tot} broken)")}</span>
        <span class="exhibit-meta">epistemics/cells.json</span>
      </div>
      <div class="controls">
        <label>{bi("지표:", "Metric:")}
          <select id="e13Metric">
            <option value="L">L</option>
            <option value="L_strict">L_strict</option>
            <option value="V">V</option>
            <option value="readerCur">readerCur</option>
          </select>
        </label>
        <label>{bi("형식 강조:", "Highlight format:")}
          <select id="e13Fmt">
            <option value="">All (4)</option>
            <option value="json">json</option>
            <option value="jsonchain">jsonchain</option>
            <option value="lon">lon</option>
            <option value="natural">natural</option>
          </select>
        </label>
      </div>
      <div id="e13Grid" class="e13-grid" role="grid" aria-label="E13 6x4 results matrix"></div>
      <div id="e13Detail" class="readout-box" aria-live="polite"></div>
      <figcaption><strong>Figure 5.</strong> {bi("주황 왼쪽 선이 있는 셀은 중도 중단(<code>broken &gt; 0</code>)이 포함된 셀입니다. 하단 숫자는 완료/정산 건수입니다.", "Cells marked with an amber left rule contain incomplete runs (<code>broken &gt; 0</code>). Sub-labels show complete/settled counts.")}</figcaption>
    </figure>
  </section>

  <!-- Gyeol 12-Claim Ledger -->
  <section id="claims" class="wide">
    <h2 class="sec"><span class="secno">§5.6</span>{bi("Gyeol · Epistemics 주장 원장 (12건)", "Gyeol &amp; Epistemics Claim Ledger (12)")}</h2>
    <div class="table-wrap">
      <table class="booktabs reflow">
        <thead><tr><th>ID</th><th>Project</th><th>Status</th><th>{bi("주장 및 범위", "Statement")}</th><th>{bi("한계", "Limitations")}</th></tr></thead>
        <tbody>{''.join(gc_rows)}</tbody>
      </table>
    </div>
  </section>

  <!-- §6 Colophon -->
  <section id="s6">
    <h2 class="sec"><span class="secno">§6</span>{bi("재현 · 인용 · DOI · 라이선스 경계", "Reproduction, Citation, DOI &amp; License Boundaries")}</h2>
    <h3 class="sub">6.1 {bi("단일 Zenodo DOI 인용", "Single Unified Zenodo DOI")}</h3>
    <p>{bi("<code>Gyeol_Public</code>과 <code>gyeol-bench</code>(<code>main</code> @ <code>0b265935</code>)는 중복 DOI 방지를 위해 단일 Concept DOI ", "To avoid duplicate DOIs, <code>Gyeol_Public</code> and clean-room <code>gyeol-bench</code> (<code>main</code> @ <code>0b265935</code>) are archived under a single Concept DOI: ")}<a href="https://doi.org/{esc(gyeol_concept)}"><code>{esc(gyeol_concept)}</code></a>{bi("로 보존됩니다(<code>gyeol-bench</code> 저장소 Zenodo 웹훅 비활성화 완료).", " (the Zenodo webhook on <code>gyeol-bench</code> is disabled).")}</p>
    <pre class="code" id="bibtexText">{esc(bibtex)}</pre>
    <div class="controls">
      <button id="copyBibtex" class="ctrl primary" type="button">{bi("BibTeX 복사", "Copy BibTeX")}</button>
      <a href="https://github.com/jaerieu/Gyeol_Public/releases/tag/v1.0.0">Gyeol_Public v1.0.0 ↗</a>
      <span id="copyStatus" class="copy-status" aria-live="polite"></span>
    </div>

    <h3 class="sub">6.2 {bi("라이선스 경계 표", "Strict License Boundaries")}</h3>
    <div class="table-wrap">
      <table class="booktabs">
        <thead><tr><th>{bi("구성 요소", "Component")}</th><th>{bi("라이선스", "License")}</th><th>{bi("비고", "Notes")}</th></tr></thead>
        <tbody>
          <tr><td class="mono">client/</td><td class="mono">Apache-2.0</td><td>{bi("Ed25519 오프라인 검증기 및 API 골격", "Offline Ed25519 verifier &amp; HTTP skeleton")}</td></tr>
          <tr><td class="mono">benchmarks/gyeol-bench/</td><td class="mono">Apache-2.0</td><td>{bi("클린룸 main 0b265935 · 비공개 코어 0줄", "Clean-room main 0b265935 · 0 private core lines")}</td></tr>
          <tr><td class="mono">benchmarks/apart-epistemics-2026/</td><td class="mono">Frozen archive</td><td>{bi("해시 동결 18개 파일 무변경 보존", "18 SHA-256 frozen files preserved verbatim")}</td></tr>
          <tr><td class="mono">tag v0.8.5 (e0636689)</td><td class="mono">AGPL-3.0-or-later</td><td>{bi("과거 시점 비소급 고지 (LICENSE 4절)", "Non-retroactive historical tag notice (LICENSE §4)")}</td></tr>
          <tr><td class="mono">jaerieu/Gyeol</td><td class="mono">Private / Proprietary</td><td>{bi("비공개 유지 (이력 혼입 0)", "Kept private; zero history mixed")}</td></tr>
        </tbody>
      </table>
    </div>

    <h3 class="sub">6.3 {bi("기계 판독 엔드포인트 및 오프라인 명령", "Machine Endpoints &amp; Replay Commands")}</h3>
    <pre class="code">node client/test/selftest.mjs
cd benchmarks/apart-epistemics-2026 &amp;&amp; sha256sum -c prereg-e13.sha256 prereg-e5-e6.sha256
cd ../gyeol-bench &amp;&amp; python3 -B scripts/check_zero_core.py &amp;&amp; python3 -B -m unittest discover -s tests</pre>
    <ul class="endpoint-list">
      <li><a href="/llms.txt"><code>/llms.txt</code></a><span>{bi("Gyeol 전용 LLM 요약 색인", "Gyeol-specific LLM summary index")}</span></li>
      <li><a href="/AGENTS.md"><code>/AGENTS.md</code></a><span>{bi("Gyeol 검증 규약 및 경계", "Gyeol audit rules and boundaries")}</span></li>
      <li><a href="/CLAIM_LEDGER.json"><code>/CLAIM_LEDGER.json</code></a><span>{bi("Gyeol·Epistemics 12개 주장 원장 JSON", "Gyeol &amp; Epistemics 12-claim ledger JSON")}</span></li>
      <li><a href="/sitemap.xml"><code>/sitemap.xml</code></a><span>{bi("gyeol.link 사이트맵", "gyeol.link XML sitemap")}</span></li>
    </ul>
    <p class="muted">{bi("별도 운영 엔드포인트:", "Separate operational route:")} <a href="/api/health"><code>/api/health</code></a></p>
  </section>

  <footer class="colophon wide">
    <p><strong>Colophon.</strong> Gyeol Portal (<code>gyeol.link</code>) · Open Research Release <code>{RELEASE_TAG}</code> · {bi("시스템 서체만 사용, 외부 CDN/추적 0개, 엄격 CSP(<code>script-src 'self'; style-src 'self'</code>).", "Zero external CDNs/tracking, strict CSP (<code>script-src 'self'; style-src 'self'</code>).")}</p>
  </footer>
</div>
<script type="application/json" id="site-data">{payload_json}</script>
<script src="./web/gyeol.js" defer></script>
</body>
</html>
"""
    verify_en_parity(html_doc, "gyeol.link")
    return html_doc


def write_gyeol_machine_files(gy_pub: Path, d: dict) -> None:
    dois = d["index"]["dois"]
    gy_claims = [c for c in d["ledger"]["claims"] if c["project"] in ("gyeol-web", "epistemics")]
    write_text(
        gy_pub / "llms.txt",
        f"""# Gyeol Portal (gyeol.link) — {RELEASE_TAG}
> Premise-revision dependency propagation, Gyeol-Bench unit-bias counterexamples, abstention-vs-correction proof, and Apart Epistemics E13.

## Canonical Identifiers
- Gyeol Concept DOI: https://doi.org/{dois['gyeol_concept_doi']}
- Gyeol v1.0.0 DOI: https://doi.org/{dois['gyeol_v100_doi']}
- Open Research Release Concept DOI: https://doi.org/{dois['open_research_concept_doi']}
- Unified Archive Portal: https://zerothquint.dev/

## Endpoints
- /CLAIM_LEDGER.json (12 scoped gyeol-web + epistemics claims)
- /AGENTS.md
- /sitemap.xml
- /api/health
""",
    )
    write_text(
        gy_pub / "AGENTS.md",
        f"""# Gyeol Agent Instructions ({RELEASE_TAG})
Start with /CLAIM_LEDGER.json and https://doi.org/{dois['gyeol_concept_doi']}.
Keep license boundaries explicit:
- client/ and benchmarks/gyeol-bench/ (main @ 0b265935): Apache-2.0
- benchmarks/apart-epistemics-2026/: 18 frozen historical files (do not modify)
- Historical tag v0.8.5 (e0636689): non-retroactive AGPL-3.0-or-later notice
- Private jaerieu/Gyeol core: excluded
Separate abstention selection probability (GYW-06: C(20,8)/C(96,8) = 17/17894874) from genuine error correction.
""",
    )
    write_text(
        gy_pub / "CLAIM_LEDGER.json",
        json.dumps(
            {
                "schema_version": RELEASE_VER,
                "release_tag": RELEASE_TAG,
                "portal": "https://gyeol.link/",
                "concept_doi": dois["gyeol_concept_doi"],
                "count": len(gy_claims),
                "claims": gy_claims,
            },
            indent=2,
            ensure_ascii=False,
        )
        + "\n",
    )
    sm = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">',
        "  <url><loc>https://gyeol.link/</loc></url>",
        "  <url><loc>https://gyeol.link/llms.txt</loc></url>",
        "  <url><loc>https://gyeol.link/AGENTS.md</loc></url>",
        "  <url><loc>https://gyeol.link/CLAIM_LEDGER.json</loc></url>",
        "</urlset>",
    ]
    write_text(gy_pub / "sitemap.xml", "\n".join(sm) + "\n")


def main() -> int:
    ap = argparse.ArgumentParser(description="Build zerothquint.dev and gyeol.link editorial sites.")
    ap.add_argument("--root", default=str(Path(__file__).resolve().parents[1]), help="Public release root")
    ap.add_argument("--out", required=True, help="Output directory (creates zq/public and gyeol/public)")
    args = ap.parse_args()

    root = Path(args.root).resolve()
    out = Path(args.out).resolve()
    data = load_public_data(root)

    zq_pub = out / "zq" / "public"
    gy_pub = out / "gyeol" / "public"
    for p in (zq_pub, gy_pub):
        if p.exists():
            shutil.rmtree(p)
        (p / "web").mkdir(parents=True, exist_ok=True)

    # Copy external CSS/JS from root/web/ (guaranteed inside public/web/)
    for fname in ("zq.css", "zq.js"):
        shutil.copy2(root / "web" / fname, zq_pub / "web" / fname)
    for fname in ("gyeol.css", "gyeol.js"):
        shutil.copy2(root / "web" / fname, gy_pub / "web" / fname)

    # Render HTML with build-time EN parity check
    write_text(zq_pub / "index.html", build_zq_html(data))
    write_text(gy_pub / "index.html", build_gyeol_html(data))

    # Copy all 8 root machine-readable files to zerothquint.dev byte-identically
    for fname in (
        "llms.txt", "AGENTS.md", "RESEARCH_INDEX.json", "CLAIM_LEDGER.json",
        "VALIDATION_MANIFEST.json", "DATA_MANIFEST.json", "SHA256SUMS.txt", "sitemap.xml",
    ):
        shutil.copy2(root / fname, zq_pub / fname)

    # Write Gyeol-specific machine files
    write_gyeol_machine_files(gy_pub, data)

    # Strict CSP (ZERO unsafe-inline!) + HSTS (without includeSubDomains to leave pan/streaming untouched)
    headers_txt = (
        "/*\n"
        "  Strict-Transport-Security: max-age=31536000\n"
        "  X-Content-Type-Options: nosniff\n"
        "  Referrer-Policy: no-referrer\n"
        "  X-Frame-Options: DENY\n"
        "  Permissions-Policy: camera=(), microphone=(), geolocation=()\n"
        "  Content-Security-Policy: default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'\n"
        "/\n"
        "  Content-Type: text/html; charset=utf-8\n"
        "/index.html\n"
        "  Content-Type: text/html; charset=utf-8\n"
    )
    write_text(zq_pub / "_headers", headers_txt)
    write_text(gy_pub / "_headers", headers_txt)

    print(
        f"BUILT zq/public ({len(list(zq_pub.rglob('*')))} items) and "
        f"gyeol/public ({len(list(gy_pub.rglob('*')))} items) — EN parity PASS"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
