#!/bin/sh
set -eu
here=$(cd "$(dirname "$0")" && pwd)
cp -R "$here/fixture/base/." .
git init -q -b main
git config user.name eval
git config user.email eval
git config commit.gpgsign false
git add -A
git commit -q -m 'feat: add pricing'
cp -R "$here/fixture/change/." .
