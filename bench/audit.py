"""Offline audit of tracked documentation links and locally identifiable Git references."""
from __future__ import annotations

import argparse
import bisect
from collections import Counter
import html
import json
from pathlib import Path
import posixpath
import re
import subprocess
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
LOCAL = "lp-xxx/moonmo"
HEX = re.compile(r"(?<![\w])(?:[0-9a-f]{64}|[0-9a-f]{7,40})(?![\w])", re.I)
GITHUB = re.compile(r"github\.com/(?P<repo>[^/\s]+/[^/\s]+)/(?P<kind>commit|blob|tree)/(?P<oid>[0-9a-f]{7,40})(?![0-9a-z])", re.I)
GITHUB_COMPARE = re.compile(
    r"(?:\[([0-9a-f]{7,40})(?:…|\.\.\.)([0-9a-f]{7,40})\]\(\s*<?)?"
    r"\bhttps?://github\.com/(?P<repo>[a-z0-9-]+/[a-z0-9_.-]+)/compare/(?P<range>[^\s?#<>()\]\"'`|]*)",
    re.I,
)
COMPARE_RANGE = re.compile(r"([0-9a-f]{7,40})\.\.\.([0-9a-f]{7,40})", re.I)
UUID = re.compile(r"\b[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}\b", re.I)
INLINE_CODE = re.compile(r"(\x60+)(?!\x60).*?\1(?!\x60)")
FENCE = re.compile(r"^ {0,3}(\x60{3,}|~{3,})(.*)$")
FILETYPES = {".md", ".py", ".mbt", ".mbti", ".pkg", ".mod", ".work", ".json", ".jsonl",
             ".sh", ".ps1", ".yml", ".yaml", ".html", ".po", ".toml", ".txt", ".c", ".h"}
FIELD = re.compile(r"(?:\bcommit(?:_sha)?|\bCODE_SHA|\bHEAD|\bbaseline_sha|\bgit (?:checkout|show)|提交(?:为)?|起点)\W{0,12}$", re.I)
TREE_FIELD = re.compile(r"(?:source[_ ]tree|tree(?:_sha)?|源码树|树对象)\W{0,12}$", re.I)
TOOL_OID = re.compile(r"(?:\d+\.\d+\.\d+\s*\(|(?:v?\d+\.\d+\.\d+-rc\d+)\+)([a-f0-9]{7,40})", re.I)


def git(*args, data=None):
    return subprocess.run(["git", *args], cwd=ROOT, input=data, stdout=subprocess.PIPE, check=True).stdout


def prose_lines(text):
    """Exclude fenced code, HTML comments and indented example code from rendered Markdown."""
    fence = None
    text = re.sub(r"<!--.*?-->", lambda m: "\n" * m[0].count("\n"), text, flags=re.S)
    for num, line in enumerate(text.splitlines(), 1):
        mark = FENCE.match(line)
        if fence is not None:
            if mark and mark[1][0] == fence[0] and len(mark[1]) >= len(fence) and not mark[2].strip():
                fence = None
            continue
        if mark:
            fence = mark[1]
            continue
        if not line.startswith(("    ", "\t")):
            yield num, line


def heading_anchors(lines):
    """GitHub-style heading IDs for the Markdown syntax present in this repository."""
    seen = set()
    previous = ""
    for _, line in lines:
        seen.update(re.findall(r'<[^>]*?\b(?:id|name)=["\']([^"\']+)["\']', INLINE_CODE.sub("", line), re.I))
        heading = re.match(r"^ {0,3}#{1,6}\s+(.+?)\s*#*\s*$", line)
        label = heading[1] if heading else previous if re.fullmatch(r" {0,3}(?:=+|-+)\s*", line) else ""
        previous = line.strip()
        if not label:
            continue
        label = html.unescape(re.sub(r"<[^>]+>", "", re.sub(r"\[([^]]+)]\([^)]*\)", r"\1", label)))
        slug = re.sub(r"[^\w -]", "", label.lower().strip()).replace(" ", "-")
        if not slug:
            continue
        unique, suffix = slug, 0
        while unique in seen:
            suffix += 1
            unique = f"{slug}-{suffix}"
        seen.add(unique)
    return seen


