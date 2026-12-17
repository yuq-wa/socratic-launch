#!/usr/bin/env python3
"""socratic-launch project knowledge base tool (Python standard library only).

Usage:
  kb.py init     <kb> --name "Project name"          create the skeleton (adds missing files only)
  kb.py refresh  <kb> [--global FILE] [--dry-run]    rebuild the auto index in INDEX.md and run the health check
  kb.py next     <kb> <A|D|H|Q|B|L>                  print the next free ID
  kb.py find     <kb> words... [--global FILE]       search; with a single ID, list its fields and references
  kb.py lessons  <kb> [--tags a,b] [--global FILE]   list lessons for some tags, with how often each was applied
  kb.py graph    <kb> [--entries] [--aspect A-03]    print a Mermaid dependency graph
  kb.py brief    <kb>                                create/update launch-brief.md and fill its tables
  kb.py renumber <kb> OLD [NEW] [--only FILE]        change an ID everywhere, or in one file
  kb.py promote  <kb> --global FILE [--project NAME] copy proven Global lessons into the global lessons file

Format: see references/kb-format.md. Field names and keywords are case-insensitive.
refresh exits with 1 on errors.
"""

import argparse
import datetime as dt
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

AUTO_START = "<!-- AUTO:START"
AUTO_END = "<!-- AUTO:END"

ID_PATTERN = r"(?:[DHQBLG]-\d{3,}|A-\d{2,})"
REF_RE = re.compile(r"(?<![A-Za-z0-9_-])(" + ID_PATTERN + r")(?![0-9])")
FULL_ID_RE = re.compile(r"^" + ID_PATTERN + r"$")
HEADING_RE = re.compile(r"^(#{1,6})\s+(.*?)\s*#*\s*$")
ID_HEAD_RE = re.compile(r"^(" + ID_PATTERN + r")(?![0-9])\s*[:]?\s*(.*)$")
FIELD_RE = re.compile(r"^\s*[-*]\s*([^:\s`][^:`]{0,19}?)\s*:\s*(.*?)\s*$")
INLINE_CODE_RE = re.compile(r"`[^`]*`")
FENCE_RE = re.compile(r"^\s*(```|~~~)")
DATE_RE = re.compile(r"(\d{4})-(\d{1,2})-(\d{1,2})")

KIND_NAMES = {"A": "Aspects", "D": "Decisions", "H": "Hypotheses", "Q": "Open questions",
              "B": "Bad branches", "L": "Lessons", "G": "Global lessons"}
KIND_SINGULAR = {"A": "aspect", "D": "decision", "H": "hypothesis", "Q": "open question",
                 "B": "bad branch", "L": "lesson", "G": "global lesson"}
KIND_ORDER = ["A", "D", "H", "Q", "B", "L", "G"]

# ---------------------------------------------------------------- vocabulary

FIELDS = ["Status", "Rationale", "Alternatives", "Reversibility", "Revisit when", "Depends on", "Source",
          "Confidence", "Lesson", "Tags", "Stakes", "Certainty", "Validation", "Deadline", "If falsified",
          "Evidence", "Blocking", "Owner", "Due", "Type", "Found in", "Reason", "Impact", "Trigger", "Rule",
          "Scope", "Track", "Risk", "Projects", "Origin"]
FIELD_ALIASES = {f.lower(): f for f in FIELDS}
FIELD_ALIASES.update({
    "depends": "Depends on", "dependencies": "Depends on", "deps": "Depends on", "tag": "Tags",
    "lessons": "Lesson", "lessons applied": "Lesson", "how to validate": "Validation",
    "owner / when": "Owner", "owner/when": "Owner", "revisit": "Revisit when", "due date": "Due",
})

STATUSES = {
    "A": ["Not started", "In progress", "Done", "Skipped", "Merged"],
    "D": ["Decided", "Needs review", "Void"],
    "H": ["Untested", "Confirmed", "Falsified"],
    "Q": ["Open", "Resolved", "Parked"],
    "B": ["Pruned", "Suspected"],
    "L": ["Active", "Obsolete"],
    "G": ["Active", "Obsolete"],
}
DEFAULT_STATUS = {"L": "Active", "G": "Active"}
DEAD = {"Void", "Falsified", "Pruned", "Obsolete"}
REQUIRED_FIELDS = {
    "D": ["Rationale", "Reversibility"],
    "H": ["Validation", "Stakes", "Certainty"],
    "Q": ["Blocking"],
    "B": ["Reason"],  # the lesson link has its own check
    "L": ["Trigger", "Rule"],
}
US_HEADERS = {"us", "ours", "we"}
LEVEL_RANK = {"High": 0, "Medium": 1, "Low": 2, None: 3}


