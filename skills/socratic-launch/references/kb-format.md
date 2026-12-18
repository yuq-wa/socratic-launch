# Knowledge base format

`kb.py` parses the knowledge base using the format below. It is forgiving about formatting (see "Hand edits"), but entries it can't recognize are left out of the index and the health check.

## One file or a folder

The same content can live in either form; `kb.py convert <src> <dst>` switches between them without losing anything.

**Single file** (`project-kb.md`, the default). It starts with an identifying header, then each part follows a `<!-- part: name -->` marker:

```markdown
<!-- socratic-launch knowledge base · format 2 · https://github.com/yuq-wa/socratic-launch -->
> This file is a socratic-launch project knowledge base. To continue in any Claude chat or project, …

<!-- part: INDEX.md -->
# Lunch app · Project knowledge base
…
<!-- part: principles.md -->
…
<!-- part: aspects/A-01-scope.md -->
# A-01 Scope
…
<!-- part: revisions.md -->
# Revision log
…
```

**Folder** (for example `docs/kb/` in a code repository): each part is a file with the same name.

| Part | Holds |
|---|---|
| `INDEX.md` | Progress (owner, team, size, phase, next step), main-line summary, and the auto index |
| `principles.md` | P entries |
| `framework.md` | Domain overview, aspect tree, structure change log |
| `benchmark.md` | Benchmark subjects, coverage matrix, findings |
| `sources.md` | S entries |
| `aspects/A-01-<short-name>.md` | One per aspect: its D, H and Q entries |
| `lessons-learned.md` | L entries and B entries |
| `reviews.md` | Review log |
| `launch-brief.md` | Added in phase 4 by `kb.py brief` |
| `revisions.md` | Revision log, written by `save` and `merge` only |

## IDs

| Prefix | Meaning | Defined in | Heading |
|---|---|---|---|
| `A-01` | Aspect | Level-1 heading of its aspect part | `# A-03 MVP scope` |
| `P-01` | Principle | principles | `### P-01 Ship the MVP within 8 weeks` |
| `D-001` | Decision | Its aspect | `### D-007 MVP supports WeChat login only` |
| `H-001` | Hypothesis | Its aspect | `### H-003 Target users mostly live inside WeChat` |
| `Q-001` | Open question (or fork) | Its aspect (cross-aspect ones in the most relevant one) | `### Q-012 Add phone-number login in v2?` |
| `B-001` | Bad branch | lessons-learned, "Bad-branch register" | `### B-002 Designed for multi-tenancy from day one` |
| `L-001` | Lesson | lessons-learned, "Lessons" | `### L-002 What a benchmark does is not what we need` |
| `S-001` | Source | sources | `### S-004 Food delivery market report 2026` |
| `G-001` | Global lesson | `~/.socratic-launch/global-lessons.md` (written by `kb.py promote`) | `### G-004 …` |

- IDs only go up and are never reused. Keep entries that are dropped and change their status instead of deleting them: history is searchable too.
- Get IDs with `kb.py next <kb> <prefix>`. To change an ID, use `kb.py renumber`.
- Refer to entries by writing the ID (for example `Depends on: D-003, H-001`). The tool finds every ID in the text and checks that each one is defined. G-IDs are only checked when `refresh` is given `--global`.
- Fenced code blocks, inline code (anything in backticks), HTML comments and the generated `AUTO` blocks are not parsed. Put example IDs in one of these, or they will be treated as references.

## Entry format

The heading is `<ID> <one-line conclusion or question>`, followed immediately by a field list (`- Field: value`). Any free text can follow the field list (follow-up notes, background, links). Decisions, hypotheses and open questions normally use level-3 headings; at level 4 or deeper the health check flags them as nested too deeply.

Field names are case-insensitive. Levels (`High`, `Medium`, `Low`) can also be written `H`, `M`, `L`. Dates are written `YYYY-MM-DD` so the tool can spot overdue items. Who did something is written as a name, optionally with the role: `User Ken 2026-12-18`, `--by "Ken (member)"`.

### Decision D

