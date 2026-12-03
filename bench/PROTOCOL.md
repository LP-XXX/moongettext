# Round 7 paired comparison, protocol v2

Freeze before formal observations on 2026-12-03, Asia/Shanghai. Library A is LP-XXX/moonmo 0.1.0 from the local 94b209ae0149bab159f1370c20475fe4b6278a1a root sources. Library B is YanFangNie/moongettext 0.1.1. Its downloaded 54,476-byte registry ZIP has SHA-256 `437289439235baac1f3fc8f540add7dd8f76ea5b4907b1ebe7d482831886d338`. Build only the benchmark workspace with release optimization. Do not compare absolute times across targets.

## T0

The initial checkout had empty short status and origin https://github.com/LP-XXX/moonmo.git. Native, wasm and wasm-gc each passed 107/107 under Moon and moonrun 0.1.20261126 (ccd306a), moonc v1.0.0-rc1+3c0520448, Node v24.15.0 and Python 3.13.5. Host: Windows 11 build 26100, Core i9-13980HX (24 cores, 32 logical processors), balanced scheme 381b4222-f694-41f0-9685-ff5bb260df2e. Hold the active scheme constant and check before/after the formal matrix. No other experiment or build runs during collection. OS scheduling and background activity are uncontrolled. Prior release consumption and remote CI success are supplied historical baselines. Round 6's interop matrix ran Yan on native only.

## Inputs and page selection

Use Git-tracked original GNU MO bytes without regeneration. Entry counts include the metadata row (5 translation entries per catalog).

|ID|Path from repository root|Bytes|Rows|SHA-256|
|---|---|---:|---:|---|
|simple|fixtures/mo/fr_le.mo|507|6|80848374c09801e73c18d3697a0c67b73ffaf0954db14c033fe9703c2139c0ad|
|complex|fixtures/mo/pl_le.mo|581|6|dbf609a670737e3edcf170d2a41def81ed32bb7439ea0d37cd943154895ec313|

French: `nplurals=2; plural=(n > 1);`. Polish: `nplurals=3; plural=(n==1 ? 0 : n%10>=2 && n%10<=4 && (n%100<12 || n%100>14) ? 1 : 2);`. Compare libraries within catalog. Catalogs also differ in byte content.

Use [queries.json](queries.json), UTF-8 SHA-256 `ae26f3fe083901b129e2caf06e3af151e0b2bbd03ffaf023037f5c88d350d3a4`. Repeat in file order from index zero. Plain queries use simple (4 Ready hits, 1 Untranslated miss per cycle). Plural queries use lamp/lamps and the corresponding catalog's count cycle. Choose batch sizes that are multiples of the cycle. Construct all query data outside the clock.

Target order is native + wasm-gc, replacing wasm-gc with wasm, then js only after a recorded build/runtime failure before formal timing. JS is otherwise outside the matrix. The installed moonbitstack/moonpug 0.2.1 distribution lacks src/examples/08-application and its examples directory. Use a self-built adapter page based on fixed repository adapter test components, French catalog, one shared renderer, replacing only the lookup callback. This fallback limits overall acceptance to PARTIAL. Freeze the actual page, context, counters, trace encoding, four outputs and calibration in Q2 before timing.

## Timing and order

Fixed cell order within each target: load_simple, load_complex, query_plain, query_plural_simple, query_plural_complex, page_render. Complete native before the second target. Within a cell, run ten adjacent serial pairs, AB BA AB BA AB BA AB BA AB BA. Each observation comes from a new process executing the built release artifact. No command-line runner startup, disk reads, parsing plans, hashing, logging or compilation within the measured interval. Optional working-set samples omitted. No separately scheduled memory/startup benchmark.

Load from pre-read Bytes to returned public directory. No preloading that catalog. When the timer cannot resolve an individual small load reliably, use fixed independent constructions in one new process, dividing batch elapsed by K_load. Calibration aims for at least 50 ms on the faster library in that case. Repeated construction can warm allocators and include GC. Inspect the first lookup separately during correctness checks. For hot queries/page, preload catalog (and page template), perform 3 full warm batches then time 1 batch. Consume returned strings identically and check the accumulator outside the clock. No detailed tracing in timing mode. Freeze shared batch sizes for each cell using both libraries and a fastest-side minimum of 100 ms. Report aggregate amortized ns/query, throughput based on per-process ops/elapsed, and ms/page. These figures are batch averages.

## Analysis

Median and observed [min, max] of each side's ten process-level values, with no trimming. Report reciprocal throughput from individual observations and then summarize. Full ranges are not confidence intervals. Use paired differences in raw units, load A minus B, queries and pages B minus A, with separate sign counts (positive, zero, negative). Stable requires at least nine strict signs matching. Show ties, failures and incomplete cells. Do not pool batches or targets. Keep every attempted sample. No speed/rank/crossover conclusions from incomplete cells. Report one-sided completion counts separately if a pair fails.

For one load and N identical subsequent operations, model the total A minus B as ΔL − N Δq, in common units. Compute differences as medians of within-pair differences. Compare load_simple only with plain/simple plural/French pages, load_complex only with complex plural. Page models use measured ms/page. For stable (+,+) publish ceil(ΔL/Δq) as a model estimate until confirmed on both sides. For stable (−,+) A is no slower from the start; for stable (+,−) A has no positive break-even; for stable (−,−) give the reverse crossover. Unresolved signs or effectively zero denominator: no estimate. Significant first-query delay or a first-query diagnostic too coarse to exclude a material delay: withhold crossover estimates for affected cases; distinguish unresolved measurement from demonstrated lazy initialization. If a typical documented lifetime lies below a positive crossover, explicitly report that A has no total-time advantage in that lifetime. Do not invent a typical workload lifetime.

A new protocol after any driver error must retain the failure and repeat both sides. No changes for unfavorable results. At 19:10 prioritize an in-progress cell, stop opening new cells at 19:30, verification only after 20:00 and hard stop 21:00 CST. Published verification coverage is determined by the timed clean checkout.

## Measured Q1 gates

Native and wasm-gc release builds exited 0. Four smoke streams, each 478 bytes, were byte-identical and matched Python GNUTranslations; SHA-256 b83ae6a35d856d3e2a4c64da845fcba5d27250db746ca559fc443e8bd4ef2704. At 100,000 readings the minimum positive intervals were 100 ns (native, 74,354 zeros) and 500 ns (wasm-gc, no zeros), with no negative readings. The shortest individual first loads were 42,700 ns and 1,301,400 ns respectively. Freeze K_load=1 for all four load cells. The eight native first-query groups each triggered the predeclared threshold 0/10 times; each of eight wasm-gc groups triggered it 10/10. For wasm-gc publish the observed sum of load + first + second lookup intervals in the same diagnostic process (two same-key queries), and withhold extrapolated break-even points. This includes potential host first-execution cost. Full raw readings and cutoff definition are in [the probe record](evidence/q1-probes.json) and [pre-calibration decisions](freeze-notes.md).