def canon_field(key):
    k = key.strip()
    return FIELD_ALIASES.get(k.lower(), k)


def canon_status(raw, kind):
    """Map a written status to its canonical English keyword, or None if unrecognised."""
    r = raw.strip()
    low = r.lower()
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
    if not low:
        return None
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
    low = (value or "").strip().lower()
    return low.startswith("global")


def split_list(raw):
    return [t.strip() for t in re.split(r"[,;]", raw or "") if t.strip()]


def norm_text(s):
    return re.sub(r"[\W_]+", "", (s or "").lower())


# ---------------------------------------------------------------- parsing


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

    def where(self):
        return f"{self.rel}:{self.line}"


class KB:
    def __init__(self, root, global_file=None):
        self.root = Path(root)
        self.global_file = Path(global_file).expanduser() if global_file else None
        self.global_loaded = False
        self.items = {}  # id -> Item (first definition)
        self.defs = defaultdict(list)  # id -> [Item]
        self.refs = []  # (id, rel, line, owner_id)

    def md_files(self):
        for p in sorted(self.root.rglob("*.md")):
            rel = p.relative_to(self.root)
            if any(part.startswith(("_", ".")) for part in rel.parts):
                continue
            yield p, rel.as_posix()

    def load(self):
        if not self.root.is_dir():
            sys.exit(f"Knowledge base folder not found: {self.root}")
        for path, rel in self.md_files():
            self._parse(path, rel)
        if self.global_file is not None and self.global_file.exists():
            self._parse(self.global_file, "global:" + self.global_file.name)
            self.global_loaded = True
        return self

    def _parse(self, path, rel):
        lines = clean_lines(path.read_text(encoding="utf-8", errors="replace"))
        section = None
        file_aspect = None
        current = None
        collecting = False
        for no, line in enumerate(lines, 1):
            m = HEADING_RE.match(line)
            if m:
                level, text = len(m.group(1)), strip_inline_code(m.group(2))
                hm = ID_HEAD_RE.match(text)
                if hm:
                    iid, title = hm.group(1), hm.group(2).strip()
                    is_aspect = iid.startswith("A-")
                    if (is_aspect and level == 1) or (not is_aspect and level >= 2):
                        item = Item(iid, title, level, rel, no, section, file_aspect)
                        if is_aspect:
                            file_aspect = iid
                            item.aspect = iid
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
                    section = None
                elif level == 2:
                    section = text
                for r in REF_RE.findall(text):
                    self.refs.append((r, rel, no, None))
                continue

            fm = FIELD_RE.match(line) if (current is not None and collecting) else None
            if fm:
                value = fm.group(2).replace("`", "")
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

    def referrers(self, iid):
        return [(rel, no, owner) for (r, rel, no, owner) in self.refs if r == iid and owner != iid]

    def applied_count(self, iid):
        """How often a lesson is cited in aspect files (mostly `Lessons` fields), i.e. actually applied."""
        return sum(1 for (rel, _, owner) in self.referrers(iid) if rel.startswith("aspects/"))

    def aspect_order(self, aspect_id):
        try:
            return int(aspect_id.split("-")[1])
        except (AttributeError, IndexError, ValueError):
            return 999


def strip_inline_code(s):
    return INLINE_CODE_RE.sub("", s)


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
            rest = s[len(AUTO_START):].strip()
            if rest.split(" ")[0] == name:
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
    path = kb.root / "benchmark.md"
    if not path.exists():
        return None
    lines = clean_lines(path.read_text(encoding="utf-8", errors="replace"))
    result = {"full": 0, "partial": 0, "missing": 0, "na": 0, "missing_dims": [], "partial_dims": []}
    found = False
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


CERTAINTY_RANK = {"Low": 0, "Medium": 1, "High": 2, None: 1}


def hypothesis_key(h):
    """Highest stakes first, then lowest certainty (unknown certainty counts as medium)."""
    return (LEVEL_RANK[canon_level(h.f("Stakes"))], CERTAINTY_RANK[canon_level(h.f("Certainty"))], h.id)


