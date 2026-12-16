#!/usr/bin/env python3
"""Sign the unpushed commits BASE..HEAD, one signature each, and rewrite every
reference to their old SHAs in tracked text files and later commit messages.

usage: sign.py [BASE]

BASE defaults to the parent of the oldest unsigned commit in @{upstream}..HEAD.

Each commit is rebuilt with `git commit-tree -S` from its own tree, so nothing
is merged and nothing can conflict. The branch moves only after every commit
is signed: a failure leaves the repository as it was.
"""
import os
import re
import subprocess
import sys
import tempfile

SIGNED = "GU"  # %G?: good signature, with or without a trusted key
# A SHA after "-" or "/" is part of a name on disk (anchor-1234567, runs/1234567),
# which signing does not rename. A commit URL is the exception.
SHA = re.compile(rb"(?<![0-9A-Za-z])(?:(?<![-/])|(?<=/commit/))[0-9a-f]{7,40}(?![0-9A-Za-z])")


def git(*args, stdin=None, env=None, check=True):
    return subprocess.run(
        ("git",) + args, input=stdin, stdout=subprocess.PIPE, env=env, check=check
    ).stdout


def text(*args, **kwargs):
    return git(*args, **kwargs).decode().strip()


def rewrite(data, renamed):
    """Replace each abbreviation (7+ digits) of an old SHA with the new SHA at the same length."""

    def swap(match):
        for old, new in renamed.items():
            if old.startswith(match[0]):
                return new[: len(match[0])]
        return match[0]

    return SHA.sub(swap, data)


def rewrite_tree(commit, renamed, index):
    """The commit's tree, with old SHAs rewritten in its text files."""
    if renamed:
        pattern = b"|".join(old[:7] for old in renamed).decode()
        hits = git("grep", "-zlIE", pattern, commit, check=False)  # exit 1: no hit
    else:
        hits = b""
    if not hits:
        return text("rev-parse", commit + "^{tree}")

    env = {**os.environ, "GIT_INDEX_FILE": index}
    git("read-tree", commit, env=env)
    for hit in hits.rstrip(b"\0").split(b"\0"):
        path = os.fsdecode(hit.split(b":", 1)[1])
        mode, _, blob = text("--literal-pathspecs", "ls-tree", commit, "--", path).split("\t")[0].split()
        fixed = text("hash-object", "-w", "--stdin", stdin=rewrite(git("cat-file", "blob", blob), renamed))
        git("update-index", "--cacheinfo", mode, fixed, path, env=env)
    return text("write-tree", env=env)


def sign(commit, parent, tree, message):
    name, email, date = text("log", "-1", "--format=%an%x00%ae%x00%ad", "--date=raw", commit).split("\0")
    env = {**os.environ, "GIT_AUTHOR_NAME": name, "GIT_AUTHOR_EMAIL": email, "GIT_AUTHOR_DATE": date}
    # ponytail: three tries per commit, then give up with nothing changed.
    # Make it resumable if re-touching for the commits already signed gets old.
    for _ in range(3):
        done = subprocess.run(
            ("git", "commit-tree", "-S", "-p", parent, tree), input=message, stdout=subprocess.PIPE, env=env
        )
        if not done.returncode:
            return done.stdout.decode().strip()
        print(f"no signature for {commit[:7]}, trying again: touch the key", file=sys.stderr)
    sys.exit("gave up after 3 tries. Nothing was changed.")


def main():
    os.chdir(text("rev-parse", "--show-toplevel"))
    text("symbolic-ref", "HEAD")  # fails on a detached HEAD: there is no branch to move
    head = text("rev-parse", "HEAD")
    upstream = text("rev-parse", "--verify", "-q", "@{upstream}", check=False)

    if len(sys.argv) > 1:
        base = text("rev-parse", "--verify", sys.argv[1] + "^{commit}")
    elif upstream:
        log = text("log", "--reverse", "--format=%G? %H", upstream + "..HEAD").split("\n")
        unsigned = [line[2:] for line in log if line and line[0] not in SIGNED]
        if not unsigned:
            sys.exit("Nothing to sign.")
        base = text("rev-parse", unsigned[0] + "^")
    else:
        sys.exit("No upstream: name BASE, the last commit to leave alone.")

    if subprocess.run(("git", "merge-base", "--is-ancestor", base, head)).returncode:
        sys.exit("BASE is not an ancestor of HEAD.")
    if upstream and subprocess.run(("git", "merge-base", "--is-ancestor", upstream, base)).returncode:
        sys.exit("BASE..HEAD holds pushed commits. Refusing to rewrite them.")
    if text("rev-list", "--merges", base + "..HEAD"):
        # ponytail: linear history only. Carry every parent through `renamed` to support merges.
        sys.exit("BASE..HEAD holds a merge commit. Sign this range by hand.")

    renamed = {}  # old SHA -> new SHA, as bytes
    parent = base
    with tempfile.TemporaryDirectory() as tmp:
        for commit in text("rev-list", "--reverse", base + "..HEAD").split():
            message = git("cat-file", "commit", commit).split(b"\n\n", 1)[1]
            tree = rewrite_tree(commit, renamed, os.path.join(tmp, "index"))
            parent = sign(commit, parent, tree, rewrite(message, renamed))
            renamed[commit.encode()] = parent.encode()
            print(commit[:7], "->", parent[:7], text("log", "-1", "--format=%s", parent), flush=True)

    # --keep carries uncommitted work across, and refuses if it touches a rewritten file.
    if subprocess.run(("git", "reset", "-q", "--keep", parent)).returncode:
        sys.exit(f"Signed, but the branch did not move. Stash, then: git reset --keep {parent}")

    status = text("log", "--format=%G?", base + "..HEAD").split()
    if any(s not in SIGNED for s in status):
        sys.exit(f"Signature check failed: {' '.join(status)}. Undo with: git reset --keep {head}")
    diff = text("diff", "-U0", head, "HEAD")
    print(f"\n{len(status)} commits signed.", "Rewritten references:\n" + diff if diff else "Trees unchanged.")


if __name__ == "__main__":
    main()