```markdown
### D-007 MVP supports WeChat login only
- Status: Decided
- Rationale: 90% of target users use the product inside WeChat; skipping a separate account system saves about 2 weeks. Cost: overseas users can't sign in for now
- Alternatives: phone-number login (postponed, see Q-012); email login (not doing: target users don't use it)
- Reversibility: Easy
- Revisit when: more than 10% of sign-up attempts come from outside WeChat
- Depends on: D-002, H-003
- Principles: P-01, P-02
- Source: User Mia 2026-12-12
- Confidence: High
- Lessons: L-002
- Tags: login, accounts
```

- Status: `Decided` | `Proposed` (settled by a member but hard to reverse: waiting for the owner) | `Needs review` (something it depends on changed, or another copy changed it differently) | `Void`
- Reversibility: `Hard` (costly or impossible to undo: data model, platform, contracts, public commitments) | `Easy`
- Revisit when: the observable condition that would reopen the decision. Expected for Easy decisions.
- Principles: the principles the decision follows. Expected for every decision once principles exist; warned about for Hard ones.
- Source: `User <name> <date>` | `Doc <name>` (imported) | `Research S-004` | `Adopted proposal`
- Confidence: `High` | `Medium` | `Low`
- Lessons: lessons (L or G) that shaped this entry; this is how the tool counts which lessons are actually used.
- The health check warns about Hard decisions with Low confidence, and Hard decisions marked Decided whose source is "Adopted proposal".

### Hypothesis H

```markdown
### H-003 Target users mostly live inside WeChat
- Status: Untested
- Stakes: High
- Certainty: Low
- Validation: interview 10 seed users; check traffic sources in the existing official account
- Owner: Ken
- Deadline: 2027-01-15
- If falsified: D-007 needs review
- Evidence: 
- Tags: users, channels
```

- Status: `Untested` | `Confirmed` | `Falsified`
- Stakes: how much is lost if it's wrong. Certainty: how sure we are now. High stakes with low certainty are validated first; the index sorts hypotheses this way, and the health check warns when one has no deadline.
- Validation: the cheapest test that would settle it. Evidence: filled in when it's settled.
- Decisions listed under "If falsified" are flagged once the hypothesis is falsified. An Untested hypothesis past its deadline is flagged as overdue.

### Open question Q, and forks

```markdown
### Q-012 Bundle reference material in the skill, or search each time?
- Status: Open
- Fork: Yes
- Blocking: No
- Owner: Mia
- Due: 2027-01-10
- Tags: references

Option A, bundle (P-02: consistent answers, reviewed once): every session gives the same answer; material goes stale unless someone updates it.
Option B, search each time (P-01: fresh information): always current; answers vary between sessions and sources need checking.
```

- Status: `Open` | `Resolved → D-020` | `Parked`
- Blocking: `Yes` (the main line can't move until it's settled) | `No`
- Fork: `Yes` when two options are both defensible under the principles. Forks are decided by the owner; write both options with their costs and the principle each favours. `kb.py merge` also creates forks, tagged `merge`, when two copies changed the same entry differently.
- An Open question past its due date is flagged as overdue.

### Principle P

```markdown
### P-01 Ship the MVP within 8 weeks
- Why: funding review in February
- Priority: 1
- Set by: Mia 2026-12-18
```

- Status (optional): `Active` (default) | `Retired`
- Priority ranks principles against each other; when two principles pull in different directions, the higher one wins unless the owner says otherwise.

### Source S

```markdown
### S-004 Food delivery market report 2026
- Link: https://example.com/report
- Type: industry report
- Accessed: 2026-12-18
- Used for: market size, peak-hour demand
- Reliability: Medium
```

- Status (optional): `Active` (default) | `Outdated`
- Cite a source by ID wherever its facts are used ("Peak demand is 11:30–12:30 (S-004)"). Before searching again, check whether a registered source covers it. When a new search contradicts a registered source, record a Q rather than silently replacing the fact.

### Bad branch B

```markdown
### B-002 Designed for multi-tenancy from day one
- Status: Pruned
- Type: blind benchmarking, premature detail
- Found in: A-04 review, 2026-12-12
- Reason: every benchmark subject is a multi-tenant SaaS, so it was copied by default; but D-005 already settled that the MVP serves one customer
- Impact: D-015 void; D-016 needs review
- Lesson: L-002
```

