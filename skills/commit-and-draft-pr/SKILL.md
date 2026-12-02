---
name: commit-and-draft-pr
description: Commit work and open a draft pull request.
---

# Commit and draft PR

## Before the first commit

Follow the `git-identity-recovery` skill.

## Stage

- Stage explicit repository-relative paths only.
- Do not use `git add -f`, `git add -A`, or `git add .`.
- Do not stage anything under `.scratch/` or `.worktrees/`.

## Scan

Run these on the staged files. On a finding, stop all commits and posts.
Report the file and line without the value. Recommend rotation for a
secret.

- `python scripts/check_secrets_heuristic.py <files>`
- `python scripts/check_local_paths.py <files>`

## Commit

1. Write the message to a file in `.scratch/<id>/`.
2. Subject: `type: description`, imperative, at most 50 characters, no
   trailing period. Types: feat, fix, chore, docs, test, ci.
3. Body: wrapped at 72 characters.
4. Trailers: `Co-authored-by: <tool>` and `Assisted-by: <model>` with no
   email. Name the true active model.
5. Run `git commit -F <message file>`.

Do not pass message text on the command line.

## Changelog

Advance the SemVer version in `CHANGELOG.md`. Keep one entry per UTC date.
Merge same-day changes into that entry under the new version.

## Push

Ask before each push. Name the branch explicitly:
`git push -u origin <branch>`.

## Draft PR

1. Read the PR template when present. Fill its headings.
2. Write the body to `.comment-drafts/<file>`.
3. Ask once. Then run
   `python scripts/trusted_gh.py run pr create --draft --title <title> --body-file .comment-drafts/<file>`.
4. Do not set labels.

## Merge

Run each step alone and in order. Stop on the first failure.

1. Fetch the target with `python scripts/trusted_git.py fetch <repository> [refspec...]`.
   Never run `git pull`. The shell gates deny it.
2. Resolve the target to its commit ID with
   `git rev-parse --verify <ref>^{commit}`. The shell gates accept only a
   full commit ID. A branch can move after the check. A commit ID cannot.
3. Run `python scripts/check_merge_safety.py <commit-id>`. A
   `gate manifest would conflict: <file>` line names a manifest that the
   merge would break. Stop and report the file to the active human.
4. Run `git merge --no-ff --no-commit <commit-id>`. The shell gates repeat
   the manifest check on that exact commit before the merge starts.
5. Never resolve `shared-files.json` or `policy-digests.json` by hand.
   Regenerate them:
   - `python scripts/sync.py --write-shared`
   - `python scripts/sync.py`
6. Verify:
   - `python scripts/sync.py --check`
   - `python scripts/check_gate_adoption.py`
   - `python scripts/check_conflict_markers.py`
7. Commit with the steps in the Commit section.

Agents never run `git merge-tree` from a shell. The gates classify it as
an unresolved alias. The safety script and the shell gates run the trial
merge internally.

When a merge leaves the gate set incomplete, the adoption gate routes
`git merge --abort` to the active human. Run it alone. Every other tool
stays denied until the gate set is complete.

## Client map

- Claude asks with the structured question tool.
- Codex, Gemini, and Antigravity ask in chat.
- Claude, Codex, Gemini, Antigravity, and Pi receive the same merge
  preflight through the shared gates.

## Enforcement

Tier 3 guidance for staging and drafting. `check_commit_message.py`,
`check_commit_attribution.py`, `check_changelog.py`, and the agent prose
gate run in CI.

Tier 1 for merges. `hooks/_gate_core.py` denies `git pull` and a
`git merge` that would conflict on a gate manifest.
`tests/test_merge_manifest_preflight.py` backs the check.

Tiers: `docs/enforcement-matrix.md`.
