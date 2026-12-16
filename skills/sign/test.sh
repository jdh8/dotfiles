#!/bin/sh
# Self-check for sign.py: a throwaway repo and a stub in place of gpg, so no key is needed.
set -eu
here=$(cd "$(dirname "$0")" && pwd)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cd "$tmp"

cat > gpg <<'EOF'
#!/bin/sh
case "$*" in
*--verify*) echo '[GNUPG:] GOODSIG 0000000000000000 stub' ;;
*) cat > /dev/null
   printf '\n[GNUPG:] SIG_CREATED \n' >&2
   printf '%s\n' '-----BEGIN PGP SIGNATURE-----' '' 'stub' '-----END PGP SIGNATURE-----' ;;
esac
EOF
chmod +x gpg

git init -q repo
cd repo
git config gpg.program "$tmp/gpg"
git config gpg.format openpgp
git config user.name Test
git config user.email test@example.com
commit() { git add -A && git commit -q --no-gpg-sign -m "$1"; }

echo '# Changelog' > CHANGELOG.md
echo scratch > notes.txt
commit base
base=$(git rev-parse HEAD)

echo '- one' >> CHANGELOG.md
commit one
one=$(git rev-parse HEAD)

# Adjacent changelog lines: the case that conflicts under a plain rebase.
echo "- two, fixes $(git rev-parse --short "$one")" >> CHANGELOG.md
commit "two, follow-up to $(git rev-parse --short "$one")"
two=$(git rev-parse HEAD)

echo "- three, reverts $two" >> CHANGELOG.md
# Names on disk keep the old SHA; a commit URL follows the new one.
printf '%s\n' "~/ab/anchor-$one" "runs/$one/log" "https://example.com/commit/$one" > paths.txt
commit three
old=$(git rev-parse HEAD)

echo dirty >> notes.txt   # uncommitted work must survive

python3 "$here/sign.py" "$base"

fail() { echo "FAIL: $1" >&2; exit 1; }
short() { git rev-parse --short "$1"; }
stale="$(short "$one")|$(short "$two")"

[ "$(git rev-list --count "$base..HEAD")" = 3 ] || fail 'commit count'
git log --format=%G? "$base..HEAD" | grep -qv '[GU]' && fail 'unsigned commit left'
git grep -qE "$stale" HEAD -- ':!paths.txt' && fail 'old SHA left in a file'
git log --format=%B "$base..HEAD" | grep -qE "$stale" && fail 'old SHA left in a message'
grep -q "fixes $(short HEAD~2)\$" CHANGELOG.md || fail 'short SHA not rewritten'
grep -q "reverts $(git rev-parse HEAD~1)\$" CHANGELOG.md || fail 'full SHA not rewritten'
git log -1 --format=%s HEAD~1 | grep -q "follow-up to $(short HEAD~2)\$" || fail 'message not rewritten'
[ "$(git diff --numstat "$old" HEAD -- CHANGELOG.md | cut -f1)" = 2 ] || fail 'more than the SHA lines changed'
printf '%s\n' "~/ab/anchor-$one" "runs/$one/log" "https://example.com/commit/$(git rev-parse HEAD~2)" |
    cmp -s - paths.txt || fail 'path names or commit URL'
[ "$(tail -n1 notes.txt)" = dirty ] || fail 'uncommitted work lost'
echo PASS
