#!/bin/bash
set -eu
root=$(cd "$(dirname "$0")" && pwd)
tmp=$(mktemp -d)
echo "$tmp"
mkdir "$tmp/kit"
cp "$root"/{robloxset,brief.py,catalog.py,placement.py,place.luau,workflow.py,routes.txt,ROUTER.md,toolchains.json,library.py,library.luau} "$tmp/kit/"
cp -R "$root/skills" "$root/references" "$tmp/kit/"
cd "$tmp/kit"
git init -q
git add .
git -c user.email=test@example.com -c user.name=test commit -qm test
./robloxset init "$tmp/game one" --lite --no-studio
cd "$tmp/game one"
r=tools/robloxset/robloxset
"$r" check
echo existing >> AGENTS.md
"$tmp/kit/robloxset" init . --lite --no-studio
test "$(grep -c ROUTER AGENTS.md)" = 1
grep existing AGENTS.md
"$r" guide systems data
echo 'print("hello")' > src/server/Test.server.luau
"$r" check
git add .
git -c user.email=test@example.com -c user.name=test commit -qm test
git -c protocol.file.allow=always clone --recurse-submodules . "$tmp/copy"
cd "$tmp/copy"
"$r" guide qa
test -z "$(git status --porcelain)"
echo 'local number: number = "broken"' > src/server/Broken.server.luau
if "$r" check > "$tmp/negative.log" 2>&1; then exit 1; fi
grep -q 'Broken.server.luau' "$tmp/negative.log"
mkdir "$tmp/old"
echo '{"name":"preserve"}' > "$tmp/old/custom.project.json"
"$tmp/kit/robloxset" init "$tmp/old" --lite --no-studio
test ! -e "$tmp/old/default.project.json"
grep -q preserve "$tmp/old/custom.project.json"
echo PASS
