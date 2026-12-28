#!/usr/bin/env bash
# Installs skills from this repository for any agent that supports Agent Skills.
set -euo pipefail

usage() {
  cat <<'USAGE'
Usage: scripts/install.sh [options] [skill or category ...]

With no names, installs every skill.

  --agent NAME    shared   .agents/skills, read by Codex, Cursor, Gemini CLI,
                           GitHub Copilot, OpenCode and others
                  claude   .claude/skills, read by Claude Code
                  all      both (default)
  --project DIR   Install into DIR instead of your home folder
  --dir PATH      Install into exactly this skills folder, for any other agent
  --link          Symlink instead of copy, so edits here apply at once
  --force         Replace an existing different skill; the old one is backed up
  --list          List skills and exit
  -h, --help      Show this help

Examples:
  scripts/install.sh backend ss-system-architect
  scripts/install.sh --agent shared --project ~/code/shop frontend
USAGE
}

root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
agent=all project="" dir="" link=0 force=0 list=0
names=""

need_value() {
  [ "$1" -ge 2 ] || { echo "$2 needs a value" >&2; exit 2; }
}

while [ $# -gt 0 ]; do
  case "$1" in
    --agent)
      need_value $# "$1"
      case "$2" in
        shared|claude|all) agent="$2" ;;
        *) echo "Unknown agent: $2 (use shared, claude or all, or --dir)" >&2; exit 2 ;;
      esac
      shift ;;
    --project)
      need_value $# "$1"
      [ -d "$2" ] || { echo "No such directory: $2" >&2; exit 2; }
      project="$(cd "$2" && pwd)"
      shift ;;
    --dir)
      need_value $# "$1"
      mkdir -p "$2"
      dir="$(cd "$2" && pwd)"
      shift ;;
    --link) link=1 ;;
    --force) force=1 ;;
    --list) list=1 ;;
    -h|--help) usage; exit 0 ;;
    -*) echo "Unknown option: $1" >&2; usage >&2; exit 2 ;;
    *) names="$names $1" ;;
  esac
  shift
done

if [ "$list" = 1 ]; then
  for file in "$root"/skills/*/*/SKILL.md; do
    src="$(dirname "$file")"
    printf '%-18s %s\n' "$(basename "$(dirname "$src")")" "$(basename "$src")"
  done
  exit 0
fi

# Check every name before changing anything.
for name in $names; do
  found=0
  for file in "$root"/skills/*/*/SKILL.md; do
    src="$(dirname "$file")"
    if [ "$name" = "$(basename "$src")" ] || [ "$name" = "$(basename "$(dirname "$src")")" ]; then
      found=1
    fi
  done
  [ "$found" = 1 ] || { echo "Unknown skill or category: $name (try --list)" >&2; exit 2; }
done

skipped=0

install_into() {
  local target="$1" file src skill category dest backup backups
  # Kept outside the skills folder so old copies are not loaded as skills.
  backups="$(dirname "$target")/skills-backup"
  mkdir -p "$target"
  echo "Location: $target"

  for file in "$root"/skills/*/*/SKILL.md; do
    src="$(dirname "$file")"
    skill="$(basename "$src")"
    category="$(basename "$(dirname "$src")")"

    if [ -n "$names" ]; then
      case " $names " in
        *" $skill "*|*" $category "*) ;;
        *) continue ;;
      esac
    fi

    dest="$target/$skill"
    if [ "$link" = 1 ] && [ -L "$dest" ] && [ "$(readlink "$dest")" = "$src" ]; then
      echo "  unchanged  $skill"
      continue
    fi
    if [ -e "$dest" ] || [ -L "$dest" ]; then
      if [ "$link" = 0 ] && [ ! -L "$dest" ] && diff -rq -x evals -x __pycache__ -x .DS_Store "$src" "$dest" >/dev/null 2>&1; then
        echo "  unchanged  $skill"
        continue
      fi
      if [ "$force" = 0 ]; then
        echo "  skipped    $skill (exists and differs; use --force to replace)" >&2
        skipped=1
        continue
      fi
      backup="$backups/$skill.$(date +%Y%m%d-%H%M%S).$$"
      mkdir -p "$backups"
      mv "$dest" "$backup"
      echo "  backed up  $skill -> $backup"
    fi

    if [ "$link" = 1 ]; then
      ln -s "$src" "$dest"
      echo "  linked     $skill"
    else
      cp -R "$src" "$dest"
      rm -rf "$dest/evals"
      echo "  installed  $skill"
    fi
  done
}

if [ -n "$dir" ]; then
  install_into "$dir"
else
  if [ "$agent" != claude ]; then
    install_into "${project:-$HOME}/.agents/skills"
  fi
  if [ "$agent" != shared ]; then
    if [ -n "$project" ]; then
      install_into "$project/.claude/skills"
    else
      install_into "${CLAUDE_CONFIG_DIR:-$HOME/.claude}/skills"
    fi
  fi
fi

exit "$skipped"
