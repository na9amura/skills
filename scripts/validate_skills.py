#!/usr/bin/env python3
"""skills/ 配下のスキルを静的に検査する。

検査内容:
  - SKILL.md の frontmatter（必須キー、許可キー、name の形式、description の長さ）
  - name とフォルダ名の一致
  - 本文の「<skill-name> を使う」が、このリポジトリにあるスキルを指しているか
  - evals/<case>/ のテストケースが（evals/ がなければ警告のみ） `claude plugin eval` の読める形式か
  - evals/trigger-queries.json の形式

使い方: python3 scripts/validate_skills.py [skills ディレクトリ]
問題が 1 件でもあれば終了コード 1 を返す。
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import yaml

FRONTMATTER_RE = re.compile(r"^---\n(.*?)\n---\n?(.*)$", re.DOTALL)
NAME_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
CASE_NAME_RE = re.compile(r"^[a-z][a-z0-9-]*$")
SKILL_REF_RE = re.compile(r"([a-z0-9]+(?:-[a-z0-9]+)+) ?を使う")

SKILL_ALLOWED_KEYS = {"name", "description", "license", "allowed-tools", "metadata", "compatibility"}
PROMPT_ALLOWED_KEYS = {"tags", "max_turns", "timeout_seconds", "allowed_tools"}
GRADER_REQUIRED_KEYS = {"type", "focus", "weight"}
RESERVED_CASE_NAMES = {"results", "mocks", "node_modules", "files", "true", "false", "null"}
MAX_DESCRIPTION = 1024
MAX_SKILL_LINES = 500


def split_frontmatter(text: str) -> tuple[dict | None, str, str | None]:
    """(frontmatter, body, error) を返す。"""
    m = FRONTMATTER_RE.match(text)
    if not m:
        return None, text, "frontmatter（--- で囲んだ YAML）がない"
    try:
        data = yaml.safe_load(m.group(1))
    except yaml.YAMLError as e:
        return None, m.group(2), f"frontmatter の YAML が不正: {e}"
    if not isinstance(data, dict):
        return None, m.group(2), "frontmatter が YAML の辞書になっていない"
    return data, m.group(2), None


def check_skill_md(skill_dir: Path, known: set[str]) -> list[str]:
    errors: list[str] = []
    path = skill_dir / "SKILL.md"
    if not path.is_file():
        return [f"{skill_dir}: SKILL.md がない"]
    text = path.read_text(encoding="utf-8")
    fm, body, err = split_frontmatter(text)
    if err:
        return [f"{path}: {err}"]

    extra = set(fm) - SKILL_ALLOWED_KEYS
    if extra:
        errors.append(f"{path}: 許可されていないキー: {', '.join(sorted(extra))}")

    name = fm.get("name")
    if not isinstance(name, str) or not name.strip():
        errors.append(f"{path}: name がない")
    else:
        if not NAME_RE.match(name) or len(name) > 64:
            errors.append(f"{path}: name '{name}' は 64 文字以内の kebab-case にする")
        if name != skill_dir.name:
            errors.append(f"{path}: name '{name}' がフォルダ名 '{skill_dir.name}' と一致しない")

    desc = fm.get("description")
    if not isinstance(desc, str) or not desc.strip():
        errors.append(f"{path}: description がない")
    else:
        if len(desc) > MAX_DESCRIPTION:
            errors.append(f"{path}: description が {len(desc)} 文字（上限 {MAX_DESCRIPTION}）")
        if "<" in desc or ">" in desc:
            errors.append(f"{path}: description に < や > を含めない")

    if not body.strip():
        errors.append(f"{path}: 本文が空")
    lines = text.count("\n") + 1
    if lines > MAX_SKILL_LINES:
        errors.append(f"{path}: {lines} 行（目安 {MAX_SKILL_LINES} 行以内。詳細は references/ に分ける）")

    for ref in sorted(set(SKILL_REF_RE.findall(body))):
        if ref not in known:
            errors.append(f"{path}: 本文が参照するスキル '{ref}' がこのリポジトリにない")

    nested = [p for p in skill_dir.rglob("SKILL.md") if p != path and "evals" not in p.relative_to(skill_dir).parts[:1]]
    for p in nested:
        errors.append(f"{p}: SKILL.md はスキル直下に 1 つだけ置く")
    return errors


def check_case(case_dir: Path) -> list[str]:
    errors: list[str] = []
    name = case_dir.name
    if not CASE_NAME_RE.match(name) or name in RESERVED_CASE_NAMES:
        errors.append(f"{case_dir}: ケース名は英小文字で始まる kebab-case にし、予約名を避ける")

    prompt = case_dir / "prompt.md"
    if not prompt.is_file():
        errors.append(f"{case_dir}: prompt.md がない")
    else:
        fm, body, err = split_frontmatter(prompt.read_text(encoding="utf-8"))
        if err:
            errors.append(f"{prompt}: {err}")
        else:
            extra = set(fm) - PROMPT_ALLOWED_KEYS
            if extra:
                errors.append(f"{prompt}: 許可されていないキー: {', '.join(sorted(extra))}")
            if not body.strip():
                errors.append(f"{prompt}: プロンプト本文が空")

    case_yaml = case_dir / "case.yaml"
    if not case_yaml.is_file():
        errors.append(f"{case_dir}: case.yaml がない")
    else:
        try:
            data = yaml.safe_load(case_yaml.read_text(encoding="utf-8")) or {}
        except yaml.YAMLError as e:
            data = {}
            errors.append(f"{case_yaml}: YAML が不正: {e}")
        if not isinstance(data.get("schema_version"), str):
            errors.append(f"{case_yaml}: schema_version を文字列（\"1.1\" のように引用符付き）で書く")
        if data.get("name") != name:
            errors.append(f"{case_yaml}: name がフォルダ名 '{name}' と一致しない")
        if not str(data.get("expected_outcome", "")).strip():
            errors.append(f"{case_yaml}: expected_outcome がない")
        script = (data.get("context") or {}).get("scaffold_script")
        if script and not (case_dir / script).is_file():
            errors.append(f"{case_yaml}: scaffold_script '{script}' がない")

    graders = sorted((case_dir / "graders").glob("*.md")) if (case_dir / "graders").is_dir() else []
    if not graders:
        errors.append(f"{case_dir}: graders/*.md が 1 つもない")
    for g in graders:
        fm, body, err = split_frontmatter(g.read_text(encoding="utf-8"))
        if err:
            errors.append(f"{g}: {err}")
            continue
        missing = GRADER_REQUIRED_KEYS - set(fm)
        if missing:
            errors.append(f"{g}: frontmatter に {', '.join(sorted(missing))} がない")
        if not body.strip():
            errors.append(f"{g}: 判定文が空")
    return errors


def check_trigger_queries(path: Path) -> list[str]:
    try:
        items = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        return [f"{path}: JSON が不正: {e}"]
    if not isinstance(items, list) or not items:
        return [f"{path}: 空でない配列にする"]
    errors: list[str] = []
    for i, item in enumerate(items):
        if not isinstance(item, dict) or not isinstance(item.get("query"), str) or not isinstance(item.get("should_trigger"), bool):
            errors.append(f"{path}[{i}]: {{\"query\": str, \"should_trigger\": bool}} の形にする")
    flags = {item.get("should_trigger") for item in items if isinstance(item, dict)}
    if flags != {True, False}:
        errors.append(f"{path}: should_trigger が true と false の両方を含むようにする")
    return errors


def main() -> int:
    root = Path(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent / "skills")
    skill_dirs = sorted(p for p in root.iterdir() if p.is_dir() and not p.name.startswith("."))
    if not skill_dirs:
        print(f"{root}: スキルが見つからない")
        return 1
    known = {p.name for p in skill_dirs}

    errors: list[str] = []
    warnings: list[str] = []
    for skill_dir in skill_dirs:
        errors += check_skill_md(skill_dir, known)
        evals = skill_dir / "evals"
        if not evals.is_dir():
            warnings.append(f"{skill_dir}: evals/ がない（評価ケースを置くことを推奨）")
            continue
        cases = sorted(p for p in evals.iterdir() if p.is_dir() and p.name != "results")
        if not cases:
            errors.append(f"{evals}: テストケースがない")
        for case in cases:
            errors += check_case(case)
        trigger = evals / "trigger-queries.json"
        if trigger.is_file():
            errors += check_trigger_queries(trigger)

    for w in warnings:
        print(f"警告  {w}")
    for e in errors:
        print(f"NG  {e}")
    print(f"{len(skill_dirs)} スキルを検査、問題 {len(errors)} 件、警告 {len(warnings)} 件")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
