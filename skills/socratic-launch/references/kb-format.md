# Knowledge base format

`kb.py` parses the knowledge base using the format below. If the format is off, the index and health check will miss things.

## IDs

| Prefix | Meaning | Defined where | Heading |
|---|---|---|---|
| `A-01` | Aspect | Level-1 heading of each file in `aspects/` | `# A-03 MVP scope` |
| `D-001` | Decision | The aspect file it belongs to | `### D-007 MVP supports WeChat login only` |
| `H-001` | Hypothesis | The aspect file it belongs to | `### H-003 Target users mostly live inside WeChat` |
| `Q-001` | Open question | The aspect file it belongs to (cross-aspect ones go in the most relevant file) | `### Q-012 Add phone-number login in v2?` |
| `B-001` | Bad branch | "Bad-branch register" in lessons-learned.md | `### B-002 Designed for multi-tenancy from day one` |
| `L-001` | Lesson | "Lessons" in lessons-learned.md | `### L-002 What a benchmark does is not what we need` |
| `G-001` | Global lesson | `~/.socratic-launch/global-lessons.md` (written by `kb.py promote`) | `### G-004 What a benchmark does is not what we need` |

- IDs only go up and are never reused. Keep entries that are dropped and change their status instead of deleting them: history is searchable too, and once deleted, no one can find out why something was abandoned.
- Get IDs with `kb.py next <folder> <prefix>` to avoid collisions. To change an ID, use `kb.py renumber`.
- Refer to entries by writing the ID (for example `Depends on: D-003, H-001`). The tool finds every ID in the text and checks that each one is defined. References to G-IDs are only checked when `refresh` is given `--global`.
- Fenced code blocks, inline code (anything in backticks), HTML comments and the generated `AUTO` blocks are not parsed. Put example IDs in one of these, or they will be treated as references.

## Entry format

The heading is `<ID> <one-line conclusion or question>`, followed immediately by a field list (`- Field: value`). Any free text can follow the field list (follow-up notes, background, links). Decisions, hypotheses and open questions normally use level-3 headings; at level 4 or deeper the health check flags them as nested too deeply.

Field names are case-insensitive. Levels (`High`, `Medium`, `Low`) can also be written `H`, `M`, `L`. Dates are written `YYYY-MM-DD` so the tool can spot overdue items.

### Decision D

```markdown
### D-007 MVP supports WeChat login only
- Status: Decided
- Rationale: 90% of target users use the product inside WeChat; skipping a separate account system saves about 2 weeks. Cost: overseas users can't sign in for now
- Alternatives: phone-number login (postponed, see Q-012); email login (not doing: target users don't use it)
- Reversibility: Easy
- Revisit when: more than 10% of sign-up attempts come from outside WeChat
- Depends on: D-002, H-003
- Source: User 2026-12-12
- Confidence: High
- Lessons: L-002
- Tags: login, accounts

Follow-up notes: the user first said "login should be easy"; after a follow-up, it turned out to mean "no separate sign-up".
```

- Status: `Decided` | `Needs review` (something it depends on changed; waiting for the user to confirm) | `Void`
- Reversibility: `Hard` (costly or impossible to undo: data model, platform, contracts, public commitments) | `Easy`
- Revisit when: the observable condition that would reopen the decision. Expected for Easy decisions.
- Source: `User <date>` | `Doc <name>` (imported) | `Research <link>` | `Adopted proposal`
- Confidence: `High` | `Medium` | `Low`
- Lessons: lessons (L or G) that shaped this entry. This is how the tool counts which lessons are actually used.
- The health check warns about Hard decisions with Low confidence, and Hard decisions whose source is "Adopted proposal".

### Hypothesis H

```markdown
### H-003 Target users mostly live inside WeChat
- Status: Untested
- Stakes: High
- Certainty: Low
- Validation: interview 10 seed users; check traffic sources in the existing official account
- Owner: product lead
- Deadline: 2027-01-15
- If falsified: D-007 needs review
- Evidence: 
- Tags: users, channels
```

