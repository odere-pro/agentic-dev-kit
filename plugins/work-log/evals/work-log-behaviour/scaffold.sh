#!/bin/sh
set -eu
here=$(cd "$(dirname "$0")" && pwd)
src=$(cd "$here/../../src" && pwd)
cp -R "$here/fixture/." .
for pkg in devkit_worklog devkit_config devkit_privacy; do
  ln -s "$src/$pkg" "$pkg"
done
git init -q .
