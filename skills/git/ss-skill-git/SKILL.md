---
name: ss-skill-git
description: Expert Git and pull request practice - commits, commit messages, branches, merge, rebase, conflicts, history rewriting, undo and recovery, bisect, worktrees, tags and releases, submodules, large repositories, leaked secrets, and pull or merge request descriptions. Use whenever a task changes or investigates repository history, including when the user only says "commit this", "open a PR", "undo that", "I lost my changes", "fix these conflicts", "squash my commits", "which commit broke this", "clean up my branches" or "I pushed a password". Not for building CI pipelines, or for reviewing whether code is correct.
---

# Git

History has two readers: the reviewer today, and whoever debugs this in two years. Serve both, and never lose work on the way.

**Project rules first.** Follow the repository's `AGENTS.md`, `CONTRIBUTING.md`, pull request template and existing history where they differ from this skill. If ss-global-guidelines is available and not yet loaded, read it too: it holds the shared rules on scope, errors, security, tests and what counts as done.

## 1. Look before changing

```bash
git status -sb                      # branch, upstream, uncommitted work, operation in progress
git log --oneline --graph -15       # message style, merge or linear history
git diff && git diff --staged       # what would actually be committed
git remote -v
```

- **Changes you did not make belong to the user.** Don't stage, stash, restore or format them. If they overlap your work, ask.
- **A rebase, merge, cherry-pick or bisect may already be under way.** Find out why before continuing or aborting it.
- Find the default branch instead of assuming `main`: `git symbolic-ref --short refs/remotes/origin/HEAD`. If that is unset, `git remote show origin` prints it.

## 2. What needs permission

| Action | Rule |
|---|---|
| Read: `status`, `log`, `diff`, `show`, `blame`, `fetch` | Go ahead |
| Commit, push, open a pull request, tag | Only when asked. A request to commit is not a request to push |
| Rewrite commits that exist only locally | Fine for your own; say so |
| Rewrite pushed commits, force-push | Ask, naming the branch and who else uses it |
| Force-push a shared or default branch | Don't. Use `git revert` |
| `reset --hard`, `clean -fd`, `checkout -- .`, `restore .`, `stash drop`, `branch -D` | Show what would be lost, then ask |
| `--no-verify`, or disabling signing or hooks | Only if the user asks. A failing hook is a finding: fix the cause |
| Change Git identity or global configuration | Ask. Never invent an author name or email |

Uncommitted work is the one thing Git can't reliably bring back. Before a risky operation, commit or stash it, and mark the way back with `git branch backup/<name>`.

## 3. Commit

1. **Stage by path or hunk,** not `git add -A`, unless you have read the whole status output. Then read `git diff --staged` once as a reviewer.
2. **Keep out** secrets, `.env` files, build output, large binaries and debug code. Adding a file to `.gitignore` does not untrack it; that takes `git rm --cached`.
3. **One logical change per commit,** and each one builds. Separate moves and formatting from changes in behaviour, or the reviewer can't see the behaviour.
4. **Copy the message style in the log.** With no style to copy, use an imperative subject of about 50 characters, a blank line, then why the change was needed and what it affects. The diff already shows what changed.

If a commit hook fails, the commit did not happen. Fix, stage and commit again; `--amend` at that point would alter the previous commit.

Read [references/commits-and-pull-requests.md](references/commits-and-pull-requests.md) for message examples, splitting work, pull request descriptions, stacked changes and tags.

## 4. Merge or rebase

| Situation | Choose |
|---|---|
| Your own branch is behind the default branch | Rebase, if nobody else has built on it; otherwise merge |
| Shared branch | Merge. Never rebase it |
| Finishing a pull request | Whatever the repository does: squash, merge commit or rebase |
| Undoing something already shared | `git revert`, which adds a commit |
| One fix needed on a release branch | `git cherry-pick -x`, which records the source |

After rewriting a pushed branch, and with approval, push with `git push --force-with-lease --force-if-includes`, never plain `--force`. It refuses if the remote has commits you have not integrated.

## 5. Conflicts

A conflict is two intentions that touch the same lines. Learn both before editing: `git log --merge -p -- <file>` shows the commits on each side.

- **"Ours" and "theirs" swap during a rebase.** There, "ours" is the branch you are rebasing onto and "theirs" is your own commit.
- Don't settle a whole file with `--ours` or `--theirs` unless one side really is obsolete.
- Regenerate lockfiles and generated code with their tool rather than merging them by hand.
- Then search for leftover markers with `git diff --check`, and build and test. A merge with no conflicts can still be wrong, for example when one side renamed a function that the other newly calls.
- If the two intentions truly contradict each other, ask. That is a product decision.

Read [references/branches-and-conflicts.md](references/branches-and-conflicts.md) for branching models, a conflict walkthrough, worktrees, branch cleanup, submodules and large repositories.

## 6. Undo and recover

| Situation | Do |
|---|---|
| Unstage a file | `git restore --staged <file>` |
| Wrong message or missing file, not pushed | `git commit --amend` |
| Undo the last commit, keep the changes | `git reset --soft HEAD~1` |
| Undo a pushed commit | `git revert <sha>` |
| Committed to the wrong branch, not pushed | `git branch <new>`, then move the old branch back |
| Lost commit, bad rebase or reset, deleted branch | `git reflog`, then `git branch rescue <sha>` |
| Secret pushed | **Revoke it first.** Rewriting history comes second and does not make it safe |

When someone has lost work, stop anything that writes to the repository, and don't run `git gc` or `git prune`. Recover onto a new branch rather than over the current one.

Read [references/history-and-recovery.md](references/history-and-recovery.md) before rewriting history, reverting a merge, recovering lost work, removing a secret, or searching for the commit that broke something.

## 7. Working without a terminal editor

Commands that open an editor or pager hang an automated session.

- Write multi-line messages to a file and use `git commit -F <file>`. This also avoids shell quoting errors.
- Continue with `GIT_EDITOR=true git rebase --continue`. For cleanup, commit with `--fixup=<sha>`, then run `GIT_SEQUENCE_EDITOR=true git rebase -i --autosquash <base>`.
- Use `git --no-pager` when output may be long, and `--porcelain` when a script reads it.
- Set `GIT_TERMINAL_PROMPT=0` so that missing credentials fail instead of waiting.

## Before finishing

- [ ] `git status` is as expected, with no operation half finished and no changes of the user's missing.
- [ ] The diff against the base (`git diff <base>...HEAD`) holds only the intended change.
- [ ] No secrets, conflict markers or stray files.
- [ ] Build and tests pass after any merge, rebase or conflict resolution.
- [ ] The summary gives the branch and commits, says what was and was not pushed, and names any backup branch left behind.
