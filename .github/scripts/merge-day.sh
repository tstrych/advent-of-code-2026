#!/usr/bin/env bash
set -euo pipefail
other_workflow="$1"
export OTHER_JOB="$2"
script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

run_id="$(gh run list --workflow "$other_workflow" --commit "$HEAD_SHA" --limit 1 --json databaseId \
  --jq '.[0].databaseId // empty')"
if [ -z "$run_id" ]; then
  echo "no $other_workflow run for $HEAD_SHA yet: not merging"
  exit 0
fi
conclusion="$(gh run view "$run_id" --json jobs --jq '.jobs[] | select(.name == env.OTHER_JOB) | .conclusion')"
if [ "$conclusion" != "success" ]; then
  echo "$other_workflow job $OTHER_JOB for $HEAD_SHA is '${conclusion:-pending}': not merging"
  exit 0
fi
verdict="$("$script_dir/review-verdict.sh")"
if [ "$verdict" != "REVIEW: CLEAN" ]; then
  echo "latest verdict is '$verdict': not merging"
  exit 0
fi
if ! gh pr merge --merge --delete-branch "$PR_URL"; then
  state="$(gh pr view "$PR_URL" --json state --jq .state)"
  [ "$state" = "MERGED" ] || exit 1
fi
