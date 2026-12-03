# Catalog on 100,000 messages

Windows x64, Intel Core i9-13980HX, Moon 0.1.20261126, release-native. The deterministic little-endian MO is 4,850,162 bytes with one ASCII header, 50,000 singular entries and 50,000 three-slot plural entries. Each run starts a fresh process. The build timer starts after reading the MO and ends when Catalog returns. For each query kind the worker preallocates 50,000 distinct keys, traverses a permutation four times, checks the returned length checksum and divides elapsed time by 200,000.

| Median of eight runs per binary, alternating launch order | Before | After |
| --- | ---: | ---: |
| Catalog construction (ms) | 91.4466 | 92.4013 |
| gettext on singular key (ns/query) | 723.95 | 723.63 |
| gettext on plural key (ns/query) | 1195.29 | 834.09 |
| Missing key, common prefix (ns/query) | 221.90 | 215.72 |
| Process peak working set (MiB) | 43.85 | 43.84 |

The original ordinary lookup re-evaluated the same plural expression at n=1 for every plural hit. Construction now selects that translation once and stores a reference alongside the slots. The measured query cost fell by 30.2% on this workload. Checked count-dependent queries still evaluate the caller's count, and ordinary lookup keeps its slot-zero fallback. The index remains the sorted original table with binary search.

Run `python scripts/benchmark.py` with Python and psutil to regenerate the MO and measure the current build in seven fresh processes. psutil is only used by the measurement script. Memory includes the runtime, input buffer, construction temporaries and query key arrays. Windows reports the process high-water mark sampled every 2 ms. On POSIX the script samples resident bytes, so it may miss brief peaks. Timings cover in-process lookups on one host and do not include CLI startup or file I/O.
