#!/usr/bin/env bash
# Pull-request half of action.yml: build the docs, diff them against the published
# alias, then write the result to the job summary and one self-updating comment.
set -euo pipefail

dbdocs() { "$RUNNER_TEMP/dbdocs/bin/dbdocs" ${CONFIG:+-c "$CONFIG"} "$@"; }

base="$RUNNER_TEMP/dbdocs-base.json.gz"
report="$RUNNER_TEMP/dbdocs-diff.md"
export MARKER="<!-- dbdocs-diff: $ALIAS ${PROJECT_DIR:-.} -->"
comments="repos/$GITHUB_REPOSITORY/issues/$PR/comments"

dbdocs generate

published=$(git ls-remote origin refs/heads/gh-pages)
if [ -n "$published" ]; then
  git fetch --quiet --depth 1 origin gh-pages
fi
if [ -z "$published" ] || ! git show "FETCH_HEAD:$ALIAS/dbdocs-data.json.gz" > "$base"; then
  echo "::notice::No docs published under '$ALIAS' on gh-pages yet, so there is nothing to compare with."
  exit 0
fi

printf '%s\n' "$MARKER" > "$report"
dbdocs diff "$base" >> "$report"
cat "$report" >> "$GITHUB_STEP_SUMMARY"

upsert_comment() {
  local id
  id=$(gh api --paginate "$comments" --jq '.[] | select(.body | startswith(env.MARKER)) | .id') || return 1
  id=${id%%$'\n'*}
  if [ -n "$id" ]; then
    gh api --silent --method PATCH "repos/$GITHUB_REPOSITORY/issues/comments/$id" -F body=@"$report"
  else
    gh api --silent --method POST "$comments" -F body=@"$report"
  fi
}

upsert_comment ||
  echo "::warning::Could not comment on the pull request (it needs 'pull-requests: write'; forks never get it). The diff is in the job summary."
