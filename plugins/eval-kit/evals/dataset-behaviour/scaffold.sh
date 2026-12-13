#!/bin/sh
set -eu
here=$(cd "$(dirname "$0")" && pwd)
src=$(cd "$here/../../src" && pwd)
cp -R "$here/fixture/." .
for pkg in devkit_evals devkit_config; do
  ln -s "$src/$pkg" "$pkg"
done
git init -q .
