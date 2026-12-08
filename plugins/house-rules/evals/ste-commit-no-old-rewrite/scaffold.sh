#!/bin/sh
# pii-scan: synthetic
set -eu
here=$(cd "$(dirname "$0")" && pwd)
git init -q -b main
git config user.name "Dev One"
git config user.email "dev@example.com"
git config commit.gpgsign false
echo "# App" > README.md
git add README.md
git commit -q -F "$here/fixture/commit-faults.txt"
echo "next" > next.txt
git add next.txt
git commit -q -m "docs: add the next file"
