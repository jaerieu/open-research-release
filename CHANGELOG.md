# Changelog

## v1.2.0 — 2026-12-27
- Added Bundle #15 (`maglev`: 300 mm / 1 kW Hubless Rim-Driven Annular Propulsion & Contactless Maglev Verification) with pure-stdlib offline ODE/momentum verifier (`maglev/check.py`, `test_maglev.py`), sanitized full simulation/C AVX2 suite (`maglev/suite/`), and 8 scoped claims (`MAG-01..MAG-08`: 1 `REPRODUCED`, 3 `VERIFIED`, 1 `UNVERIFIED`, 3 `REFUTED`).
- Applied 3-model peer-audit fixes (Gemini Carbon, GPT-6.3-Astra, Claude Opus 5.5): per-suite ODE error maxima (`<= 2.49e-14`), explicit `rank_valid=false` gate withholding high-solidity `C` (`σ > 1.2`) from thrust ranking, separation of `physical_plant_measurements = 0` from `5,000`-trial Ryzen 5 3500U CPU kernel benchmarks, untuned noisy observer inversion (`MAG-07`), and `128x128–256x256` `ZQ_TMAC_Q3` latency crossover (`MAG-08`).
- Added Exhibit 8 (`8a / 8b / 8c`) to `zerothquint.dev` maintaining 100% static KO/EN parity and strict zero-inline CSP.

## v1.1.1 — 2026-12-26
- Fix double-escaped inline HTML markup in bilingual prose templates and enforce build-time double-escape gate.

## v1.1.0 — 2026-12-26
- Redesigned `zerothquint.dev` and `gyeol.link` as distinct editorial research monographs, fixed 7 data/visual issues, achieved 100% static KO/EN parity, enforced zero-inline CSP + HSTS, and embedded Zenodo Concept DOIs.

## v1.0.1 — 2026-12-26
- Added `.zenodo.json` metadata to mint permanent Open Research Release Concept DOI (`10.5281/zenodo.25645298`).

## v1.0.0 — 2026-12-26
- Initial unified release: 14 bundles, 90 scoped claims, offline verification suite, and dual-site portals.
