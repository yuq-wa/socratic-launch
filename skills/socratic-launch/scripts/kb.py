#!/usr/bin/env python3
"""socratic-launch knowledge base tool (Python 3 standard library only).

A knowledge base is either one Markdown file (project-kb.md, the default) or a folder
(for example docs/kb/). Every command accepts either form.

  kb.py init     <kb> --name "Project"              create one (a path ending in .md makes a single file)
  kb.py refresh  <kb> [--global FILE]               rebuild the auto index and run the health check
  kb.py save     <kb> --by "Name (role)" [--note]   record a revision; run at each review and before handing the file over
  kb.py merge    <kb> <other copy> --by "Name"      combine another copy into this one (older, newer or diverged)
  kb.py status   <kb>                               last revision, unsaved changes, counts
  kb.py convert  <src> <dst>                        single file <-> folder, losslessly
  kb.py next     <kb> <A|D|H|Q|B|L|P|S>             next free ID
  kb.py find     <kb> words... | <ID>               search; with one ID, its fields and everything referencing it
  kb.py lessons  <kb> [--tags a,b] [--global FILE]  lessons for some tags, with how often each was applied
  kb.py graph    <kb> [--entries] [--aspect A-03]   Mermaid dependency graph
  kb.py brief    <kb>                               create or update the launch brief and fill its tables
  kb.py renumber <kb> OLD [NEW] [--only PART]       change an ID everywhere, or in one part
  kb.py promote  <kb> --global FILE [--project N]   copy proven Global lessons into the global lessons file

Format: see references/kb-format.md. Field names and keywords are case-insensitive.
refresh exits with 1 when it finds errors.
"""

import argparse
import datetime as dt
import hashlib
import random
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

try:  # some Windows consoles can't print the symbols otherwise
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

SKILL_DIR = Path(__file__).resolve().parent.parent
TEMPLATE_DIR = SKILL_DIR / "assets" / "kb-template"
BRIEF_TEMPLATE = SKILL_DIR / "assets" / "launch-brief-template.md"
SKILL_URL = "https://github.com/yuq-wa/socratic-launch"

FORMAT_MARK = "<!-- socratic-launch knowledge base"
FORMAT_LINE = f"{FORMAT_MARK} · format 2 · {SKILL_URL} -->"
FILE_INTRO = ("> This file is a socratic-launch project knowledge base. To continue in any Claude chat or project, "
              f"add the socratic-launch skill ({SKILL_URL}), upload this file and say \"continue\".")
PART_RE = re.compile(r"^\s*<!--\s*part:\s*(.+?)\s*-->\s*$")
PART_ORDER = ["INDEX.md", "principles.md", "framework.md", "benchmark.md", "sources.md", "aspects/",
              "lessons-learned.md", "reviews.md", "launch-brief.md", "revisions.md"]
REVISIONS = "revisions.md"
LOOSE_PART = "project-kb.md"  # a single file without part markers (pasted or hand-written) is read as one part
SNAPSHOTS_KEPT = 5  # enough to find a common ancestor; older revisions keep their summary line only

AUTO_START = "<!-- AUTO:START"
AUTO_END = "<!-- AUTO:END"

ID_PATTERN = r"(?:[DHQBLGS]-\d{3,}|[AP]-\d{2,})"
REF_RE = re.compile(r"(?<![A-Za-z0-9_-])(" + ID_PATTERN + r")(?![0-9])")
FULL_ID_RE = re.compile(r"^" + ID_PATTERN + r"$")
HEADING_RE = re.compile(r"^(#{1,6})\s+(.*?)\s*#*\s*$")
ID_HEAD_RE = re.compile(r"^(" + ID_PATTERN + r")(?![0-9])\s*:?\s*(.*)$")
FIELD_RE = re.compile(r"^\s*[-*•]\s+(?:\*\*|__)?([A-Za-z][A-Za-z /]{0,24}?)(?:\*\*|__)?\s*:\s*(?:\*\*|__)?\s*(.*?)\s*$")
INLINE_CODE_RE = re.compile(r"`[^`]*`")
FENCE_RE = re.compile(r"^\s*(```|~~~)")
DATE_RE = re.compile(r"(\d{4})-(\d{1,2})-(\d{1,2})")
OWNER_RE = re.compile(r"^\s*-\s*Owner:\s*(.+?)\s*$", re.M)

KIND_NAMES = {"A": "Aspects", "D": "Decisions", "H": "Hypotheses", "Q": "Open questions", "B": "Bad branches",
              "L": "Lessons", "G": "Global lessons", "P": "Principles", "S": "Sources"}
KIND_SINGULAR = {"A": "aspect", "D": "decision", "H": "hypothesis", "Q": "open question", "B": "bad branch",
                 "L": "lesson", "G": "global lesson", "P": "principle", "S": "source"}
KIND_ORDER = ["A", "P", "D", "H", "Q", "B", "L", "S", "G"]
TWO_DIGIT = {"A", "P"}

# ---------------------------------------------------------------- vocabulary

FIELDS = ["Status", "Rationale", "Alternatives", "Reversibility", "Revisit when", "Depends on", "Principles",
          "Source", "Confidence", "Lesson", "Tags", "Stakes", "Certainty", "Validation", "Deadline",
          "If falsified", "Evidence", "Blocking", "Fork", "Options", "Owner", "Due", "Type", "Found in", "Reason",
          "Impact", "Trigger", "Rule", "Scope", "Track", "Risk", "Projects", "Origin", "Why", "Priority",
          "Set by", "Link", "Accessed", "Used for", "Reliability"]
FIELD_ALIASES = {f.lower(): f for f in FIELDS}
FIELD_ALIASES.update({
    "depends": "Depends on", "dependencies": "Depends on", "deps": "Depends on", "tag": "Tags",
    "lessons": "Lesson", "lessons applied": "Lesson", "how to validate": "Validation", "owner / when": "Owner",
    "owner/when": "Owner", "revisit": "Revisit when", "due date": "Due", "principle": "Principles",
    "url": "Link", "sources": "Source",
})

STATUSES = {
    "A": ["Not started", "In progress", "Done", "Skipped", "Merged"],
    "D": ["Decided", "Proposed", "Needs review", "Void"],
    "H": ["Untested", "Confirmed", "Falsified"],
    "Q": ["Open", "Resolved", "Parked"],
    "B": ["Pruned", "Suspected"],
    "L": ["Active", "Obsolete"],
    "G": ["Active", "Obsolete"],
    "P": ["Active", "Retired"],
    "S": ["Active", "Outdated"],
}
DEFAULT_STATUS = {"L": "Active", "G": "Active", "P": "Active", "S": "Active"}
DEAD = {"Void", "Falsified", "Pruned", "Obsolete", "Retired", "Outdated"}
REQUIRED_FIELDS = {
    "D": ["Rationale", "Reversibility"],
    "H": ["Validation", "Stakes", "Certainty"],
    "Q": ["Blocking"],
    "B": ["Reason"],  # the lesson link has its own check
    "L": ["Trigger", "Rule"],
    "S": ["Link"],
}
US_HEADERS = {"us", "ours", "we"}
LEVEL_RANK = {"High": 0, "Medium": 1, "Low": 2, None: 3}
CERTAINTY_RANK = {"Low": 0, "Medium": 1, "High": 2, None: 1}


def canon_field(key):
    k = key.strip()
    return FIELD_ALIASES.get(k.lower(), k)


def canon_status(raw, kind):
    """Map a written status to its canonical keyword, or None if unrecognised."""
    low = raw.strip().lower()
    for s in STATUSES[kind]:
        if low.startswith(s.lower()):
            return s
    return None


def canon_level(value):
    low = (value or "").strip().lower()
    if not low:
        return None
    if low.startswith("high") or low == "h":
        return "High"
    if low.startswith("med") or low == "m":
        return "Medium"
    if low.startswith("low") or low == "l":
        return "Low"
    return None


def canon_reversibility(value):
    low = (value or "").strip().lower()
    if low.startswith(("hard", "one-way", "irreversible")):
        return "Hard"
    if low.startswith(("easy", "two-way", "reversible")):
        return "Easy"
    return None


def is_yes(value):
    low = (value or "").strip().lower()
    return low in ("y", "yes", "true") or low.startswith(("yes", "true"))


def parse_date(value):
    m = DATE_RE.search(value or "")
    if not m:
        return None
    try:
        return dt.date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    except ValueError:
        return None


def is_global_scope(value):
    return (value or "").strip().lower().startswith("global")


def split_list(raw):
    return [t.strip() for t in re.split(r"[,;]", raw or "") if t.strip()]


def norm_text(s):
    return re.sub(r"[\W_]+", "", (s or "").lower())


def strip_inline_code(s):
    return INLINE_CODE_RE.sub("", s)


def heading_text(raw):
    return strip_inline_code(raw).replace("**", "").replace("__", "").strip()


def id_width(prefix):
    return 2 if prefix in TWO_DIGIT else 3


def fmt_id(prefix, n):
    return f"{prefix}-{n:0{id_width(prefix)}d}"


# ---------------------------------------------------------------- the document: one file or a folder


def part_sort_key(name):
    for i, p in enumerate(PART_ORDER):
        if (p.endswith("/") and name.startswith(p)) or name == p:
            return (i, name)
    return (len(PART_ORDER) - 1.5, name)  # unknown parts go just before the revision log


