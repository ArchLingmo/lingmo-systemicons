#!/bin/sh
# Brings LingmoOS's icon theme (the base of Lingmo / Lingmo-dark) up to date:
#   lingmo-theme/sync-upstream.sh [REF]      (default: main)
# Replaces src/, links/, dark/, tools/, cmake/, docs/, tests/ with upstream's and
# records the commit in UPSTREAM; our own files (lingmo-theme/, CMakeLists.txt,
# debian/, .github/) are left alone.  Review with git status, then build.
set -eu
cd "$(dirname "$0")/.."
ref=${1:-main}
git fetch https://github.com/LingmoOS/lingmo-systemicons.git "$ref:refs/remotes/upstream/$ref"
git rm -r -q --ignore-unmatch src links dark tools cmake docs tests
git checkout "upstream/$ref" -- src links dark tools cmake docs tests LICENSE README.md README.zh_CN.md
printf 'https://github.com/LingmoOS/lingmo-systemicons %s\n' "$(git rev-parse "upstream/$ref")" > UPSTREAM
echo "synced with upstream $(git log -1 --format='%h %s' "upstream/$ref")"