def link_destinations(line):
    """Inline links/images, reference-link definitions, and raw HTML href/src."""
    line = INLINE_CODE.sub("", line)
    for item in re.finditer(r"""(?:href|src)\s*=\s*["']([^"']*)["']""", line, re.I):
        yield html.unescape(item[1])
    for item in re.finditer(r"(?<!\\)\]\(\s*|^ {0,3}\[[^]]+]:\s*", line):
        offset = item.end()
        if line[offset:offset + 1] == "<":
            end = line.find(">", offset + 1)
            if end >= 0:
                yield html.unescape(line[offset + 1:end])
            continue
        target = []
        depth = 0
        while offset < len(line):
            char = line[offset]
            if char == "\\" and offset + 1 < len(line):
                offset += 1
                char = line[offset]
            elif char.isspace() or char == ")" and not depth:
                break
            elif char == "(":
                depth += 1
            elif char == ")":
                depth -= 1
            target.append(char)
            offset += 1
        yield html.unescape("".join(target))


def check_links(docs, tracked, totals, failures):
    lines = {name: list(prose_lines(content)) for name, content in docs.items()}
    anchors = {name: heading_anchors(rows) for name, rows in lines.items()}
    directories = {str(parent).replace("\\", "/") for name in tracked for parent in Path(name).parents}
    for name, rows in lines.items():
        for number, line in rows:
            for target in link_destinations(line):
                url = urlsplit(target)
                if url.scheme or url.netloc:
                    totals["external_links_unrequested"] += 1
                    continue
                totals["relative_links"] += 1
                path = unquote(url.path)
                if path:
                    base = "" if path.startswith("/") else posixpath.dirname(name)
                    dest = posixpath.normpath(posixpath.join(base, path.lstrip("/")))
                else:
                    dest = name
                reason = None
                if dest not in tracked and dest not in directories:
                    reason = "target is absent from tracked checkout"
                elif "#" in target:
                    fragment = unquote(url.fragment)
                    totals["relative_fragment_links"] += 1
                    if fragment and dest in anchors and fragment not in anchors[dest]:
                        reason = "missing Markdown anchor"
                    elif fragment and dest not in anchors:
                        totals["non_markdown_fragments_unchecked"] += 1
                if reason:
                    failures.append({"file": name, "line": number, "target": target, "error": reason})


def compare_revisions(line, name, number, failures):
    """Classify endpoint occurrences and their matching external link labels."""
    repos_by_offset = {}
    for link in GITHUB_COMPARE.finditer(line):
        endpoints = COMPARE_RANGE.fullmatch(link["range"])
        if endpoints is None:
            failures.append({"file": name, "line": number, "target": link[0],
                             "error": "expected GitHub compare path with two hexadecimal commit references"})
            continue
        repo = link["repo"].lower()
        for index in (1, 2):
            repos_by_offset[link.start("range") + endpoints.start(index)] = repo
        if repo != LOCAL and link[1] and all(endpoints[i].lower().startswith(link[i].lower()) for i in (1, 2)):
            for index in (1, 2):
                repos_by_offset[link.start(index)] = repo
    return repos_by_offset