- Status: `Pruned` | `Suspected` (looks like a bad branch; waiting for confirmation)
- If a decision listed under "Impact" is still Decided or Proposed, the health check flags it.

### Lesson L

```markdown
### L-002 What a benchmark does is not what we need
- Trigger: the main reason for a proposal is "competitors all do it"
- Rule: before adopting something from a benchmark, confirm which of our user scenarios or decisions it serves; if none, ask instead of carrying it over by default
- Source: B-002
- Scope: Global
- Tags: benchmark, architecture
```

- Status (optional): `Active` (default) | `Obsolete` (write "merged into L-xxx" in the text when consolidating)
- Scope: `Project` | `Global`
- Applied count: how many decisions, hypotheses and questions cite the lesson (mostly in their `Lessons` field). Shown in the index; lessons never applied once two aspects are done are flagged.

### Global lesson G (in `~/.socratic-launch/global-lessons.md`)

```markdown
### G-004 What a benchmark does is not what we need
- Trigger: the main reason for a proposal is "competitors all do it"
- Rule: before adopting something from a benchmark, confirm which of our scenarios or decisions it serves
- Projects: Lunch delivery, Team wiki
- Origin: Lunch delivery L-002
- Tags: benchmark, architecture
```

- `kb.py promote` writes these; when a lesson with the same title or rule is already there, it adds the project to `Projects` instead of creating a duplicate. Two or more projects = proven; one = candidate.

## Aspects

```markdown
# A-03 MVP scope
- Status: In progress
- Track: Main
- Depends on: A-01, A-02
- Risk: High
- Owner: Mia
- Tags: scope, mvp

## Core questions
## Benchmark notes
## <Topic>
### D-… / H-… / Q-…
## Details (moved down)
## Summary
```

- Status: `Not started` | `In progress` | `Done` | `Skipped` | `Merged` (when folded into another aspect, say where in the text)
- Track: `Main` (main line) | `Branch`
- Depends on: other aspects; these become the edges of the dependency graph in the index.
- Tags: used with `kb.py lessons --tags` when opening the aspect.
- Each `##` topic is the second level of the aspect tree, and the entries under it are the third.

## The index

"Current progress" lists `Owner`, `Team`, `Size`, `Phase`, `Current aspect` and `Next step`, written by Claude. `kb.py` reads the owner from the `- Owner:` line.

## Benchmark coverage table

Any table with an "Us" column header is used to compute coverage. The "Us" column records how well **our knowledge base** covers the dimension, not whether the product has the feature:

- ✅ Covered: there's a clear decision (D) or a hypothesis (H) with a validation method
- ◐ Partial: discussed, but a key Q is still open
- ❌ Missing: not discussed yet
- ➖ Won't do: give the reason or link a D in the notes column; not counted in the denominator

Coverage = (✅ + 0.5 × ◐) / (✅ + ◐ + ❌)

## Generated blocks

Blocks between `<!-- AUTO:START <name>` and `<!-- AUTO:END <name> -->` are generated by the tool; manual edits there get overwritten. The index has one (`index`, from `refresh` and `save`); the launch brief has three (`decisions`, `hypotheses`, `questions`, from `brief`). Keep hand-written content outside them.

## Revision log

Written only by `kb.py save` and `kb.py merge`. Each save adds a short record (who, when, what changed, the revision it builds on) and a compact fingerprint of the content, kept for the last five saves. That is how any copy can tell whether another copy is older, newer or changed separately, and how merging keeps both sides' work. Don't edit it by hand, except in text mode (see storage-and-sync.md).

## Hand edits

People may edit the knowledge base by hand, in any editor, Notion or Google Docs. The tool accepts:
- field names in bold (`**Status:** Decided`) and `-`, `*` or `•` bullets
- IDs in bold inside headings (`### **D-007** …`)
- Windows line endings
- a pasted file with no header or part markers (read as one part; the next save adds the header)

Text the tool doesn't understand is kept as it is; nothing is ever dropped.