def run_checks(kb, today=None):
    today = today or dt.date.today()
    errors, warns, infos = [], [], []
    project_items = [it for it in kb.items.values() if not it.rel.startswith("global:")]

    for iid, defs in sorted(kb.defs.items()):
        if len(defs) > 1:
            errors.append(f"Duplicate ID {iid}: " + ", ".join(d.where() for d in defs)
                          + " (fix with kb.py renumber … --only <file>)")

    broken = defaultdict(list)
    for r, rel, no, _ in kb.refs:
        if r not in kb.items and not (r.startswith("G-") and not kb.global_loaded):
            broken[r].append(f"{rel}:{no}")
    for r, locs in sorted(broken.items()):
        more = f" and {len(locs) - 3} more" if len(locs) > 3 else ""
        errors.append(f"Broken reference: {r} is not defined; referenced at " + ", ".join(locs[:3]) + more)

    missing = defaultdict(list)
    for it in sorted(project_items, key=lambda x: x.id):
        raw = it.raw_status
        if not raw and it.kind not in DEFAULT_STATUS:
            warns.append(f"{it.id} has no Status ({it.where()})")
        elif raw and it.status is None:
            warns.append(f"{it.id} has an unrecognised status \"{raw}\" (expected: {' / '.join(STATUSES[it.kind])})")
        if it.kind == "B" or not it.is_dead():
            for f in REQUIRED_FIELDS.get(it.kind, []):
                if not it.f(f):
                    missing[(it.kind, f)].append(it.id)
    for (kind, f), ids in sorted(missing.items()):
        warns.append(f"{plural(len(ids), kind)} missing \"{f}\": {id_list(ids)}")

    # live entries that depend on void / falsified / pruned ones
    for it in project_items:
        if it.kind not in "DHQ" or it.is_dead() or it.status in ("Needs review", "Resolved", "Parked"):
            continue
        for dep in it.field_refs("Depends on"):
            t = kb.items.get(dep)
            if t is not None and t.is_dead():
                warns.append(f"{it.id} depends on {dep} ({t.status or 'bad branch'}); set it to \"Needs review\" or void it")

    # falsified hypotheses / pruned bad branches whose affected decisions are still "Decided"
    for it in project_items:
        targets = []
        if it.kind == "H" and it.status == "Falsified":
            targets = it.field_refs("If falsified")
        elif it.kind == "B" and it.status == "Pruned":
            targets = it.field_refs("Impact")
        for t_id in targets:
            t = kb.items.get(t_id)
            if t is not None and t.kind == "D" and t.status == "Decided":
                warns.append(f"{it.id} is {it.status.lower()}, but the affected {t_id} is still \"Decided\"; review it")

    for b in kb.of_kind("B"):
        if not [x for x in b.field_refs("Lesson") if x[0] in "LG"]:
            warns.append(f"{b.id} has no matching lesson (L), so it may be repeated")

    # decisions: depth by reversibility
    no_revisit = []
    for d in kb.of_kind("D"):
        if d.is_dead():
            continue
        rev = canon_reversibility(d.f("Reversibility"))
        if d.f("Reversibility") and rev is None:
            warns.append(f"{d.id} has an unrecognised Reversibility \"{d.f('Reversibility')}\" (expected Hard / Easy)")
        if rev == "Hard" and canon_level(d.f("Confidence")) == "Low":
            warns.append(f"{d.id} is hard to reverse but made with low confidence; test it first (add an H) or confirm the risk with the user")
        if rev == "Hard" and d.f("Source").lower().startswith("adopted"):
            warns.append(f"{d.id} is hard to reverse but was adopted from a proposal without an explicit choice; ask the user to choose")
        if rev == "Easy" and not d.f("Revisit when"):
            no_revisit.append(d.id)
    if no_revisit:
        infos.append(f"{plural(len(no_revisit), 'D')} easy to reverse with no \"Revisit when\": {id_list(no_revisit)}")

    # hypotheses: priority, deadlines, evidence
    no_evidence = []
    for h in kb.of_kind("H"):
        if h.status == "Untested":
            deadline = parse_date(h.f("Deadline"))
            if deadline and deadline < today:
                warns.append(f"{h.id} is overdue: deadline {deadline.isoformat()} has passed and it is still untested")
            if (canon_level(h.f("Stakes")) == "High" and canon_level(h.f("Certainty")) == "Low"
                    and not deadline):
                warns.append(f"{h.id} is high-stakes and low-certainty but has no deadline; agree when it will be tested")
        elif h.status in ("Confirmed", "Falsified") and not h.f("Evidence"):
            no_evidence.append(h.id)
    if no_evidence:
        infos.append(f"{plural(len(no_evidence), 'H')} settled without \"Evidence\": {id_list(no_evidence)}")

    for q in kb.of_kind("Q"):
        due = parse_date(q.f("Due"))
        if q.status == "Open" and due and due < today:
            warns.append(f"{q.id} is overdue: due {due.isoformat()} and still open")

    # aspects
    framework = kb.root / "framework.md"
    fw_refs = {r for r, rel, _, _ in kb.refs if rel == "framework.md"}
    for a in kb.of_kind("A"):
        if framework.exists() and a.id not in fw_refs:
            warns.append(f"{a.id} is missing from the aspect tree in framework.md")
        if a.status == "Done":
            blocking = [q.id for q in kb.of_kind("Q")
                        if q.aspect == a.id and q.status == "Open" and is_yes(q.f("Blocking"))]
            if blocking:
                warns.append(f"{a.id} is marked Done but still has blocking open questions: {', '.join(blocking)}")

    # lessons never applied (only meaningful once some aspects are done)
    done = {a.id for a in kb.of_kind("A") if a.status == "Done"}
    if len(done) >= 2:
        unused = [l.id for l in kb.of_kind("L") if l.status == "Active" and kb.applied_count(l.id) == 0]
        if unused:
            infos.append(f"{plural(len(unused), 'L')} never applied so far (is the trigger too vague?): {id_list(unused)}")

    # merge candidates (finished aspects only) and over-deep nesting
    by_section = defaultdict(list)
    for it in project_items:
        if it.kind in "DHQ" and not it.is_dead():
            by_section[(it.rel, it.section)].append(it)
            if it.level >= 4:
                infos.append(f"{it.id} sits under a level-{it.level} heading; nested too deeply, consider merging upward ({it.where()})")
    for (rel, section), its in sorted(by_section.items(), key=lambda kv: (kv[0][0], kv[0][1] or "")):
        if len(its) == 1 and its[0].aspect in done and section and not kb.referrers(its[0].id):
            infos.append(f"Topic \"{section}\" holds only {its[0].id} and nothing references it; consider folding it into a neighbouring topic ({rel})")

    untagged = [it.id for it in project_items if it.kind in "DHQL" and not it.is_dead() and not it.tags()]
    if untagged:
        infos.append(f"{len(untagged)} {'entry has' if len(untagged) == 1 else 'entries have'} no tags, "
                     f"so lookups and lesson matching miss {'it' if len(untagged) == 1 else 'them'}: {id_list(untagged, 10)}")

    return errors, warns, infos