class Doc:
    """The raw text of a knowledge base, as named parts. Parts map to files in folder mode and to
    `<!-- part: name -->` sections in single-file mode, so converting between the two is lossless."""

    def __init__(self, path, mode, parts, preamble="", offsets=None):
        self.path = Path(path)
        self.mode = mode  # "folder" or "file"
        self.parts = dict(sorted(parts.items(), key=lambda kv: part_sort_key(kv[0])))
        self.preamble = preamble
        self.offsets = offsets or {}

    @classmethod
    def read(cls, path):
        path = Path(path).expanduser()
        if path.is_dir():
            parts = {}
            for p in sorted(path.rglob("*.md")):
                rel = p.relative_to(path)
                if any(seg.startswith(("_", ".")) for seg in rel.parts):
                    continue
                parts[rel.as_posix()] = p.read_text(encoding="utf-8", errors="replace").replace("\r\n", "\n")
            return cls(path, "folder", parts)
        if not path.exists():
            sys.exit(f"Knowledge base not found: {path}")
        text = path.read_text(encoding="utf-8", errors="replace").replace("\r\n", "\n").replace("\r", "\n")
        lines = text.split("\n")
        parts, offsets, pre, cur, buf = {}, {}, [], None, []
        for i, line in enumerate(lines):
            m = PART_RE.match(line)
            if m:
                if cur is None:
                    pre = buf
                else:
                    parts[cur] = "\n".join(buf)
                name = m.group(1).strip()
                while name in parts:
                    name += " (2)"
                cur, buf = name, []
                offsets[cur] = i + 1
            else:
                buf.append(line)
        if cur is None:
            return cls(path, "file", {LOOSE_PART: text}, "", {LOOSE_PART: 0})
        parts[cur] = "\n".join(buf)
        return cls(path, "file", parts, "\n".join(pre), offsets)

    def write(self, path=None, mode=None):
        path = Path(path or self.path)
        mode = mode or self.mode
        ordered = sorted(self.parts.items(), key=lambda kv: part_sort_key(kv[0]))
        if mode == "folder":
            for name, text in ordered:
                p = path / name
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text(text.strip("\n") + "\n", encoding="utf-8")
            return
        pre = self.preamble.strip("\n")
        if FORMAT_MARK not in pre:
            pre = FORMAT_LINE + "\n" + FILE_INTRO + ("\n\n" + pre if pre else "")
        out = [pre, ""]
        for name, text in ordered:
            out += [f"<!-- part: {name} -->", text.strip("\n"), ""]
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("\n".join(out).rstrip("\n") + "\n", encoding="utf-8")

    def index_part(self):
        if "INDEX.md" in self.parts:
            return "INDEX.md"
        return next(iter(self.parts), "INDEX.md")

    def owner(self):
        m = OWNER_RE.search(self.parts.get(self.index_part(), ""))
        if m and m.group(1).strip() not in ("—", "-", ""):
            return m.group(1).split("(")[0].strip()
        return None

    def project_name(self):
        for line in self.parts.get(self.index_part(), "").split("\n"):
            if line.startswith("# "):
                return line[2:].split(" · ")[0].strip()
        return "Project"


# ---------------------------------------------------------------- parsing entries


class Item:
    def __init__(self, iid, title, level, rel, line, section, aspect):
        self.id = iid
        self.kind = iid[0]
        self.title = title
        self.level = level
        self.rel = rel
        self.line = line
        self.section = section
        self.aspect = aspect
        self.fields = {}
        self.body = []

    def f(self, name):
        return self.fields.get(name, "").strip()

    @property
    def raw_status(self):
        return self.f("Status")

    @property
    def status(self):
        raw = self.raw_status
        if not raw:
            return DEFAULT_STATUS.get(self.kind)
        return canon_status(raw, self.kind)

    def is_dead(self):
        return self.kind == "B" or self.status in DEAD

    def field_refs(self, name):
        return REF_RE.findall(self.fields.get(name, ""))

    def tags(self):
        return [t.strip() for t in re.split(r"[,;/]", self.f("Tags")) if t.strip()]

    def shown_status(self):
        return self.raw_status or self.status or "—"

    def is_fork(self):
        return self.kind == "Q" and is_yes(self.f("Fork"))


class KB:
    def __init__(self, doc, global_file=None):
        self.doc = doc
        self.root = doc.path
        self.global_file = Path(global_file).expanduser() if global_file else None
        self.global_loaded = False
        self.items = {}
        self.defs = defaultdict(list)
        self.refs = []  # (id, rel, line, owner_id)

    @classmethod
    def open(cls, path, global_file=None):
        kb = cls(Doc.read(path), global_file)
        for name, text in kb.doc.parts.items():
            kb._parse(text, name)
        if kb.global_file is not None and kb.global_file.exists():
            kb._parse(kb.global_file.read_text(encoding="utf-8", errors="replace"), "global:" + kb.global_file.name)
            kb.global_loaded = True
        return kb

    def _parse(self, text, rel):
        lines = clean_lines(text)
        section = file_aspect = current = None
        collecting = False
        for no, line in enumerate(lines, 1):
            m = HEADING_RE.match(line)
            if m:
                level, text_ = len(m.group(1)), heading_text(m.group(2))
                hm = ID_HEAD_RE.match(text_)
                if hm:
                    iid, title = hm.group(1), hm.group(2).strip()
                    is_aspect = iid.startswith("A-")
                    if (is_aspect and level == 1) or (not is_aspect and level >= 2):
                        item = Item(iid, title, level, rel, no, section, iid if is_aspect else file_aspect)
                        if is_aspect:
                            file_aspect = iid
                        self.defs[iid].append(item)
                        self.items.setdefault(iid, item)
                        current, collecting = item, True
                        for r in REF_RE.findall(title):
                            self.refs.append((r, rel, no, iid))
                        continue
                if current is not None and (current.kind == "A" or level <= current.level):
                    current = None
                collecting = False
                if level == 1:
                    section = file_aspect = None
                elif level == 2:
                    section = text_
                for r in REF_RE.findall(text_):
                    self.refs.append((r, rel, no, None))
                continue

            fm = FIELD_RE.match(line) if (current is not None and collecting) else None
            if fm:
                value = fm.group(2).replace("`", "").rstrip("*_ ").strip()
                current.fields[canon_field(fm.group(1))] = value
                scan = value
            else:
                if current is not None and collecting and line.strip():
                    collecting = False
                if current is not None and not collecting:
                    current.body.append(line)
                scan = strip_inline_code(line)
            owner = current.id if current is not None else None
            for r in REF_RE.findall(scan):
                self.refs.append((r, rel, no, owner))

    def of_kind(self, kind):
        return [it for it in self.items.values() if it.kind == kind]

    def project_items(self):
        return [it for it in self.items.values() if not it.rel.startswith("global:")]

    def referrers(self, iid):
        return [(rel, no, owner) for (r, rel, no, owner) in self.refs if r == iid and owner != iid]

    def applied_count(self, iid):
        """How often a lesson is cited by a decision, hypothesis or question, i.e. actually applied."""
        return sum(1 for (rel, _, owner) in self.referrers(iid)
                   if owner and owner[0] in "DHQ" and not rel.startswith("global:"))

    def where(self, item_or_rel, line=None):
        if isinstance(item_or_rel, Item):
            rel, line = item_or_rel.rel, item_or_rel.line
        else:
            rel = item_or_rel
        if rel.startswith("global:"):
            return "global lessons file"
        if self.doc.mode == "file":
            return f"line {self.doc.offsets.get(rel, 0) + (line or 0)}"
        return f"{rel}:{line}" if line else rel

    def link(self, item):
        if self.doc.mode == "file" or item.rel.startswith("global:"):
            return self.where(item)
        return f"[{item.rel}:{item.line}]({item.rel})"


def clean_lines(text):
    """Blank out generated AUTO blocks, HTML comments and fenced code, keeping line numbers."""
    out = []
    in_auto = in_comment = in_code = False
    for line in text.split("\n"):
        if in_auto:
            if AUTO_END in line:
                in_auto = False
            out.append("")
            continue
        if not in_comment and not in_code and line.strip().startswith(AUTO_START):
            in_auto = AUTO_END not in line
            out.append("")
            continue
        if in_code:
            if FENCE_RE.match(line):
                in_code = False
            out.append("")
            continue
        if not in_comment and FENCE_RE.match(line):
            in_code = True
            out.append("")
            continue
        res, i = [], 0
        while i < len(line):
            if in_comment:
                j = line.find("-->", i)
                if j == -1:
                    i = len(line)
                else:
                    in_comment, i = False, j + 3
            else:
                j = line.find("<!--", i)
                if j == -1:
                    res.append(line[i:])
                    i = len(line)
                else:
                    res.append(line[i:j])
                    in_comment, i = True, j + 4
        out.append("".join(res))
    return out


def replace_block(text, name, content, fallback_first=False):
    """Replace the AUTO block called `name` (markers included) with `content`. Returns (text, found)."""
    lines = text.split("\n")
    start = end = None
    for i, line in enumerate(lines):
        s = line.strip()
        if start is None and s.startswith(AUTO_START):
            if s[len(AUTO_START):].strip().split(" ")[0] == name:
                start = i
        elif start is not None and AUTO_END in line:
            end = i
            break
    if start is None and fallback_first:
        for i, line in enumerate(lines):
            if line.strip().startswith(AUTO_START):
                start = i
                break
        if start is not None:
            end = next((j for j in range(start, len(lines)) if AUTO_END in lines[j]), None)
    if start is None or end is None:
        return text, False
    return "\n".join(lines[:start] + content.split("\n") + lines[end + 1:]), True


def update_field(lines, heading_idx, field, value):
    """Set `field` in the field list under the heading at lines[heading_idx]; insert it if missing."""
    i = heading_idx + 1
    last_field = heading_idx
    while i < len(lines):
        line = lines[i]
        if HEADING_RE.match(line):
            break
        m = FIELD_RE.match(line)
        if m:
            if canon_field(m.group(1)) == field:
                indent = line[: len(line) - len(line.lstrip())]
                lines[i] = f"{indent}- {field}: {value}"
                return
            last_field = i
        elif line.strip():
            break
        i += 1
    lines.insert(last_field + 1, f"- {field}: {value}")


# ---------------------------------------------------------------- blocks, hashes and revisions


def split_blocks(name, text):
    """Split a part into blocks of consecutive lines: (key, text). An entry block runs from its ID heading
    to the next heading of the same or a higher level, so its own sub-headings stay inside it."""
    blocks, cur, key = [], [], f"{name}#^"
    entry_level = aspect = None
    counts = Counter()
    in_code = in_auto = False
    for line in text.split("\n"):
        if in_auto or (not in_code and line.strip().startswith(AUTO_START)):
            # generated blocks are opaque: never split inside them (they are rebuilt, not merged)
            in_auto = AUTO_END not in line if not in_auto else AUTO_END not in line
            cur.append(line)
            continue
        if FENCE_RE.match(line):
            in_code = not in_code
            cur.append(line)
            continue
        m = None if in_code else HEADING_RE.match(line)
        if not m:
            cur.append(line)
            continue
        level, htext = len(m.group(1)), heading_text(m.group(2))
        if entry_level is not None and level > entry_level:
            cur.append(line)
            continue
        blocks.append((key, "\n".join(cur)))
        cur, entry_level = [line], None
        hm = ID_HEAD_RE.match(htext)
        iid = hm.group(1) if hm else None
        if iid and iid.startswith("A-") and level == 1:
            aspect = key = iid
        elif iid and not iid.startswith("A-") and level >= 2:
            key, entry_level = iid, level
        else:
            if level == 1:
                aspect = None
            base = f"{name}|{aspect or ''}#{norm_text(htext)[:60]}"
            counts[base] += 1
            key = base if counts[base] == 1 else f"{base}#{counts[base]}"
    blocks.append((key, "\n".join(cur)))
    seen, out = Counter(), []
    for k, t in blocks:
        seen[k] += 1
        out.append((k if seen[k] == 1 else f"{k}#dup{seen[k]}", t))
    return out


