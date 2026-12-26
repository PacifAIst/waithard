#!/bin/sh
#
# Puts what `cargo xtask pack` makes on the branch "online", as its only commit. Cloudflare looks at that branch and
# has everything ready there, so it needs no Rust: whatever comes here is online a minute later. Test before.
#
#   cargo xtask pack && ./online.sh
#
set -eu
cd "$(dirname "$0")"
[ -f ready/server/index.js ] || { echo "First: cargo xtask pack" >&2; exit 1; }
[ -z "$(git status --porcelain)" ] || { echo "Commit first. The branch says which commit it was made from." >&2; exit 1; }
FROM=$(git rev-parse --short HEAD)

cp LICENSE ready/
cat > ready/README.md <<TEXT
The game as it is online, made by \`cargo xtask pack\` from commit $FROM of the branch main. The source is there.
TEXT
export GIT_INDEX_FILE="$PWD/.git/online"
rm -f "$GIT_INDEX_FILE"
git --work-tree=ready add --all --force .
COMMIT=$(git commit-tree "$(git write-tree)" -m "Online, from $FROM")
rm -f "$GIT_INDEX_FILE"
unset GIT_INDEX_FILE
git push --force origin "$COMMIT:refs/heads/online"