# ---------------------------------------------------------------- rendering helpers


def esc(s):
    return (s or "").replace("|", "\\|").replace("\n", " ")


def short(s, n=70):
    s = (s or "").strip()
    return s if len(s) <= n else s[: n - 1] + "…"


def link(rel, line=None):
    label = f"{rel}:{line}" if line else rel
    return f"[{label}]({rel})"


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
            "```",
            "",
            "_Rectangles are main-line aspects, rounded boxes are branches; arrows point from an aspect to the ones that depend on it._"]
    return "\n".join(out)


def entry_graph(kb, aspect=None):
    live = [it for it in kb.items.values() if it.kind in "DHQ" and not it.rel.startswith("global:")]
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
        label = f"{mermaid_label(it.id + ' ' + short(it.title, 32))}"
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


def hypotheses_table(hs, with_location=True):
    head = "| ID | Hypothesis | Stakes | Certainty | Validation | Owner | Deadline | If falsified |"
    sep = "|---|---|---|---|---|---|---|---|"
    if with_location:
        head = head[:-1] + " Location |"
        sep += "---|"
    rows = [head, sep]
    for h in sorted(hs, key=hypothesis_key):
        row = (f"| {h.id} | {esc(h.title)} | {canon_level(h.f('Stakes')) or '—'} | {canon_level(h.f('Certainty')) or '—'} | "
               f"{esc(short(h.f('Validation'), 60)) or '—'} | {esc(h.f('Owner')) or '—'} | {esc(h.f('Deadline')) or '—'} | "
               f"{esc(short(h.f('If falsified'), 40)) or '—'} |")
        if with_location:
            row += f" {link(h.rel, h.line)} |"
        rows.append(row)
    return "\n".join(rows)


