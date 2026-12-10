#!/usr/bin/env bash
# Clone the OCA repositories CalERP depends on, at the pinned commits.
#
#   deploy/fetch_oca.sh [TARGET_DIR]           clone/check out pinned commits (default: ./oca)
#   deploy/fetch_oca.sh --update [TARGET_DIR]  move each repo to the latest 19.0 commit and
#                                              rewrite oca-repos.txt (test before deploying!)
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
PINS="$HERE/oca-repos.txt"
UPDATE=0
if [[ "${1:-}" == "--update" ]]; then UPDATE=1; shift; fi
TARGET="${1:-$HERE/../oca}"
mkdir -p "$TARGET"

tmp="$(mktemp)"
grep -v '^\s*#' "$PINS" | grep -v '^\s*$' | while read -r repo sha; do
    dir="$TARGET/$repo"
    url="https://github.com/OCA/$repo.git"
    if [[ ! -d "$dir/.git" ]]; then
        git init -q "$dir"
        git -C "$dir" remote add origin "$url"
    fi
    if [[ $UPDATE == 1 ]]; then
        git -C "$dir" fetch -q --depth 1 origin 19.0
    else
        git -C "$dir" fetch -q --depth 1 origin "$sha"
    fi
    git -C "$dir" checkout -q --force FETCH_HEAD
    new_sha="$(git -C "$dir" rev-parse HEAD)"
    echo "$repo $new_sha" >> "$tmp"
    echo "  $repo @ ${new_sha:0:12}"
done

if [[ $UPDATE == 1 ]]; then
    { grep '^\s*#' "$PINS"; cat "$tmp"; } > "$PINS.new" && mv "$PINS.new" "$PINS"
    echo "Updated $PINS"
fi
rm -f "$tmp"
