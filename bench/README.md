# Round 7 reproducibility

The [report](../docs/perf-round7.md) compares LP-XXX/moonmo 0.1.0 with YanFangNie/moongettext 0.1.1 on Windows native and wasm-gc. The French page is a self-built integration page. The installed moonpug 0.2.1 distribution omits the upstream example page. The two original GNU MO files live under fixtures/mo in the root checkout.

Use a fresh checkout of this local repository, Python 3.10+, Git for Windows, Moon and moonrun 0.1.20261126, and cached or reachable dependencies. Node v24.15.0 is needed for the separate JS regression. The native compiler and Windows SDK must be available to Moon. Run the following from the root of the fresh checkout. Run the first command to record the checkout revision. Time the four Python commands together as the public verification path.

```text
git rev-parse HEAD
python bench/verify_round7.py check-inputs
python bench/verify_round7.py summarize --raw bench/results/raw.jsonl --check-report docs/perf-round7.md
python bench/verify_round7.py verify-page --backends native,wasm-gc
python bench/verify_round7.py rerun --profile 10min --backends native,wasm-gc
```

The [profile manifest](results/profile.json) names the exact cells selected for ten-pair replication. The current ten-minute profile selects all twelve cells. The `--profile full` option always selects the full matrix. Fresh validation runs write new raw observations beneath the ignored bench/_build/perf7-verification directory. The report check requires exact recomputation of the original tables. A new performance run uses the original checksums and operations and reports new observations that may differ in direction or magnitude. The public path includes dependency resolution/builds and correctness checks. The exact timed coverage and machine/cache conditions are recorded in the [independent Q4 verification report](../docs/perf-round7-q4.md).

[Q1 protocol](PROTOCOL.md), [input and first-call criteria](freeze-notes.md), [Q2 calibration and parser correction](q2-freeze.md), [frozen batches](evidence/calibration.json), [four original page outputs and callback counts](evidence/page-final/page.json), [formal observations](results/raw.jsonl), [formal run wall time](results/collection.json). All OS process launches and file I/O occur outside the MoonBit stopwatch. Each library gets ten fresh processes per cell.

Run the regression and repository checks separately from the ten-minute path:

```text
moon test --target native
moon test --target wasm
moon test --target wasm-gc
moon build --target js
moon test --target js
python scripts/oracle_diff.py --check --target native --target wasm --target wasm-gc --target js
moon publish --dry-run
git diff 94b209a..HEAD -- catalog.mbt errors.mbt mo plural fs adapters moon.mod
python bench/audit.py
```

The report and bench workspace are excluded from the root publication. No release operation is part of the reproduction.