# ---------------------------------------------------------------- INDEX generation


def build_auto(kb, errors, warns, infos, cov, today=None):
    today = today or dt.date.today()
    now = dt.datetime.now().strftime("%Y-%m-%d %H:%M")
    out = [f"{AUTO_START} index - generated by kb.py refresh, do not edit by hand -->", "", "## Auto index", "",
           f"_Updated {now}_", ""]

    out += ["### Health check", "", f"❌ Errors {len(errors)} | ⚠️ Warnings {len(warns)} | 💡 Suggestions {len(infos)}", ""]
    for mark, msgs in (("❌", errors), ("⚠️", warns), ("💡", infos)):
        for msg in msgs[:30]:
            out.append(f"- {mark} {msg}")
        if len(msgs) > 30:
            out.append(f"- {mark} …and {len(msgs) - 30} more; run refresh to see them all")
    out.append("")

    aspects = sorted(kb.of_kind("A"), key=lambda a: a.id)
    if aspects:
        out += ["### Aspect progress", "",
                "| Aspect | Status | Track | Risk | Owner | Decisions | Hypotheses (untested) | Open questions (blocking) | File |",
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
                f"{esc(a.f('Owner')) or '—'} | {d} | {len(h)} ({h_open}) | {len(q)} ({q_block}) | {link(a.rel)} |"
            )
        out.append("")
        out += ["### Dependency graph", "", aspect_graph(kb), ""]

    todo = []
    for it in sorted(kb.items.values(), key=lambda x: x.id):
        if it.rel.startswith("global:"):
            continue
        due = parse_date(it.f("Due")) if it.kind == "Q" else parse_date(it.f("Deadline")) if it.kind == "H" else None
        overdue = bool(due and due < today)
        if it.kind == "Q" and it.status == "Open" and (is_yes(it.f("Blocking")) or overdue):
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
                       f"{due.isoformat() if due else '—'} | {link(it.rel, it.line)} |")
        out.append("")

    untested = [h for h in kb.of_kind("H") if h.status == "Untested"]
    if untested:
        out += ["### Hypotheses by priority", "", "_Highest stakes and lowest certainty first._", "",
                hypotheses_table(untested), ""]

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
                       f"{l.shown_status()} | {link(l.rel, l.line)} |")
        for g in globals_:
            if kb.applied_count(g.id):
                out.append(f"| {g.id} | {esc(g.title)} | Global ({len(split_list(g.f('Projects')))} projects) | "
                           f"{kb.applied_count(g.id)} | {g.shown_status()} | global lessons file |")
        out.append("")

    out += ["### All entries", ""]
    columns = {
        "D": ("| ID | Title | Status | Reversibility | Tags | Location |",
              lambda it: f"| {it.id} | {esc(it.title)} | {esc(it.shown_status())} | "
                         f"{canon_reversibility(it.f('Reversibility')) or '—'} | {esc(', '.join(it.tags()))} | {link(it.rel, it.line)} |"),
    }
    default = ("| ID | Title | Status | Tags | Location |",
               lambda it: f"| {it.id} | {esc(it.title)} | {esc(it.shown_status())} | {esc(', '.join(it.tags()))} | {link(it.rel, it.line)} |")
    for kind in "DHQB":
        its = sorted(kb.of_kind(kind), key=lambda x: x.id)
        if not its:
            continue
        head, row = columns.get(kind, default)
        out += [f"#### {KIND_NAMES[kind]} ({len(its)})", "", head, "|" + "---|" * (head.count("|") - 1)]
        out += [row(it) for it in its]
        out.append("")

    tag_map = defaultdict(list)
    for it in kb.items.values():
        if it.rel.startswith("global:"):
            continue
        for t in it.tags():
            tag_map[t].append(it.id)
    if tag_map:
        out += ["### Tags", ""]
        for t in sorted(tag_map, key=str.lower):
            out.append(f"- **{esc(t)}**: {', '.join(sorted(tag_map[t]))}")
        out.append("")

    out.append(f"{AUTO_END} index -->")
    return "\n".join(out)


