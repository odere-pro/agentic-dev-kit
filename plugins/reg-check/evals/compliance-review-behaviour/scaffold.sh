#!/bin/sh
set -eu
here=$(cd "$(dirname "$0")" && pwd)
plugin=$(cd "$here/../.." && pwd)
cp -R "$plugin/tests/fixtures/demo/." .
rm -rf demo_gate/__pycache__
for pkg in devkit_regcheck devkit_config devkit_privacy; do
  ln -s "$plugin/src/$pkg" "$pkg"
done
git init -q .