def strip_auto(text):
    out, skipping = [], False
    for line in text.split("\n"):
        if skipping:
            if AUTO_END in line:
                skipping = False
            continue
        if line.strip().startswith(AUTO_START):
            skipping = AUTO_END not in line
            out.append("<auto>")
            continue
        out.append(line)
    return "\n".join(out)


def block_hash(text):
    lines, out, blank = [l.rstrip() for l in strip_auto(text).split("\n")], [], False
    for l in lines:
        if not l:
            if out and not blank:
                out.append("")
            blank = True
        else:
            out.append(l)
            blank = False
    return hashlib.sha1("\n".join(out).strip().encode("utf-8")).hexdigest()[:8]


def key_hash(key):
    return hashlib.sha1(key.encode("utf-8")).hexdigest()[:6]


def doc_hashes(doc):
    """Block key -> content hash for the whole knowledge base (generated blocks and the revision log excluded)."""
    return {k: block_hash(t) for name, text in doc.parts.items() if name != REVISIONS
            for k, t in split_blocks(name, text)}


def compact(hashes):
    """What a snapshot stores: hashed block keys -> content hashes (small enough to keep in the file)."""
    return {key_hash(k): v for k, v in hashes.items()}


REV_HEAD_RE = re.compile(r"^##\s+r(\d+)\s+·\s+(.+?)\s+·\s+(.+?)\s*$")
REV_ID_RE = re.compile(r"^-\s*id:\s*([0-9a-f]+)(?:\s*·\s*parents?:\s*(.*))?\s*$")
REV_FIELD_RE = re.compile(r"^-\s*(changes|note):\s*(.*)$")
SNAP_RE = re.compile(r"^<!--\s*snapshot\s+([0-9a-f]+)\s+([0-9a-f:,]*)\s*-->\s*$")


def parse_revisions(text):
    revs, cur = [], None
    for line in (text or "").split("\n"):
        m = REV_HEAD_RE.match(line)
        if m:
            cur = {"n": int(m.group(1)), "when": m.group(2), "by": m.group(3), "id": None, "parents": [],
                   "changes": "", "note": "", "snap": None}
            revs.append(cur)
            continue
        if cur is None:
            continue
        m = REV_ID_RE.match(line)
        if m:
            cur["id"] = m.group(1)
            cur["parents"] = [p.strip() for p in (m.group(2) or "").split(",") if p.strip() and p.strip() != "—"]
            continue
        m = REV_FIELD_RE.match(line)
        if m:
            cur[m.group(1)] = m.group(2)
            continue
        m = SNAP_RE.match(line)
        if m:
            cur["snap"] = dict(pair.split(":", 1) for pair in m.group(2).split(",") if ":" in pair)
    return [r for r in revs if r["id"]]


def render_revisions(revs):
    out = ["# Revision log", "",
           "Written by `kb.py save` and `kb.py merge`; it lets any copy of this knowledge base tell whether another "
           "copy is older, newer or has changes of its own.", ""]
    keep_snap = {r["id"] for r in revs[-SNAPSHOTS_KEPT:]}
    for i, r in enumerate(revs, 1):
        out.append(f"## r{i} · {r['when']} · {r['by']}")
        out.append(f"- id: {r['id']} · parent: {', '.join(r['parents']) or '—'}")
        if r.get("changes"):
            out.append(f"- changes: {r['changes']}")
        if r.get("note"):
            out.append(f"- note: {r['note']}")
        if r.get("snap") and r["id"] in keep_snap:
            pairs = ",".join(f"{k}:{v}" for k, v in sorted(r["snap"].items()))
            out.append(f"<!-- snapshot {r['id']} {pairs} -->")
        out.append("")
    return "\n".join(out)


def describe_changes(before, after):
    def label(k):
        if FULL_ID_RE.match(k):
            return k
        return k.split("|")[0].split("#")[0]
    added = [k for k in after if key_hash(k) not in before]
    changed = [k for k in after if key_hash(k) in before and before[key_hash(k)] != after[k]]
    parts = []
    for sign, keys in (("+", added), ("~", changed)):
        seen = []
        for k in keys:
            lab = label(k)
            if lab not in seen:
                seen.append(lab)
        parts += [f"{sign}{lab}" for lab in seen]
    return ", ".join(parts[:40]) + (" …" if len(parts) > 40 else ""), bool(added or changed)


def head_snapshot(revs):
    for r in reversed(revs):
        if r.get("snap"):
            return r
    return None


def record_revision(doc, by, note="", parents=None, force=False):
    revs = parse_revisions(doc.parts.get(REVISIONS, ""))
    cur = doc_hashes(doc)
    head = head_snapshot(revs)
    before = head["snap"] if head else {}
    changes, any_change = describe_changes(before, cur)
    if revs and not any_change and not force and parents is None:
        return None
    rev = {"id": "%06x" % random.getrandbits(24), "when": dt.datetime.now().strftime("%Y-%m-%d %H:%M"),
           "by": by or "unknown", "parents": parents if parents is not None else ([revs[-1]["id"]] if revs else []),
           "changes": changes if revs else "first save", "note": note, "snap": compact(cur)}
    revs.append(rev)
    doc.parts[REVISIONS] = render_revisions(revs)
    return rev


# ---------------------------------------------------------------- merging two copies


def merge_docs(ours, theirs, by, owner=None):
    """Three-way merge of `theirs` into `ours`, block by block. Returns a report dict."""
    o_revs = parse_revisions(ours.parts.get(REVISIONS, ""))
    t_revs = parse_revisions(theirs.parts.get(REVISIONS, ""))
    o_ids, t_ids = [r["id"] for r in o_revs], {r["id"] for r in t_revs}
    o_cur, t_cur = doc_hashes(ours), doc_hashes(theirs)
    o_head, t_head = head_snapshot(o_revs), head_snapshot(t_revs)
    o_clean = o_head is not None and o_head["snap"] == compact(o_cur) and o_head is o_revs[-1]
    t_clean = t_head is not None and t_head["snap"] == compact(t_cur) and t_head is t_revs[-1]
    report = {"result": None, "from_theirs": [], "added": [], "renamed": {}, "conflicts": [], "questions": []}

    def union_revs():
        seen, out = set(), []
        for r in sorted(o_revs + t_revs, key=lambda r: r["when"]):
            if r["id"] not in seen:
                seen.add(r["id"])
                out.append(r)
        return out

    if o_cur == t_cur:
        report["result"] = "same"
        ours.parts[REVISIONS] = render_revisions(union_revs())
        return report
    if t_clean and t_revs and t_revs[-1]["id"] in o_ids:
        report["result"] = "older"
        return report
    if o_clean and o_revs and o_revs[-1]["id"] in t_ids:
        report["result"] = "newer"
        ours.parts = dict(theirs.parts)
        return report

    base = {}
    for r in reversed(o_revs):
        if r["id"] in t_ids:
            snap = r.get("snap") or next((x.get("snap") for x in t_revs if x["id"] == r["id"]), None)
            if snap:
                base = snap
                break
    report["result"] = "merged"

    o_blocks = {n: [list(b) for b in split_blocks(n, t)] for n, t in ours.parts.items() if n != REVISIONS}
    t_blocks = {n: split_blocks(n, t) for n, t in theirs.parts.items() if n != REVISIONS}
    o_where = {k: (n, i) for n, bl in o_blocks.items() for i, (k, _) in enumerate(bl)}
    t_text = {k: txt for n, bl in t_blocks.items() for k, txt in bl}
    t_part = {k: n for n, bl in t_blocks.items() for k, _ in bl}

    used = set(KB_ids_from_hashes(o_cur)) | set(KB_ids_from_hashes(t_cur))
    rename = {}

    def fresh_id(prefix):
        n = max([int(i.split("-")[1]) for i in used if i.startswith(prefix + "-")], default=0) + 1
        while fmt_id(prefix, n) in used:
            n += 1
        new = fmt_id(prefix, n)
        used.add(new)
        return new

    # theirs-only additions whose ID was also added independently in ours: keep both, renumber theirs
    o_when = o_revs[-1]["when"] if o_revs else ""
    t_when = t_revs[-1]["when"] if t_revs else ""
    theirs_newer = t_when > o_when
    to_replace, to_insert, conflicts, combined, newer_taken = [], [], [], [], []
    for k in t_text:
        oh, th, bh = o_cur.get(k), t_cur.get(k), base.get(key_hash(k))
        if k not in o_where:
            to_insert.append(k)
        elif oh == th:
            continue
        elif bh is not None and oh == bh:
            to_replace.append(k)
        elif bh is not None and th == bh:
            continue
        elif base and bh is None and FULL_ID_RE.match(k):
            rename[k] = fresh_id(k.split("-")[0])
            to_insert.append(k)
        elif k.startswith("A-") or (o_where[k][0] == ours.index_part() and not FULL_ID_RE.match(k)):
            # progress notes and aspect status change all the time: the more recently saved copy wins
            if theirs_newer:
                to_replace.append(k)
                newer_taken.append(k)
        elif FULL_ID_RE.match(k):
            conflicts.append(k)
        else:
            combined.append(k)

    def remap(text):
        if not rename:
            return text
        return REF_RE.sub(lambda m: rename.get(m.group(1), m.group(1)), text)

    for k in to_replace:
        n, i = o_where[k]
        o_blocks[n][i][1] = remap(t_text[k])
        if k not in newer_taken:
            report["from_theirs"].append(k)
    report["newer_taken"] = newer_taken

    # prose both sides changed: keep every line, ours first, then theirs' lines that ours lacks
    report["combined"] = []
    for k in combined:
        n, i = o_where[k]
        mine, other = o_blocks[n][i][1], remap(t_text[k])
        m_lines = [l for l in mine.split("\n")]
        m_set = {l.strip() for l in m_lines if l.strip()}
        t_new = [l for l in other.split("\n") if l.strip() and l.strip() not in m_set]
        o_set = {l.strip() for l in other.split("\n") if l.strip()}
        if all(l.strip() in o_set for l in m_lines if l.strip()):
            o_blocks[n][i][1] = other  # theirs only added to ours
        elif t_new:
            body = mine.rstrip("\n").split("\n") + t_new
            o_blocks[n][i][1] = "\n".join(body) + "\n"
        report["combined"].append(k)

    renamed_parts = {}
    for k in to_insert:
        n = t_part[k]
        if k in rename and k.startswith("A-"):
            renamed_parts[n] = n.replace(k, rename[k], 1) if k in n else n
        target = renamed_parts.get(n, n)
        if target not in o_blocks:
            o_blocks[target] = []
        # insert after the nearest preceding block of theirs that already exists in ours (same part)
        seq = [kk for kk, _ in t_blocks[n]]
        pos = len(o_blocks[target])
        for prev in reversed(seq[: seq.index(k)]):
            prev_key = rename.get(prev, prev)
            hit = next((j for j, (kk, _) in enumerate(o_blocks[target]) if kk == prev_key), None)
            if hit is not None:
                pos = hit + 1
                break
        text = remap(t_text[k]).rstrip("\n") + "\n"
        if pos > 0 and not o_blocks[target][pos - 1][1].endswith("\n"):
            prev_lines = o_blocks[target][pos - 1][1].rstrip("\n").split("\n")
            if not HEADING_RE.match(prev_lines[-1]):
                o_blocks[target][pos - 1][1] += "\n"
        o_blocks[target].insert(pos, [rename.get(k, k), text])
        if FULL_ID_RE.match(k):
            report["added"].append(rename.get(k, k))
    report["renamed"] = dict(rename)

    who = (theirs_last_author(t_revs) or "another copy")
    for k in conflicts:
        n, i = o_where[k]
        mine = o_blocks[n][i][1]
        other = remap(t_text[k])
        qid = fresh_id("Q")
        quoted = "\n".join("> " + l if l.strip() else ">" for l in other.strip("\n").split("\n"))
        lines = mine.split("\n")
        if k.startswith("D-"):
            update_field(lines, 0, "Status", "Needs review")
        mine = "\n".join(lines)
        title = f"Merge conflict: two versions of {k}"
        body = (f"Two copies changed {k} in different ways. The version above is kept for now; the version "
                f"from {who} is below. Decide which one stands (or combine them), update {k}, then resolve this.")
        q = [f"### {qid} {title}", "- Status: Open", "- Fork: Yes", "- Blocking: No",
             f"- Owner: {owner or 'project owner'}", "- Tags: merge", "", body, "", quoted, ""]
        o_blocks[n][i][1] = mine.rstrip("\n") + "\n\n" + "\n".join(q)
        report["conflicts"].append(k)
        report["questions"].append(qid)

    ours.parts = {n: "\n".join(t for _, t in bl) for n, bl in o_blocks.items()}
    ours.parts[REVISIONS] = render_revisions(union_revs())
    return report


