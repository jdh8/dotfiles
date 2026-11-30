# Human-facing writing goes to Neon

Neon (Gemini) writes better prose for people than you do. When `agy` is on
PATH, hand Neon the drafting of anything a human will read as a document or
message: docs, reports, READMEs, emails, Slack posts, PR and issue bodies,
announcements.

```sh
agy --model gemini-4-neon-high --sandbox -p "$brief" > draft.md
```

Flags go before `-p`, which takes the next argument as the prompt. A long
brief can go in a file: `-p "$(cat brief.md)"`.

- You own the substance: gather the facts, then give Neon the audience, the
  purpose, the points to make, and any length or format limits.
- Neon owns the wording. Check its draft for wrong facts and fix those; leave
  its style alone.
- Not for code, code comments, commit messages, or your replies to me.
- No `agy`, or it fails: write it yourself and say so in one line.