def write_index(kb, auto):
    path = kb.root / "INDEX.md"
    text = path.read_text(encoding="utf-8") if path.exists() else "# Project knowledge base\n\n"
    text, found = replace_block(text, "index", auto, fallback_first=True)
    if not found:
        text = text.rstrip("\n") + "\n\n" + auto + "\n"
    path.write_text(text, encoding="utf-8")


def project_name(kb):
    path = kb.root / "INDEX.md"
    if path.exists():
        for line in path.read_text(encoding="utf-8", errors="replace").split("\n"):
            if line.startswith("# "):
                return line[2:].split(" · ")[0].strip()
    return "Project"


# ---------------------------------------------------------------- commands


def cmd_init(args):
    root = Path(args.kb)
    today = dt.date.today().isoformat()
    existed = (root / "INDEX.md").exists()
    created = []
    for src in sorted(TEMPLATE_DIR.rglob("*")):
        dst = root / src.relative_to(TEMPLATE_DIR)
        if src.is_dir():
            dst.mkdir(parents=True, exist_ok=True)
            continue
        if dst.exists():
            continue
        dst.parent.mkdir(parents=True, exist_ok=True)
        text = src.read_text(encoding="utf-8").replace("{{PROJECT}}", args.name).replace("{{DATE}}", today)
        dst.write_text(text, encoding="utf-8")
        created.append(dst.relative_to(root).as_posix())
    if existed:
        print(f"A knowledge base already exists at {root} (follow the resume steps).")
    print("Created: " + ", ".join(created) if created else "Nothing to add.")
    return 0


def cmd_refresh(args):
    kb = KB(args.kb, args.global_file).load()
    errors, warns, infos = run_checks(kb)
    cov = coverage(kb)
    if not args.dry_run:
        write_index(kb, build_auto(kb, errors, warns, infos, cov))

    counts = Counter(it.kind for it in kb.items.values())
    print("Entries: " + " | ".join(f"{KIND_NAMES[k]} {counts.get(k, 0)}" for k in KIND_ORDER if k != "G" or kb.global_loaded))
    if cov is not None and cov.get("rate") is not None:
        print(f"Benchmark coverage: {cov['rate']:.0%} (✅ {cov['full']} ◐ {cov['partial']} ❌ {cov['missing']} ➖ {cov['na']})")
    print(f"Health check: ❌ {len(errors)} | ⚠️ {len(warns)} | 💡 {len(infos)}")
    for mark, msgs in (("❌", errors), ("⚠️", warns), ("💡", infos)):
        for msg in msgs:
            print(f"  {mark} {msg}")
    print("(not written: --dry-run)" if args.dry_run else f"Updated {kb.root / 'INDEX.md'}")
    return 1 if errors else 0


def next_free(kb, prefix):
    fmt = (lambda n: f"{prefix}-{n:02d}") if prefix == "A" else (lambda n: f"{prefix}-{n:03d}")
    defined = [int(i.split("-")[1]) for i in kb.defs if i.startswith(prefix + "-")]
    # skip numbers that are referenced but undefined, so a new entry never silently "fixes" a broken reference
    referenced = {r for r, *_ in kb.refs}
    n = max(defined, default=0) + 1
    while fmt(n) in referenced:
        n += 1
    return fmt(n)


def cmd_next(args):
    prefix = args.prefix.upper()
    if prefix not in KIND_NAMES or prefix == "G":
        sys.exit("Prefix must be one of A, D, H, Q, B, L (global G-IDs are assigned by promote)")
    print(next_free(KB(args.kb).load(), prefix))
    return 0


