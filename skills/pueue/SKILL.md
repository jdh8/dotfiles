---
name: pueue
description: Harvest the pueue job queue. Read the verdict of each finished task, commit each verdict atomically, pop the read tasks from pueue, then author and queue the follow-up runs. Use when the user says "/pueue", "read the queue", "harvest the queue", "what finished", "read the verdicts", "queue follow-ups", or when a memory entry owes a verdict for a pueue task that has finished.
---

# pueue

The queue is the inbox. A finished task still listed in `pueue status` is an unread verdict, and removing it is the read receipt. So a task is popped only after its verdict is committed, and never by anyone who did not read it.

Take one task through steps 1 to 3 before starting the next, oldest first. Step 4 comes after all of them.

## 0. Take stock

```sh
pueue status
git worktree list
```

- **Yours:** finished tasks (`Success`, `Failed`, `Killed`) whose Path is this repo or one of its worktrees.
- **Not yours:** anything Running, Queued, Stashed or Paused, and every other project's task. Name another project's finished tasks in the report; do not read or pop them.
- For each of yours, find the memory entry naming its id or label. It says what the run measures, where the output lands, the seed, and what is owed. No entry: the command and the script it runs are the spec.

Nothing finished: say what is running, and stop. Do not wait on it.

## 1. Read the verdict

Exit status first. `Failed` or `Killed` is not a verdict:

- Read the end of the log (`pueue log ID -l 50`, or the file the command redirects into) and find the cause.
- Cause was transient, or fixed without touching the task's checkout, and the runner resumes: `pueue restart -i ID` (in place, same id). It is in flight again; update its memory entry and move on.
- Otherwise it needs a fix and a requeue in step 4. Pop it once the replacement is queued.

`Success`:

- Read the result the way the project prescribes (its CLAUDE.md, the memory entry's "owed" line, the runner script's header), with the project's reader tool, not by eyeballing the log.
- Do every breakdown the memory entry owes before the headline number.
- State the verdict in one sentence with its numbers before editing any file. Inconclusive is a verdict; say it as one.

## 2. Commit atomically

One task, one commit. It holds everything the verdict owes (the docs row, the script's measured header, the changelog line) and nothing else.

- Stage by path, never `git add -A`: the tree may hold the user's edits or the next experiment.
- Two finished tasks are two commits, even in the same file. Write and commit the first verdict before editing for the second.
- Follow the project's commit convention. The body carries the numbers, the verdict, the task's label and seed.
- A decision the project reserves for the user (flipping a default, shipping) is raised in the report, not made.
- Do not push unless asked.

## 3. Pop

Only once the commit exists:

```sh
pueue remove ID
git worktree remove --force WORKTREE   # only a worktree the queue script made for this task
```

Check the results live outside the worktree before removing it. Then update memory: delete the task's in-flight entry (the commit is the record now), or trim it to what is still owed.

Never `pueue clean` or `pueue reset`: they drop every finished task, unread ones and other projects' included.

## 4. Follow-ups

Queue the runs the verdicts call for: the confirmation a win still needs, the re-measure after authoring the piece a loss was traced to, the requeue of a failed run. An idea the verdict does not support is a proposal in the report, not a task. Box time is the scarce resource.

For each follow-up:

1. Author the change and its runner. Build and run the project's quick checks now: a task that fails to compile wastes its slot hours later.
2. Commit it alone, under step 2's rules, so the run's SHA names exactly what is measured.
3. Queue it with the project's queue script when it has one (pons: `scripts/queue-ab.sh SLUG COMMAND...`), otherwise

   ```sh
   pueue add -l SLUG -w DIR -- 'COMMAND >>LOG 2>&1'
   ```

   One fresh seed per experiment, shared by its arms. Add `--after ID` when it only makes sense if another task succeeds. Never `--immediate`, and never start it by hand beside the queue.
4. Write the in-flight memory entry and its `MEMORY.md` pointer: task id, label, command, commit, seed, log and results paths, worktree, and what is owed when it finishes (which reader, which breakdowns, which files take the numbers).

## Report

Per task: the verdict and its commit. Then the ids popped, the ids queued and the question each answers, failed tasks, and decisions waiting on the user. End the turn there; the next session reads the queue.
