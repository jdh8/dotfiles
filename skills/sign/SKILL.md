---
name: sign
description: Sign unpushed, unsigned commits in one pass and rewrite every reference to their old SHAs. Use when the user says "/sign" or "sign the commits", replies "sign" to a report of unsigned commits, or another skill hands off unsigned commits.
---

# sign

Signing a commit changes its SHA and the SHA of every commit after it. A signing pass therefore rewrites every reference to an old SHA (changelog lines, later commit messages, memory entries) to the new one.

## 1. Take stock

```sh
git log --format='%G? %h %s' @{upstream}..HEAD   # N = unsigned
```

- If no commit has `N`, say so and stop.
- Set BASE to the parent of the oldest unsigned commit: every commit after BASE is re-signed, even if already signed, because its parent changes.
- Rewrite unpushed commits only. With no upstream, ask the user for BASE.
- Start step 2 once the user confirms they are at the key, and state the touch count: the key requires one touch per signature, and an unanswered touch times out. A typed "/sign" or "sign" confirms this.

## 2. Sign

```sh
python3 ~/.claude/skills/sign/sign.py [BASE]   # sign.py sits beside this file
```

Give the command a 10-minute timeout: it waits for the user's key touches.

Working oldest first, the script rebuilds each commit from its tree, swaps in the new SHA wherever a tracked text file or commit message names an already-signed commit (any abbreviation of 7 digits or more, keeping its length; a SHA right after `-` or `/` is part of a path or label and stays, except in a `/commit/` URL), and signs it with one touch. It prints `old -> new` per commit, then the diff between the unsigned and signed HEAD.

- Verify the diff holds SHA lines only; if anything else appears, stop and show the user.
- If signing fails mid-pass, re-run the script: the branch moves only after the last signature, so a failure leaves the repository unchanged.
- If the script prints "The branch did not move", stash, run the printed `git reset --keep` command, and pop: an uncommitted edit sits in a file the pass rewrote.
- If the script refuses due to a merge commit in the range, tell the user.
- Skip re-running hooks and checks: the trees are identical apart from the SHAs.

## 3. Rename what the script cannot reach

Search the project's memory directory and uncommitted files for each old short SHA from the `old -> new` list and replace it: the script updates tracked files and commit messages only. Keep an old SHA that is part of a name on disk or a job label. Finish when a search for every old short SHA returns only such names.

Leave any worktree used by a queued job alone: it keeps its unsigned twin, which has the same tree.

## 4. Report

List each `old -> new` pair and every rewritten reference. Push only when asked.

After changing the script, run `test.sh` beside it: it signs a throwaway repository with a stub key.
