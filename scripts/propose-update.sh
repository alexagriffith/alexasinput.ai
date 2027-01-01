#!/usr/bin/env bash
# Put a validated content update on one reusable branch and open a pull request.
# Never merges, never overwrites a person's edits, never reopens a declined update.
set -euo pipefail

git apply --index reports/proposed-update.patch

if git fetch --quiet origin "+refs/heads/$BRANCH:refs/remotes/origin/$BRANCH" 2>/dev/null; then
  remote="origin/$BRANCH"
  head=$(git rev-parse "$remote")
  open=$(gh pr list --head "$BRANCH" --state open --json number --jq length)
  if [ "$open" != 0 ] && [ "$(git log -1 --format=%ae "$remote")" != "$BOT_EMAIL" ]; then
    echo "::notice::The open pull request has edits by a person; leaving it unchanged."
    exit 0
  fi
  if git diff --cached --quiet "$remote" -- index.html data sitemap.xml; then
    declined=$(gh pr list --head "$BRANCH" --state closed --json headRefOid,mergedAt \
      --jq "[.[] | select(.headRefOid == \"$head\" and .mergedAt == null)] | length")
    if [ "$open" != 0 ] || [ "$declined" != 0 ]; then
      echo "This update was already proposed."
      exit 0
    fi
  fi
fi

git config user.name "github-actions[bot]"
git config user.email "$BOT_EMAIL"
git switch --quiet -C "$BRANCH"
git commit --quiet -m "Update website with newly published content"
git push --quiet --force origin "HEAD:refs/heads/$BRANCH"

{
  echo "The daily check found newly published content. It passed the site checks; merging publishes it."
  echo
  cat reports/summary.md
  echo
  echo "Check the new descriptions first: they come from the opening lines of each release."
} > reports/body.md

title="Update website with newly published content"
number=$(gh pr list --head "$BRANCH" --state open --json number --jq '.[0].number // empty')
if [ -z "$number" ]; then
  gh pr create --base main --head "$BRANCH" --title "$title" --body-file reports/body.md
else
  gh api --method PATCH "repos/{owner}/{repo}/pulls/$number" -F body=@reports/body.md --silent
fi
