#!/usr/bin/env python3
"""Checks every skill in this repository. Needs PyYAML. Exits 1 on any problem."""
import json
import re
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
ALLOWED = {"name", "description", "license", "compatibility", "metadata", "allowed-tools"}
FENCE = re.compile(r"^```.*?^```", re.S | re.M)
# Skills must work in any agent, so instructions may not depend on one product.
VENDOR = re.compile(r"\b(claude|anthropic|openai|chatgpt|codex|gemini|copilot|windsurf)\b", re.I)
LINK = re.compile(r"\[[^\]]*\]\(([^)\s]+)\)")


def frontmatter(path: Path) -> tuple[dict, str]:
    match = re.match(r"---\n(.*?)\n---\n(.*)", path.read_text(encoding="utf-8"), re.S)
    if not match:
        raise ValueError("missing frontmatter")
    data = yaml.safe_load(match.group(1))
    if not isinstance(data, dict):
        raise ValueError("frontmatter is not a mapping")
    return data, match.group(2)


def check_skill(folder: Path) -> list[str]:
    try:
        meta, body = frontmatter(folder / "SKILL.md")
    except (OSError, ValueError, yaml.YAMLError) as error:
        return [str(error)]
    problems = []
    if extra := set(meta) - ALLOWED:
        problems.append(f"fields outside the Agent Skills standard: {sorted(extra)}")
    name = str(meta.get("name", ""))
    if name != folder.name:
        problems.append(f"name '{name}' differs from folder")
    if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", name) or len(name) > 64:
        problems.append("name must be kebab-case, at most 64 characters")
    description = str(meta.get("description", ""))
    if not 1 <= len(description) <= 1024:
        problems.append(f"description is {len(description)} characters; allowed 1 to 1024")
    if re.search(r"[<>]", description):
        problems.append("description contains angle brackets")
    if len(body.splitlines()) > 500:
        problems.append("SKILL.md is over 500 lines; move detail to references/")

    linked = set()
    for doc in [folder / "SKILL.md", *folder.glob("references/*.md")]:
        text = doc.read_text(encoding="utf-8")
        if len(re.findall(r"^```", text, re.M)) % 2:
            problems.append(f"{doc.name}: unbalanced code fence")
        for target in LINK.findall(FENCE.sub("", text)):
            if re.match(r"[a-z]+:|#", target):
                continue
            path = (doc.parent / target.split("#")[0]).resolve()
            if not path.exists():
                problems.append(f"{doc.name}: broken link {target}")
            linked.add(path)
    for doc in folder.glob("references/*.md"):
        if doc.resolve() not in linked:
            problems.append(f"references/{doc.name} is never linked")

    for doc in [folder / "SKILL.md", *folder.glob("references/*.md")]:
        if found := VENDOR.search(doc.read_text(encoding="utf-8")):
            problems.append(f"{doc.name}: names a specific agent vendor: {found.group(0)}")

    try:
        data = json.loads((folder / "evals/evals.json").read_text(encoding="utf-8"))
        if data["skill_name"] != name:
            problems.append("evals.json: skill_name differs from folder")
        if not data["evals"]:
            problems.append("evals.json: no cases")
        for case in data["evals"]:
            if not (case["prompt"] and case["assertions"]):
                problems.append(f"evals.json: case {case['id']} needs a prompt and assertions")
            for file in case.get("files", []):
                if not (folder / file).exists():
                    problems.append(f"evals.json: missing file {file}")
    except (OSError, ValueError, KeyError, TypeError) as error:
        problems.append(f"evals.json: {error!r}")

    try:
        triggers = json.loads((folder / "evals/triggers.json").read_text(encoding="utf-8"))
        if {bool(t["should_trigger"]) for t in triggers if t["query"]} != {True, False}:
            problems.append("triggers.json: needs queries that should and should not trigger")
    except (OSError, ValueError, KeyError, TypeError) as error:
        problems.append(f"triggers.json: {error!r}")
    return problems


def main() -> int:
    folders = sorted(p.parent for p in ROOT.glob("skills/*/*/SKILL.md"))
    failed = not folders
    names = [f.name for f in folders]
    for duplicate in {n for n in names if names.count(n) > 1}:
        print(f"FAIL {duplicate}: duplicate name")
        failed = True
    for folder in folders:
        problems = check_skill(folder)
        failed |= bool(problems)
        print(f"{'FAIL' if problems else 'ok  '} {folder.relative_to(ROOT)}")
        for problem in problems:
            print(f"       {problem}")

    marketplace = json.loads((ROOT / ".claude-plugin/marketplace.json").read_text(encoding="utf-8"))
    listed = {(ROOT / p["source"]).resolve() for p in marketplace["plugins"]}
    for category in {f.parent for f in folders}:
        if category.resolve() not in listed:
            print(f"FAIL marketplace.json does not list {category.relative_to(ROOT)}")
            failed = True
    print(f"\n{len(folders)} skills checked")
    return int(failed)


if __name__ == "__main__":
    sys.exit(main())
