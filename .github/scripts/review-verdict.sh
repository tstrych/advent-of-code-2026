#!/usr/bin/env bash
set -euo pipefail
: "${HEAD_SHA:?HEAD_SHA must name the commit whose verdict is wanted}"
gh pr view "$PR_URL" --json comments --jq '
  [ .comments[]
    | select(.author.login == "claude" or .author.login == "claude[bot]")
    | [ .body | split("\n")[] | sub("\\s+$"; "")
        | select(test("^REVIEW: (CLEAN|CHANGES) [0-9a-f]{40}$"))
        | select(endswith(" " + env.HEAD_SHA))
        | sub(" [0-9a-f]{40}$"; "") ]
    | last
    | select(. != null) ]
  | last // "REVIEW: NONE"'
