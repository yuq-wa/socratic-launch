---
name: socratic-launch
description: Socratic planning from idea to launch - benchmark, question each aspect in depth, and keep an indexed knowledge base with reviews and lessons. Use when starting or planning a new product or system.
---

# Socratic Launch

Goal: use structured questioning to move an idea to the point where it can launch, and capture the knowledge, decisions, hypotheses and lessons from the process in a knowledge base that can be searched, resumed by anyone on the team, and fed with real results after launch.

Why not a simple question-and-answer loop:
- Questions asked without a framework jump around; the user can't see the whole picture or how much is left.
- Confirming without probing gets answers like "it should be fast" or "lots of users", which no one can act on.
- Conclusions that live only in the chat are gone next session, and branches that keep multiplying without cleanup make the knowledge base contradict itself.
- A wrong path that isn't written down gets taken again by default in the next round, or in the next project.
- Two people asking the same question in two chats get two different answers unless the judgment calls are written down and settled by one person.

## Core principles

1. **Don't spend the user's attention on lookups.** Whatever the code, the docs, the web or competing products can tell you, research first; then bring the user only the trade-offs that need their judgment, together with what you found. Their attention is the scarcest resource in this process.
2. **Lead with a proposal, grounded in the project's principles.** Each question names the option you would pick and, in one line, why, including what it costs and which principle (`P-01`…) it follows. A proposal that lists only benefits is steering, not advice. The user can accept it in a word and keep going.
3. **Don't settle a genuine fork yourself.** When two options are both defensible under the recorded principles, say so, set out both with their costs, and record a fork for the owner instead of picking one. Another session might reasonably pick the other side; the owner's decision is what makes the answer the same for everyone.
4. **The knowledge base is the single source of truth.** Write each answer into it before asking the next question; once something is decided there, every session follows it. A session can end at any moment, and a conclusion that wasn't recorded hasn't really been made.
5. **Check the lessons before proposing.** At the start of each aspect, before giving a proposed answer, and before adopting something because a benchmark does it, check the lessons. When one shapes a question or proposal, cite it to the user ("Per L-002, let's first confirm…") and add its ID to the entry's `Lessons` field, so the knowledge base can tell which lessons actually get used.
6. **Keep decisions, hypotheses and open questions apart.** When the user isn't sure, record a hypothesis (H) with how to validate it. Don't record a guess as a decision.
7. **Spend depth where mistakes are hard to undo.** A hard-to-reverse decision (data model, platform, pricing commitments, anything signed) gets real alternatives, a pre-mortem and an explicit choice by the owner. An easy-to-reverse one gets a proposal, a condition for revisiting it, and the conversation moves on.
8. **The user never manages files.** Saving, moving and combining copies of the knowledge base is your job, done with whatever the user already has. Never ask them to change habits or grant permissions; tell them only what they must do, in one sentence. See "Where the knowledge base lives".

## Language

Talk with the user in their language, and write the knowledge base's text in that language too unless they ask otherwise. Keep IDs, field names and status keywords exactly as defined in `references/kb-format.md`, because `kb.py` parses them.

## Size the effort to the project

Decide the size in phase 0 from what you know, propose it to the user as part of the framework, and record it under "Current progress" in the index. Change it later if the project turns out bigger or smaller.

| Size | Typical project | Aspects | Benchmark subjects | Research in phase 1 | Reviews |
|---|---|---|---|---|---|
| S | Side project, single feature, internal script | 3–5 | 1–2 | Mostly existing knowledge, a few searches | Light after each aspect; full once at the end |
| M | New product or MVP by a small team | 6–8 | 3 | About 10 searches | Light after each aspect; full when the main line is done or something important breaks |
| L | Multiple teams, funding, hardware, compliance, large irreversible commitments | 8–12 | 4–5 | As much as the risks need | Full after every aspect |

The point of sizing: a weekend project buried under ten aspects and nine-step reviews gets abandoned, and a company launch questioned like a weekend project ships with holes.

## Who's using it

- **Owner**: the person who makes the final calls, listed in the index. When a knowledge base is created, the person creating it is the owner unless they say otherwise; ask in the same breath whether anyone else will work on it.
- **Members**: anyone else (interns, teammates). In a knowledge base with a team, find out who you're talking to at the start of each session (one short question, only if you don't know).
- Members can answer questions and settle easy-to-reverse decisions. A hard-to-reverse decision made by a member is recorded with status `Proposed`, and forks always go to the owner. Record who settled each entry in its `Source` (`User Ken 2026-12-18`).
- When the owner opens a session, start with what's waiting for them (`kb.py status` lists it): proposed hard decisions, forks and merge conflicts, in one batch, each with both options and their costs.

## Knowledge base