def cmd_find(args):
    kb = KB(args.kb, args.global_file).load()
    words = [w.lower() for w in args.words]

    if len(args.words) == 1 and FULL_ID_RE.match(args.words[0].upper()):
        iid = args.words[0].upper()
        it = kb.items.get(iid)
        if it is None:
            print(f"{iid} is not defined.")
        else:
            print(f"{it.id} {it.title}  —  {it.where()}")
            for k, v in it.fields.items():
                print(f"  {k}: {v}")
            if it.kind in "LG":
                print(f"  (applied {kb.applied_count(iid)} time(s))")
        refs = kb.referrers(iid)
        if refs:
            print(f"\nReferenced in {len(refs)} place(s):")
            for rel, no, owner in refs:
                who = owner or "text"
                status = f" ({kb.items[owner].shown_status()})" if owner in kb.items else ""
                print(f"  {rel}:{no}  {who}{status}")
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
        print(f"{it.id} [{it.shown_status()}] {it.title}  —  {it.where()}{tags}")
    if hits:
        return 0

    print("No matching entries; searching the full text instead:")
    shown = 0
    for path, rel in kb.md_files():
        for no, line in enumerate(clean_lines(path.read_text(encoding="utf-8", errors="replace")), 1):
            if line.strip() and all(w in line.lower() for w in words):
                print(f"  {rel}:{no}  {line.strip()[:100]}")
                shown += 1
                if shown >= 30:
                    return 0
    if not shown:
        print("  Nothing found.")
    return 0


def cmd_lessons(args):
    kb = KB(args.kb, args.global_file).load()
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
    kb = KB(args.kb).load()
    if args.entries or args.aspect:
        print(entry_graph(kb, args.aspect.upper() if args.aspect else None))
    else:
        g = aspect_graph(kb)
        print(g if g else "No aspects yet.")
    return 0


def cmd_brief(args):
    kb = KB(args.kb).load()
    path = kb.root / "launch-brief.md"
    created = False
    if not path.exists():
        text = BRIEF_TEMPLATE.read_text(encoding="utf-8")
        text = text.replace("{{PROJECT}}", project_name(kb)).replace("{{DATE}}", dt.date.today().isoformat())
        created = True
    else:
        text = path.read_text(encoding="utf-8")

    aspects = {a.id: a for a in kb.of_kind("A")}

    def aspect_name(it):
        a = aspects.get(it.aspect)
        return f"{a.id} {a.title}" if a else (it.aspect or "—")

    decisions = sorted([d for d in kb.of_kind("D") if d.status in ("Decided", "Needs review")],
                       key=lambda d: (kb.aspect_order(d.aspect), d.id))
    rows = ["| ID | Decision | Rationale | Reversibility | Confidence | Aspect |", "|---|---|---|---|---|---|"]
    for d in decisions:
        flag = " ⚠️ needs review" if d.status == "Needs review" else ""
        rows.append(f"| {d.id} | {esc(d.title)}{flag} | {esc(short(d.f('Rationale'), 80)) or '—'} | "
                    f"{canon_reversibility(d.f('Reversibility')) or '—'} | {canon_level(d.f('Confidence')) or '—'} | {esc(aspect_name(d))} |")
    dec = "\n".join(rows) if decisions else "_No decisions yet._"

    untested = [h for h in kb.of_kind("H") if h.status == "Untested"]
    hyp = hypotheses_table(untested, with_location=False) if untested else "_No untested hypotheses._"

    questions = sorted([q for q in kb.of_kind("Q") if q.status == "Open"],
                       key=lambda q: (not is_yes(q.f("Blocking")), q.id))
    rows = ["| ID | Question | Blocking | Owner | Due |", "|---|---|---|---|---|"]
    for q in questions:
        rows.append(f"| {q.id} | {esc(q.title)} | {'Yes' if is_yes(q.f('Blocking')) else 'No'} | "
                    f"{esc(q.f('Owner')) or '—'} | {esc(q.f('Due')) or '—'} |")
    que = "\n".join(rows) if questions else "_No open questions._"

    for name, title, body in (("decisions", "Key decisions", dec), ("hypotheses", "Hypotheses to validate", hyp),
                              ("questions", "Open questions", que)):
        block = f"{AUTO_START} {name} - generated by kb.py brief -->\n{body}\n{AUTO_END} {name} -->"
        text, found = replace_block(text, name, block)
        if not found:
            text = text.rstrip("\n") + f"\n\n## {title}\n\n{block}\n"
            print(f"Note: the {name} block was missing, so it was added at the end of launch-brief.md.")
    path.write_text(text, encoding="utf-8")
    print(f"{'Created' if created else 'Updated'} {path}: {len(decisions)} decisions, {len(untested)} untested hypotheses, "
          f"{len(questions)} open questions. Fill in the other sections from the Launch aspect.")
    return 0


