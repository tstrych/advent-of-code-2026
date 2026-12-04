#!/usr/bin/env bash
# Prints the latest AI review verdict on a PR: REVIEW: CLEAN, REVIEW: CHANGES or REVIEW: NONE.
# Only comments by the Claude GitHub App count (anyone else could type a verdict); in each comment the
# last line that is exactly a verdict wins, and the newest such comment is the PR's verdict.
# Env: PR_URL, GH_TOKEN (pull-requests: read), GH_REPO.
set -euo pipefail
gh pr view "$PR_URL" --json comments --jq '
  [ .comments[]
    | select(.author.login == "claude" or .author.login == "claude[bot]")
    | [ .body | split("\n")[] | sub("\\s+$"; "") | select(test("^REVIEW: (CLEAN|CHANGES)$")) ]
    | last
    | select(. != null) ]
  | last // "REVIEW: NONE"'