def KB_ids_from_hashes(hashes):
    return [k for k in hashes if FULL_ID_RE.match(k)]


def theirs_last_author(revs):
    return revs[-1]["by"] if revs else None


def heading_of(text):
    for line in text.split("\n"):
        m = HEADING_RE.match(line)
        if m:
            return heading_text(m.group(2))
    return None


# ---------------------------------------------------------------- benchmark coverage


def classify_cell(v):
    low = v.strip().lower()
    if low.startswith(("✅", "✔", "☑", "√", "covered", "yes")):
        return "full"
    if low.startswith(("◐", "◑", "🟡", "partial")):
        return "partial"
    if low.startswith(("➖", "won't", "wont", "n/a", "out of scope")):
        return "na"
    return "missing"


def split_row(line):
    return [c.strip() for c in line.strip().strip("|").split("|")]


def coverage(kb):
    result = {"full": 0, "partial": 0, "missing": 0, "na": 0, "missing_dims": [], "partial_dims": []}
    found = False
    for name, text in kb.doc.parts.items():
        lines = clean_lines(text)
        i = 0
        while i < len(lines) - 1:
            line, nxt = lines[i], lines[i + 1]
            if line.strip().startswith("|") and re.match(r"^\s*\|?\s*:?-{3,}", nxt):
                header = [h.lower() for h in split_row(line)]
                col = next((k for k, h in enumerate(header) if h in US_HEADERS), None)
                if col is not None:
                    found = True
                    j = i + 2
                    while j < len(lines) and lines[j].strip().startswith("|"):
                        cells = split_row(lines[j])
                        if any(cells):
                            kind = classify_cell(cells[col] if col < len(cells) else "")
                            result[kind] += 1
                            if kind == "missing":
                                result["missing_dims"].append(cells[0])
                            elif kind == "partial":
                                result["partial_dims"].append(cells[0])
                        j += 1
                    i = j
                    continue
            i += 1
    if not found:
        return None
    denom = result["full"] + result["partial"] + result["missing"]
    result["rate"] = (result["full"] + 0.5 * result["partial"]) / denom if denom else None
    return result


# ---------------------------------------------------------------- health check


def id_list(ids, limit=12):
    ids = sorted(ids)
    more = f" and {len(ids) - limit} more" if len(ids) > limit else ""
    return ", ".join(ids[:limit]) + more


def plural(n, kind):
    word = KIND_SINGULAR[kind]
    if n == 1:
        return f"1 {word}"
    return f"{n} {'hypotheses' if kind == 'H' else word + 's'}"


def hypothesis_key(h):
    """Highest stakes first, then lowest certainty (unknown certainty counts as medium)."""
    return (LEVEL_RANK[canon_level(h.f("Stakes"))], CERTAINTY_RANK[canon_level(h.f("Certainty"))], h.id)


def owner_items(kb):
    """What only the project owner can settle: proposed decisions, forks and merge conflicts."""
    out = []
    for it in sorted(kb.project_items(), key=lambda x: x.id):
        if it.kind == "D" and it.status == "Proposed":
            hard = canon_reversibility(it.f("Reversibility")) == "Hard"
            out.append((it, "Hard-to-reverse decision proposed by a member" if hard else "Proposed decision"))
        elif it.is_fork() and it.status == "Open":
            out.append((it, "Merge conflict" if "merge" in [t.lower() for t in it.tags()] else "Fork: two defensible options"))
    return out


