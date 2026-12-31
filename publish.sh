#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"

message="${1:-Update site}"
site_repo="https://github.com/HTCdev-Reborn/HTCdev-Reborn.github.io.git"
site_url="https://htcdev-reborn.pages.dev"
work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT

python3 -B hv_revival.py --skip-fetch --base-url "$site_url"

if [ -e archive/revival/member ] || grep -rqE "name=[\"']XID[\"']" --include='*.html' archive/revival; then
  echo "Stopped: the built site contains account pages or sign-in tokens." >&2
  exit 1
fi

git clone -q --depth 1 "$site_repo" "$work/site"
rsync -a --delete --exclude .git --exclude .github --exclude /closed.json --exclude .DS_Store archive/revival/ "$work/site/"

save() {
  git -C "$1" add -A
  if git -C "$1" diff --cached --quiet; then
    echo "$2: nothing new"
  else
    git -C "$1" commit -q -m "$message"
    echo "$2: saved"
  fi
  git -C "$1" push -q
}

git -C "$work/site" config user.name "$(git config user.name)"
git -C "$work/site" config user.email "$(git config user.email)"
save . "Code"
save "$work/site" "Site"
echo "Published. The live sites update in about a minute."
