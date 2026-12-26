# Changelog

## v1.1.1 — 2026-12-26
- Fix double-escaped inline HTML markup in bilingual prose templates and enforce build-time double-escape gate.

## v1.1.0 — 2026-12-26
- Redesigned `zerothquint.dev` and `gyeol.link` as distinct editorial research monographs (warm archival paper vs cool stone indigo, zero card grids, Tufte/Distill reading layout, booktabs tables).
- Fixed 7 data/visual integrity issues: honest zero track for `A(32,12,15)` `k=0`, `Δχ²` W4 dot plot relative to ΛCDM + R-hat threshold line, exact `ccz/results.json` values, actual `K_USD/cm/mL/mg` Condition D unit-bias data, `round(..., 8)` precision note, exact `N=96/20/8` `P(X=8)=17/17894874` hypergeometric counterexample, and `0/3 verified` Physlib phrasing.
- Achieved 100% static bilingual KO/EN parity with build-time Hangul-leak gate.
- Eliminated `'unsafe-inline'` CSP directives by externalizing CSS/JS (`web/zq.{css,js}`, `web/gyeol.{css,js}`) and added `Strict-Transport-Security: max-age=31536000`.
- Embedded persistent Zenodo Concept DOIs (`10.5281/zenodo.25645298`, `10.5281/zenodo.25645289`, `10.5281/zenodo.24689365`).

## v1.0.1 — 2026-12-26
- Added `.zenodo.json` metadata to mint permanent Open Research Release Concept DOI (`10.5281/zenodo.25645298`).

## v1.0.0 — 2026-12-26
- Initial unified release: 14 bundles, 90 scoped claims, offline verification suite, and dual-site portals.
