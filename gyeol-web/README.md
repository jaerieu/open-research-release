# Gyeol-Bench · independent public-data checks

2026-12-25 · Open Research Release v1.0.0 (public). CPU only. This directory checks the public tables and implementation. No model inference or human annotation was repeated.

## Scope and provenance

Gyeol-Bench asks whether an agent updates dependent quantities when a numeric premise changes, while retaining independent conclusions. A corrected mass may alter a downstream total without altering an unrelated budget. The browser demo, the public benchmark and the language engine have different interfaces. The [live design](https://gyeol.link/api/benchmarks) describes five conditions, a rational oracle and a balanced control group. The following versions must remain distinguishable.

| Source | Snapshot | Status |
|---|---|---|
| [Gyeol public client and archive](https://github.com/jaerieu/Gyeol_Public/tree/ca6c8943fac9410443ae3b79d1ebc8ee74b6c8eb) | ca6c894 | 6 client tests passed. All 18 archived file hashes agree with both manifests and site metadata. |
| [Benchmark main](https://github.com/jaerieu/gyeol-bench/tree/0b265935fb3129d56ba2534f959e660742ce8794) | 0b26593 | 7 tests passed. Unit distribution fails the separate coverage test. |
| [Benchmark PR 1](https://github.com/jaerieu/gyeol-bench/pull/1) · [experimental tree](https://github.com/jaerieu/gyeol-bench/tree/f185df6d5c7066118f03253baf7da8cccb42eeae) | f185df6 | 47 passed, 1 skipped. Missing cached model episodes prevent the replay test. No upstream merge implied. |
| [Browser JavaScript](https://gyeol.link/app.js) | spec 0.8.5 | SHA-256 `0be17a7472214e1c474bbb6f711b7c00eb30936c02dc058c75cfb1c48edff9e4`. Four paired valid and flawed examples behaved as expected. |

## Reproducible audit

Run from this directory in a disposable working copy with git, curl, Python 3.11+ and Node.js. Tests ran on Ubuntu 26.04.1 x86-64, Python 3.14.4, Node 24.24.0, SymPy 1.14.0 and Pint 0.26.2. Install the latter two in an isolated Python environment for the optional cross-checks. Detached checkouts are deliberate. Network access is used only to obtain public input files. Run test code offline.

```bash
D=$(mktemp -d)
git clone --no-checkout https://github.com/jaerieu/gyeol-bench.git "$D/main"
git -C "$D/main" checkout --detach 0b265935fb3129d56ba2534f959e660742ce8794
git -C "$D/main" fetch origin refs/pull/1/head
git -C "$D/main" worktree add --detach "$D/pr" f185df6d5c7066118f03253baf7da8cccb42eeae
git clone https://github.com/jaerieu/Gyeol_Public.git "$D/public"
git -C "$D/public" checkout --detach ca6c8943fac9410443ae3b79d1ebc8ee74b6c8eb
curl -fsS https://gyeol.link/app.js -o "$D/app.js"
curl -fsS https://gyeol.link/api/benchmarks -o "$D/benchmarks.json"
node "$D/public/client/test/selftest.mjs"
(cd "$D/public/benchmarks/apart-epistemics-2026" && sha256sum -c prereg-e13.sha256 prereg-e5-e6.sha256)
python3 audit.py
python3 selection.py > "$D/selection.json"
diff -u selection.json "$D/selection.json"
python3 audit.py --pr "$D/pr" --archive "$D/public" "$D/benchmarks.json" > "$D/observed.json"
diff -u results.json "$D/observed.json"
node demo.cjs "$D/app.js" > "$D/demo.json"
diff -u demo-results.json "$D/demo.json"
```

The app and metadata hashes are pinned. If either site file has changed, first run `python3 audit.py --pr "$D/pr"` to check the tables without the live site. Review new files independently. Never relax the pin to force a pass.

## Findings and proposed patches

- **GYW-01 VERIFIED**. The design gives two-sided exact McNemar p = 0.0498792 for 396 discordant pairs with a difference of 40. At 398 pairs p = 0.0504591. The two-sided 95% Clopper–Pearson upper bound for 5/400 controls is 2.89283%. The one-sided upper bound for 0/150 audit errors is 1.97734%. These are arithmetic thresholds conditional on the sampling model. No external audit completion is inferred. See [exact McNemar](https://www.statsmodels.org/stable/generated/statsmodels.stats.contingency_tables.mcnemar.html) and [binomial intervals](https://www.statsmodels.org/stable/generated/statsmodels.stats.proportion.proportion_confint.html).
- **GYW-02 REFUTED**. At seed 20261122, the claim of both SI and currency coverage in condition D fails on the 800-item main generator. Each of B, C, D and E recurs at a fixed index modulo 8. Using that index modulo 4 also fixes its unit. D uses K_USD for all 100 examples. B, C and E each have one initial unit. The candidate patch rotates by block and separately alternates the display scale. It yields 25 per unit family, with a 12/13 split between display scales. It changes the dataset and requires its own version. Retain the original results. PR 1 defines a different task and already uses a block index.
- **GYW-03 VERIFIED**. In the [experimental control output](https://github.com/jaerieu/gyeol-bench/blob/f185df6d5c7066118f03253baf7da8cccb42eeae/manifests/p1-frontier-v03-aliasing-results.json), rounding to eight decimals stores zero for 29 vs 0 discordant pairs. The exact p-value is 2⁻²⁸ ≈ 3.72529 × 10⁻⁹. The proposed writer patch preserves precision in future reports. Original tables are unchanged.
- **GYW-04 PARTIALLY_VERIFIED**. All 30 paired intention-to-treat comparisons and Holm-adjusted p-values agree with the stored counts (relative tolerance 10⁻¹²). Body hashes, margins and integer counts are checked exactly. The [prompt-only comparison](https://github.com/jaerieu/gyeol-bench/blob/f185df6d5c7066118f03253baf7da8cccb42eeae/manifests/day60-empirical-results.json) failed its gain threshold on 3/3 models. Net gains were −1, −220 and −45 correct answers per 800. The [hybrid intervention](https://github.com/jaerieu/gyeol-bench/blob/f185df6d5c7066118f03253baf7da8cccb42eeae/manifests/arm3-empirical-k2-results.json) used an additional correction opportunity and an oracle signal. Its Qwen14B control failure count was 6/400, exceeding the ceiling of 5. Full per-episode inference provenance remains unverified.
- **GYW-05 VERIFIED**. The deployed demo accepts extra dependency IDs. Its third example uses the same identifier in the step and its dependency list. Clarify the namespaces for turns and graph nodes before assuming acyclicity. The numeric token 9007199254740993 becomes 9007199254740992 before BigInt parsing while a string retains the intended value. Use quoted integer or fraction strings for exact transfer. Test the same examples across the browser and benchmark before asserting equivalence.

- **GYW-06 VERIFIED**. A one-sided hypergeometric tail can test whether abstentions select unusually many baseline errors. The same number cannot establish a gain in correctness among answered items. In a synthetic set of 96 items, 20 are initially wrong. Withhold eight of these errors and change one retained outcome. For net repairs of −1, 0 and +1, the selection probability stays at C(20,8)/C(96,8) = 17/17894874. Run `python3 selection.py` to reproduce the counterexample. A separate net-repair threshold can still distinguish these cases. Compare changes in matched retained decisions against a budget-matched control, then report coverage and full-population utility separately. These are synthetic counts.

### Patch tests on disposable copies

The two patches apply to distinct commits. The original coverage run must exit nonzero. Both candidate versions pass their original offline test suites with the same one unavailable replay for PR 1.

```bash
PYTHONPATH="$D/main" python3 coverage.py > "$D/old.json" || echo "Expected failure on 0b26593"
diff -u main-units.json "$D/old.json"
git -C "$D/main" apply --unidiff-zero "$PWD/balanced-units.patch"
git -C "$D/pr" apply --unidiff-zero "$PWD/retain-precision.patch"
PYTHONPATH="$D/main" python3 coverage.py > "$D/new.json"
diff -u candidate-units.json "$D/new.json"
(cd "$D/main" && python3 -m unittest discover -s tests -v)
(cd "$D/pr" && python3 -m unittest discover -s tests -v)
```

A test may load an unrelated installed checkout if PYTHONPATH includes a second version of the package. Use just one source tree in each process and keep the output of the exact test selection.

The next informative comparison holds the generated items, tokens and correction budget fixed, then varies whether the agent sees prose, a value-only ledger or a ledger with dependency edges. Release de-identified paired decisions and use independently scored controls. Predefine the unit distribution and rejection policy. If the advantage disappears at equal budget or harms unrelated conclusions, narrow the claim accordingly.

Apache-2.0 covers the software and modified excerpts in this folder. See LICENSE and NOTICE. The upstream site and historical assets retain their own terms.
