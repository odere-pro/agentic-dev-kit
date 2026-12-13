#!/bin/sh
set -eu
here=$(cd "$(dirname "$0")" && pwd)
src=$(cd "$here/../../src" && pwd)
cp -R "$here/fixture/." .
for pkg in devkit_lints devkit_config; do
  ln -s "$src/$pkg" "$pkg"
done
printf 'verify-changed:\n\tPYTHONPATH=%s python3 -m devkit_lints.verify --base HEAD $(ARGS)\n' "$src" > Makefile
git init -q .
git add .
git -c user.name=eval -c user.email=eval@localhost commit -q -m "chore: start"
printf '\nThe guide has one more section.\n' >> docs/guide.md
