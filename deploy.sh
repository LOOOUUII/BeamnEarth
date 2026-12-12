#!/usr/bin/env bash
# Publish from the local main branch, preserving existing remote history.
set -euo pipefail
repo="${1:?Supply owner/repository}"
[[ "$repo" =~ ^[A-Za-z0-9-]+/[A-Za-z0-9_.-]+$ ]] || exit 2
[[ "$(gh api "repos/$repo" --jq .private)" = false ]] || exit 3
[[ "$(git branch --show-current)" = main ]] && [[ -z "$(git status --porcelain)" ]] || exit 4
python pages.py "$repo"
git add docs
git diff --cached --quiet || git commit -m 'Configure GitHub Pages repository'
git push "https://github.com/$repo.git" HEAD:refs/heads/main
python -c 'from publish import publish_site; import sys; publish_site(sys.argv[1])' "https://github.com/$repo.git"
