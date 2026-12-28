# Branches, conflicts and large repositories

## Branching model

| Situation | Choose |
|---|---|
| One version in production, deployed often | Short-lived branches into one main branch, unfinished work behind flags |
| Several supported versions, or installed software | The same, plus a release branch per supported version |
| An existing Git Flow setup that works | Keep it. Changing it is a team decision |

- Merge within a day or two where possible. Conflicts grow with the age of a branch.
- Fix on the main branch first, then `git cherry-pick -x` to release branches. The other way round, the next release loses the fix.
- Protect the default branch: review and passing checks required, no force-push, no deletion.

## Resolving a conflict

Turn on the common ancestor, which shows what each side changed rather than only the results:

```bash
git -c merge.conflictStyle=zdiff3 merge <branch>          # Git 2.35 or later
git checkout --conflict=zdiff3 -- <file>                  # redo the markers in one file; discards edits to it
```

```
<<<<<<< HEAD
timeout = 30
||||||| ancestor
timeout = 10
=======
timeout = config.timeout
>>>>>>> feature
```

One side raised the value and the other made it configurable. The right answer is probably configurable with a default of 30, which neither side contains.

1. List the files: `git diff --name-only --diff-filter=U`.
2. For each, find out why both sides changed: `git log --merge -p -- <file>` during a merge. During a rebase, `git show REBASE_HEAD` is your commit being replayed.
3. Edit to satisfy both intentions, then `git add <file>`.
4. For a file deleted on one side and changed on the other, check whether the code moved. The change may belong in its new home.
5. Run `git diff --check`, build and test, then continue.
6. For a merge, look at `git show --remerge-diff` afterwards. It shows exactly what the resolution added.

`git merge --abort` and `git rebase --abort` return to the start. Aborting a confused resolution is cheaper than repairing it.

To see whether branches would conflict without touching the working tree (Git 2.38 or later):

```bash
git merge-tree --write-tree --name-only <base> <branch>   # exits 1 on conflict
```

If a long rebase meets the same conflict repeatedly, enable `rerere.enabled`, squash your branch first, or merge instead.

## Worktrees

A worktree is a second checkout sharing one repository. It lets you handle an urgent fix, or run several tasks at once, without stashing.

```bash
git worktree add -b fix/login ../app-fix-login origin/main
git worktree list
git worktree remove ../app-fix-login      # refuses if there is uncommitted work
```

A branch can be checked out in only one worktree. Ignored files such as `.env` and installed dependencies are not copied. Stashes are shared by all worktrees, so don't `pop` without reading `git stash list`.

## Cleaning up branches

```bash
git fetch --prune
git branch --merged origin/main           # safe to delete with -d
git for-each-ref --format='%(refname:short) %(upstream:track)' refs/heads    # [gone]: remote branch deleted
```

`--merged` and `-d` don't recognise squash merges or rebased branches. For a `[gone]` branch, confirm that its pull request was merged before using `-D`. Show the list and ask first, leave out the current branch and any in a worktree, and report each deleted name with its commit so that it can be restored. Deleting remote branches is a separate question.

## Line endings and file modes

If every line of a file shows as changed, look at line endings before anything else: `git diff --ignore-space-at-eol` goes quiet. Set them in the repository rather than on each machine:

```
# .gitattributes
* text=auto
*.sh text eol=lf
*.png binary
```

Apply it once with `git add --renormalize .` in a commit of its own. List such bulk commits in `.git-blame-ignore-revs`, and set `blame.ignoreRevsFile` to that file so that blame skips them.

## Submodules

The parent repository stores one commit ID per submodule.

- After cloning or switching: `git submodule update --init --recursive`.
- Push the submodule commit before the parent that points at it, or others can't check it out. `git push --recurse-submodules=check` enforces this.
- An unexpected submodule change in `git status` usually means it was not updated after a switch. Don't commit it.
- For code used by several projects, prefer a versioned package.

## Large repositories

| Problem | Try |
|---|---|
| Slow clone, full history needed | `git clone --filter=blob:none <url>` |
| Slow clone in CI, history not needed | `git clone --depth 1`; `blame`, `describe` and merge bases won't work properly |
| Only some folders needed | `git sparse-checkout set <dir>` |
| Slow `status` | `core.fsmonitor` and `core.untrackedCache` |
| Large binaries that change | Git LFS from now on; moving old ones rewrites history |
| General slowness | `git maintenance start`, which changes global configuration and adds scheduled jobs, so ask |
