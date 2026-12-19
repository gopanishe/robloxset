#!/bin/bash
set -eu
root=$(cd "$(dirname "$0")/.." && pwd)
tmp=$(mktemp -d)
echo "$tmp"
mkdir "$tmp/kit"
cp "$root"/{robloxset,ROUTER.md} "$tmp/kit/"
cp -R "$root/runtime" "$root/skills" "$root/references" "$tmp/kit/"
cd "$tmp/kit"
git init -q
git add .
git -c user.email=test@example.com -c user.name=test commit -qm test
./robloxset init "$tmp/game one"
cd "$tmp/game one"
r="$tmp/kit/robloxset"
test -f .robloxset.json
test ! -e tools/robloxset
test ! -e .gitmodules
test ! -e .agents/skills
"$r" router | grep "Roblox Director"
"$r" brief "сделай карту" | grep rs-world
"$r" brief "Сделай карту в стиле Steal an Egg" --topic world --topic art > "$tmp/egg.log"
head -10 "$tmp/egg.log" | grep "rs-assets rs-visual"
"$r" review | grep "rs-visual skill — vault —"
"$r" map start TestZone
"$r" review | grep "Пропущено: rs-assets"
"$r" study world > "$tmp/study.log"
"$r" review plan "landmark" | grep landmark
"$r" review check "spawn" | grep spawn
"$r" review | grep "rs-world skill ✓ vault ✓"
"$r" review | grep "rs-visual skill ✓ vault ✓"
"$r" brief "пещера" > "$tmp/brief.log"
"$r" review | grep "rs-world skill — vault —"
"$r" check
"$r" doctor --lite
"$r" guide quality --rubric animation
"$r" brief shop --topic shop --module Shop | grep Receipts
echo local-only >> "docs/roblox/Project Hub.md"
echo local-only >> ROADMAP.md
echo existing >> AGENTS.md
"$tmp/kit/robloxset" init
test "$(grep -c "robloxset router" AGENTS.md)" = 1
grep existing AGENTS.md
grep local-only "docs/roblox/Project Hub.md"
grep local-only ROADMAP.md
test ! -e docs/roblox/project.uuid
"$r" guide systems data
echo 'print("hello")' > src/server/Test.server.luau
"$r" check
git add .
git -c user.email=test@example.com -c user.name=test commit -qm test
git clone . "$tmp/copy"
cd "$tmp/copy"
"$r" guide qa
test -z "$(git status --porcelain)"
echo 'local number: number = "broken"' > src/server/Broken.server.luau
if "$r" check > "$tmp/negative.log" 2>&1; then exit 1; fi
grep -q 'Broken.server.luau' "$tmp/negative.log"
mkdir "$tmp/old"
echo '{"name":"preserve"}' > "$tmp/old/custom.project.json"
"$tmp/kit/robloxset" init "$tmp/old"
test ! -e "$tmp/old/default.project.json"
grep -q preserve "$tmp/old/custom.project.json"
test -f "docs/roblox/Project Hub.md"
"$r" map build Port forest --seed 42
test -f docs/roblox/maps/Port/forest-*/Map.rbxmx
"$r" map next Port | grep rs-art
echo PASS
