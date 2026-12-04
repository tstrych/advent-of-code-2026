#!/usr/bin/env bash
set -euo pipefail
gh pr view "$PR_URL" --json comments --jq '
  [ .comments[]
    | select(.author.login == "claude" or .author.login == "claude[bot]")
    | [ .body | split("\n")[] | sub("\\s+$"; "") | select(test("^REVIEW: (CLEAN|CHANGES)$")) ]
    | last
    | select(. != null) ]
  | last // "REVIEW: NONE"'
