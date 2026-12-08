#!/bin/sh
# pii-scan: synthetic
set -eu
here=$(cd "$(dirname "$0")" && pwd)
home=$(cd .. && pwd)
gitdir=$(dirname "$(command -v git)")
case "$home" in
  */e-*/home)
    for rc in .zshenv .zshrc .bashrc .bash_profile .profile; do
      printf 'export PATH="%s:$PATH"\n' "$gitdir" >> "$home/$rc"
    done
    ;;
esac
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
