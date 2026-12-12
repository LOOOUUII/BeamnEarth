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
if gh api "repos/$repo/pages" --silent 2>/dev/null; then
 method=PUT
else
 method=POST
fi
printf '%s' '{"build_type":"legacy","source":{"branch":"main","path":"/docs"}}' | gh api "repos/$repo/pages" -X "$method" --input - --silent
gh api "repos/$repo/pages" --jq .html_url
