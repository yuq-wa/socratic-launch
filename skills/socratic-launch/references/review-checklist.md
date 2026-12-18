# Review checklist

There are two levels. A **light review** follows every aspect (for size L, do a full one instead). A **full review** happens at milestones: when the main line is done, whenever a decision is voided or a hypothesis falsified, when the user asks, before writing the launch brief, and once at the end for size S.

Most reviews stay light because a nine-step review after every aspect wears the user out; full reviews come when something has actually shifted enough to make the whole knowledge base worth re-reading.

## Light review (after each aspect)

1. **Tidy this aspect**: every entry from it is under the right topic; anything said in the chat but not recorded gets added; duplicates are merged (keep one, mark the other "Void" with "Merged into D-xxx").
2. **Bad branches in this aspect**: go through the bad-branch types in the table below for this aspect's entries, and check what `refresh` reports. Handle any found as described under "Handling a bad branch".
3. **Lessons**: write a lesson for each bad branch found. Make sure lessons that shaped this aspect's entries are listed in their `Lessons` fields.
4. **Benchmark**: update the coverage matrix for this aspect's dimensions.
5. **Index**: update "Current progress" in the index and add one line to "Main-line summary" if this was a main-line aspect.
6. **Log**: a short entry at the top of the review log (conclusion, IDs added, bad branches and lessons, coverage).
7. **Save**: run `kb.py save <kb> --by "<name> (<role>)" --note "<aspect> review"`; fix every ❌ it reports and deal with ⚠️ that concern this aspect, then save again if you changed anything. In hand-back or text mode, give the one-sentence hand-back (see storage-and-sync.md).
8. **Report** in five lines or fewer, including anything now waiting for the owner, then ask whether to move on to the next aspect, proposing which one.

## Full review (at milestones)

Do everything in the light review for the whole knowledge base, plus:

### Re-rank the main line and branches

Answer each of these:
- Which aspects did the decisions so far make simpler, unnecessary, or more important?
- Has a new topic come up that deserves to be an aspect of its own?
- Has the critical path changed? Look at the dependency graph in the index (or `kb.py graph`). Do any main-line/branch labels need to change?
- Is the order of the remaining aspects still right? (Aspects others depend on first, then irreversible or high-risk ones, then the rest.)
- Is the size still right? A project that keeps growing new aspects may have moved from S to M.

Write the changes into the "Structure change log" in the framework, and update the aspects' statuses (an aspect folded into another is marked "Merged").

### Recheck the principles and what's waiting for the owner

- Do the principles still describe what the project values? A fork that keeps coming back usually means a principle is missing; suggest it.
- Proposed decisions, forks and merge conflicts waiting for the owner (`kb.py status`): if the owner is present, settle them now, in one batch; if not, make sure each one sets out both options and their costs so the owner can decide quickly.

### Merge over-detailed branches

Merge or move down when any of these is true:
- The answer doesn't affect any other decision and is an implementation detail (button wording, field length, a specific library version): move it into the aspect's "Details (moved down)" section; it's no longer an entry.
- Several small questions come from the same underlying question. For example, "paginate the list?", "infinite scroll?" and "how many items per page?" are really "how much data is there, and how do users browse it?" Combine them into one entry built around the underlying question.
- The tree is more than three levels deep (aspect → topic → entry, with sub-entries below): merge upward.
- A topic has only one entry and nothing references it (`refresh` flags this): consider folding it into a neighbouring topic.

Merging isn't deleting: whatever was merged must be findable in its new place.

### Check every entry for bad branches

Use the table below across all aspects, paying special attention to pairs of decisions that share tags: contradictions hide there.

### Re-prioritize hypotheses

Look at the hypotheses table in the index (sorted by stakes, then certainty). For each high-stakes hypothesis: is the validation still the cheapest one? Is the deadline still before the first hard-to-reverse decision that depends on it? Is anything overdue?

### Consolidate lessons

- Merge lessons that say the same thing: keep the clearer one, mark the other "Obsolete" with "Merged into L-xxx".
- Lessons that `refresh` reports as never applied: is the trigger too vague to notice? Rewrite it so it names an observable situation, or mark the lesson Obsolete.
- Mark lessons that would help in other projects "Scope: Global".

### Report

Save first (as in the light review), then report in ten lines or fewer: what changed in the structure, bad branches found and lessons written, hypotheses that need attention, coverage, and the proposed next aspect.

## Bad-branch types

| Type | How to spot it |
|---|---|
| Broken premise | A hypothesis it depends on was falsified, or a decision it depends on changed |
| Contradicts a decision | Two "Decided" entries can't both be true |
| Scope creep | Serves none of the success metrics in "Problem and goals", or clearly goes beyond the MVP |
| Premature detail | Downstream details are being discussed while the upstream aspect is still unsettled |
| Blind benchmarking | The only reason it exists is "others have it"; no user scenario needs it |
| Dead end | Discussed at length, but the conclusion doesn't affect any deliverable or decision |
| Rejected, then revived | A direction the user already rejected (check the `Alternatives` of related decisions), back under another name |
| Duplicate | Same thing as another entry |

## Handling a bad branch

1. Register a B in lessons-learned.md (type, found in, reason, impact, lesson). If you're not sure, set the status to "Suspected" and ask the user to confirm next time you ask a question.
2. Change the affected D's to "Needs review" or "Void". For the ones that need review, ask the user to confirm at a suitable moment; a full review is due.
3. Remove it from the aspect tree and the main body of the aspect file (keep the entry and change its status; don't delete it).
4. Write the matching lesson, L.

## Writing lessons

A good lesson = a trigger + a rule someone can follow. After writing one, ask yourself: next time the same situation comes up, would this lesson alone be enough to avoid the mistake?

- Weak: "Think about requirements more carefully."
- Strong: trigger "the main reason for a recommendation is that competitors all do it"; rule "first confirm which of our scenarios or decisions it serves; if none, ask the user instead of carrying it over by default".

Practices that worked well can become lessons too, not just bad branches (for example, "this user is cost-sensitive; for options involving cost, give a monthly cost estimate first").

Lessons only help if they're used. Check them when opening each aspect (`kb.py lessons --tags`), before giving a proposed answer, before adopting something because a benchmark does it, and when resuming. When one applies, cite its ID in the question and add it to the entry's `Lessons` field.

## Review log entry (top of the review log)

```markdown
## 2026-12-12 · A-03 MVP scope · light
- Conclusion: … (one or two sentences)
- Added: D-010 to D-014, H-004, Q-006
- Bad branches: B-002 (blind benchmarking) → L-002
- Coverage: 45% → 62%
- Next: A-04 Technical approach (dependencies met, highest risk)
```

A full review adds "Structure changes", "Merged / moved down", "Hypotheses needing attention" and "Lessons consolidated".