def run_checks(kb, today=None):
    today = today or dt.date.today()
    errors, warns, infos = [], [], []
    items = kb.project_items()

    for iid, defs in sorted(kb.defs.items()):
        if len(defs) > 1:
            errors.append(f"Duplicate ID {iid}: " + ", ".join(kb.where(d) for d in defs)
                          + " (kb.py renumber can fix one of them)")

    broken = defaultdict(list)
    for r, rel, no, _ in kb.refs:
        if r not in kb.items and not (r.startswith("G-") and not kb.global_loaded):
            broken[r].append(kb.where(rel, no))
    for r, locs in sorted(broken.items()):
        more = f" and {len(locs) - 3} more" if len(locs) > 3 else ""
        errors.append(f"Broken reference: {r} is not defined; referenced at " + ", ".join(locs[:3]) + more)

    missing = defaultdict(list)
    for it in sorted(items, key=lambda x: x.id):
        raw = it.raw_status
        if not raw and it.kind not in DEFAULT_STATUS:
            warns.append(f"{it.id} has no Status ({kb.where(it)})")
        elif raw and it.status is None:
            warns.append(f"{it.id} has an unrecognised status \"{raw}\" (expected: {' / '.join(STATUSES[it.kind])})")
        if it.kind == "B" or not it.is_dead():
            for f in REQUIRED_FIELDS.get(it.kind, []):
                if not it.f(f):
                    missing[(it.kind, f)].append(it.id)
    for (kind, f), ids in sorted(missing.items()):
        warns.append(f"{plural(len(ids), kind)} missing \"{f}\": {id_list(ids)}")

    for it in items:
        if it.kind not in "DHQ" or it.is_dead() or it.status in ("Needs review", "Resolved", "Parked"):
            continue
        for dep in it.field_refs("Depends on"):
            t = kb.items.get(dep)
            if t is not None and t.is_dead():
                warns.append(f"{it.id} depends on {dep} ({t.status or 'bad branch'}); set it to \"Needs review\" or void it")

    for it in items:
        targets = []
        if it.kind == "H" and it.status == "Falsified":
            targets = it.field_refs("If falsified")
        elif it.kind == "B" and it.status == "Pruned":
            targets = it.field_refs("Impact")
        for t_id in targets:
            t = kb.items.get(t_id)
            if t is not None and t.kind == "D" and t.status in ("Decided", "Proposed"):
                warns.append(f"{it.id} is {it.status.lower()}, but the affected {t_id} is still \"{t.status}\"; review it")

    for b in kb.of_kind("B"):
        if not [x for x in b.field_refs("Lesson") if x[0] in "LG"]:
            warns.append(f"{b.id} has no matching lesson (L), so it may be repeated")

    has_principles = bool([p for p in kb.of_kind("P") if not p.is_dead()])
    no_revisit, hard_no_principle, no_principle = [], [], []
    for d in kb.of_kind("D"):
        if d.is_dead():
            continue
        rev = canon_reversibility(d.f("Reversibility"))
        if d.f("Reversibility") and rev is None:
            warns.append(f"{d.id} has an unrecognised Reversibility \"{d.f('Reversibility')}\" (expected Hard / Easy)")
        if rev == "Hard" and canon_level(d.f("Confidence")) == "Low":
            warns.append(f"{d.id} is hard to reverse but made with low confidence; test it first (add an H) or confirm the risk")
        if rev == "Hard" and d.status == "Decided" and d.f("Source").lower().startswith("adopted"):
            warns.append(f"{d.id} is hard to reverse but was adopted from a proposal without an explicit choice; ask the owner to choose")
        if rev == "Easy" and not d.f("Revisit when"):
            no_revisit.append(d.id)
        if has_principles and not [x for x in d.field_refs("Principles") if x.startswith("P-")]:
            (hard_no_principle if rev == "Hard" else no_principle).append(d.id)
    if hard_no_principle:
        warns.append(f"{plural(len(hard_no_principle), 'D')} hard to reverse but citing no principle: {id_list(hard_no_principle)}")
    if no_principle:
        infos.append(f"{plural(len(no_principle), 'D')} citing no principle: {id_list(no_principle)}")
    if no_revisit:
        infos.append(f"{plural(len(no_revisit), 'D')} easy to reverse with no \"Revisit when\": {id_list(no_revisit)}")

    no_evidence = []
    for h in kb.of_kind("H"):
        if h.status == "Untested":
            deadline = parse_date(h.f("Deadline"))
            if deadline and deadline < today:
                warns.append(f"{h.id} is overdue: deadline {deadline.isoformat()} has passed and it is still untested")
            if canon_level(h.f("Stakes")) == "High" and canon_level(h.f("Certainty")) == "Low" and not deadline:
                warns.append(f"{h.id} is high-stakes and low-certainty but has no deadline; agree when it will be tested")
        elif h.status in ("Confirmed", "Falsified") and not h.f("Evidence"):
            no_evidence.append(h.id)
    if no_evidence:
        infos.append(f"{plural(len(no_evidence), 'H')} settled without \"Evidence\": {id_list(no_evidence)}")

    for q in kb.of_kind("Q"):
        due = parse_date(q.f("Due"))
        if q.status == "Open" and due and due < today:
            warns.append(f"{q.id} is overdue: due {due.isoformat()} and still open")

    open_conflicts = [q.id for q in kb.of_kind("Q") if q.status == "Open" and "merge" in [t.lower() for t in q.tags()]]
    if open_conflicts:
        warns.append(f"Unresolved merge conflicts for the owner: {id_list(open_conflicts)}")

    if "framework.md" in kb.doc.parts:
        fw_refs = {r for r, rel, _, _ in kb.refs if rel == "framework.md"}
        for a in kb.of_kind("A"):
            if a.id not in fw_refs:
                warns.append(f"{a.id} is missing from the aspect tree in framework.md")
    for a in kb.of_kind("A"):
        if a.status == "Done":
            blocking = [q.id for q in kb.of_kind("Q")
                        if q.aspect == a.id and q.status == "Open" and is_yes(q.f("Blocking"))]
            if blocking:
                warns.append(f"{a.id} is marked Done but still has blocking open questions: {', '.join(blocking)}")

    sources = [s for s in kb.of_kind("S") if not s.is_dead()]
    if sources:
        cited = {r for r, rel, _, owner in kb.refs if r.startswith("S-") and owner != r}
        uncited = [s.id for s in sources if s.id not in cited]
        if uncited:
            infos.append(f"{plural(len(uncited), 'S')} registered but never cited: {id_list(uncited)}")

    done = {a.id for a in kb.of_kind("A") if a.status == "Done"}
    if len(done) >= 2:
        unused = [l.id for l in kb.of_kind("L") if l.status == "Active" and kb.applied_count(l.id) == 0]
        if unused:
            infos.append(f"{plural(len(unused), 'L')} never applied so far (is the trigger too vague?): {id_list(unused)}")

    by_section = defaultdict(list)
    for it in items:
        if it.kind in "DHQ" and not it.is_dead():
            by_section[(it.rel, it.aspect, it.section)].append(it)
            if it.level >= 4:
                infos.append(f"{it.id} sits under a level-{it.level} heading; nested too deeply, consider merging upward ({kb.where(it)})")
    for (rel, aspect, section), its in sorted(by_section.items(), key=lambda kv: (kv[0][0], kv[0][1] or "", kv[0][2] or "")):
        if len(its) == 1 and its[0].aspect in done and section and not kb.referrers(its[0].id):
            infos.append(f"Topic \"{section}\" holds only {its[0].id} and nothing references it; consider folding it into a neighbouring topic")

    untagged = [it.id for it in items if it.kind in "DHQL" and not it.is_dead() and not it.tags()]
    if untagged:
        noun = "entry has" if len(untagged) == 1 else "entries have"
        pron = "it" if len(untagged) == 1 else "them"
        infos.append(f"{len(untagged)} {noun} no tags, so lookups and lesson matching miss {pron}: {id_list(untagged, 10)}")

    return errors, warns, infos


# ---------------------------------------------------------------- rendering helpers


def esc(s):
    return (s or "").replace("|", "\\|").replace("\n", " ")


def short(s, n=70):
    s = (s or "").strip()
    return s if len(s) <= n else s[: n - 1] + "…"


def mermaid_label(s):
    return re.sub(r'["<>\[\]{}]', "", s or "")


def mermaid_node_id(iid):
    return iid.replace("-", "_")


def aspect_graph(kb):
    aspects = sorted(kb.of_kind("A"), key=lambda a: a.id)
    if not aspects:
        return None
    css = {"Done": "done", "In progress": "doing", "Skipped": "off", "Merged": "off"}
    out = ["```mermaid", "graph LR"]
    for a in aspects:
        nid = mermaid_node_id(a.id)
        label = f"{mermaid_label(a.id + ' ' + short(a.title, 28))}<br/>{a.status or '?'}"
        main = a.f("Track").lower().startswith("main")
        shape = f'{nid}["{label}"]' if main else f'{nid}("{label}")'
        out.append(f"  {shape}:::{css.get(a.status, 'todo')}")
    for a in aspects:
        for dep in a.field_refs("Depends on"):
            if dep in kb.items and dep.startswith("A-"):
                out.append(f"  {mermaid_node_id(dep)} --> {mermaid_node_id(a.id)}")
    out += ["  classDef done fill:#d8f0dc,stroke:#2e7d32",
            "  classDef doing fill:#fff4cc,stroke:#b58900",
            "  classDef todo fill:#f4f4f4,stroke:#888",
            "  classDef off fill:#eeeeee,stroke:#aaa,stroke-dasharray: 4 3",
            "```", "",
            "_Rectangles are main-line aspects, rounded boxes are branches; arrows point from an aspect to the ones that depend on it._"]
    return "\n".join(out)


def entry_graph(kb, aspect=None):
    live = [it for it in kb.project_items() if it.kind in "DHQ"]
    if aspect:
        focus = {it.id for it in live if it.aspect == aspect}
        nodes = set(focus)
        for it in live:
            deps = set(it.field_refs("Depends on"))
            if it.id in focus:
                nodes |= deps
            elif deps & focus:
                nodes.add(it.id)
    else:
        nodes = {it.id for it in live if not it.is_dead()}
        for it in live:
            if it.id in nodes:
                nodes |= set(it.field_refs("Depends on"))
    nodes = {n for n in nodes if n in kb.items}
    out = ["```mermaid", "graph LR"]
    for nid in sorted(nodes):
        it = kb.items[nid]
        label = mermaid_label(it.id + " " + short(it.title, 32))
        cls = "dead" if it.is_dead() else {"D": "dec", "H": "hyp", "Q": "que"}.get(it.kind, "dec")
        shape = {"D": f'["{label}"]', "H": f'("{label}")', "Q": f'{{"{label}"}}'}.get(it.kind, f'["{label}"]')
        out.append(f"  {mermaid_node_id(nid)}{shape}:::{cls}")
    for nid in sorted(nodes):
        for dep in kb.items[nid].field_refs("Depends on"):
            if dep in nodes:
                out.append(f"  {mermaid_node_id(dep)} --> {mermaid_node_id(nid)}")
    out += ["  classDef dec fill:#e3f0ff,stroke:#1f6feb",
            "  classDef hyp fill:#fff4cc,stroke:#b58900",
            "  classDef que fill:#f4f4f4,stroke:#888",
            "  classDef dead fill:#fde2e1,stroke:#c62828,stroke-dasharray: 4 3",
            "```"]
    return "\n".join(out)


def hypotheses_table(kb, hs, with_location=True):
    head = "| ID | Hypothesis | Stakes | Certainty | Validation | Owner | Deadline | If falsified |"
    sep = "|---|---|---|---|---|---|---|---|"
    if with_location:
        head, sep = head + " Location |", sep + "---|"
    rows = [head, sep]
    for h in sorted(hs, key=hypothesis_key):
        row = (f"| {h.id} | {esc(h.title)} | {canon_level(h.f('Stakes')) or '—'} | {canon_level(h.f('Certainty')) or '—'} | "
               f"{esc(short(h.f('Validation'), 60)) or '—'} | {esc(h.f('Owner')) or '—'} | {esc(h.f('Deadline')) or '—'} | "
               f"{esc(short(h.f('If falsified'), 40)) or '—'} |")
        if with_location:
            row += f" {kb.link(h)} |"
        rows.append(row)
    return "\n".join(rows)


# ---------------------------------------------------------------- INDEX generation


