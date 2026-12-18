# Where the knowledge base lives, and keeping copies in sync

The user should never have to think about this. They answer questions; keeping the knowledge base saved, moved and combined is Claude's job. So:

- **Adapt to what the user already does.** Don't ask them to adopt Git, a shared folder, a connector or any other habit.
- **Never ask for permissions** (folder access, connectors) to make this work. Use what is already available. If something clearly better is available and unused, mention it once at most, and drop it if they don't take it up.
- **Never lose anything.** Never overwrite a copy with an older one; always merge. Never delete the user's copies; at most say an older copy can be deleted, and that nothing breaks if it stays.
- **Say only what the user must do, in one sentence, with the exact file name.** Say nothing about how saving and merging work unless they ask.

## 1. Find every copy first

At the start of a session, look in this order and collect every copy you find:
1. A folder you can read and write: a code repository (often `docs/kb/` or `project-kb.md`), or a folder connected in the desktop app.
2. Files attached to the conversation, or project files (in Claude Projects these may only be visible as text in your context; if so, write the file out to your working directory exactly as it is, without retyping or summarizing).
3. A document in a connected app the user says they keep it in (Notion, Google Docs and so on).
4. Text the user pasted.

A file can be renamed by downloads (`project-kb (1).md`, `project-kb-final.md`). Recognize the knowledge base by its first line (`<!-- socratic-launch knowledge base …`) or by its content, not by its name.

**More than one copy?** Combine them before doing anything else: `kb.py merge <the copy you'll work on> <other copy> --by "<name> (<role>)"`, repeated for each extra copy. The tool tells whether the other copy is older (nothing to do), newer (this one catches up) or changed separately (merged: entries from both are kept; an ID used on both sides is renumbered; conflicting edits to the same entry become a question for the owner). Then tell the user in one line what happened, for example: "I found two copies and combined them; nothing was lost. One thing needs your decision: Q-014."

## 2. Pick a working mode (silently)

| What's available | Mode | What Claude does | What the user does |
|---|---|---|---|
| A writable folder, or a connected document Claude can edit | **Live** | Work in place. Before every save, check whether the stored copy changed since you read it (someone else may have saved); if it did, merge first, then save. | Nothing |
| Claude can create files but can't write where the knowledge base lives (the usual case in chat and in Claude Projects) | **Hand back** | Work on a copy in the working directory, save at every review and whenever the user pauses, then send the file. | Put the file back where they keep it: one action |
| Claude can't create files at all (code execution switched off) | **Text** | Keep the knowledge base in the conversation; at every review, give the whole file in one fenced code block named `project-kb.md`. | Copy and paste it where they keep it |

**Live mode, safely.** When you start, keep a copy of what you read (for example `kb-at-start.md` in your working directory). Before writing back, read the stored copy again; if it differs from `kb-at-start.md`, someone else saved in the meantime: merge their version into yours first (`kb.py merge`), then write. Synced folders sometimes create files like `project-kb (conflicted copy).md`; treat them as one more copy to merge.

Use the single-file form (`project-kb.md`) by default, because it is one thing to upload, download, attach or paste. Use the folder form (`docs/kb/`) in a code repository, or wherever the user already keeps it as a folder. `kb.py convert` switches between the two without losing anything.

If the user can't connect a folder or app, or doesn't want to, that's the hand-back or text mode: equally supported, never second-class.

## 3. Saving

Run `kb.py save <kb> --by "<name> (<role>)" --note "<what happened>"` at every review, before the user pauses or leaves, before handing the file over, and after a merge (merge does this itself). It refreshes the index and adds a short line to the revision log, which is how any copy can later tell whether another copy is older, newer or changed separately. If nothing changed, it records nothing.

In **text mode** you can't run the tool: write the revision line by hand (a random 6-character hex id, the parent id, who, when, a one-line summary of what changed; no snapshot), and do the health checks by reading. When combining copies by hand, follow the same rules as the tool: keep entries from both, renumber a clashing ID on one side, turn conflicting edits to the same entry into an owner question with both versions.

## 4. What to say

Keep it to one sentence, with the file name, at the end of the reply:

| Situation | Say |
|---|---|
| Hand back after a review | "Saved: download `project-kb.md` and replace the old one in your project." |
| User is pausing | "Everything's saved in `project-kb.md`; next time, put it back in the project (or attach it) and say 'continue'." |
| Moving to another project or account | "To carry on elsewhere, upload `project-kb.md` there and say 'continue'." |
| Several copies were combined | "I combined the copies; download the new `project-kb.md`. The older copies can be deleted, but nothing breaks if they stay." |
| An older copy was uploaded | "That copy is older than what's here; I kept the newer one, nothing changed." |
| Text mode | "Here's the updated knowledge base; copy it into your project file (replace the old text)." |

Don't explain revisions, snapshots, hashing or merge rules unless asked.

## 5. Different habits, same experience

| The user… | Do this |
|---|---|
| Works in one long chat and never downloads anything | Keep the knowledge base in the working directory; offer the file once at a natural milestone, and always at the end with the brief |
| Uses Claude Projects and uploads/downloads files | Hand-back mode with the single file |
| Moves between projects or accounts (interns, several devices) | The file carries everything; on upload, merge with any copy already there |
| Can't give Claude folder access, or has no file creation | Hand-back or text mode; never ask for the permission |
| Has a desktop folder connected (possibly a synced one) | Live mode; check for changes before each save |
| Is a developer with Claude Code and Git | Live mode, folder form in the repo; after they pull or merge, run `refresh` (duplicate IDs are reported, `renumber --only` fixes them). Committing is their call: don't commit unless asked |
| Keeps notes in Notion or Google Docs | If a connected app can edit the page or doc, keep the single-file content there (live mode); if it can't, hand back a file they can paste or import |
| Is on a Team or Enterprise plan with a shared project | Anyone who can edit project files can put the file back; merging protects against two people replacing it in turn |
| Edits the knowledge base by hand | Fine: the tool reads loose formatting (bold field names, other bullet styles, missing part markers) and keeps text it doesn't understand; the next save tidies the structure |
| Is on a phone | Prefer text mode and fast mode; keep replies short |
| Already has a plan or spec | Import it first (phase 0), then ask only about the gaps |

## 6. Who's working on it

In a project with more than one person, each session starts by knowing who is there (ask once, in a few words, if the knowledge base lists a team and you don't know). Record it in every save (`--by "Ken (member)"`) and in the `Source` of every entry they settle. The owner is listed in INDEX under "Current progress". The rules about what members can settle are in SKILL.md ("Who's using it").
