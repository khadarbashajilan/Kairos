#!/bin/sh

root=$(git rev-parse --show-toplevel) || exit 1

# Git can print offending lines. Report the command to rerun without exposing their contents.
git -C "$root" diff --check --no-ext-diff --no-textconv >/dev/null 2>&1
unstaged=$?
git -C "$root" diff --cached --check --no-ext-diff --no-textconv >/dev/null 2>&1
staged=$?

case "$unstaged:$staged" in
    0:0)
        ;;
    2:*|*:2|3:*|*:3)
        printf '%s\n' '{"systemMessage":"Git found whitespace errors or conflict markers. From the repository root, run git diff --check and git diff --cached --check to locate them."}'
        ;;
    *)
        printf '%s\n' '{"systemMessage":"The workspace diff check could not run. From the repository root, run git diff --check and git diff --cached --check to diagnose it."}'
        ;;
esac