def revision_audit(texts, counts, failures, details):
    oids = git("rev-list", "--objects", "--no-object-names", "HEAD")
    objects = dict(line.split() for line in git("cat-file", "--batch-check=%(objectname) %(objecttype)",
                                                 data=oids).decode().splitlines())
    ordered = sorted(objects)
    external = {m["oid"].lower() for text in texts.values() for m in GITHUB.finditer(text)
                if m["repo"].lower() != LOCAL}
    refs = []
    for name, text in texts.items():
        for number, line in enumerate(text.splitlines(), 1):
            safe = UUID.sub("", line)
            tools = {m[1].lower() for m in TOOL_OID.finditer(safe)}
            local_urls = [m for m in GITHUB.finditer(safe) if m["repo"].lower() == LOCAL]
            commit_urls = compare_revisions(safe, name, number, failures)
            for url in local_urls:
                if url["kind"].lower() == "tree" and len(url["oid"]) == 40 and safe[url.end():].startswith("/"):
                    commit_urls[url.start("oid")] = LOCAL
            for token in HEX.finditer(safe):
                oid = token[0].lower()
                label = safe[:token.start()]
                explicit = bool(FIELD.search(label))
                tree = bool(TREE_FIELD.search(label))
                if len(oid) == 64:
                    counts["content_sha256_occurrences"] += 1
                    continue
                url_repo = commit_urls.get(token.start())
                if (url_repo is not None and url_repo != LOCAL) or (url_repo is None and (oid in external or oid in tools)):
                    counts["external_revision_occurrences_unverified"] += 1
                    continue
                on_local_url = url_repo == LOCAL or any(g["oid"].lower() == oid for g in local_urls)
                i = bisect.bisect_left(ordered, oid)
                match = ordered[i] if i < len(ordered) and ordered[i].startswith(oid) else ""
                ambiguous = bool(match and i + 1 < len(ordered) and ordered[i + 1].startswith(oid))
                # Unknown unlabelled numbers in data/source are not Git references.
                if not (explicit or tree or on_local_url or match) and (oid.isdecimal() or not any(ch.isdigit() for ch in oid)):
                    continue
                if not (name.lower().endswith(".md") or explicit or tree or on_local_url or match):
                    continue
                wanted = "tree" if tree and url_repo != LOCAL else "commit"
                valid = bool(match and not ambiguous and objects[match] == wanted)
                counts[f"local_{wanted}_occurrences"] += 1
                counts[f"valid_local_{wanted}_occurrences"] += int(valid)
                row = {"file": name, "line": number, "reference": oid, "expected": wanted,
                       "resolved": match if not ambiguous else None}
                refs.append(row)
                if not valid:
                    reason = "ambiguous reachable object prefix" if ambiguous else "unknown reachable object" if not match else f"object is {objects[match]}"
                    failures.append({**row, "error": reason})
    counts["distinct_commit_spellings"] = len({r["reference"] for r in refs if r["expected"] == "commit"})
    counts["distinct_resolved_commit_objects"] = len({r["resolved"] for r in refs if r["expected"] == "commit" and r["resolved"]})
    return refs if details else None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--details", action="store_true", help="include the location of every local Git reference")
    args = parser.parse_args()
    tracked = set(git("ls-files", "-z").decode().rstrip("\0").split("\0"))
    texts = {name: (ROOT / name).read_text(encoding="utf-8-sig")
             for name in sorted(tracked) if Path(name).suffix.lower() in FILETYPES}
    docs = {k: v for k, v in texts.items() if k.lower().endswith(".md")}
    counts = Counter(tracked_files=len(tracked), scanned_text_files=len(texts), markdown_files=len(docs))
    for field in ("valid_local_tree_occurrences", "local_tree_occurrences", "valid_local_commit_occurrences",
                  "local_commit_occurrences", "relative_links", "relative_fragment_links", "non_markdown_fragments_unchecked"):
        counts[field] = 0
    failures = []
    check_links(docs, tracked, counts, failures)
    counts["broken_relative_links"] = len(failures)
    refs = revision_audit(texts, counts, failures, args.details)
    result = {"head": git("rev-parse", "HEAD").decode().strip(), "counts": counts, "failures": failures,
              "scope": ["Tracked Markdown inline links/images, reference definitions and HTML href/src outside code examples.",
                        "Case-sensitive tracked paths and directories. Markdown fragments include same-file links, empty top fragments, headings and explicit IDs.",
                        "Commit/tree candidates in tracked UTF-8 source, manifests, scripts, data and documentation; require unambiguous reachable objects of expected type.",
                        "64-hex content digests, toolchain build identifiers and third-party GitHub revisions are separate; external resources are not contacted."]}
    if refs is not None:
        result["references"] = refs
    print(json.dumps(result, ensure_ascii=True, indent=2))
    return int(bool(failures))


if __name__ == "__main__":
    raise SystemExit(main())
