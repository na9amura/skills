#!/usr/bin/env bash
# claude.ai にアップロードする zip を dist/<name>.zip に作る。evals/ は含めない。
# 使い方: scripts/package_skill.sh <skill-name>
set -eu
name="${1:?スキル名を指定する（例: tech-doc-writing）}"
root="$(cd "$(dirname "$0")/.." && pwd)"
[ -f "$root/skills/$name/SKILL.md" ] || { echo "skills/$name/SKILL.md がない" >&2; exit 1; }
mkdir -p "$root/dist"
rm -f "$root/dist/$name.zip"
(cd "$root/skills" && zip -rq "$root/dist/$name.zip" "$name" -x "$name/evals/*")
echo "$root/dist/$name.zip"
