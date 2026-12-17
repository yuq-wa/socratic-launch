# socratic-launch

A skill for Claude that takes a project from idea to launch through Socratic questioning, and builds a searchable project knowledge base as it goes.

Unlike a plain interview, it builds a framework before asking, records every answer, reviews itself, learns from its mistakes, and ends with a launch plan.

## How it works

0. **Start, resume or import.** Finds an existing knowledge base and picks up where you left off, or creates one. If you already have docs or notes, it imports their decisions first so it only asks about the gaps.
1. **Framework first.** Domain overview, benchmark with a coverage matrix, and an aspect tree (main line vs. branches), sized to the project.
2. **Work through one aspect after another.** Each question carries a proposed answer and its cost, vague or risky answers get follow-ups, and everything is written down before the next question.
3. **Review.** Light after each aspect; full at milestones (main line done, a decision voided, an assumption falsified).
4. **Plan the launch.** Go/no-go and rollback criteria, release checklist, first iteration, success metrics, then a generated launch brief for you to sign off.
5. **After launch.** Settle assumptions with evidence, compare metrics with targets, run a retro, promote proven lessons to a global file.

Projects are sized **S / M / L** so a weekend project doesn't get a ten-aspect interrogation and a company launch doesn't get a weekend-project one.

## The knowledge base

```
docs/kb/
├── INDEX.md            progress, main-line summary, auto index, dependency graph
├── framework.md        domain overview, aspect tree, change log
├── benchmark.md        benchmark subjects and coverage matrix
├── aspects/A-01-*.md   decisions (D), hypotheses (H), open questions (Q) per aspect
├── lessons-learned.md  lessons (L) and bad branches (B)
├── reviews.md          review log
└── launch-brief.md     launch brief

~/.socratic-launch/global-lessons.md   lessons proven across projects (G)
```

Plain Markdown, so it lives happily in your repository and renders on GitHub (the dependency graph is Mermaid).

## Install

**Claude app (web or desktop).** Zip the skill folder so that `socratic-launch/` is at the root of the zip:

```bash
cd skills && zip -r ../socratic-launch.zip socratic-launch
```

Then upload `socratic-launch.zip` where you manage skills in Claude (see [Use skills in Claude](https://support.claude.com/en/articles/12512180-use-skills-in-claude)). The helper script needs code execution to be enabled.

**Claude Code.** Copy the folder into your skills directory:

```bash
cp -r skills/socratic-launch ~/.claude/skills/          # for all your projects
cp -r skills/socratic-launch .claude/skills/            # for one project
```

## Use

Just describe what you want to build:

> I want to build an app that lets office workers pre-order lunch from nearby restaurants. Help me plan it from zero to launch.

Other things you can say along the way: "go with your proposal", "skip", "fast mode", "make it smaller", "pause", "continue socratic-launch", "change D-007", "post-launch review — here are our first-week numbers".

## The `kb.py` helper

Python 3, standard library only. Claude runs it for you; you can run it too.

| Command | What it does |
|---|---|
| `init <kb> --name "…"` | Create the skeleton (never overwrites) |
| `refresh <kb> [--global FILE]` | Rebuild the index and run the health check: broken references, duplicate IDs, decisions resting on falsified assumptions or pruned branches, hard-to-reverse decisions made with low confidence, overdue items, unused lessons, merge candidates, benchmark coverage |
| `next <kb> D` | Next free ID |
| `find <kb> words…` / `find <kb> D-007` | Search; with an ID, show everything that references it |
| `lessons <kb> --tags a,b [--global FILE]` | Lessons relevant to a topic, with how often each was applied |
| `graph <kb> [--entries] [--aspect A-03]` | Mermaid dependency graph |
| `brief <kb>` | Create or update the launch brief's tables from the knowledge base |
| `renumber <kb> OLD [NEW] [--only FILE]` | Change an ID, e.g. to fix a duplicate after a merge |
| `promote <kb> --global FILE` | Copy proven lessons into the global lessons file |

## Working as a team

Keep `docs/kb/` in Git. Give aspects an owner, and record questions meant for someone else as open questions with that owner. After a merge, run `kb.py refresh`; if two people took the same ID, fix one with `kb.py renumber <kb> D-012 --only <file>`.

## Language

The skill's instructions are in English; Claude talks to you in your language and writes the knowledge base in it. Field names and status keywords stay in English.

## License

[MIT](LICENSE)