def build_auto(kb, errors, warns, infos, cov, today=None):
    today = today or dt.date.today()
    now = dt.datetime.now().strftime("%Y-%m-%d %H:%M")
    out = [f"{AUTO_START} index - generated by kb.py refresh, do not edit by hand -->", "", "## Auto index", "",
           f"_Updated {now}_", ""]

    waiting = owner_items(kb)
    if waiting:
        out += ["### Waiting for the owner", "", "| ID | Title | Why | Location |", "|---|---|---|---|"]
        for it, why in waiting:
            out.append(f"| {it.id} | {esc(it.title)} | {why} | {kb.link(it)} |")
        out.append("")

    out += ["### Health check", "", f"❌ Errors {len(errors)} | ⚠️ Warnings {len(warns)} | 💡 Suggestions {len(infos)}", ""]
    for mark, msgs in (("❌", errors), ("⚠️", warns), ("💡", infos)):
        for msg in msgs[:30]:
            out.append(f"- {mark} {msg}")
        if len(msgs) > 30:
            out.append(f"- {mark} …and {len(msgs) - 30} more; run refresh to see them all")
    out.append("")

    principles = sorted([p for p in kb.of_kind("P")], key=lambda p: p.id)
    if principles:
        out += ["### Principles", "", "| ID | Principle | Status | Cited by |", "|---|---|---|---|"]
        for p in principles:
            cited = len({o for _, _, o in kb.referrers(p.id) if o and o[0] in "DHQ"})
            out.append(f"| {p.id} | {esc(p.title)} | {p.shown_status()} | {cited} |")
        out.append("")

    aspects = sorted(kb.of_kind("A"), key=lambda a: a.id)
    if aspects:
        out += ["### Aspect progress", "",
                "| Aspect | Status | Track | Risk | Owner | Decisions | Hypotheses (untested) | Open questions (blocking) | Location |",
                "|---|---|---|---|---|---|---|---|---|"]
        for a in aspects:
            mine = [it for it in kb.items.values() if it.aspect == a.id and it.kind in "DHQ" and not it.is_dead()]
            d = sum(1 for it in mine if it.kind == "D")
            h = [it for it in mine if it.kind == "H"]
            h_open = sum(1 for it in h if it.status == "Untested")
            q = [it for it in mine if it.kind == "Q" and it.status == "Open"]
            q_block = sum(1 for it in q if is_yes(it.f("Blocking")))
            out.append(
                f"| {a.id} {esc(a.title)} | {a.shown_status()} | {esc(a.f('Track')) or '—'} | {esc(a.f('Risk')) or '—'} | "
                f"{esc(a.f('Owner')) or '—'} | {d} | {len(h)} ({h_open}) | {len(q)} ({q_block}) | {kb.link(a)} |")
        out += ["", "### Dependency graph", "", aspect_graph(kb), ""]

    todo = []
    for it in sorted(kb.project_items(), key=lambda x: x.id):
        due = parse_date(it.f("Due")) if it.kind == "Q" else parse_date(it.f("Deadline")) if it.kind == "H" else None
        overdue = bool(due and due < today)
        if it.kind == "Q" and it.status == "Open" and not it.is_fork() and (is_yes(it.f("Blocking")) or overdue):
            todo.append((it, "Overdue question" if overdue else "Blocking question", due))
        elif it.kind == "H" and it.status == "Untested" and overdue:
            todo.append((it, "Overdue hypothesis", due))
        elif it.kind == "D" and it.status == "Needs review":
            todo.append((it, "Decision to review", None))
        elif it.kind == "B" and it.status == "Suspected":
            todo.append((it, "Bad branch to confirm", None))
    if todo:
        out += ["### To do", "", "| ID | Title | Why | Owner | Due | Location |", "|---|---|---|---|---|---|"]
        for it, why, due in todo:
            out.append(f"| {it.id} | {esc(it.title)} | {why} | {esc(it.f('Owner')) or '—'} | "
                       f"{due.isoformat() if due else '—'} | {kb.link(it)} |")
        out.append("")

    untested = [h for h in kb.of_kind("H") if h.status == "Untested"]
    if untested:
        out += ["### Hypotheses by priority", "", "_Highest stakes and lowest certainty first._", "",
                hypotheses_table(kb, untested), ""]

    if cov is not None:
        out += ["### Benchmark coverage", ""]
        rate = "—" if cov["rate"] is None else f"{cov['rate']:.0%}"
        out.append(f"Coverage **{rate}** (✅ {cov['full']} | ◐ {cov['partial']} | ❌ {cov['missing']} | ➖ {cov['na']})")
        if cov["missing_dims"]:
            out += ["", "Missing: " + ", ".join(esc(d) for d in cov["missing_dims"][:20])]
        if cov["partial_dims"]:
            out += ["", "Partial: " + ", ".join(esc(d) for d in cov["partial_dims"][:20])]
        out.append("")

    lessons = sorted(kb.of_kind("L"), key=lambda x: x.id)
    globals_ = sorted(kb.of_kind("G"), key=lambda x: x.id)
    if lessons or globals_:
        out += ["### Lessons", "", "| ID | Lesson | Scope | Applied | Status | Location |", "|---|---|---|---|---|---|"]
        for l in lessons:
            out.append(f"| {l.id} | {esc(l.title)} | {esc(l.f('Scope')) or 'Project'} | {kb.applied_count(l.id)} | "
                       f"{l.shown_status()} | {kb.link(l)} |")
        for g in globals_:
            if kb.applied_count(g.id):
                n = len(split_list(g.f("Projects")))
                out.append(f"| {g.id} | {esc(g.title)} | Global ({n} project{'s' if n != 1 else ''}) | "
                           f"{kb.applied_count(g.id)} | {g.shown_status()} | global lessons file |")
        out.append("")

    out += ["### All entries", ""]
    for kind in "DHQBS":
        its = sorted(kb.of_kind(kind), key=lambda x: x.id)
        if not its:
            continue
        if kind == "D":
            head = "| ID | Title | Status | Reversibility | Source | Tags | Location |"
            rows = [f"| {it.id} | {esc(it.title)} | {esc(it.shown_status())} | {canon_reversibility(it.f('Reversibility')) or '—'} | "
                    f"{esc(short(it.f('Source'), 30)) or '—'} | {esc(', '.join(it.tags()))} | {kb.link(it)} |" for it in its]
        elif kind == "S":
            head = "| ID | Source | Link | Accessed | Reliability |"
            rows = [f"| {it.id} | {esc(it.title)} | {esc(it.f('Link')) or '—'} | {esc(it.f('Accessed')) or '—'} | "
                    f"{canon_level(it.f('Reliability')) or '—'} |" for it in its]
        else:
            head = "| ID | Title | Status | Tags | Location |"
            rows = [f"| {it.id} | {esc(it.title)} | {esc(it.shown_status())} | {esc(', '.join(it.tags()))} | {kb.link(it)} |"
                    for it in its]
        out += [f"#### {KIND_NAMES[kind]} ({len(its)})", "", head, "|" + "---|" * (head.count("|") - 1)] + rows + [""]

    tag_map = defaultdict(list)
    for it in kb.project_items():
        for t in it.tags():
            tag_map[t].append(it.id)
    if tag_map:
        out += ["### Tags", ""]
        for t in sorted(tag_map, key=str.lower):
            out.append(f"- **{esc(t)}**: {', '.join(sorted(tag_map[t]))}")
        out.append("")

    out.append(f"{AUTO_END} index -->")
    return "\n".join(out)


def refresh_doc(kb):
    """Rebuild the INDEX auto block inside kb.doc (not written). Returns (errors, warns, infos, cov)."""
    errors, warns, infos = run_checks(kb)
    cov = coverage(kb)
    auto = build_auto(kb, errors, warns, infos, cov)
    name = kb.doc.index_part()
    text = kb.doc.parts.get(name, "# Project knowledge base\n")
    text, found = replace_block(text, "index", auto, fallback_first=True)
    if not found:
        text = text.rstrip("\n") + "\n\n" + auto + "\n"
    kb.doc.parts[name] = text
    return errors, warns, infos, cov


def reload(doc, global_file=None):
    kb = KB(doc, global_file)
    for name, text in doc.parts.items():
        kb._parse(text, name)
    if kb.global_file is not None and kb.global_file.exists():
        kb._parse(kb.global_file.read_text(encoding="utf-8", errors="replace"), "global:" + kb.global_file.name)
        kb.global_loaded = True
    return kb


def unsaved_changes(doc):
    revs = parse_revisions(doc.parts.get(REVISIONS, ""))
    head = head_snapshot(revs)
    if not head:
        return None, revs
    changes, any_change = describe_changes(head["snap"], doc_hashes(doc))
    return (changes if any_change else ""), revs


# ---------------------------------------------------------------- commands


def template_parts(name):
    today = dt.date.today().isoformat()
    parts = {}
    for src in sorted(TEMPLATE_DIR.rglob("*.md")):
        rel = src.relative_to(TEMPLATE_DIR).as_posix()
        parts[rel] = src.read_text(encoding="utf-8").replace("{{PROJECT}}", name).replace("{{DATE}}", today)
    return parts


def cmd_init(args):
    target = Path(args.kb).expanduser()
    parts = template_parts(args.name)
    if target.suffix.lower() == ".md":
        if target.exists():
            print(f"A knowledge base already exists at {target} (follow the resume steps).")
            return 0
        doc = Doc(target, "file", {k: v for k, v in parts.items() if not Path(k).name.startswith("_")})
        doc.write()
        print(f"Created {target} (single file).")
        return 0
    existed = (target / "INDEX.md").exists()
    created = []
    for rel, text in parts.items():
        dst = target / rel
        if dst.exists():
            continue
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_text(text, encoding="utf-8")
        created.append(rel)
    if existed:
        print(f"A knowledge base already exists at {target} (follow the resume steps).")
    print("Created: " + ", ".join(created) if created else "Nothing to add.")
    return 0


def print_health(kb, errors, warns, infos, cov):
    counts = Counter(it.kind for it in kb.items.values())
    shown = [k for k in KIND_ORDER if counts.get(k) or k in "ADHQ"]
    print("Entries: " + " | ".join(f"{KIND_NAMES[k]} {counts.get(k, 0)}" for k in shown))
    if cov is not None and cov.get("rate") is not None:
        print(f"Benchmark coverage: {cov['rate']:.0%} (✅ {cov['full']} ◐ {cov['partial']} ❌ {cov['missing']} ➖ {cov['na']})")
    waiting = owner_items(kb)
    if waiting:
        print("Waiting for the owner: " + ", ".join(f"{it.id} ({why.lower()})" for it, why in waiting))
    print(f"Health check: ❌ {len(errors)} | ⚠️ {len(warns)} | 💡 {len(infos)}")
    for mark, msgs in (("❌", errors), ("⚠️", warns), ("💡", infos)):
        for msg in msgs:
            print(f"  {mark} {msg}")


def cmd_refresh(args):
    kb = KB.open(args.kb, args.global_file)
    errors, warns, infos, cov = refresh_doc(kb)
    if not args.dry_run:
        kb.doc.write()
    print_health(kb, errors, warns, infos, cov)
    changes, revs = unsaved_changes(kb.doc)
    if changes:
        print(f"Unsaved changes since r{len(revs)}: {changes} (run save)")
    elif changes is None:
        print("Never saved yet (run save).")
    print("(not written: --dry-run)" if args.dry_run else f"Updated {kb.root}")
    return 1 if errors else 0


