#!/bin/sh
set -eu
exec "$(dirname "$0")/robloxset" init "${1:-.}"