- Status: `Untested` | `Confirmed` | `Falsified`
- Stakes: how much is lost if it's wrong. Certainty: how sure we are now. High stakes with low certainty are validated first; the index sorts hypotheses this way, and the health check warns when one has no deadline.
- Validation: the cheapest test that would settle it.
- Evidence: filled in when it's settled (phase 5 or earlier).
- Decisions listed under "If falsified" are flagged for review once the hypothesis is falsified. An Untested hypothesis past its deadline is flagged as overdue.

### Open question Q

```markdown
### Q-012 Add phone-number login in v2?
- Status: Open
- Blocking: No
- Owner: product lead
- Due: 2027-03-01
- Tags: login
```

- Status: `Open` | `Resolved → D-020` | `Parked`
- Blocking: `Yes` (the main line can't move until it's settled) | `No`
- An Open question past its due date is flagged as overdue.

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

- Status: `Pruned` | `Suspected` (looks like a bad branch; waiting for the user to confirm)
- If a decision listed under "Impact" is still `Decided`, the health check flags it.

### Lesson L

```markdown
### L-002 What a benchmark does is not what we need
- Trigger: the main reason for a recommendation is "competitors all do it"
- Rule: before adopting something from a benchmark, confirm which of our user scenarios or decisions it serves; if none, ask the user first instead of carrying it over by default
- Source: B-002
- Scope: Global
- Tags: benchmark, architecture
```

- Status (optional): `Active` (default) | `Obsolete` (write "merged into L-xxx" in the text when consolidating)
- Scope: `Project` | `Global`
- Applied count: the number of times the lesson is cited in aspect files, mostly in `Lessons` fields (mentions in the review log don't count). Shown in the index; lessons never applied once two aspects are done are flagged.

### Global lesson G (in `~/.socratic-launch/global-lessons.md`)

```markdown
### G-004 What a benchmark does is not what we need
- Trigger: the main reason for a recommendation is "competitors all do it"
- Rule: before adopting something from a benchmark, confirm which of our scenarios or decisions it serves
- Projects: Lunch delivery, Team wiki
- Origin: Lunch delivery L-002
- Tags: benchmark, architecture
```

- `kb.py promote` writes these. When a lesson with the same title or rule is already there, it adds the project to `Projects` instead of creating a duplicate.
- Two or more projects in `Projects` = proven; one = candidate. `kb.py lessons` lists proven ones first.

## Aspect files

File name `aspects/A-03-scope.md` (ID plus a short English name). Files whose names start with `_` (such as the template) are not parsed.

```markdown
# A-03 MVP scope
- Status: In progress
- Track: Main
- Depends on: A-01, A-02
- Risk: High
- Owner: product lead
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
- Depends on: other aspects. These become the edges of the dependency graph in INDEX.md.
- Tags: used with `kb.py lessons --tags` when opening the aspect.
- Each `##` topic is the second level of the aspect tree, and the entries under it are the third.

## Benchmark coverage table

Any table in benchmark.md with an "Us" column header is used to compute coverage. The "Us" column records how well **our knowledge base** covers the dimension, not whether the product has the feature:

- ✅ Covered: there's a clear decision (D) or a hypothesis (H) with a validation method
- ◐ Partial: discussed, but a key Q is still open
- ❌ Missing: not discussed yet
- ➖ Won't do: give the reason or link a D in the notes column; not counted in the denominator

Coverage = (✅ + 0.5 × ◐) / (✅ + ◐ + ❌)

## Generated blocks

Blocks between `<!-- AUTO:START <name>` and `<!-- AUTO:END <name> -->` are generated by the tool; manual edits there get overwritten. INDEX.md has one (`index`, from `refresh`); launch-brief.md has three (`decisions`, `hypotheses`, `questions`, from `brief`). Keep hand-written content outside them.

