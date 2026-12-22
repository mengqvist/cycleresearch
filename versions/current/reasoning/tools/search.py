"""Keyword search over an investigation: nodes, findings, notes, the log, evidence and source text.

Ranked with BM25 over small chunks: a node's title and each of its sections,
each log entry, each section of the map, question, reviews and synthesis, and
windows of lines in evidence and source files. Tokenised chunks are cached in
.handoff/search.pickle and refreshed per file when its size or modification
time changes, so only changed files are read again. Standard library only.
"""
from __future__ import annotations

import math
import os
import pickle
import re
import tempfile
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

CACHE = ".handoff/search.pickle"
CACHE_VERSION = 1
SOURCE_PATHS = "search-paths.txt"  # optional: one folder per line, relative to the repository root
KINDS = ("findings", "nodes", "log", "notes", "evidence", "sources")
TEXT_SUFFIXES = {".md", ".txt", ".csv", ".tsv", ".py", ".r", ".jl", ".json", ".yaml", ".yml", ".toml",
                 ".tex", ".bib", ".rst", ".log", ".sh", ".html", ".xml", ".ipynb", ".sql", ".c", ".h",
                 ".cpp", ".rs", ".go", ".js", ".ts", ".m", ".do", ".sas", ".dat", ".out"}
MAX_BYTES = 20_000_000
WINDOW, STEP = 30, 20  # lines per evidence or source chunk, and the stride between chunks
K1, B = 1.2, 0.75
STOPWORDS = set("""a an and are as at be been but by can could did do does for from had has have he her his how i if in
into is it its may might more most no not of on or our she should so such than that the their them then there these
they this those to was we were what when where which while who why will with would you your""".split())

WORD_RE = re.compile(r"\w+", re.UNICODE)
PHRASE_RE = re.compile(r'"([^"]+)"')
NODE_FILE_RE = re.compile(r"N\d{3,}\.md")


def stem(word: str) -> str:
    """A light, predictable stem: lower case, without the commonest English plural and verb endings."""
    w = word.lower()
    if len(w) > 4 and w.endswith("ies"):
        return w[:-3] + "y"
    if len(w) > 5 and w.endswith("ing"):
        return w[:-3]
    if len(w) > 4 and w.endswith("ed") and not w.endswith("eed"):
        return w[:-2]
    if len(w) > 3 and w.endswith("s") and not w.endswith(("ss", "us", "is")):
        return w[:-1]
    return w


def tokens(text: str) -> list[str]:
    return [stem(w) for w in WORD_RE.findall(text) if w.lower() not in STOPWORDS]


@dataclass
class Chunk:
    kind: str  # one of KINDS
    path: str  # relative to the repository root
    label: str  # 'N014', 'N014 Result', 'log 12', 'map: Current picture', 'evidence/run.txt'
    node: str | None
    first: int  # 1-based line range in the file
    last: int
    terms: Counter
    length: int


# ---------------------------------------------------------------- chunking

def sections(lines: list[str]) -> list[tuple[str, int, int]]:
    """(heading, first line, last line) for each H2 section, ignoring headings inside fences; '' for the head."""
    out, start, name, fence = [], 0, "", None
    for i, line in enumerate(lines):
        marker = re.match(r"^ {0,3}(`{3,}|~{3,})(.*)$", line)
        if fence:
            if marker and marker[1][0] == fence[0] and len(marker[1]) >= len(fence) and not marker[2].strip():
                fence = None
        elif marker:
            fence = marker[1]
        elif line.startswith("## "):
            out.append((name, start, i - 1))
            name, start = line[3:].strip(), i
    out.append((name, start, len(lines) - 1))
    return [(n, a, b) for n, a, b in out if b >= a]