def cmd_save(args):
    kb = KB.open(args.kb, args.global_file)
    errors, warns, infos, cov = refresh_doc(kb)
    rev = record_revision(kb.doc, args.by, args.note or "", force=args.force)
    kb.doc.write()
    if rev is None:
        print("No changes since the last save; nothing recorded.")
    else:
        revs = parse_revisions(kb.doc.parts[REVISIONS])
        print(f"Saved r{len(revs)} ({rev['id']}) by {rev['by']}: {rev['changes']}")
    print(f"Health check: ❌ {len(errors)} | ⚠️ {len(warns)} | 💡 {len(infos)}" + ("  (run refresh for details)" if errors or warns else ""))
    waiting = owner_items(reload(kb.doc))
    if waiting:
        print("Waiting for the owner: " + ", ".join(it.id for it, _ in waiting))
    return 0


def cmd_merge(args):
    ours = Doc.read(args.kb)
    theirs = Doc.read(args.other)
    o_revs = parse_revisions(ours.parts.get(REVISIONS, ""))
    t_revs = parse_revisions(theirs.parts.get(REVISIONS, ""))
    parents = [r[-1]["id"] for r in (o_revs, t_revs) if r]
    report = merge_docs(ours, theirs, args.by, owner=ours.owner())
    res = report["result"]
    if res == "older":
        print(f"{args.other} is an older copy: everything in it is already here. Nothing to merge; it can be deleted.")
        return 0
    if res == "same":
        ours.write()
        print(f"{args.other} has the same content. Revision logs combined; nothing else changed.")
        return 0
    kb = reload(ours)
    refresh_doc(kb)
    note = "fast-forward to a newer copy" if res == "newer" else f"merged {Path(args.other).name}"
    if res == "newer":
        rev = record_revision(kb.doc, args.by, note, force=False)
    else:
        rev = record_revision(kb.doc, args.by, note, parents=parents)
    kb.doc.write()
    if res == "newer":
        print(f"{args.other} is a newer copy of this one; this knowledge base now matches it.")
    else:
        print(f"Merged {args.other} into {args.kb}.")
        if report["from_theirs"]:
            print("  Taken from the other copy: " + ", ".join(short_key(k) for k in report["from_theirs"]))
        if report["added"]:
            print("  Added from the other copy: " + ", ".join(report["added"]))
        if report.get("newer_taken"):
            print("  Progress notes and aspect statuses taken from the more recently saved copy: "
                  + ", ".join(short_key(k) for k in report["newer_taken"]))
        if report.get("combined"):
            print("  Sections changed in both copies, lines from both kept: "
                  + ", ".join(short_key(k) for k in report["combined"]))
        if report["renamed"]:
            print("  Renumbered to avoid clashes: " + ", ".join(f"{a} → {b}" for a, b in report["renamed"].items()))
        if report["conflicts"]:
            print("  Conflicts for the owner: " + ", ".join(f"{short_key(k)} → {q}" for k, q in zip(report["conflicts"], report["questions"])))
        else:
            print("  No conflicts.")
    if rev:
        print(f"Recorded r{len(parse_revisions(kb.doc.parts[REVISIONS]))} ({rev['id']}).")
    return 0


def short_key(k):
    return k if FULL_ID_RE.match(k) else k.split("#")[0].split("|")[0] + " · " + k.split("#")[-1]


def cmd_status(args):
    kb = KB.open(args.kb)
    doc = kb.doc
    changes, revs = unsaved_changes(doc)
    print(f"{doc.project_name()} · {'single file' if doc.mode == 'file' else 'folder'}: {doc.path}")
    print(f"Owner: {doc.owner() or 'not set'}")
    if revs:
        r = revs[-1]
        print(f"Last saved: r{len(revs)} ({r['id']}) {r['when']} by {r['by']}")
    else:
        print("Last saved: never")
    print(f"Unsaved changes: {changes or 'none'}" if changes is not None else "Unsaved changes: everything (never saved)")
    counts = Counter(it.kind for it in kb.project_items())
    print("Entries: " + " | ".join(f"{KIND_NAMES[k]} {counts.get(k, 0)}" for k in KIND_ORDER if k != "G"))
    waiting = owner_items(kb)
    if waiting:
        print("Waiting for the owner: " + ", ".join(it.id for it, _ in waiting))
    return 0


def cmd_convert(args):
    src = Doc.read(args.src)
    dst = Path(args.dst).expanduser()
    mode = "file" if dst.suffix.lower() == ".md" else "folder"
    if mode == "file" and dst.exists() and not args.force:
        sys.exit(f"{dst} already exists (use --force to overwrite)")
    if mode == "folder" and dst.exists() and any(dst.iterdir()) and not args.force:
        sys.exit(f"{dst} is not empty (use --force to write into it)")
    src.write(dst, mode)
    print(f"Wrote {dst} as a {'single file' if mode == 'file' else 'folder'} ({len(src.parts)} parts).")
    return 0


def next_free(kb, prefix):
    defined = [int(i.split("-")[1]) for i in kb.defs if i.startswith(prefix + "-")]
    referenced = {r for r, *_ in kb.refs}
    n = max(defined, default=0) + 1
    while fmt_id(prefix, n) in referenced:
        n += 1
    return fmt_id(prefix, n)


def cmd_next(args):
    prefix = args.prefix.upper()
    if prefix not in KIND_NAMES or prefix == "G":
        sys.exit("Prefix must be one of A, D, H, Q, B, L, P, S (global G-IDs are assigned by promote)")
    print(next_free(KB.open(args.kb), prefix))
    return 0


def cmd_find(args):
    kb = KB.open(args.kb, args.global_file)
    words = [w.lower() for w in args.words]
    if len(args.words) == 1 and FULL_ID_RE.match(args.words[0].upper()):
        iid = args.words[0].upper()
        it = kb.items.get(iid)
        if it is None:
            print(f"{iid} is not defined.")
        else:
            print(f"{it.id} {it.title}  —  {kb.where(it)}")
            for k, v in it.fields.items():
                print(f"  {k}: {v}")
            if it.kind in "LG":
                print(f"  (applied {kb.applied_count(iid)} time(s))")
        refs = kb.referrers(iid)
        if refs:
            print(f"\nReferenced in {len(refs)} place(s):")
            for rel, no, owner in refs:
                status = f" ({kb.items[owner].shown_status()})" if owner in kb.items else ""
                print(f"  {kb.where(rel, no)}  {owner or 'text'}{status}")
        else:
            print("\nNothing else references it.")
        return 0
    hits = []
    for it in sorted(kb.items.values(), key=lambda x: x.id):
        hay = " ".join([it.id, it.title, " ".join(f"{k} {v}" for k, v in it.fields.items()), " ".join(it.body)]).lower()
        if all(w in hay for w in words):
            hits.append(it)
    for it in hits:
        tags = f"  #{' #'.join(it.tags())}" if it.tags() else ""
        print(f"{it.id} [{it.shown_status()}] {it.title}  —  {kb.where(it)}{tags}")
    if hits:
        return 0
    print("No matching entries; searching the full text instead:")
    shown = 0
    for name, text in kb.doc.parts.items():
        for no, line in enumerate(clean_lines(text), 1):
            if line.strip() and all(w in line.lower() for w in words):
                print(f"  {kb.where(name, no)}  {line.strip()[:100]}")
                shown += 1
                if shown >= 30:
                    return 0
    if not shown:
        print("  Nothing found.")
    return 0


def cmd_lessons(args):
    kb = KB.open(args.kb, args.global_file)
    wanted = {t.lower() for t in split_list(args.tags)} if args.tags else set()
    pool = [l for l in kb.of_kind("L") + kb.of_kind("G") if args.all or l.status != "Obsolete"]

    def matches(l):
        return not wanted or bool(wanted & {t.lower() for t in l.tags()})

    def sort_key(l):
        projects = len(split_list(l.f("Projects")))
        return (0 if l.kind == "L" else 1, -(projects >= 2), -kb.applied_count(l.id), l.id)

    chosen = sorted([l for l in pool if l.tags() and matches(l)], key=sort_key)
    untagged = sorted([l for l in pool if not l.tags()], key=sort_key) if wanted else []
    if not chosen and not untagged:
        print("No lessons match." if wanted else "No lessons yet.")
        return 0

    def show(l):
        extra = f"applied {kb.applied_count(l.id)}"
        if l.kind == "G":
            n = len(split_list(l.f("Projects")))
            extra += f", {'proven' if n >= 2 else 'candidate'} in {n} project{'s' if n != 1 else ''}"
        if l.status == "Obsolete":
            extra += ", obsolete"
        print(f"{l.id} {l.title}  [{extra}]")
        if l.f("Trigger"):
            print(f"    Trigger: {l.f('Trigger')}")
        if l.f("Rule"):
            print(f"    Rule: {l.f('Rule')}")

    for l in chosen:
        show(l)
    if untagged:
        print("\nUntagged lessons (can't be matched by tag; check them yourself):")
        for l in untagged:
            show(l)
    if args.global_file and not kb.global_loaded:
        print(f"\n(No global lessons file at {kb.global_file} yet.)")
    return 0


def cmd_graph(args):
    kb = KB.open(args.kb)
    if args.entries or args.aspect:
        print(entry_graph(kb, args.aspect.upper() if args.aspect else None))
    else:
        print(aspect_graph(kb) or "No aspects yet.")
    return 0


