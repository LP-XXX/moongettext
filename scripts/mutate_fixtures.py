"""Check distinct deterministic byte mutations of every committed MO fixture."""
import argparse
from pathlib import Path
import random
import struct
import tempfile

from fuzz_catalogs import SEED, run_mutations, write_frame
from oracle_diff import FIXTURES, TARGETS


def structural(data):
    # Exercise the header and descriptors in their actual byte order.
    order = ">" if data.startswith(b"\x95\x04\x12\xde") else "<"
    positions = list(range(0, min(28, len(data) - 3), 4))
    if len(data) >= 28:
        _, _, count, orig, trans, _, _ = struct.unpack_from(order + "7I", data)
        for table in (orig, trans):
            if 28 <= table <= len(data) and count <= (len(data) - table) // 8:
                positions.extend(range(table, table + 8 * count, 4))
    for word in [0xffffffff, 0, len(data), 27, len(data) + 1]:
        for pos in positions:
            yield data[:pos] + struct.pack(order + "I", word) + data[pos + 4:]
    for pos in range(len(data)):
        yield data[:pos]


def scattered(data, rng):
    # Include payload edits even for catalogs with many descriptor words.
    while True:
        pos = rng.randrange(len(data) + 1)
        value = rng.randbytes(rng.randint(1, 8))
        yield data[:pos] + value + data[pos:]
        if pos < len(data):
            yield data[:pos] + bytes([data[pos] ^ (1 << rng.randrange(8))]) + data[pos + 1:]
            yield data[:pos] + data[pos + len(value):]


def mutants(data, name, count):
    rng = random.Random(f"{SEED}:{name}")
    seen = {data}
    edits = scattered(data, rng)
    for source, quota in [(structural(data), count // 2), (edits, count)]:
        for item in source:
            if item in seen:
                continue
            seen.add(item)
            yield item
            if len(seen) - 1 >= quota:
                break


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--target", action="append", choices=TARGETS)
    parser.add_argument("--per-fixture", type=int, default=1024)
    args = parser.parse_args()
    if args.per_fixture < 2:
        parser.error("at least two variants required")
    paths = sorted(FIXTURES.rglob("*.mo"))
    if not paths:
        raise ValueError("no fixtures")
    with tempfile.TemporaryDirectory() as temp:
        bundle = Path(temp) / "fixtures.bin"
        with bundle.open("wb") as stream:
            for path in paths:
                name = path.relative_to(FIXTURES).as_posix()
                frames = list(mutants(path.read_bytes(), name, args.per_fixture))
                assert len(frames) == args.per_fixture
                for frame in frames:
                    write_frame(stream, frame)
        print(f"{len(paths)} fixtures x {args.per_fixture} distinct mutations; seed={SEED}", flush=True)
        for target in args.target or TARGETS:
            print(target, flush=True)
            run_mutations(target, bundle, len(paths) * args.per_fixture)


if __name__ == "__main__":
    main()