def chunk_file(path: Path, rel: str, kind: str) -> list[Chunk]:
    text = path.read_text(encoding="utf-8", errors="replace")
    if "\x00" in text[:4096]:
        return []
    lines = text.splitlines()
    if kind == "notes" and path.name == "map.md":
        # The generated Tree block only repeats titles and states; blank it, keeping line numbers.
        inside = False
        for i, line in enumerate(lines):
            if line.startswith("<!-- tree:begin"):
                inside = True
            if inside:
                lines[i] = ""
            if line.startswith("<!-- tree:end"):
                inside = False
    out = []

    def add(label, a, b, node=None, sub=None):
        body = "\n".join(lines[a:b + 1])
        terms = Counter(tokens(body))
        if terms:
            out.append(Chunk(sub or kind, rel, label, node, a + 1, b + 1, terms, sum(terms.values())))

    if kind == "nodes":
        nid = path.stem
        finding = any(line.strip() == "Kind: finding" for line in lines[:12])
        for name, a, b in sections(lines):
            add(f"{nid} {name}" if name else nid, a, b, nid, "findings" if finding else "nodes")
    elif kind == "log":
        starts = [i for i, line in enumerate(lines) if re.match(r"^(\d+\.|-) ", line)]
        for j, a in enumerate(starts):
            b = (starts[j + 1] - 1) if j + 1 < len(starts) else len(lines) - 1
            m = re.match(r"^(\d+)\.", lines[a])
            add(f"log {m[1]}" if m else f"log line {a + 1}", a, b)
    elif kind == "notes":
        for name, a, b in sections(lines):
            add(f"{path.stem}: {name}" if name else path.stem, a, b)
    else:
        for a in range(0, max(len(lines), 1), STEP):
            b = min(a + WINDOW, len(lines)) - 1
            add(rel, a, b)
            if b >= len(lines) - 1:
                break
    return out


# ---------------------------------------------------------------- the corpus

def source_dirs(root: Path, extra: list[str] | None = None) -> list[Path]:
    """Folders of source text outside the investigation: search-paths.txt plus --path."""
    base = root.parent
    found = []
    listed = root / SOURCE_PATHS
    names = [l.strip() for l in listed.read_text().splitlines()] if listed.exists() else []
    for name in [*names, *(extra or [])]:
        if name and not name.startswith("#"):
            p = (base / name).resolve()
            if p.is_dir() and p not in found:
                found.append(p)
    return found


def corpus(root: Path, extra: list[str] | None = None) -> list[tuple[Path, str]]:
    """Every searchable file with its kind."""
    files = [(p, "nodes") for p in sorted((root / "nodes").glob("N*.md")) if NODE_FILE_RE.fullmatch(p.name)]
    if (root / "log.md").is_file():
        files.append((root / "log.md", "log"))
    files += [(root / n, "notes") for n in ("question.md", "map.md", "reviews.md", "synthesis.md", "hypotheses.md")
              if (root / n).is_file()]
    seen = {p.resolve() for p, _ in files}
    for folder, kind in [(root / "evidence", "evidence"), *[(d, "sources") for d in source_dirs(root, extra)]]:
        if not folder.is_dir():
            continue
        for dirpath, dirnames, filenames in os.walk(folder):
            dirnames[:] = sorted(d for d in dirnames if not d.startswith(".") and d != "__pycache__")
            for name in sorted(filenames):
                p = Path(dirpath) / name
                if p.suffix.lower() in TEXT_SUFFIXES and not name.startswith(".") and p.resolve() not in seen:
                    seen.add(p.resolve())
                    files.append((p, kind))
    return files


def load_index(root: Path, extra: list[str] | None = None) -> tuple[list[Chunk], list[str]]:
    """Every chunk, refreshing only files that changed since the cache was written."""
    cache_path = root / CACHE
    cache = {}
    if cache_path.exists():
        try:
            with open(cache_path, "rb") as f:
                saved = pickle.load(f)
            if saved.get("version") == CACHE_VERSION:
                cache = saved["files"]
        except Exception:
            cache = {}
    base = root.parent.resolve()
    fresh, chunks, skipped, changed = {}, [], [], False
    for p, kind in corpus(root, extra):
        try:
            st = p.stat()
        except OSError:
            continue
        key = str(p.resolve())
        rel = os.path.relpath(p.resolve(), base)
        if st.st_size > MAX_BYTES:
            skipped.append(rel)
            continue
        stamp = (st.st_mtime_ns, st.st_size, kind)
        entry = cache.get(key)
        if entry is None or entry[0] != stamp:
            try:
                entry = (stamp, chunk_file(p, rel, kind))
            except OSError:
                continue
            changed = True
        fresh[key] = entry
        chunks += entry[1]
    if changed or fresh.keys() != cache.keys():
        cache_path.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp = tempfile.mkstemp(dir=cache_path.parent, prefix=".search-")
        try:
            with os.fdopen(fd, "wb") as f:
                pickle.dump({"version": CACHE_VERSION, "files": fresh}, f, protocol=pickle.HIGHEST_PROTOCOL)
            os.replace(tmp, cache_path)  # concurrent searches each write a complete cache; the last one stays
        except OSError:
            if os.path.exists(tmp):
                os.unlink(tmp)
    return chunks, skipped


# ---------------------------------------------------------------- ranking

BOOST = {"findings": 1.5, "nodes": 1.0, "notes": 0.9, "log": 0.8, "evidence": 0.9, "sources": 0.9}