def cmd_brief(args):
    kb = KB.open(args.kb)
    doc = kb.doc
    created = "launch-brief.md" not in doc.parts
    if created:
        doc.parts["launch-brief.md"] = (BRIEF_TEMPLATE.read_text(encoding="utf-8")
                                        .replace("{{PROJECT}}", doc.project_name())
                                        .replace("{{DATE}}", dt.date.today().isoformat()))
    aspects = {a.id: a for a in kb.of_kind("A")}

    def aspect_name(it):
        a = aspects.get(it.aspect)
        return f"{a.id} {a.title}" if a else (it.aspect or "—")

    decisions = sorted([d for d in kb.of_kind("D") if d.status in ("Decided", "Proposed", "Needs review")],
                       key=lambda d: (int(d.aspect.split("-")[1]) if d.aspect else 999, d.id))
    rows = ["| ID | Decision | Rationale | Reversibility | Confidence | Aspect |", "|---|---|---|---|---|---|"]
    for d in decisions:
        flag = {"Needs review": " ⚠️ needs review", "Proposed": " ⏳ awaiting owner"}.get(d.status, "")
        rows.append(f"| {d.id} | {esc(d.title)}{flag} | {esc(short(d.f('Rationale'), 80)) or '—'} | "
                    f"{canon_reversibility(d.f('Reversibility')) or '—'} | {canon_level(d.f('Confidence')) or '—'} | {esc(aspect_name(d))} |")
    dec = "\n".join(rows) if decisions else "_No decisions yet._"
    untested = [h for h in kb.of_kind("H") if h.status == "Untested"]
    hyp = hypotheses_table(kb, untested, with_location=False) if untested else "_No untested hypotheses._"
    questions = sorted([q for q in kb.of_kind("Q") if q.status == "Open"],
                       key=lambda q: (not q.is_fork(), not is_yes(q.f("Blocking")), q.id))
    rows = ["| ID | Question | Blocking | Owner | Due |", "|---|---|---|---|---|"]
    for q in questions:
        fork = " (fork: owner decides)" if q.is_fork() else ""
        rows.append(f"| {q.id} | {esc(q.title)}{fork} | {'Yes' if is_yes(q.f('Blocking')) else 'No'} | "
                    f"{esc(q.f('Owner')) or '—'} | {esc(q.f('Due')) or '—'} |")
    que = "\n".join(rows) if questions else "_No open questions._"
    text = doc.parts["launch-brief.md"]
    for name, title, body in (("decisions", "Key decisions", dec), ("hypotheses", "Hypotheses to validate", hyp),
                              ("questions", "Open questions", que)):
        block = f"{AUTO_START} {name} - generated by kb.py brief -->\n{body}\n{AUTO_END} {name} -->"
        text, found = replace_block(text, name, block)
        if not found:
            text = text.rstrip("\n") + f"\n\n## {title}\n\n{block}\n"
            print(f"Note: the {name} block was missing, so it was added at the end of the launch brief.")
    doc.parts["launch-brief.md"] = text
    doc.write()
    print(f"{'Created' if created else 'Updated'} the launch brief: {len(decisions)} decisions, {len(untested)} untested "
          f"hypotheses, {len(questions)} open questions. Fill in the other sections from the Launch aspect.")
    return 0


def cmd_renumber(args):
    kb = KB.open(args.kb)
    old = args.old.upper()
    if not FULL_ID_RE.match(old):
        sys.exit(f"{old} is not a valid ID")
    prefix = old.split("-")[0]
    new = args.new.upper() if args.new else next_free(kb, prefix)
    if not FULL_ID_RE.match(new) or new.split("-")[0] != prefix:
        sys.exit(f"{new} must be an ID with the same prefix as {old}")
    if new in kb.defs or any(r == new for r, *_ in kb.refs):
        sys.exit(f"{new} is already used; pick another or leave it out to get the next free one")
    names = list(kb.doc.parts)
    if args.only:
        if args.only not in kb.doc.parts:
            sys.exit(f"No part called {args.only}. Parts: " + ", ".join(names))
        names = [args.only]
    pattern = re.compile(r"(?<![A-Za-z0-9_-])" + re.escape(old) + r"(?![0-9])")
    total = 0
    for name in names:
        if name == REVISIONS:
            continue
        text, n = pattern.subn(new, kb.doc.parts[name])
        if n:
            kb.doc.parts[name] = text
            print(f"  {name}: {n} replaced")
            total += n
    kb.doc.write()
    print(f"{old} → {new}: {total} replacement(s).")
    if args.only:
        others = sorted({rel for r, rel, *_ in kb.refs if r == old and rel != args.only})
        if others:
            print(f"Other parts still mention {old} (check whether they meant the renumbered entry): " + ", ".join(others))
    print("Run refresh next.")
    return 0


def cmd_promote(args):
    kb = KB.open(args.kb)
    gpath = Path(args.global_file).expanduser()
    name = args.project or kb.doc.project_name()
    gpath.parent.mkdir(parents=True, exist_ok=True)
    if not gpath.exists():
        gpath.write_text("# Global lessons (socratic-launch)\n\n"
                         "> Lessons that carry across projects. Written by `kb.py promote`; a lesson seen in two or more\n"
                         "> projects is proven. Format: see references/kb-format.md in the skill.\n", encoding="utf-8")
    gkb = KB(Doc(gpath, "file", {}), None)
    gkb._parse(gpath.read_text(encoding="utf-8"), "global:" + gpath.name)
    existing = [g for g in gkb.items.values() if g.kind == "G"]
    by_title = {norm_text(g.title): g for g in existing}
    by_rule = {norm_text(g.f("Rule")): g for g in existing if g.f("Rule")}
    next_n = max([int(g.id.split("-")[1]) for g in existing], default=0) + 1
    lines = gpath.read_text(encoding="utf-8").split("\n")
    added, updated, already, skipped, appended, pending, added_titles = [], [], [], [], [], [], set()
    for l in sorted(kb.of_kind("L"), key=lambda x: x.id):
        if l.status != "Active" or not is_global_scope(l.f("Scope")):
            continue
        proven = kb.applied_count(l.id) > 0 or any(r.startswith("B-") for r in l.field_refs("Source"))
        if not proven and not args.include_unproven:
            skipped.append(l.id)
            continue
        if norm_text(l.title) in added_titles:
            already.append(f"{l.id} (same title as a lesson added in this run)")
            continue
        match = by_title.get(norm_text(l.title)) or (by_rule.get(norm_text(l.f("Rule"))) if l.f("Rule") else None)
        if match:
            projects = split_list(match.f("Projects"))
            if name in projects:
                already.append(f"{l.id} → {match.id}")
                continue
            projects.append(name)
            pending.append((match.line - 1, ", ".join(projects)))
            match.fields["Projects"] = ", ".join(projects)
            updated.append(f"{l.id} → {match.id} ({len(projects)} project{'s' if len(projects) != 1 else ''})")
        else:
            gid = f"G-{next_n:03d}"
            next_n += 1
            entry = [f"### {gid} {l.title}", f"- Trigger: {l.f('Trigger')}", f"- Rule: {l.f('Rule')}",
                     f"- Projects: {name}", f"- Origin: {name} {l.id}"]
            if l.tags():
                entry.append(f"- Tags: {', '.join(l.tags())}")
            appended += [""] + entry
            added_titles.add(norm_text(l.title))
            added.append(f"{l.id} → {gid}")
    for heading_idx, value in sorted(pending, reverse=True):
        update_field(lines, heading_idx, "Projects", value)
    if appended:
        while lines and not lines[-1].strip():
            lines.pop()
        lines += appended + [""]
    gpath.write_text("\n".join(lines), encoding="utf-8")
    print(f"Global lessons file: {gpath}")
    print("Added: " + (", ".join(added) or "none"))
    print("Updated: " + (", ".join(updated) or "none"))
    if already:
        print("Already recorded for this project: " + ", ".join(already))
    if skipped:
        print("Not promoted (marked Global but never applied and not from a bad branch; use --include-unproven to force): "
              + ", ".join(skipped))
    return 0


def main():
    ap = argparse.ArgumentParser(description="socratic-launch project knowledge base tool")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("init", help="create a knowledge base (a path ending in .md makes a single file)")
    p.add_argument("kb")
    p.add_argument("--name", default="Untitled project")
    p.set_defaults(func=cmd_init)

    p = sub.add_parser("refresh", help="rebuild the auto index and run the health check")
    p.add_argument("kb")
    p.add_argument("--global", dest="global_file", help="global lessons file, to check G-ID references")
    p.add_argument("--dry-run", action="store_true", help="check only; don't write")
    p.set_defaults(func=cmd_refresh)

    p = sub.add_parser("save", help="refresh and record a revision")
    p.add_argument("kb")
    p.add_argument("--by", required=True, help='who is saving, e.g. "Alice (member)"')
    p.add_argument("--note", default="")
    p.add_argument("--global", dest="global_file")
    p.add_argument("--force", action="store_true", help="record a revision even without changes")
    p.set_defaults(func=cmd_save)

    p = sub.add_parser("merge", help="combine another copy into this knowledge base")
    p.add_argument("kb")
    p.add_argument("other")
    p.add_argument("--by", default="merge", help="who is merging")
    p.set_defaults(func=cmd_merge)

    p = sub.add_parser("status", help="last revision, unsaved changes and counts")
    p.add_argument("kb")
    p.set_defaults(func=cmd_status)

    p = sub.add_parser("convert", help="convert between a single file and a folder")
    p.add_argument("src")
    p.add_argument("dst")
    p.add_argument("--force", action="store_true")
    p.set_defaults(func=cmd_convert)

    p = sub.add_parser("next", help="print the next free ID")
    p.add_argument("kb")
    p.add_argument("prefix")
    p.set_defaults(func=cmd_next)

    p = sub.add_parser("find", help="search entries; with a single ID, list where it is referenced")
    p.add_argument("kb")
    p.add_argument("words", nargs="+")
    p.add_argument("--global", dest="global_file")
    p.set_defaults(func=cmd_find)

    p = sub.add_parser("lessons", help="list lessons for some tags, with how often each was applied")
    p.add_argument("kb")
    p.add_argument("--tags", help="comma-separated tags; omit to list all lessons")
    p.add_argument("--global", dest="global_file", help="also include the global lessons file")
    p.add_argument("--all", action="store_true", help="include obsolete lessons")
    p.set_defaults(func=cmd_lessons)

    p = sub.add_parser("graph", help="print a Mermaid dependency graph")
    p.add_argument("kb")
    p.add_argument("--entries", action="store_true", help="graph decisions, hypotheses and questions instead of aspects")
    p.add_argument("--aspect", help="only entries of this aspect and their direct neighbours")
    p.set_defaults(func=cmd_graph)

    p = sub.add_parser("brief", help="create or update the launch brief and fill its tables")
    p.add_argument("kb")
    p.set_defaults(func=cmd_brief)

    p = sub.add_parser("renumber", help="change an ID everywhere, or only in one part")
    p.add_argument("kb")
    p.add_argument("old")
    p.add_argument("new", nargs="?")
    p.add_argument("--only", help="part name, e.g. aspects/A-04-brand.md, to fix one of two duplicates")
    p.set_defaults(func=cmd_renumber)

    p = sub.add_parser("promote", help="copy proven Global lessons into the global lessons file")
    p.add_argument("kb")
    p.add_argument("--global", dest="global_file", required=True)
    p.add_argument("--project", help="project name (defaults to the title of the index)")
    p.add_argument("--include-unproven", action="store_true")
    p.set_defaults(func=cmd_promote)

    args = ap.parse_args()
    sys.exit(args.func(args))


if __name__ == "__main__":
    main()
