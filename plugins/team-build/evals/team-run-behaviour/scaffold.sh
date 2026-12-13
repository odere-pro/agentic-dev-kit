#!/bin/sh
set -eu
here=$(cd "$(dirname "$0")" && pwd)
src=$(cd "$here/../../src" && pwd)
cp -R "$here/fixture/." .
ln -s "$src/devkit_tasks" devkit_tasks
git init -q .