@dataclass
class Hit:
    score: float
    chunk: Chunk
    also: list[str]


def parse_query(query: str) -> tuple[list[str], list[str]]:
    phrases = [" ".join(p.lower().split()) for p in PHRASE_RE.findall(query)]
    terms = list(dict.fromkeys(tokens(query)))
    return terms, phrases


def lines_of(root: Path, rel: str, cache: dict) -> list[str]:
    if rel not in cache:
        try:
            cache[rel] = (root.parent / rel).read_text(encoding="utf-8", errors="replace").splitlines()
        except OSError:
            cache[rel] = []
    return cache[rel]


def search(root: Path, query: str, kinds: set[str] | None = None, extra: list[str] | None = None,
           limit: int = 10) -> tuple[list[Hit], int, list[str]]:
    """Ranked hits, the number of matching chunks before grouping, and files skipped as too large."""
    terms, phrases = parse_query(query)
    if not terms:
        raise ValueError("give at least one search word that is not a common word such as 'the'")
    chunks, skipped = load_index(root, extra)
    pool = [c for c in chunks if kinds is None or c.kind in kinds]
    if not pool:
        return [], 0, skipped
    avg = sum(c.length for c in pool) / len(pool)
    df = {t: sum(1 for c in pool if t in c.terms) for t in terms}
    texts: dict[str, list[str]] = {}
    scored = []
    for c in pool:
        matched = [t for t in terms if t in c.terms]
        if not matched:
            continue
        if phrases:
            body = " ".join(" ".join(lines_of(root, c.path, texts)[c.first - 1:c.last]).lower().split())
            if not all(p in body for p in phrases):
                continue
        s = 0.0
        for t in matched:
            idf = math.log(1 + (len(pool) - df[t] + 0.5) / (df[t] + 0.5))
            tf = c.terms[t]
            s += idf * tf * (K1 + 1) / (tf + K1 * (1 - B + B * c.length / avg))
        s *= BOOST[c.kind] * (len(matched) / len(terms)) ** 2  # favour chunks holding every word
        if c.node and c.label == c.node:
            s *= 1.3  # the title and header
        elif c.label.endswith(" Result"):
            s *= 1.2
        scored.append((s, c))
    scored.sort(key=lambda x: (-x[0], x[1].path, x[1].first))
    total = len(scored)
    grouped: dict[str, Hit] = {}
    windows: dict[str, list[Chunk]] = {}
    for s, c in scored:
        if c.node:
            if c.node in grouped:
                grouped[c.node].also.append(c.label[len(c.node) + 1:] if c.label != c.node else "title")
            else:
                grouped[c.node] = Hit(s, c, [])
        elif not any(c.first <= w.last and w.first <= c.last for w in windows.get(c.path, [])):
            windows.setdefault(c.path, []).append(c)  # overlapping windows of one file show once
            grouped[f"{c.path}:{c.first}"] = Hit(s, c, [])
    return list(grouped.values())[:limit], total, skipped


def snippet(root: Path, chunk: Chunk, query: str, width: int = 220, cache: dict | None = None) -> list[str]:
    """Up to two lines of the chunk holding the most query words, trimmed around the first match."""
    terms, phrases = parse_query(query)
    lines = lines_of(root, chunk.path, cache if cache is not None else {})[chunk.first - 1:chunk.last]
    ranked = []
    for i, line in enumerate(lines):
        found = set(tokens(line)) & set(terms)
        low = line.lower()
        bonus = sum(1 for p in phrases if p in " ".join(low.split()))
        if found or bonus:
            ranked.append((-(len(found) + 2 * bonus), i, line))
    out = []
    for _, _, line in sorted(ranked)[:2]:
        line = " ".join(line.split())
        if len(line) > width:
            at = [line.lower().find(p) for p in phrases if p in line.lower()]
            at += [m.start() for m in WORD_RE.finditer(line) if stem(m.group()) in terms]
            start = max(0, (at[0] if at else 0) - width // 3)
            line = ("…" if start else "") + line[start:start + width].strip() + "…"
        out.append(line)
    return out


def similar_titles(title: str, titles: dict[str, str], least: float = 0.6) -> list[str]:
    """IDs whose title shares most of this title's words, best first."""
    mine = set(tokens(title))
    if len(mine) < 2:
        return []
    found = []
    for nid, other in titles.items():
        theirs = set(tokens(other))
        shared = mine & theirs
        if len(shared) >= 2 and len(shared) / len(mine) >= least:
            found.append((-len(shared) / len(mine), -len(shared) / len(theirs), nid))
    return [nid for *_, nid in sorted(found)]
