"""Verify the Round 7 frozen catalogs and lookup plan using Python GNU gettext."""
from __future__ import annotations

import gettext
import hashlib
import json
import struct
import subprocess
from pathlib import Path

BENCH = Path(__file__).resolve().parent
ROOT = BENCH.parent
BASE = "94b209ae0149bab159f1370c20475fe4b6278a1a"
PLAN_SHA = "ae26f3fe083901b129e2caf06e3af151e0b2bbd03ffaf023037f5c88d350d3a4"


CATALOGS = {
    "simple": {
        "path": "fixtures/mo/fr_le.mo",
        "sha256": "80848374c09801e73c18d3697a0c67b73ffaf0954db14c033fe9703c2139c0ad",
        "bytes": 507,
        "plural_forms": "nplurals=2; plural=(n > 1);",
        "forms": 2,
    },
    "complex": {
        "path": "fixtures/mo/pl_le.mo",
        "sha256": "dbf609a670737e3edcf170d2a41def81ed32bb7439ea0d37cd943154895ec313",
        "bytes": 581,
        "plural_forms": "nplurals=3; plural=(n==1 ? 0 : n%10>=2 && n%10<=4 && (n%100<12 || n%100>14) ? 1 : 2);",
        "forms": 3,
    },
}


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def read_queries() -> dict:
    raw = (BENCH / "queries.json").read_bytes()
    require(hashlib.sha256(raw).hexdigest() == PLAN_SHA, "queries.json SHA-256 mismatch")
    return json.loads(raw)


def read_catalog(catalog_id: str) -> gettext.GNUTranslations:
    spec = CATALOGS[catalog_id]
    path = ROOT / spec["path"]
    raw = path.read_bytes()
    require(len(raw) == spec["bytes"], f"{path}: size mismatch")
    require(hashlib.sha256(raw).hexdigest() == spec["sha256"], f"{path}: SHA-256 mismatch")
    magic, revision, count = struct.unpack_from("<3I", raw)
    require((magic, revision, count) == (0x950412DE, 0, 6), f"{path}: MO header mismatch")
    with path.open("rb") as file:
        catalog = gettext.GNUTranslations(file)
    require(catalog.info()["plural-forms"] == spec["plural_forms"], f"{path}: Plural-Forms mismatch")
    return catalog


def reference_answers(catalog_id: str, queries: dict) -> tuple[list[str], list[str]]:
    catalog = read_catalog(catalog_id)
    plain = [catalog.gettext(key) for key in queries["plain"]]
    plural = [catalog.ngettext(queries["singular"], queries["plural"], n) for n in queries[catalog_id]]
    require(sum(answer != key for answer, key in zip(plain, queries["plain"])) == 4,
            f"{catalog_id}: expected four translated plain hits in the five-operation cycle")
    require(len(set(plural)) == CATALOGS[catalog_id]["forms"], f"{catalog_id}: incomplete plural coverage")
    return plain, plural


def check_inputs() -> None:
    head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    subprocess.run(["git", "merge-base", "--is-ancestor", BASE, head], cwd=ROOT, check=True)
    subprocess.run(["git", "diff", "--exit-code", BASE, "--", "catalog.mbt", "errors.mbt",
                    "mo", "plural", "fs", "adapters", "moon.mod"], cwd=ROOT, check=True)
    queries = read_queries()
    print(f"HEAD {head}; baseline {BASE}; queries SHA-256 {PLAN_SHA}")
    for catalog_id, spec in CATALOGS.items():
        plain, plural = reference_answers(catalog_id, queries)
        print(f"{catalog_id}: {spec['path']}, {spec['bytes']} bytes, 5 messages + header, "
              f"SHA-256 {spec['sha256']}; {len(plain)} plain, {len(plural)} plural operations")


if __name__ == "__main__":
    check_inputs()
