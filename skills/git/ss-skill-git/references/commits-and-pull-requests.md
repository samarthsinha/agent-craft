# Commits and pull requests

## Messages

```
Retry invoice export when the ledger times out

The ledger closes idle connections after 60 seconds, so the first
export after a quiet period failed and was never retried. Retry twice
with backoff; the ledger ignores repeated export IDs, so a retry
can't create a second entry.

Refs: BILL-412
```

- The subject completes "If applied, this commit will ...". No full stop.
- The body holds what the diff can't: the cause, the constraint, the rejected alternative, the side effect.
- Weak: "Fix bug", "Update files", "Address review comments". They describe the activity, not the change.
- Never state something you didn't check, such as "all tests pass".
- Use Conventional Commits (`feat(api): ...`, `fix: ...`) only where the log or a release tool already does. There, `!` or a `BREAKING CHANGE:` footer marks a break, and the type may decide the next version number.

## Splitting work

Order commits so that each one builds and explains the next:

1. Refactoring or moves with no change in behaviour
2. The change, with its tests
3. Follow-up cleanup

Use `git add -p` to stage by hunk. It is interactive, so in an automated session stage whole files, or write the wanted hunks to a patch and use `git apply --cached <patch>`. To check that every commit stands alone:

```bash
git rebase --exec '<build and test command>' <base>
```

This stops at the first commit that fails. It rewrites commits if the base has moved, so treat it as a rebase.

To fix an earlier commit that is not shared:

```bash
git commit --fixup=<sha>
GIT_SEQUENCE_EDITOR=true git rebase -i --autosquash <base>
```

During review, prefer pushing fixup commits so that the reviewer sees what changed, and squash at the end. After a rewrite, `git range-diff <base> <old-tip> <new-tip>` shows the difference between the two versions of the branch.

## Pull requests

Before opening one, read the entire diff as the reviewer will see it. Three dots compare with the merge base, two dots do not:

```bash
git fetch origin
git log --oneline origin/<base>..HEAD
git diff origin/<base>...HEAD
```

Check for an existing pull request from the branch, and use the repository's template if it has one. Otherwise:

```markdown
## Why
The problem, with a link to the issue.

## What changed
The approach, and anything surprising. Not a list of files.

## How it was checked
Commands run and their result. Screenshots for visible changes.

## Risk
What could break, how to roll back, migrations, flags. What was not tested.
```

- Describe the whole branch, not just the last commit.
- Keep it small enough to review in one sitting. Several hundred changed lines is a sign to split; generated files and moves don't count.
- Open it as a draft while it is unfinished.
- Tell the reviewer where to look hardest.
- Reply to every review comment with a change or a reason. Leave resolving threads to whoever the team expects to do it.

## Stacked changes

When one change depends on another, base the second branch on the first and point its pull request there. To move the whole stack after a change low down, check out the top branch and run:

```bash
git rebase --update-refs <base>     # Git 2.38 or later; moves the branches in between
```

If the lower pull request is squash-merged, its original commits are not in the default branch. Drop them when moving the next branch, or they come back as conflicts:

```bash
git rebase --onto origin/main <old-tip-of-lower-branch> <upper-branch>
```

## Tags and releases

- Use annotated tags for releases: `git tag -a v1.4.0 -m "v1.4.0"`. Add `-s` if the project signs.
- Push one tag by name, `git push origin v1.4.0`. `--tags` publishes every local tag, including private ones.
- Never move a published tag. Others, and package caches, keep the old one. Release a new version.
- Draft notes from `git log --first-parent <previous-tag>..HEAD`, then rewrite them for the person upgrading, with breaking changes first.