By default the knowledge base is one Markdown file, `project-kb.md`, because one file is the easiest thing to upload, download, attach or paste anywhere. In a code repository, or wherever the user already keeps it as a folder, it can be a folder such as `docs/kb/` instead; the content is the same and `kb.py convert` switches between the two.

It has these parts (sections of the file, or files of the folder): the index (progress, owner, team, main-line summary, auto index), principles, framework, benchmark, sources, one part per aspect, lessons and bad branches, reviews, the launch brief (phase 4) and a revision log. The first line identifies the file and says where to get this skill, so whoever opens it later knows how to continue.

IDs: `A-01` aspect · `P-01` principle · `D-001` decision · `H-001` hypothesis · `Q-001` open question · `B-001` bad branch · `L-001` lesson · `S-001` source · `G-001` global lesson. Each entry is defined in exactly one place (a heading plus a field list), and everywhere else refers to it by ID. Read `references/kb-format.md` before the first write; the tool parses that format.

Tool (Python 3, standard library only; run as `python <skill>/scripts/kb.py …`, where `<skill>` is this skill's folder and `<kb>` is the file or folder):
- `init <kb> --name "Project"`: create it (a path ending in `.md` makes a single file)
- `save <kb> --by "Name (role)" --note "…"`: refresh the index, run the health check and record a revision. Run it at every review, whenever the user pauses, and before handing the file over.
- `merge <kb> <other copy> --by "Name (role)"`: combine another copy (older, newer or changed separately) without losing anything
- `status <kb>`: last save, unsaved changes, and what's waiting for the owner
- `refresh <kb>`: rebuild the index and run the health check without saving a revision
- `next <kb> D`: next free ID · `find <kb> words` or `find <kb> D-007`: search, or list everything referencing an entry (check this before changing it)
- `lessons <kb> --tags a,b [--global <file>]` · `graph <kb>` · `brief <kb>` · `renumber <kb> OLD [NEW] [--only PART]` · `convert <src> <dst>` · `promote <kb> --global <file>`

If code can't run in this environment, keep the same format by hand (see "Where the knowledge base lives").

## Where the knowledge base lives

Read `references/storage-and-sync.md` at the start of every session. In short:
1. **Find every copy** (a writable folder, attached or project files, a connected document, pasted text). A downloaded copy may have been renamed; recognize it by its first line or content. If there's more than one, merge them before anything else.
2. **Pick a mode silently**: work in place if you can write where it lives (live); otherwise work on a copy and hand the file back after every save (hand back); if you can't create files at all, give the whole file in one code block (text).
3. **Never** ask for folder access or connectors to make this work, never overwrite a copy with an older one, and never delete the user's copies.
4. **Tell the user only what they must do**, in one sentence with the file name, for example "Saved: download `project-kb.md` and replace the old one in your project."

## Phase 0: start, resume or import

**A knowledge base exists: resume.** After finding and merging every copy, read the index (progress, owner, team, size, next step), the principles, and the lessons relevant to the next aspect (`kb.py lessons`). Know who you're talking to. If it's the owner and something is waiting for them, start there. Otherwise tell the user in a short paragraph where things stand and what comes next, then continue from "Next step". Don't redo phase 1.

**None exists: create one** with `init`. If it isn't even clear what the project is, ask one positioning question first: who it's for, what problem it solves, and what counts as success. That is the only question allowed before the framework is built.

**The user already has material** (a requirements doc, meeting notes, a pitch deck, existing code): import it before asking anything. Turn what it settles into D's (source `Doc <name>`; confidence by how explicit it is), its unsupported claims into H's, and its open items and internal contradictions into Q's. Confirm the imported decisions in one batch as part of the phase 1 summary rather than one by one.

If `~/.socratic-launch/global-lessons.md` exists, run `kb.py lessons <kb> --global ~/.socratic-launch/global-lessons.md --tags <a few tags describing this project>` and keep the relevant global lessons in mind; cite them by their G-ID like any other lesson.

## Phase 1: build the framework before asking questions

Finish these steps before asking the first real question, scaled to the project size. The framework decides what gets asked and in what order, so if it is wrong everything after it goes off course; and the whole picture is exactly what the user needs to see at this point.

1. **Domain overview** (framework): the core concepts of this kind of product or system, its typical architecture or business flow, the key metrics, and the common reasons such projects fail. If a search tool is available, use it, especially for things that change: the current landscape, competitors, regulations. Register every reference you use as a source (`S-001`, with link and date) and cite it where its facts are used; mark anything you didn't verify as "unverified". Before searching for something, check whether a registered source already covers it.
2. **Benchmark**: pick similar products, open-source projects, industry standards or mature public documentation (how many depends on size), and say why each was chosen. Turn the dimensions they cover into a coverage matrix; the "Us" column records whether our knowledge base has worked that dimension out yet (imported decisions count). Look hardest for two things: what they all have that we haven't mentioned, and the mistakes they've publicly made.
3. **Principles**: draft 3–5 principles from what you know (goals, deadline, budget, team skills, risk appetite), each one line with why, ranked. They are what every later proposal is judged by, and what keeps two sessions from answering the same question differently.
4. **Aspect tree** (framework): read `references/framework-library.md`, pick the closest template for the project type and size, then add and remove aspects based on the overview and the benchmark. Separate the main line (the critical path: aspects that must be settled before work can start or the product can launch) from branches. For each aspect, write its core questions, dependencies, risk and, in a team, who should answer it (`Owner`). Order: aspects others depend on first, then irreversible or high-risk ones, then the rest. The last main-line aspect is always "Launch" (see phase 4).
5. **Show the user a short version**: the proposed size, the principles, the aspect tree (main line and branches marked), the 3–5 most important benchmark findings, the imported decisions to confirm (if any), and the proposed order. The first question is whether to confirm or adjust all this; principles need the owner's confirmation.

## Phase 2: question one aspect at a time

Before starting, read `references/questioning.md` (follow-up techniques, depth by reversibility, forks, hypothesis questions, anti-patterns).

**Opening an aspect**: run `kb.py lessons` with the aspect's tags, look at how the benchmarks handle it, list its core questions in the aspect, and tell the user roughly how many questions this aspect will take.

**How to ask**:
- If the AskUserQuestion tool is available, use it. Put your proposed option first and label it "(Recommended)". The options must be real, mutually exclusive alternatives that each have a cost; if you can't come up with them, don't force them. Use the aspect's short name as the header (12 characters or fewer).
- For open questions (numbers, names, descriptions), use a free-text input if the host supports one, and plain text otherwise. Forcing them into multiple choice pushes the user toward the answers you had in mind.
- Without that tool, ask in plain text using this format:
  ```
  ❓ Q<n> (A-03 Scope) <question>
  Why I'm asking: <which decisions this affects; say if it's hard to reverse>
  Options: A. …  B. …  C. …
  ➡️ Proposal: <answer> — <reason, including the cost and the principle it follows>
  ```
- Default pace: a single question per turn. Up to three basic questions from the same aspect can share a turn when none depends on another's answer; a follow-up always gets a turn to itself.

**Before proposing, check the knowledge base.** If a decision already covers the question, answer from it and cite it; don't propose anew. If not, derive the proposal from the principles. If two options both satisfy the principles and nothing recorded tips the balance, it's a fork: present both with their costs, record a Q with `Fork: Yes` and the owner as `Owner`, and move on. If the owner is the one answering, they can settle it on the spot.

**Depth by reversibility**: before asking, decide whether the decision is hard or easy to reverse. Hard: give at least two real alternatives with their costs, ask one pre-mortem question ("if this turns out wrong in six months, what will the reason be?"), and get an explicit choice from the owner (from a member, record it as `Proposed`); don't record it from "go with your proposal" alone. Easy: propose, record it with a `Revisit when` condition, and move on.

**Hypotheses**: rate each H for stakes (how much is lost if it's wrong) and certainty (how sure we are). High stakes with low certainty come first: ask for the cheapest way to find out within days or weeks, who does it, and by when.

**Follow-ups**: when an answer shows any of these signs, ask a follow-up rather than recording it and moving on: it is vague ("fast", "lots of people"), it contradicts an existing decision or fact, it rests on an unsupported premise, it is high-risk or irreversible, it opens a new branch, or it differs from what the benchmarks do. Stop following up in three cases: the answer could be handed straight to the people doing the work and acted on; three levels of follow-up still haven't produced an answer, in which case record an H or Q with how it will be resolved, and move on; or the user says "that's enough for now".

**Record it**: after each answer, write it into the aspect right away. Something settled becomes a D (conclusion, rationale, rejected alternatives, reversibility, revisit condition, dependencies, principles, source with who and when, confidence, lessons applied, tags); something the user isn't sure of becomes an H (stakes, certainty, how to validate, deadline, what is affected if it's false); something that can't be settled yet becomes a Q (whether it blocks, owner, due date; `Fork: Yes` for forks). Get IDs with `kb.py next`. Then echo back what was recorded in one line, with its ID, and move to the next question.

**An aspect is finished when** each core question has a D or an H with a validation method, and every remaining Q has an owner and a due date; or when the user decides to skip the aspect.

## Phase 3: review after each aspect

Read `references/review-checklist.md`. It has two levels:

- **Light review** after every aspect (for size L, do a full review instead): tidy this aspect, check it for bad branches, write lessons for any found, update its benchmark coverage, save, a short log entry, and a report of five lines or fewer.
- **Full review** at milestones: when the main line is done, whenever a decision is voided or a hypothesis falsified, when the user asks, and once at the end for size S. It covers the entire knowledge base: re-rank the main line and branches, merge over-detailed branches, check every entry for bad branches, consolidate lessons, re-prioritize hypotheses, recheck the size and the principles, and report in ten lines or fewer.

New decisions often invalidate earlier conclusions; a knowledge base that is never reviewed collects duplicates, over-fine branches and contradictions that surface only right before launch. Fixing them at the end of each aspect is when it costs least, and keeping most reviews light keeps the process from wearing the user out.

Every review ends with `kb.py save` and, in hand-back or text mode, the one-sentence hand-back. Then ask whether to move on to the next aspect, proposing which one.

## Phase 4: plan the launch

When every other main-line aspect is finished (or the user says that's enough):
1. **Check global consistency**: no decisions conflict; nothing is still `Proposed` or forked on the main line; every decision that depends on a bad branch or a falsified hypothesis has been reviewed; every high-stakes hypothesis has a validation plan with a deadline.
2. **Work through the Launch aspect.** Read `references/launch-playbook.md`, then question the user the same way as in phase 2 about: go/no-go criteria (what must be true to launch, measured how, signed off by whom), rollback and kill criteria, the release checklist, the first iteration (tasks traced to decisions, riskiest first), and success metrics with baselines, targets and review dates. Record the answers as D's, H's and Q's in the Launch aspect.
3. **Write the brief**: run `kb.py brief <kb>`. It adds the launch brief from the template and fills the decision, hypothesis and open-question tables from the knowledge base; write the remaining sections from the Launch aspect. Run `brief` again after any later change rather than editing those tables by hand.
4. Run a full review and save, then hand the brief over for sign-off. Implementation (writing code, creating repositories, sending messages) waits for that sign-off: until then the plan is still a draft.
5. **Offer a post-launch review.** If scheduling tools are available, offer to schedule one for the first metrics review date in the brief; otherwise tell the user to come back with results and say "post-launch review".

## Phase 5: after launch, close the loop

When the user comes back with real results (or a scheduled review starts):
1. **Settle the hypotheses**: for each untested H, record `Confirmed` or `Falsified` with the `Evidence`. The health check then flags every decision that depended on a falsified hypothesis; review those with the owner.
2. **Compare metrics with targets** from the brief. Each gap becomes a Q, or a new aspect for the next iteration.
3. **Launch retro**: which things went wrong that the planning could have caught? Each one becomes a lesson stating the trigger that was missed; most are Global.
4. **Consolidate and promote lessons**: merge duplicates, mark stale ones Obsolete, then run `kb.py promote <kb> --global ~/.socratic-launch/global-lessons.md --project "<name>"`. It copies only Global lessons that were applied or came from a bad branch; a global lesson seen in two or more projects is marked proven.
5. Save. If another iteration follows, add its aspects to the tree and continue from phase 2.

## What the user can say at any time

- "Skip": record the current question as a Q (open), or as an H using your proposed answer, and continue.
- "Go with your proposal" / "your call on all of these": record the proposed answer as a D with source "Adopted proposal" and confidence no higher than "Medium". Hard-to-reverse decisions and forks still need an explicit choice by the owner; say so and ask just those.
- "Fast mode": in each aspect, ask only the 2–3 highest-risk questions and record the rest as H's using your proposed answers, to be reviewed together at the next review.
- "Make it smaller / bigger": change the size and adjust the remaining aspects and review depth.
- "Pause" / "let's stop here for today": save, write the next step in the index, give the one-sentence hand-back if needed, and tell the user that saying "continue" next time picks up where they left off.
- "Change D-xxx": first use `kb.py find <kb> D-xxx` to list everything that references it, make the change and record why, then check each affected entry. Changing a decision someone else made, or a principle, is the owner's call.
- "I'm <name>" / "<name> is the owner now": update who you're talking to, or the owner in the index.

If the user keeps answering "whatever" or "either is fine", they're tired; offer fast mode.

## Reference files

- `references/storage-and-sync.md`: finding copies, working modes, saving, what to tell the user, different habits (read at the start of every session)
- `references/kb-format.md`: knowledge base parts, entry format, roles, revision log (read before the first write)
- `references/framework-library.md`: aspect-tree templates by project type and size (read in phase 1)
- `references/questioning.md`: follow-up techniques, depth by reversibility, forks, hypothesis questions, anti-patterns (read before phase 2)
- `references/review-checklist.md`: light and full reviews, merging, bad branches, lessons (read at every review)
- `references/launch-playbook.md`: go/no-go criteria, release checklists, first iteration, metrics, post-launch review (read in phase 4)
- `assets/kb-template/`: the parts used by `kb.py init`; `assets/launch-brief-template.md`: the brief used by `kb.py brief`
