# socratic-launch

A skill for Claude that takes a project from idea to launch through Socratic questioning, and builds a searchable project knowledge base as it goes.

Unlike a plain interview, it builds a framework before asking, records every answer, reviews itself, learns from its mistakes, and ends with a launch plan.

## How it works

0. **Start, resume or import.** Finds an existing knowledge base and picks up where you left off, or creates one. If you already have docs or notes, it imports their decisions first so it only asks about the gaps.
1. **Framework first.** Domain overview with registered sources, benchmark with a coverage matrix, the project's principles, and an aspect tree (main line vs. branches), sized to the project.
2. **Work through one aspect after another.** Each question carries a proposed answer with its cost and the principle behind it; vague or risky answers get follow-ups; when two options are both reasonable, the choice goes to the owner instead of being made at random; and everything is written down before the next question.
3. **Review.** Light after each aspect; full at milestones (main line done, a decision voided, an assumption falsified).
4. **Plan the launch.** Go/no-go and rollback criteria, release checklist, first iteration, success metrics, then a generated launch brief for you to sign off.
5. **After launch.** Settle assumptions with evidence, compare metrics with targets, run a retro, promote proven lessons to a global file.

Projects are sized **S / M / L** so a weekend project doesn't get a ten-aspect interrogation and a company launch doesn't get a weekend-project one.

## The knowledge base

Everything Claude learns and everyone decides goes into one Markdown file, `project-kb.md`: progress, principles, framework, benchmark, sources, every aspect's decisions (D), hypotheses (H) and open questions (Q), lessons (L), bad branches (B), reviews, the launch brief and a revision log. One file is easy to upload, download, attach or paste anywhere, and whoever opens it later can see what it is and how to continue.

In a code repository it can be a folder (`docs/kb/`) instead; the content is the same and it renders on GitHub, dependency graph included. Lessons proven across projects collect in `~/.socratic-launch/global-lessons.md`.

## Install

**Claude app (web or desktop).** Zip the skill folder so that `socratic-launch/` is at the root of the zip:

```bash
cd skills && zip -r ../socratic-launch.zip socratic-launch
```

Then upload `socratic-launch.zip` where you manage skills in Claude (see [Use skills in Claude](https://support.claude.com/en/articles/12512180-use-skills-in-claude)). With code execution on, Claude uses a small helper script; without it, Claude keeps the same format by hand.

**Claude Code.** Copy the folder into your skills directory:

```bash
cp -r skills/socratic-launch ~/.claude/skills/          # for all your projects
cp -r skills/socratic-launch .claude/skills/            # for one project
```

## Use

Just describe what you want to build:

> I want to build an app that lets office workers pre-order lunch from nearby restaurants. Help me plan it from zero to launch.

Other things you can say along the way: "go with your proposal", "skip", "fast mode", "make it smaller", "pause", "continue", "change D-007", "post-launch review — here are our first-week numbers".

## Alone or with others

It works the way you already work: in one chat, in Claude Projects, across several projects or accounts, with a folder on your computer, in a Git repository, or with none of these. You don't need to set anything up or grant any access. Claude keeps the knowledge base saved, picks up wherever you left off, and combines copies if several people worked on it, without losing anyone's work. When it needs you to do something, such as putting the updated file back in your project, it tells you in one sentence.

With a team, one person is the owner. Everyone can answer questions; judgment calls where two options are both reasonable, and decisions that are hard to undo, wait for the owner, so two people asking the same question get the same answer.

## The `kb.py` helper

Python 3, standard library only. Claude runs it for you; you can run it too.

| Command | What it does |
|---|---|
| `init <kb> --name "…"` | Create a knowledge base (`project-kb.md`, or a folder) |
| `save <kb> --by "Name (role)"` | Refresh the index, run the health check and record a revision |
| `merge <kb> <other copy>` | Combine another copy: older, newer or changed separately; nothing is lost, conflicts go to the owner |
| `status <kb>` | Last save, unsaved changes, what's waiting for the owner |
| `refresh <kb> [--global FILE]` | Rebuild the index and run the health check: broken references, duplicate IDs, decisions resting on falsified assumptions or pruned branches, hard-to-reverse decisions made with low confidence or without a principle, overdue items, unused lessons, merge candidates, benchmark coverage |
| `next <kb> D` | Next free ID |
| `find <kb> words…` / `find <kb> D-007` | Search; with an ID, show everything that references it |
| `lessons <kb> --tags a,b [--global FILE]` | Lessons relevant to a topic, with how often each was applied |
| `graph <kb> [--entries] [--aspect A-03]` | Mermaid dependency graph |
| `brief <kb>` | Create or update the launch brief's tables from the knowledge base |
| `renumber <kb> OLD [NEW] [--only PART]` | Change an ID |
| `convert <src> <dst>` | Switch between a single file and a folder without losing anything |
| `promote <kb> --global FILE` | Copy proven lessons into the global lessons file |

## Language

The skill's instructions are in English; Claude talks to you in your language and writes the knowledge base in it. Field names and status keywords stay in English.

## License

[MIT](LICENSE)
