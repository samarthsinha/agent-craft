# History and recovery

## Recovering lost work

First stop writing to the repository, and don't run `gc` or `prune`. Commits stay in the object store after a reset, rebase or branch deletion. By default the reflog keeps entries for 90 days, or 30 days for commits no longer reachable from the branch. It is local: a fresh clone has none.

| Lost | Find it |
|---|---|
| Commit after `reset`, `rebase` or `--amend` | `git reflog`, or `git reflog show <branch>` |
| State before the last big operation | `ORIG_HEAD`, right after a merge, rebase or reset |
| Deleted branch | `git reflog`, the last entry while on it |
| Dropped stash | `git fsck --no-reflogs --unreachable`, below |
| Staged but never committed | `git fsck --lost-found`, then read the files in `.git/lost-found/other` |
| Never staged | Not in Git. Try the editor's local history, or a file system backup |
| Overwritten by someone's force-push | The reflog of anyone who had it, or the hosting provider's activity log |

```bash
git reflog --date=iso
git show <sha>                    # confirm before restoring
git branch rescue/<name> <sha>    # non-destructive
```

Dropped stashes, newest first:

```bash
git fsck --no-reflogs --unreachable | awk '$2 == "commit" {print $3}' |
  xargs git log --no-walk --date-order --format='%h %ci %s' | grep -E 'WIP on|On .*:'
git stash apply <sha>
```

`git stash` leaves out untracked files unless given `-u`.

## Moving commits to the right branch

Commits made on `main` by mistake and not pushed:

```bash
git status --short                  # must be empty: the reset discards uncommitted changes
git branch feature/x                # keeps the commits
git reset --hard origin/main        # with approval
git switch feature/x
```

If you don't need to stay on `main`, skip the hard reset: `git switch -c feature/x`, then `git branch -f main origin/main`.

## Rewriting safely

1. Find out who has the commits: `git branch -r --contains <sha>`. If the answer includes a shared branch, use `git revert`.
2. `git branch backup/<name>`.
3. Rewrite.
4. Compare: `git diff backup/<name>` should be empty if only messages or grouping changed.
5. With approval, `git push --force-with-lease --force-if-includes`.
6. Delete the backup once the user is satisfied.

`--force-with-lease` alone compares against your remote-tracking branch, so a background `fetch` can defeat it. `--force-if-includes` also requires that you integrated what was fetched. An exact form is `--force-with-lease=<branch>:<expected-sha>`.

## Reverting

```bash
git revert --no-edit <sha>
git revert --no-edit <oldest>^..<newest>      # a range, newest undone first
git revert --no-edit -m 1 <merge-sha>         # a merge; 1 keeps the branch merged into
```

- `--no-edit` avoids the editor, but add the reason afterwards with `git commit --amend -F <file>`.
- **After reverting a merge, merging that branch again does not bring its changes back.** Git considers them merged. Revert the revert, then add the fix.
- A revert does not undo migrations, sent messages or published packages. Check for these first.

## A secret was committed

1. **Revoke or rotate it now.** Assume that it was copied. Nothing below makes the old value safe.
2. Check the access logs for use of the credential.
3. Remove it from the current code and load it from a secret manager or the environment.
4. If it was never pushed, rewrite the local commits and stop here.
5. If it was pushed, decide with the team whether rewriting is worth it. It changes every later commit ID, breaks open branches and needs every clone replaced. With the secret revoked, leaving it is often reasonable. Personal data and customer files are different, because they can't be revoked.
6. To rewrite, use `git filter-repo` on a fresh clone, not `git filter-branch`, which Git itself warns against:

```bash
git filter-repo --invert-paths --path config/prod.env
git filter-repo --replace-text replacements.txt      # lines such as: literal:<secret>==>REMOVED
```

7. Force-push all affected branches and tags with approval, and ask the hosting provider to purge cached commits and pull request references. Forks and existing clones still have it.
8. Prevent the next one: secret scanning before the push, on the server where possible.

Never repeat the secret in a commit message, an issue or your summary.

## Finding the commit that broke it

With a command that fails when the bug is present, let Git search:

```bash
git bisect start <bad> <good>
git bisect run ./check.sh
git bisect reset
```

- Exit code 0 means good, 125 means "can't test this one, skip", and 1 to 127 otherwise means bad. Anything above 127 stops the search.
- Make the script return 125 when the build fails, or unrelated breakage is blamed.
- Keep the script outside the repository, because the checkout changes at every step.
- Run it by hand on both ends first. A flaky check gives a confident wrong answer.
- On a history of merges, `git bisect start --first-parent` finds the pull request.

## Asking why code is the way it is

| Question | Command |
|---|---|
| Who last changed these lines, ignoring whitespace and moves | `git blame -w -C -L 40,60 <file>` |
| Every version of a function | `git log -L :<function>:<file>` |
| When a string was added or removed | `git log -S '<string>' --oneline` |
| When matching lines changed | `git log -G '<regex>' --oneline` |
| Where a deleted file went | `git log --diff-filter=D -- <path>` |
| History across renames | `git log --follow -- <file>` |
| Which release contains a commit | `git tag --contains <sha>` |

Blame shows the last edit, not the origin. If that was a reformat, continue from its parent: `git blame <sha>^ -- <file>`. Then read the pull request, where the reason usually is.