def cmd_renumber(args):
    kb = KB(args.kb).load()
    old = args.old.upper()
    if not FULL_ID_RE.match(old):
        sys.exit(f"{old} is not a valid ID")
    prefix = old.split("-")[0]
    new = args.new.upper() if args.new else next_free(kb, prefix)
    if not FULL_ID_RE.match(new) or new.split("-")[0] != prefix:
        sys.exit(f"{new} must be an ID with the same prefix as {old}")
    if new in kb.defs or any(r == new for r, *_ in kb.refs):
        sys.exit(f"{new} is already used; pick another or leave it out to get the next free one")

    pattern = re.compile(r"(?<![A-Za-z0-9_-])" + re.escape(old) + r"(?![0-9])")
    if args.only:
        target = kb.root / args.only
        if not target.exists():
            sys.exit(f"Not found: {target}")
        files = [(target, Path(args.only).as_posix())]
    else:
        files = list(kb.md_files())
    total = 0
    for path, rel in files:
        text = path.read_text(encoding="utf-8")
        text2, n = pattern.subn(new, text)
        if n:
            path.write_text(text2, encoding="utf-8")
            print(f"  {rel}: {n} replaced")
            total += n
    print(f"{old} → {new}: {total} replacement(s).")
    if args.only:
        others = sorted({rel for r, rel, *_ in kb.refs if r == old and rel != Path(args.only).as_posix()})
        if others:
            print("Other files still mention " + old + " (check whether they meant the renumbered entry): " + ", ".join(others))
    print("Run refresh next.")
    return 0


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


def cmd_promote(args):
    kb = KB(args.kb).load()
    gpath = Path(args.global_file).expanduser()
    name = args.project or project_name(kb)
    gpath.parent.mkdir(parents=True, exist_ok=True)
    if not gpath.exists():
        gpath.write_text("# Global lessons (socratic-launch)\n\n"
                         "> Lessons that carry across projects. Written by `kb.py promote`; a lesson seen in two or more\n"
                         "> projects is proven. Format: see references/kb-format.md in the skill.\n", encoding="utf-8")

    gkb = KB(kb.root, gpath)
    gkb._parse(gpath, "global:" + gpath.name)
    existing = [g for g in gkb.items.values() if g.kind == "G"]
    by_title = {norm_text(g.title): g for g in existing}
    by_rule = {norm_text(g.f("Rule")): g for g in existing if g.f("Rule")}
    numbers = [int(g.id.split("-")[1]) for g in existing]
    next_n = max(numbers, default=0) + 1

    lines = gpath.read_text(encoding="utf-8").split("\n")
    added, updated, already, skipped = [], [], [], []
    appended, pending, added_titles = [], [], set()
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
    for heading_idx, value in sorted(pending, reverse=True):  # bottom-up so insertions don't shift later targets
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

    p = sub.add_parser("init", help="create the knowledge base skeleton (adds missing files only)")
    p.add_argument("kb")
    p.add_argument("--name", default="Untitled project")
    p.set_defaults(func=cmd_init)

    p = sub.add_parser("refresh", help="rebuild the auto index in INDEX.md and run the health check")
    p.add_argument("kb")
    p.add_argument("--global", dest="global_file", help="global lessons file, to check G-ID references")
    p.add_argument("--dry-run", action="store_true", help="check only; don't write INDEX.md")
    p.set_defaults(func=cmd_refresh)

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

    p = sub.add_parser("brief", help="create or update launch-brief.md and fill its tables")
    p.add_argument("kb")
    p.set_defaults(func=cmd_brief)

    p = sub.add_parser("renumber", help="change an ID everywhere, or only in one file")
    p.add_argument("kb")
    p.add_argument("old")
    p.add_argument("new", nargs="?")
    p.add_argument("--only", help="file (relative to the kb folder) to change, e.g. to fix one of two duplicates")
    p.set_defaults(func=cmd_renumber)

    p = sub.add_parser("promote", help="copy proven Global lessons into the global lessons file")
    p.add_argument("kb")
    p.add_argument("--global", dest="global_file", required=True)
    p.add_argument("--project", help="project name (defaults to the title of INDEX.md)")
    p.add_argument("--include-unproven", action="store_true")
    p.set_defaults(func=cmd_promote)

    args = ap.parse_args()
    sys.exit(args.func(args))


if __name__ == "__main__":
    main()
