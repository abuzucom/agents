# Changelog

This file documents every notable project change.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).
One deviation applies. A version heading parenthesizes the release date.
The format uses `## [1.2.3] (2026-01-01)` instead of a spaced hyphen.
The house style bans that hyphen. `scripts/check_ascii.py` enforces the ban on
this file.
All dates are UTC.
Each date has one entry. Every change still advances the version. A same-day
change renames that day's heading to the new version and merges its items
into the entry. Dates never decrease. Ask the active human when a date is in
doubt.
This project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [2.96.7] (2027-01-02)

### Added

- Add a Roadmap section to the README. It links the task index in the GitHub
  issues.

## [2.96.6] (2027-01-01)

### Fixed
- The shared Git verdict follows the option spelling rules of Git. Only an
  exact leading control flag marks an operation in progress. The clean
  check tells a dry-run option from an exclude pattern. A `git grep` that
  starts a program asks for consent. Plan mode and stable branches deny it.
  `tests/test_git_option_verdict_gaps.py` backs the fix.
- The shell gates see every file that `cp`, `mv`, `tee`, and `sed` write. A
  copy into a directory counts as a write to each file below it. A copy or
  move into a test directory now asks for consent, for a new file as well.
  `tests/test_write_target_operands.py` backs the fix.
- The `git apply` check decodes quoted header names and ignores header
  timestamps. A name that the gate cannot decode denies.
  `tests/test_git_apply_header_names.py` backs the fix.
- The wrapper checks read every word before an `env -S` expansion.
  `tests/test_env_split_prefix.py` backs the fix.
- Repository discovery stops at a directory that is itself a Git directory.
  The gates then read the config and the branch of that directory. The check
  validates HEAD, objects, and refs as Git does. A Git read that sets
  `GIT_OBJECT_DIRECTORY` asks for consent.
  `tests/test_bare_repository_config.py` and
  `tests/test_git_directory_validation.py` back the fix.
- The Git argument parsers recognize every option end marker that Git
  recognizes. `tests/test_option_end_marker.py` backs the fix.
- `tests/test_gate_option_edges.py` covers the less common option spellings.

## [2.96.5] (2026-12-31)

### Fixed
- Pin all persona review workflows to agents-personas 1.20.8 at commit
  `4b2624956d78c5bdbc9c3c9671e514bb90273bb6`. The former 1.6.2 engine failed
  the check when a retry reply broke the report contract. The euler and
  freeman reviews of pull request 352 ended that way. The new engine records
  NEEDS-HUMAN for such a reply and concludes neutral. The retry also shows
  the model its rejected reply. The wrappers keep the same inputs, secrets,
  and permissions. Version 1.20.8 adds no new persona. Active human approval
  covers the pin edit in three wiring tests.
- The checkout steps in `gate-integrity.yml` and
  `immutable-conflict-check.yml` pin `actions/checkout` v7.0.1. Both jobs
  failed checkout on a SHA-256 repository under the v4.4.0 pin.
  `CHECKOUT_ACTION` in `scripts/check_compliance_tree.py` names the same
  commit. `.compliance-tree-exemptions.json` lists only the digest of each
  file with the v7.0.1 pin. A pull request tree that holds either file with
  the v4.4.0 pin now fails the trusted digest check.
  `tests/test_trusted_checkout_pin.py` backs the fix.
  `tests/test_trusted_old_pin_tree.py` feeds the digest check a tree with the
  v4.4.0 pin restored.
- Eleven checkout steps in `agents-compliance.yml`, `policy-size-report.yml`,
  `release.yml`, and `sync-check.yml` pin `actions/checkout` v7.0.1. The
  v4.4.0 pin created a SHA-1 repository. Every fetch from a SHA-256
  repository then failed with exit code 128.
  `.compliance-tree-exemptions.json` listed the digest of each trusted file
  with the v7.0.1 pin first. The trusted checker reads that manifest from the
  base branch. `tests/test_checkout_sha256_pin.py` backs the fix.

## [2.96.2] (2026-12-30)

### Fixed
- The pi extension in `integrations/pi/` lets an accepted act run. The former
  copy asked `broker/pi_broker.py` for an `approve` command. The broker has no
  such command, and every accepted act stayed blocked. The dialog now shows the
  tool, the directory, and the arguments. The extension asks the broker again
  after an accept. Only the pi terminal interface accepts an act. The copy
  comes from `abuzucom/pi-neapple-pizza` commit
  `032a371f976e781a566a70b54ed0d942d04e5086`.
  `integrations/pi/agents-gate.test.ts` backs the fix.
- `broker/pi_broker.py` leaves a full decision log in place when
  `decisions.jsonl` is a symbolic link. A rename moved the link. The chain then
  lost those records. The next full log denied every pi decision. The broker
  now writes a warning to standard error.
  `tests/test_pi_broker_log_rotation.py` backs the fix.

## [2.96.0] (2026-12-29)

### Added
- The `status` command of `broker/pi_broker.py` reports `archives` and
  `archive_failure`. `records` counts the archived records too.

### Fixed
- `broker/pi_broker.py` moves a decision log of 4 MiB to a numbered archive.
  The log grew without a limit. Every pi decision read all of it twice under
  the lock. The next log continues the digest chain. A decision denies when the
  newest archive is missing or its end changed. The broker removes no archive.
  `tests/test_pi_broker_log_rotation.py` backs the fix.
- `gate-integrity.yml` runs on `pull_request_target`. The former
  `pull_request` trigger ran the copy from the pull request. A pull request
  could edit its own check. The default branch now supplies the file.
- `gate-integrity.yml` and `immutable-conflict-check.yml` check out the base
  only and read the pull request head as Git objects. `immutable-compliance`
  failed for every fork. `scripts/check_compliance_tree.py` accepts the former
  and the new form. An adopter upgrades that checker before the workflow.
  `tests/test_trusted_workflow_fork_head.py` backs both changes.
- `.compliance-tree-exemptions.json` drops the pins of the former versions of
  both workflows. A branch with an older copy fails until it takes the base
  version.
- `.compliance-tree-exemptions.json` pins the next versions of
  `gate-integrity.yml` and `immutable-conflict-check.yml`. Both check out the
  base only. `actions/checkout` refuses the head of a fork under
  `pull_request_target`. The former next version of `gate-integrity.yml` held
  that checkout. The former `immutable-conflict-check.yml` held it too.

## [2.95.1] (2026-12-28)

### Added
- `.compliance-tree-exemptions.json` accepts a `trusted_workflows` section.
  `scripts/check_compliance_tree.py` fails when a listed workflow is absent,
  differs from its pinned SHA-256, or lacks a listed job. Two different pins
  let the next version merge. No other workflow can use a listed job name.
  The manifest lists `gate-integrity.yml` and `immutable-conflict-check.yml`.
  A pull request with an older copy of either file fails until it takes the
  base version. `tests/test_compliance_tree_trusted_workflows.py` backs the
  check.
- `tests/gate_corpus.py` holds one strict reader for gate replies in tests.
  Empty output counts as a pass only after exit code 0 with empty stderr. A
  deny needs exit code 2. An ask or an allow needs exit code 0. Every verdict
  needs a known decision and a reason. Any other reply fails the test with the
  gate name and the full reply. `tests/test_hook_verdict_exit.py` backs the
  reader.
- `tests/test_verdict_helper_failures.py` checks that the verdict helpers in
  20 other test modules fail when a gate exits 1 and prints nothing.
- `tests/test_compaction_prompt_exit.py` asserts exit code 0 for every Claude
  Code outcome of the `UserPromptSubmit` disclosure event. It also asserts
  that no other client writes the disclosure source file.
- `tests/test_prose_target_paths.py` checks that the prose file lists in
  `Makefile` and `scripts/check_agent_prose_gate.py` match and name existing
  files.

### Removed
- The `adopters/` directory and its four adopter records. `README.md` and
  `DRIFT.md` no longer instruct adopters to add a record here. An adopting
  repository keeps local differences in its own `docs/template-drift.md`.
  `README.md` and the `gate-adoption` skill tell adopters to remove ported
  adopter records when updating to the latest release.

### Changed
- `scripts/trusted_gh.py` accepts UTF-8 drafts of up to 262144 bytes for
  comment, issue, and pull request bodies. The former rules refused every
  non-ASCII byte and every body above 65536 bytes. An edit now keeps existing
  non-ASCII text byte for byte. The wrapper refuses invalid UTF-8. It also
  refuses control and bidi characters except tab, newline, and carriage
  return. `tests/test_trusted_gh_body_encoding.py` backs the change.
- `scripts/trusted_gh.py` refuses invisible characters in drafts, such as the
  zero-width space, the byte order mark, and tag characters. The error names
  the code point. Emoji and several languages use joiners and variation
  selectors. Those characters pass. The restricted label check ignores every
  such character in bodies and titles.
  `tests/test_trusted_gh_invisible_characters.py` backs the change.
- `scripts/trusted_gh.py` applies the control, bidi, and invisible character
  rule to titles in REST write forms. Such a title also holds one line.
  `tests/test_trusted_gh_title_characters.py` backs the change.
- The `pr-steward` skill requires agents to read every review and comment in
  full before acting on feedback or reporting readiness. A summary alone does
  not suffice. The skill lists the read command for review bodies, inline
  comments, and conversation comments.
- The `pr-steward` skill lists the read commands for check runs and job logs.
  It names the chat report as the place to account for review findings.
- The `pr-steward` skill explains the `protected-gate-changes` check. It tells
  agents to omit a missing approval from reports.
- The `commit-and-draft-pr` skill lists the validation commands to run before
  a push. Its merge steps name the fetched ref to resolve.
- The `policy-change-proposal` skill covers skill edits.
- The `destructive-act-authorization` skill names
  `scripts/delete_zone_path.py` for zone deletes. It tells agents not to
  request approval for an act that the hooks refuse.
- Every skill description states when to use the skill.
- Nine skills drop needless words, passive voice, and joined clauses. The
  procedures stay the same.

### Fixed
- `hooks/_gate_core.py` splits grouped and attached `gh` short options the way
  `gh` does. The gate missed forms such as `-iXDELETE`, `-fname=value`, and
  `-dl <label>`. A hosted deletion, an API write, a label change, or a token
  display then asked for consent instead of denying. The wrapper ran these
  forms in clients without hooks. The base branch and repository target checks read the
  same groups. A `gh api` option outside a fixed list denies. The list omits
  `-x` because `gh` has no such option. An option value takes one whole
  argument, as in `gh`. Text such as `- closes a bug` is not an option group.
  `tests/test_gh_short_option_clusters.py`, `tests/test_gh_text_values.py`, and
  `tests/test_gh_option_alignment.py` back the fix.
- `hooks/github-command-denylist.txt` denies `new` for `gh pr`, `gh issue`,
  `gh repo`, and `gh gist`. `gh` reads `new` as `create`. The alias skipped
  the label, base branch, repository creation, and gist checks. Use `create`.
  `tests/test_gh_create_aliases.py` backs the fix.
- The GitHub gate checks every `-R`, `--repo`, and `--visibility` value. `gh`
  keeps the last value. The gate read only the first value. A second target
  skipped the external owner prompt. A second `public` value asked instead of
  denying. `tests/test_gh_repeated_targets.py` backs the fix.
- `scripts/check_gate_pr_integrity.py` binds a gate approval to the last push
  of the pull request head branch. The check used the earliest check suite of
  the head commit. That suite can come from another branch. A later fast
  forward to such a commit kept an older approval. `gate-integrity.yml` now
  passes the push records in `head_pushes`. An adopter updates the workflow
  and the checker together. `tests/test_gate_push_approval.py` backs the fix.
- The same checker requires approval for 18 more files. Trusted jobs and gate
  helpers load each file. `tests/test_trusted_script_protection.py` walks the
  imports and fails on an unprotected script.
- The `pr-steward` base sync act pointed to fetch and merge commands that the
  shell gates deny. The act now follows the Merge section of the
  `commit-and-draft-pr` skill.
- The `commit-and-draft-pr` skill allowed `git pull --ff-only`. The shell
  gates deny every pull. The skill now states that.
- The `session-branch-recovery` skill counted commits before the branch
  recovery. The policy blocks that read on an invalid branch. The count now
  follows the recovery.
- Claude Code shows the human a notice when the `UserPromptSubmit` event
  cannot write the disclosure source file. The failure reached only the hook
  error output. The first sign was a blocked reply. The notice names the
  folder to restore. The prompt still passes.
  `tests/test_compaction_prompt_source.py` backs the fix.
- The gate verdict helpers in 22 test modules use the strict reader in
  `tests/gate_corpus.py`. The former helpers read a silent gate failure as a
  pass or dropped the exit code. Several also read a malformed reply as a
  pass. The change affects tests only. No gate changes behavior.
- `scripts/trusted_gh.py` stops a GitHub CLI command after 120 seconds. A
  stalled command held the session without a limit. The error calls the result
  unknown and asks for a check on GitHub before a retry. A watch command also
  stops at the limit. `tests/test_trusted_gh_command_timeout.py` backs the fix.

## [2.91.0] (2026-12-27)

### Added
- `scripts/check_gate_adoption.py` requires a `UserPromptSubmit` registration
  of `hooks/reinject_agents_policy.py` for Claude Code. Adopters add it to
  `.claude/settings.json`. `hooks/claude-code-settings.example.json` holds the
  registration.

### Fixed
- Claude Code writes the disclosure source file before the first reply that
  follows a manual compaction. The compact `SessionStart` event fires before
  the summary reaches the transcript. The Stop check wrote the file only
  after a block. A summary with its own code fence then failed the first
  reply. The `UserPromptSubmit` event now writes the exact block to
  `.scratch/<session id>/compaction-disclosure.txt` and names the file. A
  transcript or write failure never rejects the prompt.
  `tests/test_compaction_prompt_source.py` backs the fix.

## [2.90.0] (2026-12-26)

### Added
- The protected gate files accept SHA-256 object IDs alongside SHA-1 object
  IDs. `gate-integrity.yml`, `policy-size-report.yml`,
  `quality-review-pr.yml`, and `security-review-pr.yml` tested the pull
  request head SHA against a 40-character pattern and failed every run in a
  SHA-256 repository. Each pattern now accepts 40 or 64 lowercase
  hexadecimal characters. The digest backfill in `scripts/sync.py` skipped
  every revision of a SHA-256 repository. `REVISION_PATTERN` now accepts both
  lengths. `broker/pi_broker.py` refused to pin a SHA-256 gate root. The
  broker now accepts a HEAD of 40 or 64 characters.
  `tests/test_sha256_head_sha_wiring.py`,
  `tests/test_sync_sha256_revisions.py`, and
  `tests/test_pi_broker_sha256_commit.py` back the change.
  `tests/test_head_sha_guard_execution.py` runs each workflow guard step
  under Node.js with valid and malformed head SHAs. The test suite now
  needs Node.js on the `PATH`.
- `scripts/_hash_algorithm.py` reads the hash algorithm of a repository from
  the GitHub REST endpoint `GET /repos/{owner}/{repo}/hash-algorithm`. The
  reader validates the repository name, bounds the timeout and the answer
  size, and follows no redirect. It sends the `GH_TOKEN` token only to the
  exact origin `https://api.github.com`. Another host, a port, user
  information, a path, or a loopback host gets a request without
  credentials. Every failure raises one error type.
  The reader remembers each answer for one run. A failed lookup keeps no
  record. The next read asks again. One reader sends at most 50 requests.
  A lookup past that bound fails. The reader accepts only the GitHub
  origin or a loopback test URL and refuses every other API URL.
  For a SHA-256 repository the reader also asks
  `GET /repos/{owner}/{repo}/git/commits/{sha}` for the pinned ID. That
  endpoint accepts only commit IDs. A branch or a tag with a 64-character
  name gets a 404 answer and fails the pin. GitHub documents a push refusal
  only for branch and tag names of 40 hexadecimal characters. The pin
  passes only when the answer names the pinned ID.
  `tests/test_hash_algorithm_lookup.py` backs the module.
- `scripts/check_gate_pr_integrity.py` lists `scripts/_hash_algorithm.py` as
  a protected file. The trusted tree checker loads that module. A change to
  the module now needs gate approval.
  `tests/test_lookup_module_protection.py` backs the entry.
- `scripts/check_compliance_tree.py` accepts a 64-character action pin or
  remote reusable workflow pin when GitHub reports `sha256` for the pinned
  repository. A 40-character pin sends no request.
- The "Check workflow action pins" step in `sync-check.yml` passes the
  workflow token in `GH_TOKEN`. `tests/test_action_pin_token_wiring.py`
  backs the step.

### Changed
- `scripts/check_action_pins.py` verifies each 64-character `uses:` pin. The
  2.89.0 checker passed every such pin. In a SHA-1 repository that text can
  name a tag or a branch. The pin now passes only when GitHub reports
  `sha256` for its repository. A `sha1` answer or a failed lookup fails the
  pin. `find_violations` takes an optional reader for the lookup.
  `tests/test_verified_action_pins.py` backs the change.
  `test_sha256_pin_passes` in `tests/test_sha256_object_ids.py` now supplies
  a `sha256` answer through a loopback stand-in.

## [2.89.1] (2026-12-25)

### Fixed
- The conflict marker tree mode reads a SHA-256 repository.
  `scripts/check_conflict_markers.py --tree` builds a scratch store with
  `git init --bare` and reads the repository's objects through an alternate.
  The scratch store took the default object format. In a SHA-256 repository
  every scan stopped with "Not a valid object name", and
  `scripts/merge_checked.py` refused every checked merge. A SHA-1 repository
  failed the same way under `GIT_DEFAULT_HASH=sha256`. The scratch store now
  takes the format that `git rev-parse --show-object-format` reports for the
  repository. The checker sets that format through `GIT_DEFAULT_HASH` in the
  scratch environment. A Git that lacks the variable ignores it. A format
  name outside `sha1` and `sha256` stops the scan with an "unsupported
  object format" error. `tests/test_sha256_tree_mode.py` and
  `tests/test_scratch_object_format.py` back the change.

### Added
- Three checkers accept SHA-256 object IDs alongside SHA-1 object IDs. A
  SHA-256 repository names each object with 64 hexadecimal characters.
  `scripts/check_test_first.py` rejected a 64-character `--base` or `--head`
  revision. It now accepts 7 to 64 hexadecimal characters.
  `scripts/check_external_pr_refs.py` matched a commit reference of at most
  40 characters. A 64-character reference to another owner passed. The
  pattern now matches 7 to 64 characters. `scripts/check_action_pins.py`
  accepts a `uses:` pin of 40 or 64 hexadecimal characters. Every other
  length still fails. GitHub documents no 64-character pin format. A tag or
  branch named with 64 hexadecimal characters passes the check when GitHub
  permits such a name. The protected workflows, `scripts/sync.py`,
  `scripts/check_compliance_tree.py`, and `broker/pi_broker.py` still accept
  only 40 characters. `tests/test_sha256_object_ids.py` backs the change.

## [2.88.4] (2026-12-24)

### Fixed
- A shell write to a target with an unresolved expansion asks first.
  `profile_verdict` in `hooks/_gate_core.py` matched only literal target
  text. A Bash write such as `cp x ~/$NPMRC` or `echo a > $RC` named no
  startup file or `.npmrc` before expansion and passed. The check now asks
  when any write target holds `$` or a backtick. A `$` expansion in a source
  operand alone still passes. A backtick follows a wider rule. The Bash
  parser splits a backtick substitution from the word it joins. A target
  such as `` `pwd`/out.txt `` read as the literal `/out.txt` and passed. A
  write command with a backtick substitution in any word now requests
  consent, a source word included. The check matches a backtick at any
  position in an argument, including a quoted word such as
  `` "a`pwd`.txt" ``. The rule reads redirect targets and the
  write operand of `tee`, `sed`, `cp`, and `mv`. An unresolved write by
  another program stays unchecked.
  `tests/test_unresolved_write_targets.py` backs the change.

### Added
- The manifest fixture classes copy the gate closure in place of every
  tracked file. Each `ManifestFixture` reset touches only the closure
  files. `SnapshotScopeTest` keeps the full tracked tree. The full tree
  proves exclusion for every file outside the closure. The test now also
  checks that `README.md`, `CHANGELOG.md`, `docs/agent-policy/adoption.md`,
  and one unlisted test module reach the copy and stay out of the pin.
  `copy_gate_closure` takes an `extra_paths` argument. It refuses an extra
  path that sits inside the closure or names no tracked file.

## [2.88.1] (2026-12-23)

### Added
- `scripts/run_tests.py` prints a timing summary after the shards stop. The
  first line states the measured shard count, the summed shard seconds,
  the shard wall seconds, and the average busy workers. A measured shard
  reported a result. Shard wall seconds exclude discovery. The next lines
  list the 25 slowest shards, slowest first. A run with failing shards
  prints the summary too. A discovery error stops the run before any
  shard starts and prints no summary. `run_suite` and `run_test_shards`
  in `scripts/check_hook_coverage.py` take an optional `timings` list that
  receives each shard label and its elapsed seconds. Existing calls
  behave as before. `tests/test_shard_timing_summary.py` covers the
  format and the collection of every shard, failures included. The
  failing synthetic shard sleeps before it fails. The test requires a
  recorded time of at least that sleep. The printed shard line must equal
  the line built from the recorded elapsed time. A discovery error test
  checks exit code 1, an empty timings list, and no summary line.
- Five Pi broker test modules copy only the gate closure into the
  fixture repository. The closure holds `GATE_PATHS`,
  `CHECKER_READ_PATHS`, and the `shared-files.json` entries. The full copy
  held all 730 tracked files. About 540 of those files sit below `tests/`.
  No pin reads a file there. `copy_gate_closure` and `gate_closure_paths` in
  `tests/test_pi_broker_snapshot.py` build the copy from the broker
  module and the manifest. The scope, manifest scope, and gate adoption
  tests keep `copy_gate_root`. Every assertion stays the same.
  `tests/test_gate_closure_fixture.py` checks that the copy holds the
  tracked closure and nothing else and that a pin runs from it. It also
  compares each broker path against the broker constants directly and
  checks that every manifest file matches its source bytes. The pin check
  asserts a zero exit status first. `gate_closure_paths` loads the broker
  module once per test process. A manifest without a `shared` object
  stops it with an error that names the manifest.
- `tests/test_prose_ban_entries.py` checks the four newest global entries in
  `scripts/prose_bans.txt`. Each entry matches in prose and code. The three
  entries with trailing punctuation skip the bare word.

### Fixed
- Five documents and this file state cause and effect again in the sentences
  that lost a banned connective in 2.87.0.

## [2.87.0] (2026-12-22)

### Added
- `scripts/prose_bans.txt` bans four more entries in the global section.
  Seven documents drop the banned wording. The rules keep the same meaning.
- `scripts/trusted_gh.py run issue create` accepts `--repo <core>` or
  `-R <core>` in its REST form. `<core>` names `abuzucom/agents`,
  `abuzucom/agents-personas`, `abuzucom/pi-neapple-pizza`, or
  `abuzucom/portableops`. Agents in adopting checkouts file issues
  upstream from sessions that block GraphQL. Other targets keep the
  unmapped `gh` path. The command gate routes each upstream issue to
  consent. `tests/test_trusted_gh_upstream_issue.py` backs the form.

### Fixed
- The `scripts/trusted_gh.py` refusal for a non-core issue target reads
  option and value pairs in twos like the REST parser. A `--repo` token
  that is the value of another option does not count as a target. The
  refusal fits the wrapper's 200 character error bound.
- `scripts/trusted_gh.py` `_rest_call` checks its target override against
  `UPSTREAM_ISSUE_REPOSITORIES`. A target outside that list exits 2. The
  request targets `origin` without an override.
- `tests/test_trusted_gh_upstream_issue.py` covers a repeated target in
  mixed spellings, an issue create with no target, a target with no
  value, and a core target with an absolute body. Each refuses with exit
  2 and starts no `gh` process. The refusal tests check the error text.
- `scripts/sync.py` names the failing path and the reason when a sync
  fails. A policy over the size limit prints the size reason, the stale
  copies, and a pointer to `python scripts/check_policy_size.py`. Path
  and copy failures name the path and the error reason. An OSError
  reports only its error text. No absolute path reaches the output.
  `tests/test_sync_error_reason.py` backs the messages.

## [2.85.4] (2026-12-19)

### Fixed
- `tests/test_npm_view_overlong_operand.py` checks that an overlong
  `npm view` option or field denies and that the reason names it without
  its text. The hook coverage check reported the overlong branch of
  `_quoted_operand` in `hooks/_command_execution_gate.py` as unreached.

## [2.85.3] (2026-12-17)

### Added
- The pi extension ships in this repository and loads by default in a
  trusted checkout (issue #309). `integrations/pi/` holds a byte-exact copy
  of `agents-gate.ts`, `agents-gate.test.ts`, and the README from
  `abuzucom/pi-neapple-pizza` commit
  `65f441a5f3f872fddaee7dd72d06fe15bdcfc17b`. `integrations/pi/pin.json`
  names that commit and the SHA-256 digest of each file.
  `scripts/check_pi_extension_pin.py` fails on an extra, missing, changed,
  or symlinked file. It also fails when the manifest names a source other
  than `abuzucom/pi-neapple-pizza`. `tests/test_check_pi_extension_pin.py`
  backs it.
  `.pi/settings.json` lists `../integrations/pi/agents-gate.ts`. pi
  resolves that path from `.pi/`. The `pi-extension` job in
  `.github/workflows/sync-check.yml` runs the pin check and
  `node --test integrations/pi/agents-gate.test.ts` on Linux, macOS, and
  Windows with `actions/setup-node` v5.0.0 pinned by SHA. The `check-sync`
  job also runs the pin check. `.gitattributes` keeps LF endings below
  `integrations/pi/` and `.pi/`. `hooks/workflow-scripts.txt` lists the
  pin check as `consent-read`. `docs/gate-internals.md` covers the trust
  prompt, `--no-approve`, `--no-extensions`, the session start notice,
  and the rule that an extension change lands in both repositories.
- The project `.pi/` directory joins the protected gate inventory (issue
  #309). pi loads `.pi/settings.json` and `.pi/extensions/` after project
  trust. A write there decides whether the pi gates load.
  `GATE_INVENTORY` names `.pi/`, `.pi/settings.json`, and the pinned
  extension files below `integrations/pi/`. The staging transaction then
  creates those files in a later change. `PROTECTED_PATH_PARTS` and
  `PROTECTED_PARTS` add `.pi`. `scripts/check_gate_pr_integrity.py` adds
  `.pi/` to `PROTECTED_PREFIXES`. `.gitattributes` gives `.pi/**` the
  binary merge driver. The protected inventory in
  `docs/agent-policy/enforcement.md` names the `.pi/` directory. The
  single route text there now states the adoption root for both
  transaction steps. `tests/test_pi_settings_path_protection.py` checks
  the label gate, the consent hook, the staged edit gate, the Bash gate,
  and the pi chain.
- The command gate allows `npm view`, `npm info`, and `npm show` without a
  prompt for registry metadata (issue #308). The command must stand alone.
  It takes one registry package name with an optional version or tag. The
  version starts with a letter or digit. npm reads a version that starts
  with `.` as a file spec. The command also takes fields from
  `NPM_VIEW_FIELDS` and an optional `--json`. A path, URL, git, file, or
  alias spec denies. Every other option and a free text field such as
  `readme` deny. A `.npmrc` in the shell directory or any ancestor up to
  the file system root denies. The home `.npmrc` alone passes. An npm
  program file in the shell directory denies. An npm that PATH resolves
  inside the repository denies. A nested shell directory requests consent.
  `tests/test_npm_view_gate.py` and `tests/test_npm_view_npmrc_walk.py`
  back the form. `tests/test_npm_view_hook_ask.py` checks that the
  Claude Code, Gemini, and Codex hooks carry the nested directory ask.
  `tests/test_npm_view_edges.py` pins the spec, field, `.npmrc`, home,
  symlink, and chain boundaries. `tests/test_npm_view_contract.py` states
  the field allowlist, the program file names, and the denial reason as
  literals. It runs every command table through each hook client and the
  pi adapter.

### Changed
- `scripts/prose_bans.txt` adds one global entry. The entry bans a phrase
  that restates an unchanged ask verdict. `test_configured_entry_scopes`
  in `tests/test_prose_policy.py` lists the new entry with human sign-off
  under Rule 3.
- The `npm view` operand denial names the first rejected operand before
  the accepted shape and field list. The message names a disallowed
  option, a missing package, an overlong or invalid package spec, a
  missing field, or an unlisted field. An echoed operand passes through
  `sanitize`. An operand longer than 214 characters is not echoed. The
  allow and deny set stays the same.

### Fixed
- `broker/` receives the binary merge driver (issue #316).
  `.gitattributes` named only `integrations/broker/**`. A plain merge
  could then write conflict markers into `broker/pi_broker.py`. The protected
  inventory now names the root `broker/` directory.
  `tests/test_protected_inventory_merge_coverage.py` checks
  `broker/sample.txt` instead of a path below `integrations/`.
- `docs/project-orientation.md` checks out with LF line endings. It feeds
  the assembled policy. A CRLF checkout on Windows added three bytes and
  pushed the policy over its byte limit.
  `tests/test_policy_input_line_endings.py` checks every policy input. It
  also checks that no rule marks an input binary and that no checked-out
  input holds a CRLF.
- `tests/test_protected_inventory_merge_coverage.py` checks that
  `integrations/broker/` keeps the binary merge driver beside the root
  `broker/` rule.
- The Pi broker pin archives only the gate closure (issue #304). The
  closure holds `GATE_PATHS`, the paths in `shared-files.json`,
  `.local-path-allowlist`, and `skills`. Other tracked files no longer
  enter the snapshot or its digests. Pin and decision time no longer grow
  with the adopter tree. `snapshot_pathspecs` lists the commit
  recursively and counts a directory as present through its files. The
  closure drops any path below another closure path. Its pathspec list
  stays under 16384 characters.
- The Pi broker pin stops on a `shared-files.json` that is absent,
  malformed, empty, larger than 262144 bytes, or larger than 1024
  entries. Each manifest path segment holds only letters, digits, `.`,
  `_`, and `-`. A Windows device name such as `CON` or `nul.txt` stops
  the pin. A manifest entry must name a file in the commit. An absent
  entry or a directory entry stops the pin. Each refusal names the first
  offending path.
- `tests/test_pi_broker_snapshot_scope.py`,
  `tests/test_pi_broker_manifest_scope.py`,
  `tests/test_pi_broker_manifest_rules.py`, and
  `tests/test_pi_broker_path_rules.py` back the closure, each refusal
  reason, each bound, and the adoption checker against a pinned snapshot.
- `scripts/check_hook_coverage.py` gives the resource timeout to the
  four Pi broker test classes that copy a gate root and run a full pin.
  A loaded Windows runner pushed `FixtureModuleTest` past the default
  limit while the other pin shards ran beside it.
- `isolated_git_environment` in `tests/test_block_destructive_bash.py`
  sets `LC_ALL=C`. Git translates its messages. The fixed locale keeps the
  Git error text that `test_failed_git_reports_stderr` checks the same on
  every machine (issue #305).
- Every write to a `.npmrc` asks first. The npm view gate exempts the home
  `.npmrc` from its ancestor walk. A write to that file could otherwise
  redirect the registry for a later `npm view` with no prompt.
  `profile_verdict` in `hooks/_gate_core.py` asks for Bash and PowerShell
  writes and redirects that name a `.npmrc`. `hooks/require_consent.py`
  asks for a file tool write to any `.npmrc`, inside or outside the
  repository. `tests/test_npmrc_write_gate.py` backs both.
- Writes to shell startup files and `.npmrc` ask through every gate. The
  CMD gate in `hooks/block_destructive_cmd.py` now runs `profile_verdict`.
  `profile_verdict` also reads the target operand of PowerShell write
  cmdlets such as `Set-Content` and CMD `copy`, `move`, and `xcopy`.
  `hooks/require_consent.py` asks for a file tool write to a shell startup
  file such as `~/.bashrc`. `tests/test_startup_file_write_gates.py`
  backs the change.

## [2.82.19] (2026-12-16)

### Fixed
- The `git reset --hard HEAD~1` corpus row runs in a scratch repository
  (issue #305). A hard reset verifies the gate modules at its target. An
  adopter's gate update commit has the previous gate set at `HEAD~1`. The
  row then reached deny and failed `check-sync` on the update pull request.
  The row moves from `BASH_CASES` to `SCRATCH_REPOSITORY_BASH_CASES` in
  `tests/gate_corpus.py` with the same ask verdict.
  `tests/test_block_destructive_bash.py` runs that tuple and
  `test_git_reset_hard_asks` in a scratch repository. No commit there holds
  a gate file. `tests/test_staged_gate_edits.py` keeps the deny case for a
  reset onto failing gate modules.
- `create_scratch_repository` in `tests/test_block_destructive_bash.py`
  runs Git without inherited `GIT_` variables, global or system config,
  hooks, templates, or commit signing. Ambient Git setup no longer changes
  the scratch history.
- `test_reset_to_valid_gates_asks` resets onto a base commit with a valid
  gate module and expects ask. `test_reset_to_failing_gates_denies` resets
  onto a failing gate module and expects deny. Both cover the verified
  reset path that the corpus row reached in this repository.
- Both reset tests read `hooks/_sample.py` at `HEAD~1` and `HEAD` before
  the hook runs. Each test then checks the gate module history that its
  verdict depends on. `test_scratch_repository_verdicts` fails on an empty
  `SCRATCH_REPOSITORY_BASH_CASES`.
- `create_scratch_repository` raises ValueError when the gate module text
  count differs from the commit count. A failed scratch Git command raises
  RuntimeError with the Git error text. `ScratchRepositoryHelperTest`
  covers both failures.
- Git built-ins resolve as built-ins in every gate path (issue #307).
  `git_builtin_names` in `hooks/_gate_core.py` asks the trusted Git binary
  for its built-in list once per hook process. Git ignores an alias that
  shadows a built-in. The gates now skip alias lookup for a built-in.
- The branch hook passes the read-only built-ins in `GIT_READ_BUILTINS`,
  including `check-ignore`, `rev-list`, `ls-tree`, `show-ref`, and
  `version`. The main gate gives each one the read verdict.
  `PLAN_MODE_GIT_SUBCOMMANDS` stays unchanged.
- Every other built-in outside the known set keeps a fail-closed verdict
  with an accurate reason. The main gate requests consent. The branch hook denies
  through the new `resolve_git_subcommand`. Both gates share one reason
  for a name that is neither a built-in nor a declared alias.
- A configured alias with a built-in name no longer decides the verdict.
  An alias that expanded to a denied command now requests consent. A failed built-in
  query with a configured alias asks in the main gate and denies in the
  branch hook. An empty built-in list counts as a failed query.
  `tests/test_git_builtin_query_edges.py` backs that case.
- A built-in name in other letter case matches Git name lookup on every
  file system. Git matches a built-in with exact case and an alias without
  regard to case. The main gate returns the stronger of an ask and the
  alias verdict. The branch hook denies. A write check keeps the alias
  expansion. `tests/test_git_builtin_case_variants.py` backs the change.
- `resolve_branch_alias` keeps its signature and results for existing
  callers. `tests/test_git_command_resolution.py` backs the fix.

### Changed
- `_builtin_status` in `hooks/_gate_core.py` answers every built-in
  question for both gates. It separates a skipped query, a failed query, an
  exact built-in, and a case variant. Every verdict stays the same.
- The comments, docstrings, and unconfirmed built-in reason that the
  built-in fix added use one independent clause per sentence. The
  `git_builtin_names` docstring states why the cache key needs only `cwd`.
  The `resolve_branch_alias` docstring marks the legacy form.
- `_builtin_status` returns the named `BUILTIN_NONE` constant for a name
  that is no built-in. The `_alias_write_label` docstring states that a
  confirmed built-in skips only the recursive expansion.
- `docs/gate-internals.md` names `abuzucom/pi-neapple-pizza` as the home of
  the pi extension. It names the harness commit that sets the request and
  response format for `hooks/pi_client_gate.py`. It states that the broker
  pin in this repository covers no extension file.
- `test_draft_reads_supported` checks the support rule for the running
  platform. A new case checks that a platform with no no-follow draft read
  reports no support. The `_read_list_bytes` docstring names the OSError a
  missing list raises. The pi docs state that the adopter supplies the pi
  integration.
- The read-server deny reason in `hooks/deny_mcp_github_writes.py` names
  `READ_SERVERS`, `hooks/mcp-read-servers.local.txt`, and the rules that void
  a list. `docs/gate-internals.md` states that the list is optional, that
  `broker/` sits outside the shared file set, and that the drafts directory
  opens with list access.
- The read list scope, parsing, proxy payload, and reason length tests pin
  literal action names, full reason phrases, and the 512 character bound.
  No expected value comes from the gate under test.
- The `_alias_write_label` docstring and the module docstring of
  `tests/test_git_builtin_query_calls.py` use plain English words in place
  of coined hyphenated compounds. `scripts/prose_bans.txt` bans the
  compound that the hook docstring held.

### Added
- `docs/review-read-check-coverage.md` lists the inputs that Claude Code,
  Codex, Gemini, Antigravity, and Pi expose to a review read check (issue
  #292). The record is documentation only and adds no enforcement. It
  records that `main` holds no such check. It describes a proposed Pi
  check on the extension `agent_before_settle` event. It names the Gemini
  `AfterTool` and `BeforeAgent` fields.
- `tests/test_git_builtin_query_errors.py` checks that each error the
  built-in query catches returns no list. A non-zero Git exit counts.
- `tests/test_git_builtin_status.py` checks each `_builtin_status` outcome.
  It checks that every `GIT_READ_BUILTINS` member appears in the trusted
  Git binary list.
- `tests/test_git_builtin_query_calls.py` checks that an empty built-in
  query runs once per verdict. It checks the `BUILTIN_NONE` status.
- `tests/test_mcp_read_list_guards.py` checks that a directory at the list
  path adds no server, that a write to the list file routes to the staging
  transaction, and that the read-server reason names the list.
- `tests/test_mcp_read_list_paths.py` checks that a real swap of the list
  between the check and the open adds no server, that a failed stat adds no
  server, and that a listed server read passes through the gate output. It
  checks that the pi command-path deny names `broker/pi_broker.py`.
- `tests/test_mcp_read_list_parsing.py` checks that comments, blank lines,
  padding, and case never widen the read list. It also checks that a listed
  server keeps every comment, merge, and destructive deny.
- `tests/test_pi_proxy_and_deny_reasons.py` checks that a proxy name must be
  text. It checks that a pi command ask keeps the gate cause and a gate deny
  keeps its own reason.
- `tests/test_windows_draft_shapes.py` checks that the Windows reader refuses
  a directory draft, a missing draft, and a file as the drafts directory. It
  checks that an oversized draft read stops one byte past the limit.
- `tests/test_mcp_read_list_scope.py` checks that a listed server keeps the
  verdict of every write class and that near names keep asking. It pins the
  list size limit, the whole-file ASCII rule, and duplicate names.
- `tests/test_pi_proxy_payloads.py` checks that proxy `args` reach the MCP
  gate and that a list or empty `args` denies. It checks that deny reasons
  name both MCP call shapes and the gate cause in literal text.
- `tests/test_draft_name_refusals.py` checks that a draft name cannot leave
  the drafts directory. On Windows it checks that the reader refuses device
  names and that a rename of the open drafts directory fails.

### Fixed
- `tests/test_mcp_read_list_scope.py` writes its lists with LF line endings
  on every platform. Each size limit case then holds the exact byte count
  on Windows.
- `scripts/trusted_gh.py` opens the Windows drafts directory with list
  access. Windows checks share modes only against handles with data access.
  The held directory then blocks a rename or swap during the draft read.
  `tests/test_draft_name_refusals.py` backs the rename block.
- `hooks/pi_client_gate.py` uses a shorter pi command-path deny prefix. The
  512 character reason bound then keeps the whole Rule 3 gate reason.
  `tests/test_pi_deny_reason_length.py` backs the room and the full reason.
- `hooks/deny_mcp_github_writes.py` opens the local read server list without
  following a link on POSIX. The opened file must match the checked file on
  every platform. A link or a swapped file then adds no server.
  `tests/test_mcp_read_list_open.py` backs both checks.
- `scripts/trusted_gh.py` closes the Windows draft handle when the descriptor
  conversion fails. `tests/test_windows_draft_handle_close.py` backs it.

## [2.82.2] (2026-12-15)

### Added
- `hooks/pi_client_gate.py` maps the pi `mcp` proxy tool, with `server`,
  `tool`, and `args` fields, to `mcp__<server>__<tool>`. The call then runs
  the MCP gates. `tests/test_pi_mcp_name_shapes.py` backs the mapping.
- `hooks/mcp-read-servers.local.txt` adds exact server names to the
  verified GitHub MCP read servers. A missing, linked, oversized, or
  non-ASCII list adds none. `tests/test_mcp_read_server_list.py` backs it.
- `scripts/trusted_gh.py` reads Windows drafts through handles that refuse
  reparse points, extra hard links, stream names, and devices. The drafts
  directory stays open without delete sharing. Draft writes now work on
  Windows. `tests/test_windows_draft_reader.py` backs the reader.

### Changed
- `tests/test_trusted_gh_comments.py` turns off the Windows handle reader
  as well as `dir_fd` in its two refusal cases. Each case then checks a
  platform with no no-follow draft read on every OS.
- The pi command path names the missing consent prompt in every ask it
  denies. An unmapped pi tool deny names both MCP call shapes.
  `tests/test_pi_command_ask_reason.py` backs both reasons.
- Rule 16 allows read-only GitHub MCP tools on a verified read server,
  whatever the `gh` login state. `docs/agent-policy/github.md` describes
  the Windows draft reads.
- `docs/gate-internals.md` gains a pi section with the broker audit log
  location.
- New test modules cover the `+HH:MM` expiry offset, non-regular sync
  paths, the survivor helpers, and the POSIX process table readers.
- The mirror timeout test asserts the full read failure reason. The
  `/proc` zombie test asserts the whole parsed row. A new case asserts
  that a running row carries a false zombie flag.

### Fixed
- `_run_config_reader` in `hooks/_gate_core.py` raises its read failure
  from one statement. A nonzero Git exit still raises
  `ConfigReadExitError`. Missing output still raises a plain `OSError`.
- `scripts/check_hook_coverage.py` records a real start stamp on POSIX.
  Linux rows read the `/proc` starttime field. macOS rows read the `ps`
  `lstart` column in the C locale. A reused process ID carries a new
  stamp. The survivor check then never kills an unrelated process.
  `tests/test_posix_start_stamps.py` backs the fix.

## [2.81.4] (2026-12-14)

### Fixed
- `broker/pi_broker.py pin` compiles only the snapshot entries below
  `GATE_PATHS`. A tracked `.py` fixture that cannot compile elsewhere in
  the tree no longer blocks the pin. The archive and digests still cover
  the whole commit. `tests/test_pi_broker_fixture_modules.py` backs the
  fix.
- `scripts/complete_gate_adoption.py` adds every `GATE_INVENTORY` file
  to the install set. A directory entry covers every regular file below
  it. A staged change to `scripts/banned_models.txt` or a file below
  `broker/` now reaches the live tree.
  `tests/test_gate_adoption_inventory_route.py` backs the fix.
- `scripts/report_adoption_status.py` reads the token expiry header through
  `parse_expiry` as an aware UTC instant. An offset value lands on the
  correct UTC day. An unreadable value produces a warning.
  `tests/test_adoption_expiry_parsing.py` backs the fix.
- `scripts/sync.py` adds a SHA-256 content digest to the regular file
  state. An equal-size rewrite inside one mtime tick now counts as a
  change. `tests/test_sync_content_state.py` backs the fix.
- `tests/test_check_hook_coverage.py` closes each hook file it reads.
  `tests/test_hook_coverage_file_handles.py` backs the fix.
- `scripts/check_hook_coverage.py` records every descendant of a
  timed-out shard before the stop attempt. Each recorded descendant that
  outlives a failed `taskkill` or `os.killpg` gets a forced kill by
  process ID. A survivor of that kill gets a report that names its
  process ID. Each Windows shard also runs in a dedicated Job Object.
  `tests/test_shard_descendant_cleanup.py` backs the fix.

### Changed
- New test modules cover the mirror deny reasons, directory inventory
  entries, the descendant walk bounds, the broker compile paths, the sync
  state digest, and the expiry warning window. The survivor report test
  lets the real forced kill run on POSIX.

### Security
- The push gate reads `remote.<name>.mirror` with
  `git config --type=bool`. An empty value passes as Git reads it. A bare
  key still denies. A value Git rejects or a failed read denies as
  unreadable config. Any Git output other than `false` reads as a mirror
  and denies. A rejected value and a failed read deny with distinct
  reasons. `tests/test_push_mirror_deny_reasons.py` backs the split. `tests/test_push_mirror_git_bool.py` backs the change. `tests/test_push_mirror_value_shapes.py` expects no verdict for
  an empty value.
- A heredoc body counts as data only for a listed data reader: `git`, `cat`,
  `tee`, `head`, `tail`, `wc`, `grep`, `sort`, or `uniq`, with no `xargs`.
  Every other receiving command keeps the body as commands. That covers
  `source /dev/stdin`, `awk -f -`, and a pipe into another program.
  `tests/test_heredoc_receiver.py` backs the rule.
- A relative working directory asks for reads like one outside the
  repository.

### Changed
- `tests/test_read_verdict_cwd.py` asserts the exact Codex denial, the
  Claude ask reason, and the full root verdict.
  `tests/test_read_pipeline_verdict.py` asserts the read-only class of each
  pipeline.

## [2.81.0] (2026-12-13)

### Security
- Read verdicts in `hooks/_command_execution_gate.py` resolve relative
  operands from the shell working directory. `workflow_decision` and
  `read_only_workflow` take an optional `cwd` keyword. The branch hook
  passes Codex `workdir`, Antigravity `Cwd`, or the payload `cwd`. A
  working directory outside the repository turns every allow into a
  prompt. A nested working directory keeps the allow for reads only. An
  absent `cwd` keeps the repository root. `tests/test_read_verdict_cwd.py`
  backs the change. Issue 297.
- A heredoc keeps its body as commands when the receiving command names an
  interpreter or `xargs`. A line that holds `<<` with `((`, `$[`, `[[`, or
  `${` fails the parse. `tests/test_heredoc_commit_body.py` covers the
  hidden command cases.
- The hook's session file write refuses a name planted as a hard link,
  another owner's file, or a file that is not regular. `O_NOFOLLOW` stops
  only a symbolic link. The open no longer truncates. The write truncates
  through the open file only after that check. A planted FIFO fails the
  open instead of stalling it. `tests/test_compaction_linked_write.py`
  backs the refusal for the temporary name and the direct target.

### Changed
- No hook deletes the disclosure source file. A passing Stop check leaves
  `.scratch/<session id>/compaction-disclosure.txt` in place. The next
  blocked Stop overwrites it. A person deletes it by hand. The removal
  notices go with the delete. `tests/test_compaction_source_kept.py` backs
  the kept file. `tests/test_compaction_notice_session.py` goes with the
  removed notice.
- A compact `SessionStart` event writes no disclosure source file. The event
  fires before the new summary reaches the transcript. It gives the pending
  note for a readable or unreadable transcript. A session id the hook rules
  out gets no note. `tests/test_compaction_restart_pending.py` backs the
  note.
- The disclosure checker refuses to read on a platform without opens
  relative to a folder descriptor or without `O_NOFOLLOW`. The hook writes
  no source file on such a platform.

### Fixed
- The Bash gates parse POSIX commands with Bash quoting. A newline inside
  quotes stays in its argument. A quoted or escaped `<` or `>` stays data.
  `git log --format='%an <%ae>'` passes. PowerShell and CMD keep the
  quoted operator check. A heredoc body is data for its command. A quoted
  delimiter allows any body. An unquoted delimiter allows a body without
  `$`, a backtick, or a backslash. Issue 226.
- POSIX read pipelines receive the read verdict. A grep, rg, listed read
  form, or checksum call may feed `head`, `tail`, `wc`, or a stdin grep.
  `ls tests | grep identity` passes the gate. `grep` accepts `-E`. A
  quoted `#` no longer blocks a workflow verdict.
  `tests/test_read_pipeline_verdict.py`,
  `tests/test_multiline_quoted_argument.py`, and
  `tests/test_quoted_angle_data.py` back the forms.
- The `AGENTS.md` compaction line reads "After a rejection, run and report
  the checker." The shorter line keeps the assembled policy under the
  65,536-byte cap on the Windows checkout. The `compaction-replan` skill
  names the checker script.
- The hook writes the source file to a temporary name and renames it over
  the target. A failed write leaves the previous content. A platform
  without renames relative to a folder descriptor keeps the direct write.
- A failed close during the checker's component walk leaks no descriptor.
  `tests/test_compaction_checker_hardening.py` backs the open, the link
  error, and both refusals. Its link test creates `.scratch/` first. The
  test then runs in a fresh checkout.
- The disclosure hook comment and the compaction test docstrings drop terms
  that `scripts/prose_bans.txt` lists.
- The shell gates resolve `git merge-base` and `git merge-tree` as built-in
  subcommands. Git never lets an alias shadow a built-in. `merge-base`
  joins `READ_SUBCOMMANDS`. `merge-tree` sits in
  `DRIVER_CHECKED_INSPECTIONS` and receives the read config check because it
  runs configured merge drivers. It writes unreachable objects only. Plan
  mode permits no object write and still refuses `merge-tree`.
- `hooks/deny_mcp_github_writes.py` asks for consent on `delete_trigger`
  from the `claude-code-remote` server. The tool cancels a session reminder
  and touches no GitHub resource. The gate checks the exact pair before the
  known action lists. The consent reason names the server and the tool. A
  case variant of either name keeps the denial. Clients without a consent
  prompt still deny.
- A `remote.<name>.mirror` value Git rejects as a boolean now denies with a
  reason that names `remote.<name>.mirror`. An unreadable config on an
  `--all` or `--branches` push names the same key. The old reason named
  `remote.<name>.push`. A true mirror value denies even when a forced
  feature refspec in `remote.<name>.push` would ask.
  `tests/test_push_mirror_value_shapes.py` backs the reasons and pins the
  value shapes, remote resolution, and precedence.
- A true `remote.<name>.mirror` in `hooks/_gate_core.py` also denies an
  unforced `--all` or `--branches` push to that remote. Git applies the
  mirror setting to those pushes. A command line refspec still gets no
  verdict. Git exits on that form with an error.
  `tests/test_push_mirror_every_branch.py` backs the deny.
  `tests/test_push_mirror_config.py` now expects the deny for `--all` and
  `--branches`. The `_parse_git_boolean` docstring states that an empty
  value denies on purpose. `docs/agent-policy/enforcement.md` names a
  refspec-less push.

### Added
- `tests/test_compaction_checker_report.py` pins the excerpt text, the
  120-character excerpt limit, the unclosed fence class, and the latest
  block in a reply.
- `tests/test_git_builtin_subcommands.py` covers `git merge-base` and
  `git merge-tree` verdicts in the shell gates and in plan mode. It also
  covers a merge driver set in repository config, a configured alias that
  shadows either subcommand, plan mode with a configured merge driver, and
  the set membership of both subcommands. Each test asserts a literal
  expected verdict.
- `tests/test_mcp_session_tool_ask.py` covers the consent prompt for the
  session reminder delete tool, its reason text, the denial on every other
  server, and the denial in clients without a consent prompt. Each test
  asserts literal reason text.

## [2.80.5] (2026-12-11)

### Security
- The disclosure checker opens each path component relative to the folder
  before it and refuses a link. A session folder swapped for a link after
  the path checks fails the open. A platform without `dir_fd` opens or
  `O_NOFOLLOW` keeps one open of the whole path.
  `tests/test_compaction_checker_race.py` backs the open.
- The disclosure checker walks each path component for a parent step or a
  link before it resolves the path. A link that leads outside `.scratch/`
  fails in that walk. A file that grows past the 16 MiB cap after the size
  check fails the read. `tests/test_compaction_checker_reads.py` backs both
  checks.
- `scripts/check_compaction_disclosure.py` reads only the hook's
  `compaction-disclosure.txt` and a draft in the same
  `.scratch/<session id>/` folder. It rejects a nested file, a parent step,
  and a link in any path component. It opens each file without following a
  link. The checker cannot tell which session runs it.
  `tests/test_compaction_checker_scope.py` backs the scope.

### Added
- `tests/test_compaction_codex_divergence.py` pins the divergence class and
  offset in the Codex Stop reason with literal offsets.
- `tests/test_compaction_checker_paths.py` pins the checker exit code 2 for
  an absolute path, a folder, a file above the size cap, and a link that
  resolves outside `.scratch/`.

### Fixed
- A compact `SessionStart` event no longer writes the previous compaction
  summary to `.scratch/<session id>/compaction-disclosure.txt`. The event can
  fire before the new summary reaches the transcript. A last summary that
  already holds a passing disclosure belongs to the previous compaction. The
  hook then writes no file and states that the Stop check writes it on its
  first block.
- On a platform where `os.unlink` lacks `dir_fd` support, a passing Stop
  check prints a notice that names a leftover disclosure source file.
  `tests/test_compaction_source_restart.py` backs both fixes.
- The disclosure source removal notice names the real session id in place
  of a `<session id>` placeholder.
  `tests/test_compaction_notice_session.py` backs the notice.
- The push gate in `hooks/_gate_core.py` denies a plain `git push` when
  `remote.<name>.mirror` is true for the resolved remote. Git treats that
  push as `git push --mirror`. The gate reads the key from config files,
  `-c` settings, `GIT_CONFIG_COUNT` vectors, and `GIT_CONFIG_PARAMETERS`.
  A value Git rejects as a boolean denies as unreadable config. A bare key
  and an empty value both deny. `tests/test_push_mirror_config.py` backs
  the change. `tests/test_push_mirror_integer_values.py` covers integer
  values with a `k`, `m`, or `g` unit suffix. `docs/agent-policy/enforcement.md` states the deny.
  `docs/agent-policy/adoption.md` drops a sentence that
  `docs/agent-policy/security.md` already states.
- `tests/test_push_config_edge_cases.py` covers four push config shapes.
  A forced stable value denies among several `remote.<name>.push` values.
  A remote operand beats `remote.pushDefault`. A detached HEAD skips the
  `branch.<name>.*` keys. The last repeated `remote.pushDefault` wins.
- `tests/test_push_remote_precedence.py` pins the order in which the push
  gate picks a remote. Each case sets two competing keys at once:
  `branch.<name>.pushRemote` over `remote.pushDefault`,
  `remote.pushDefault` over `branch.<name>.remote`, and
  `branch.<name>.remote` over the `origin` default.

## [2.80.0] (2026-12-09)

### Added
- `scripts/check_compaction_disclosure.py --expected <path> --disclosure
  <path>` compares a saved disclosure draft with the expected block. Both
  paths stay below `.scratch/`. It prints the Stop divergence class, the
  character offset, and 120-character excerpts. A `consent-read` entry in
  `hooks/workflow-scripts.txt` lists it.
- The Claude Stop check and a compact `SessionStart` event write the exact
  expected disclosure block to `.scratch/<session id>/compaction-disclosure.txt`
  and name the file (issue 277). A passing Stop check deletes the file. A
  blocked Stop keeps it for the next copy attempt.
- `tests/test_compaction_disclosure_divergence.py` backs the divergence
  report, the source file, and the checker.
  `tests/test_compaction_disclosure_cleanup.py` backs the file lifetime.

### Changed
- A rejected compaction disclosure in the Claude and Codex Stop checks names
  one divergence class and a character offset in the expected block body. The
  classes are missing marker line, unclosed fence, early fence close, missing
  tail, missing head, added text, and changed span. The reason still quotes
  no compaction text.
- `AGENTS.md` replaces the second-rejection stop with a checker run and a
  report of the checker after any rejection. The `compaction-replan` skill
  holds the full procedure.

### Fixed
- The push gate in `hooks/_gate_core.py` no longer denies every plain
  `git push` while `GIT_CONFIG_PARAMETERS` is set. The native config reader
  now passes the variable to Git. Git parses each `-c` setting there. A
  forced `remote.<name>.push` refspec in the variable gets the destination
  check. A malformed value still denies as unreadable config.
  `tests/test_push_config_parameters.py` backs the change. The parameters
  test in `tests/test_configured_push_refspec.py` now expects an ask for a
  forced feature refspec.
- The push gate in `hooks/_gate_core.py` matches config subsections by
  exact case. Git treats a branch or remote name in a config key as
  case-sensitive. A `branch.<name>.pushRemote` entry for another branch
  case no longer selects the push remote. A `remote.<name>.push` entry for
  another remote case no longer applies its refspecs.
  `tests/test_push_config_subsection_case.py` backs the change.
- `tests/test_configured_push_refspec.py` now tells a correct push remote
  lookup from a broken one. The `origin` and `fork` remotes carry refspecs
  with different verdicts. The unforced refspec case starts from a denied
  forced refspec and checks that the deny clears. Each ask in the remote
  selection test also checks that the reason names `remote.origin.push`.
  The forced half of the unforced refspec case checks the same reason key.
- `tests/test_prefix_assignment_gate.py` checks the gate names by exact
  match instead of a suffix match.
- One link resolution decides each `rg` path operand.
  `_resolved_path_verdict` takes an optional `missing` verdict. The search
  passes ASK. The checksum reads keep the ALLOW default.
  `tests/test_search_single_resolution.py` backs the change.
- The command gate no longer resolves the `rg` pattern operand as a path. On
  Windows a regex escape such as `\bword` resolved to the drive root and asked.
- Every `rg` path operand must exist inside the repository. A missing name or
  a dangling link requests consent. A pattern from `-e` or a `--files` call leaves every
  positional operand a path.
- `tests/test_search_pattern_operand.py` backs the pattern and path split.

## [2.79.10] (2026-12-08)

### Added
- `hooks/enforce_staged_gate_edits.py` denies every file tool write to a live
  gate file in every client and permission mode. The denial names the staging
  transaction as the only route. Staging writes pass only through real
  directories into files that are not hardlinks of live gate files.
- `scripts/verify_gate_modules.py` checks candidate gate modules without
  execution. It rejects syntax errors, unbound module names, stale globals
  in functions, and missing names read from sibling gate modules.
- `scripts/complete_gate_adoption.py --prepare .gate-staging/<name>` creates
  a staging worktree.
- `tests/test_staged_gate_edits.py` and
  `tests/test_gate_transaction_hardening.py` back the new route.

### Changed
- The `AGENTS.md` Test names rule requires a name that states only the
  behavior under test. The rule text states that
  `scripts/check_test_names.py` checks only the prefix and word count.
- `AGENTS.md` drops three duplicate statements in the Authorization and
  Code quality sections. Each rule keeps its meaning and enforcement.
- `scripts/complete_gate_adoption.py` copies the candidate into a private
  snapshot without following links. It installs only paths in the live
  inventory and refuses `.git` paths. It runs the live checkers and the static
  verifier from a private copy. Messages print only fixed ASCII text.
- `hooks/_gate_core.py` denies shell and Git writes to gate files. Switch,
  checkout, and `reset --hard` pass only after the static verifier approves
  the target revision. Rebase, cherry-pick, revert, stash apply, restore,
  `rm`, `mv`, `checkout-index`, `read-tree -u`, and `git apply` deny on any
  change to a gate file. An unknown program that names a gate file denies.
- `git pull --ff-only` denies. Fetch through `scripts/trusted_git.py fetch`
  and move the branch with a verified `git reset --hard`.
- `AGENTS.md` Rule 22 names the transaction as the only route to change gate
  files. It bans seeking a weaker gate.
- The `rebase main` evasion forms in `tests/test_block_destructive_bash.py`
  run in a scratch repository with gate files equal to the base. A rebase onto
  a base with other gate files now denies.
- `GitMetadataWriteTest` in `tests/test_gate_bypass_regressions.py` expects
  a deny for a shell write below `.git/hooks/`.
- `HOOK_MATCHERS` in `tests/test_enforce_branch_name.py` declares the new
  gate registration.
- `tests/test_native_client_gate.py` expects a deny from every client for a
  direct edit of a live gate file.
- `ShellGateTest` in `tests/test_pi_gate_path_protection.py` expects a deny
  for a shell write below the pi chain paths.
- `.gitattributes` sets the binary merge driver for
  `scripts/complete_gate_adoption.py` and `scripts/verify_gate_modules.py`.
- `tests/test_workflow_allow_verdict.py` expects a consent prompt for the
  staging transaction command.
- `tests/test_staged_gate_coverage.py` exercises every reachable branch of
  the staged-edit gate and the gate file checks in `hooks/_gate_core.py`.
- `_revision_operands` in `hooks/_gate_core.py` drops a rebase branch that
  no caller reaches. `_rebase_gate_verdict` reads `--onto` for every rebase.
- `hook-coverage-baseline.json` records two unreached statements in
  `git_checker_environment`. The suite now reaches a third.
- `tests/test_staged_gate_edits.py` starts each gate as client registrations
  do. The hook coverage tracer then follows the gate processes.
- `link_tree` in `tests/test_complete_gate_adoption_main.py` copies files.
  The transaction refuses a hardlinked candidate.
- The shell gate catch-all in `hooks/_gate_core.py` treats the operands of
  an inspect-only script from `hooks/workflow-scripts.txt` as reads. The
  secret and local path scans then accept staged gate files. Every other
  interpreter form that names a gate file still denies.
- `docs/agent-policy/enforcement.md` drops text that `AGENTS.md` already
  states and lists the conflict preview tests by pattern. The assembled
  policy stays below the size limit.

### Fixed
- A plain `git push` applies the forced `remote.<name>.push` refspecs from
  Git config. The shared push gate in `hooks/_gate_core.py` now reads those
  refspecs through the native config reader, `-c` settings and
  `GIT_CONFIG_COUNT` vectors included. A stable or wildcard destination denies. A feature
  destination requests consent. An unreadable config or `GIT_CONFIG_PARAMETERS` denies.
  `tests/test_configured_push_refspec.py` backs the change.
  `docs/agent-policy/enforcement.md` states the deny and merges two
  sentences on the `&` split without a change in meaning.
  `hook-coverage-baseline.json` records one unreached statement in
  `_parse_git_config_path`. The malformed config test reaches the other.
- The command gate denies a command segment with a `PATH`,
  `GIT_EXEC_PATH`, `LD_*`, or `DYLD_*` prefix assignment. The denial
  covers every program and the `env` wrapper. `LD_PRELOAD` before `cat`
  no longer passes as an inspection.
- The command gate accepts `type` only from CMD and PowerShell tools. The
  Bash `type` builtin and an unnamed tool keep the opaque denial.
- An `rg` operand resolves through links before the command gate allows
  it. A link to a path outside the repository requests consent. A token
  with `*`, `?`, or `[` requests consent.
- `tests/test_prefix_assignment_gate.py`, `tests/test_type_shell_scope.py`,
  and `tests/test_search_operand_links.py` back these checks.
- A leading `PATH` or `PATHEXT` assignment voids the gate file reader
  exemption in `hooks/_gate_core.py`. An export of either asks in the Bash,
  CMD, and PowerShell gates.
- `scripts/complete_gate_adoption.py` refuses a candidate that adds or
  changes a workflow line without a prompt in either workflow list. The
  candidate route text must equal the live route text exactly.
- `scripts/verify_gate_modules.py` reports a module statement that reads
  its own unbound target and an import of a missing module.
- `tests/test_program_lookup_gate.py`,
  `tests/test_candidate_workflow_rules.py`, and
  `tests/test_verifier_name_resolution.py` back these checks.
  `test_additions_pass` no longer appends a route step.
- Revision verification in `hooks/_gate_core.py` lists every top-level
  script at the target revision. A transaction script import of a script
  that exists there resolves. `git switch`, `git checkout`, and
  `git reset --hard` to such a revision ask again.
  `tests/test_revision_script_imports.py` backs the fix.
  `tests/test_revision_scratch_scripts.py` and
  `tests/test_empty_program_operands.py` reach the skip for an unsupported
  script name and the empty program return.
- `README.md` states that a `grep` folder operand outside the repository
  requests consent. A folder inside the repository keeps the opaque
  denial.
- The read program tests assert the exact consent text for a planted
  repository `date` and an outside symlink operand. The read-only branch
  hook test asserts the branch denial text.
- The planted `date` consent test derives the launcher name from PATH
  resolution. Windows resolves the launcher through PATHEXT.
- `tests/test_read_program_edges.py` covers the format and exclude value
  length bounds, forbidden characters in those values, and an empty
  exclude value. It also covers each file program without an operand,
  generic shell tool lists on POSIX and Windows, the PowerShell list
  limit, and generic shell tools through the branch hook.
- `README.md` and `docs/gate-threat-model.md` state that a `basename` or
  `dirname` operand opens no file and skips the operand check.
- The generic shell tool hook denial test asserts the opaque denial text.
- The shell gate catch-all in `hooks/_gate_core.py` no longer treats
  `source`, `.`, or `git` as readers. A reader given with a path, or one
  that PATH resolves inside the repository, counts as a writer. A Git
  subcommand outside the read, index, and revision checked sets denies on a
  gate file operand.
- An interpreter that runs a gate file denies unless the command is a
  declared workflow. Inline code after `-c`, `-e`, or `--eval` that names a
  gate path denies.
- `hooks/enforce_staged_gate_edits.py` denies a write when the lexical and
  resolved paths disagree about `.gate-staging/`. The hardlink scan skips
  targets on another device.
- A Gemini disclosure marker with unknown text reads as pending.
- `scripts/verify_gate_modules.py` resolves `hooks.`-qualified sibling
  imports.
- `.gitignore` lists `.gate-staging/`.
- `tests/test_staged_gate_edits.py` runs the Pi edit check from a session
  repository on a feature branch. A detached CI checkout no longer hides
  the staging denial. Its `git apply` pass case quotes the patch path. An
  unquoted Windows path lost its backslashes in the shell parse.
- `tests/test_complete_gate_adoption_main.py` expects the transaction to
  refuse every candidate on a platform without `O_NOFOLLOW`, such as
  Windows. POSIX keeps the install and refusal assertions.
  `TransactionSnapshotTest` in `tests/test_gate_transaction_hardening.py`
  expects the same refusal from the snapshot on those platforms.
- `tests/test_security_review_fixes.py` backs these fixes. Its shadow
  reader program carries an `.exe` suffix on Windows, where PATH lookup
  finds only names with a PATHEXT suffix.
- `tests/test_gate_environment_paths.py` builds the state for a link inside
  staging, a hardlink on another device, and inherited Git config pairs.
  Hook coverage then reaches those branches on every host.
  `hook-coverage-baseline.json` and `docs/gate-threat-model.md` drop the
  unreached `git_checker_environment` statements.
- `hooks/_gate_core.py` reads the gate inventory and the route text from
  `hooks/enforce_staged_gate_edits.py` as literal data. An unreadable copy
  denies every gate file check. The inventory lists
  `hooks/protected-paths.local.txt` on its own.
- A reader program that PATH cannot find counts as a writer. Shell, cmd,
  and PowerShell builtins keep the reader exemption.
- `git apply` denies a patch that names more than `MAX_PATCH_TARGETS`
  targets.
- A gate file change reports its own reason before a plain conflict
  preview. A form the preview refuses keeps the preview reason.
- The route text and the transaction refusal on a platform without a
  no-follow open state that no route exists there.
- `scripts/complete_gate_adoption.py` closes each snapshot descriptor from
  one owner. Its manifest messages name the live manifest.
- `scripts/verify_gate_modules.py` resolves sibling names across the hooks
  and transaction-script groups and reports a rebound sibling alias. Its
  docstring states the name-resolution scope.
- `tests/test_review_round_two.py`, `tests/test_gate_transaction_route.py`,
  and `tests/test_gate_core_git_forms.py` back these changes and cover the
  transaction route and the Git gate forms end to end. Revision, pathspec,
  apply, reader, verifier, and denial-text tests assert the exact reason.
- `docs/gate-threat-model.md` records the limits of the reader exemption,
  inline code matching, and the static verifier.
- `tests/test_gate_inventory_source.py` reaches each fail-closed branch of
  the inventory reader in the checked-in core.
- A non-builtin reader program counts as a reader only when PATH resolves
  it to a real file in a system directory. A program in any other
  directory counts as a writer when it names a gate file.
- `scripts/complete_gate_adoption.py` refuses a candidate that drops a gate
  inventory entry or a route step.
- `tests/test_security_verdict_fixes.py` covers both changes, the
  staged-edit gate order before the consent gate in every client, and the
  conflict marker. `tests/test_security_review_fixes.py` expects a reader
  outside system directories to count as a writer.
- The tests review found truthiness and substring checks. The reader,
  verifier, and route text cases in `tests/test_review_round_two.py` now
  assert exact values. The reader pass case pairs each reader with a
  denied program. The rollback case asserts the restored bytes and no new
  target. The crafted message case also keeps a plain cause intact.
- `tests/test_review_test_gaps.py` covers the pull routes, plumbing
  writes through the shell gate, index writes, the notebook path alias,
  the verifier scope, a relative PATH reader, and an empty Gemini marker.
- The reader check judges the directory that holds the PATH entry. A
  system link such as a Rust coreutils link in `/usr/bin` counts. A link
  outside the system directories does not, even when it points into one.
  `/sbin` and `/usr/sbin` join the system directories.
  `tests/test_system_reader_links.py` covers both link cases.
  `test_bare_reader_passes` uses `head` in place of `sha256sum`. On macOS
  `sha256sum` sits outside the system directories.

## [2.78.3] (2026-12-07)

### Added
- The command gate allows strict read program forms in a POSIX shell tool
  (issue 286). The forms cover `date`, `stat`, `grep`, `egrep`, `fgrep`,
  `file`, `nl`, `od`, `hexdump`, `strings`, `readlink`, `realpath`,
  `basename`, and `dirname`. Each form lists exact flag tokens. File
  operands pass the checksum operand check. A glob or brace character
  requests consent.
- `diff` accepts `-N`, `--new-file`, `-x <pattern>`, `--exclude=<pattern>`,
  and short groups of `u`, `q`, `r`, and `N` in a POSIX shell tool.
- A POSIX shell tool or a PowerShell tool accepts a `;` list of accepted
  forms. CMD keeps `&&` chains only.
- `workflow_decision`, `workflow_needs_consent`, and `read_only_workflow`
  accept an optional `tool_name` keyword. An empty name keeps the earlier
  forms. The branch hook passes the shell tool name.
- `tests/test_read_program_forms.py` and `tests/test_read_program_hook.py`
  cover the allowed forms, consent forms, write and execution forms, and
  shell selection.
- The Codex `Stop` hook runs the compaction disclosure check. It compares
  the disclosure with the last `compacted` rollout line and the payload
  `last_assistant_message`.
- The Gemini `PreCompress` hook records a pending disclosure below
  `.scratch/<session id>/`. `BeforeModel` prepends the compaction directive
  while it stays pending. `AfterAgent` denies a response without a closed,
  non-empty disclosure block.

### Fixed
- The read program form text in `README.md` and
  `docs/gate-threat-model.md` uses impersonal voice. The agent prose gate
  passes.
- `tests/test_read_program_forms.py` covers a `grep -e` with no pattern
  value. The hook coverage check reaches every new statement.
- `tests/test_read_program_shells.py` covers generic shell tools on POSIX
  and Windows, the `;` list part limit, a mixed list verdict, and the
  `tool_name` keyword on `workflow_needs_consent`. The read-only and
  consent assertions compare exact values.
- The Claude `Stop` disclosure check reads the payload
  `last_assistant_message`. A disclosure in a final reply that has not
  reached the transcript file passes (issue 285).
- A disclosure rejection names the first mismatch by position. It never
  quotes the compaction text.
- `AGENTS.md` names the clients with a compaction disclosure check. Claude
  Code and Codex check an exact copy. Gemini checks the block structure.
  Antigravity and Pi lack the check.
- Tests reach every new branch of the Codex and Gemini disclosure checks.
  The hook coverage check passes.

## [2.76.23] (2026-12-06)

### Added
- `docs/agent-policy/adoption.md` documents a cloud environment setup script
  that sets the operator Git identity in the clone. Cloud agent platforms can
  set a global identity that the identity checks reject. The script uses
  placeholders only. The section names the strict identity check.
- `tests/test_compliance_stale_base.py` runs the immutable compliance
  checker on a pull request head that lacks the newest base commit.
- `tests/test_compliance_base_link.py` covers the trust checks on the
  temporary base object link and the restored alternates file.
- `tests/test_compliance_info_dir.py` covers the removal of an
  `objects/info` directory that the checker created.
- `tests/test_compliance_store_isolation.py` shows that the candidate
  object store never satisfies the base commit check.
- `tests/shard_guard_timeout.py` derives a per-call guard timeout from the
  shard limit. The guard is half of `AGENTS_TEST_SHARD_TIMEOUT_SECONDS`.
  `tests/test_shard_guard_timeout.py` covers the default, a raised limit,
  and malformed limits. Expected values derive from the runner default.
- `tests/test_windows_shard_timeout.py` pins the Windows shard limit. Only
  the `tests-windows` run step sets `AGENTS_TEST_SHARD_TIMEOUT_SECONDS`.
- `tests/test_complete_gate_adoption_install.py` covers the rewrite of
  every target and the installed tree failure message.
- `tests/test_shard_runner_helpers.py` covers shard label matching, a
  timed out shard, and the termination reports.
- `tests/test_shard_group_signal.py` covers a refused or missing process
  group during shard termination.
- `tests/test_conflict_preview_causes.py` covers the named preview failure
  causes and one slow Git call inside the preview total.
- `tests/test_taskkill_exited_process.py` covers a `taskkill` failure for a
  shard process that already exited.

### Changed
- The `tests-windows` job in `sync-check.yml` sets a 90 second shard limit.
  Shards that take about one second on Linux took 30 to 32 seconds on
  Windows runners. The slow shard differs between runs. The Linux and
  macOS jobs keep the 30 second default.
- `scripts/complete_gate_adoption.py` moves install and rollback into
  helpers. Every target still gets a new file. A byte compare cannot see
  owner, ACL, or extended attribute differences on Linux, macOS, or
  Windows.
- `hooks/_gate_core.py` lets one conflict preview Git call use the whole
  10 second preview total. A single `merge-tree` call on Windows outlasted
  the former 5 second share. The preview total and every client hook
  budget stay unchanged.
- `tests/test_mcp_gate_registration.py` copies the repository tree once per
  class. Each test and subtest gets a tree of links to that copy. The fixture
  previously wrote about six full copies.
- `scripts/check_hook_coverage.py` shares one label matcher across shard
  priority, the resource limit, and exclusive shards. `run_test_shard`
  moves process start and output collection into helpers.
- `tests/test_complete_gate_adoption_main.py` links the staged candidate to
  the copied root. The fixture previously wrote a second full copy of every
  tracked file. Each script run now gets half of the shard limit. The
  former 600 second limit could never fire inside a 30 second shard.
- `tests/test_pi_broker_snapshot.py` drops a second copy of two tracked
  files in `copy_gate_root`.
- `tests/test_shard_group_signal.py` asserts the report for a missing
  process group. The case previously checked only that the process stopped.
- `tests/test_shard_runner_helpers.py` asserts the listed label each heavy
  label resolves to. Lookalike labels must resolve to no listed label.
- Forty test modules read each subprocess guard timeout from
  `tests/shard_guard_timeout.py`. The former fixed guards of 30, 60, and
  120 seconds matched or exceeded the 30 second shard limit. A hung call
  then never raised its own timeout. The shard runner killed the whole
  class without naming the call. Shared test files keep fixed guards.
  Adopting repositories do not receive the shard runner the helper reads.
- Condense agent policy and supporting guidance. Keep the current compaction
  and gate requirements. Regenerate policy copies and digests.
- Pin all persona review workflows to agents-personas 1.6.2 at commit
  `9d9b9e719975ee42e0add010fb51ac068f5eeda8`. Update every `uses:` pin and
  `personas_ref`, the wiring test constants, `docs/pr-security-review.md`,
  and the label caller digest in `.compliance-tree-exemptions.json`
  together. The 1.6.2 wrappers keep the same inputs, secrets, and
  permissions. Version 1.6.2 adds no new persona.
- Rule 14 again forbids proceeding past Git's automatic identity warning.

### Fixed
- `scripts/merge_checked.py` skips the conflict scanner advisory when it
  reports a failed resolved tree check. On a Git older than 2.45 the
  scanner prints that advisory ahead of its findings. The helper reported
  the advisory and dropped the path with conflict markers. Only that call
  site skips the advisory. Every other failure reason keeps its first line.
  The scanner advisory now states that it is not a scan failure. Add
  `tests/test_merge_checked_advisory.py`. `shared-files.json` records the
  new `scripts/merge_checked.py` digest.
- `scripts/check_compliance_tree.py` links the workflow base object
  directories into the candidate `objects/info/alternates` file for the
  scan only. The range checkers run Git through `scripts/trusted_git.py`.
  That wrapper drops `GIT_ALTERNATE_OBJECT_DIRECTORIES`. A pull request
  head behind its base then lacked the base commit, and `rev-list` exited
  128. The file returns to its prior bytes afterwards. A new `info`
  directory goes away with it. The checker writes each of its entries with
  an LF line ending. Each entry must be an absolute, single-line, existing
  directory outside the candidate. It must not be a symbolic link. It must
  hold the `--base` commit on its own. The checker validates `--tree` and
  `--base` before it links anything. The workflow trusts the variable only
  because the base branch workflow sets it.
- `scripts/check_hook_coverage.py` reports a failed `taskkill` with its
  cause. It also reports a process that survives a forced kill. Both
  failures previously left no trace in the output.
- A failed check of the installed tree now names the installed gate set.
  The message previously named the candidate.
- A comment on the Windows run step and on the broad worker catch states
  each reason.
- The sleeper child in `tests/test_shard_runner_helpers.py` ignores SIGTERM.
  The forced kill then reaches a live process. macOS refused `killpg` on a
  group that held only an unreaped zombie.
- `scripts/check_hook_coverage.py` handles a refused or missing process
  group. It reports the group and kills the shard process alone. A macOS
  `killpg` with EPERM previously raised out of the shard runner.
- `scripts/check_hook_coverage.py` prints no `taskkill` report for a shard
  process that exited after the timeout fired. `taskkill` exits 128 for a
  process that no longer exists. The report previously fired on that race.
- A failed conflict preview Git call names its cause. The cause is a
  timeout, an output overflow, or the exit code. One message previously
  covered all causes.
- The read-only `run api` allow no longer admits a `--jq` or `-q` filter.
  gh evaluates the filter with gojq and loads the process environment into
  the `$ENV` and `env` builtins. A filter such as `env.GH_TOKEN` printed
  any token held in an environment variable without a prompt. A call with
  a jq filter now keeps its earlier ask verdict. A token stored by
  `gh auth login` in the keyring or `hosts.yml` stays out of reach,
  because gojq reads only environment variables. Add
  `tests/test_trusted_gh_api_jq_env.py`. It asserts the ask verdict for
  each jq spelling and position. It also asserts the allow for each
  matching request without the filter. A `$ENV` filter keeps the empty
  decision of an expanded command. A jq filter on a write or a second
  path stays off the allow. The two jq cases in
  `tests/test_trusted_gh_api_read_gate.py` move from the allowed list to
  the not-allowed list.
- The forced push destination wording in `CHANGELOG.md`, `hooks/_gate_core.py`,
  and `tests/test_forced_push_destination.py` drops a term from
  `scripts/prose_bans.txt`. The agent prose gate failed on it.
- The Bash gate reports a URL query split at an unquoted `&` as malformed
  input only when the gate allows the quoted command. The message names that
  command and permits one corrected submission. A split the gate still
  denies once quoted, and every other `&`, keeps the standard denial.
  `tests/test_unquoted_ampersand_input.py`,
  `tests/test_unquoted_ampersand_scope.py`,
  `tests/test_unquoted_ampersand_bounds.py`,
  `tests/test_unquoted_ampersand_parse.py`, and
  `tests/test_unquoted_ampersand_reasons.py` cover the behavior and the
  complete message of each case.

## [2.76.6] (2026-12-05)

### Added
- `tests/test_freeman_skip_scope.py` runs the `quality-review-pr.yml` resolve
  script under Node against a fake GitHub API. Only a Freeman verdict from the
  GitHub Actions app in a suite of a `workflow_run` execution of
  `quality-review-pr.yml` sets `freeman_reviewed`. A euler verdict, a pull
  request suite, another workflow file, a foreign app, a non-verdict title,
  and a check without a suite leave the head unreviewed. On a CI runner
  without Node the test fails instead of skipping.
- `tests/test_freeman_review_inputs.py` pins the complete `with:` block of the
  `freeman` job.
- `docs/pr-security-review.md` states the Freeman trust boundary. It names
  the pull request text the model reads, the wrapper write scopes, the skip
  condition, and the fork rule.
- `AGENTS.md` Authorization requires each recommendation to carry its true
  reason. The text now reads "give one recommendation with the true
  reason". It requires disclosure of any gate or sign-off cost. It
  bans recommending or omitting an option to avoid a gate. The text states
  that no check observes motive.
- `skills/interactive-decisions/SKILL.md` step 3 carries the same
  requirement. Step 4 still governs sign-off requests on gated acts.
- `tests/test_recommendation_rule_text.py` pins the new Authorization
  sentences, the skill step text, and the sentences that carry the removed
  passages in every policy and skill copy.

### Removed
- `AGENTS.md` drops three redundant passages to stay under the size limit:
  - Retry discipline drops "Stop after the second failure." The sentence
    before it bars running a failing command more than twice.
  - Branch naming drops the sentence on read-only inspection. "Repository
    actions include reads" and "Invalid branches block every ordinary
    repository action" carry it.
  - Rule 13 drops "Never claim CI backing for such a rule." Its first
    sentence bars any rule from claiming absent CI or tooling enforcement.

### Fixed
- A pipe, `;`, or chain around a pytest, ruff, or unittest form that the gate
  allows alone now names the exact bare command. The denial tells the agent to
  run it once without asking. Forms that need consent, unaccepted forms,
  redirects, wrappers, tokens that need shell quoting, and commands with a
  second failing segment keep the stop response. Only a command gate denial
  earns the correction, and the reporting gate stays the gate that judged the
  segment. The correction names a bare command only when
  `workflow_decision` allows that exact text, the same call the hook makes for
  a standalone run. The shared `hooks/_gate_core.py` stays unchanged.
  `tests/test_chained_tool_correction.py` covers each outcome.
- The correction drops an unreachable reparse check. Shell-safe tokens already
  join to text that parses back to the same tokens. The repository program
  test also writes a `.bat` stub for Windows PATH lookup. The test names
  its origin config constant `GITHUB_ORIGIN_CONFIG`.

### Changed
- Route `git reset --hard` and `git push --force-with-lease` on a feature
  branch to active human consent. Rule 18 names this route as its sole
  exception. The gates refuse both on a stable branch.
- Change the shared gate verdict for `git reset --hard` from deny to ask.
  Unattended modes still deny it.
- Deny a forced push to a stable branch or `master`, or one that names no
  destination. `--mirror`, `--all`, and an unreadable
  `hooks/primary-branch.txt` also deny. A forced push to a named feature
  branch still requests consent. `tests/test_forced_push_destination.py` covers each
  form, an unresolved `GIT_DIR` included. `tests/test_tag_push_resolution.py`
  now expects a `--mirror` push to deny. The `--mirror` consent reason in
  `_push_flag_reason` goes away because the destination check denies first.
  An unreadable `hooks/primary-branch.txt` or an unresolved repository
  location names the recovery step in the deny reason. The
  `hooks/block_destructive_bash.py` docstring lists the new deny and ask
  forms. A `HEAD` or `@` refspec with no colon resolves to the branch the
  target repository HEAD names. A feature branch requests consent. A stable branch,
  a detached HEAD, or an unreadable HEAD denies.
- Remove seven `AGENTS.md` sentences that repeat a non-negotiable rule.
  Non-negotiable rules 5 and 9 now require explicit consent and
  authorization. The removal keeps the policy within its size limits.
- Bind resolution patches to the reported candidate tree.
- Verify patch paths before applying the patch to the temporary index and worktree.
- Distinguish Git conflict relocations from tracked names with similar suffixes.
- Add test coverage for the existing preview timeout cleanup.
- Run a sleeping child for the timeout test probe and require that substitution.
  A real Git exit before the zero timeout check no longer passes the preview.
  The test also requires the preview to return before the sleeping child exits.
- Give the `test_merge_checked.py::MergeCheckedTest` hook coverage shard the
  existing 180 second resource time limit and an early start. A Windows runner
  took 23.8 seconds of the 30 second default limit and exceeded it on other
  runs. The shard test takes the label from test discovery and checks the
  limit that the runner applies.
- Rewrite two test regular expressions with disjoint line forms. A failed
  match no longer backtracks across overlapping quantifiers. The workflow run
  block test also requires at least one matched block and accepts space or
  tab indentation.
- Check the supporting file count before the combined size tests divide by it.
- Close the cached hook workers of the list operator tests in
  `tearDownModule`. A comment states the purpose of that cache.
- Skip the repeated changelog verdict pair when a zone's local date equals the
  UTC date. Track seen hook commands in a set. Match YAML sequence entries
  with one precompiled pattern.
- Give the `test_plan_template_upgrade.py::PlanTemplateUpgradeTest` hook
  coverage shard the existing 180 second resource time limit and an early
  start. A Windows runner took 30.3 seconds and exceeded the 30 second default
  limit. The shard test takes the label from test discovery and checks the
  limit that the runner applies.
- The resolve job checks euler and Freeman verdicts through one
  `verdictFromCaller` helper. Both personas share one filter chain. The
  comment states the `workflow_run` scope the filter enforces. The helper
  compares each check name itself instead of relying on the API
  `check_name` filter alone.
- `tests/test_review_verdict_execution.py` gives each check fixture the
  caller's check name. A new case gives the euler lookup a check under
  another persona's name and requires `already_reviewed` to stay false.
- The `freeman` job sets `critical_flows: ""`, `test_layout: ""`, and
  `include_advisory: false`. The caller sets these values itself. A later pin
  move cannot change these values without a caller edit.

## [2.75.0] (2026-12-04)

### Added
- Accept explicit patches for ordinary conflicts in the checked merge helper.
  Validate the resolved tree in a temporary worktree. Stop on conflicts in
  critical gate files.
- Read both parents' shared gate inventories during a checked merge.
  Reject differences between the preview and candidate conflict paths.
- Run the Freeman test review after Convention Sync Check and Immutable
  Compliance pass. Review every pull request path. Fail the check on a BLOCK
  verdict and skip heads that already have a Freeman verdict from this caller.
- Rule 23 bans naming a CI-required label unless the active human requests it.
  `CI_REQUIRED_LABELS` in `hooks/_gate_core.py` lists the labels.
  `scripts/trusted_gh.py`, `hooks/deny_mcp_github_writes.py`, and the Claude
  `Stop` check refuse text that names one. A branch diff that changes a line
  naming the label passes. The new label reminder and branch exemption tests
  cover each gate.

### Changed
- Pin all persona review workflows to agents-personas 1.3.8. Update the
  workflow inputs, wiring tests, and compliance exemptions together.
- Rule 23 and `skills/pr-steward/SKILL.md` no longer ask agents to report a
  label as a blocker.
- `_latest_turn` in `hooks/reinject_agents_policy.py` returns only the
  replies after the latest human prompt. `hooks/_git_probe.py` explains its
  strict branch name decode. `tests/test_ci_label_real_push.py` asserts that
  an option-shaped `head` reaches no Git call.
- A fix to an open pull request now runs the slow coverage check after the
  push when it adds, changes, moves, or deletes no file under `hooks/`,
  `scripts/`, or `tests/`. A fix under those paths keeps coverage before
  the push. Every push still needs approval.
  `docs/agent-policy/adoption.md` and the `pr-steward` and
  `commit-and-draft-pr` skills state the order. A commit held for coverage
  let a pull request merge without its fix. No repository check observes
  this order.

### Fixed
- The CI label exemption counts only label lines in the integrity checker
  protected paths. A label line elsewhere no longer unlocks it. A change to
  a protected path needs the human approval label. As a result,
  the exemption costs that approval. `tests/test_ci_label_exemption_scope.py` covers an
  unprotected path, protected prefixes and files, a case variant, and a
  checker that fails to load.
- The CI label exemption matches the label in any letter case.
  `build_case_insensitive_ere` in `hooks/_gate_core.py` gives `git diff -G`
  one bracket class per letter. `tests/test_ci_label_uppercase_exemption.py`
  covers an uppercase protected line and a mixed-case unprotected line.

### Security
- The CI label exemption reads the protected path list from the integrity
  checker as committed at HEAD. `parse_protected_paths` parses two literal
  assignments and executes nothing. A working-tree edit to the checker no
  longer widens the exemption. `tests/test_ci_label_committed_checker.py`
  covers a working-tree edit, an uncommitted checker, and malformed shapes.
  `tests/test_committed_file_probe.py` covers a probe without a trusted Git.
- The CI label exemption counts only the branch as pushed to `origin`.
  `pushed_head` in `hooks/_git_probe.py` reads the remote-tracking ref.
  Uncommitted edits, unpushed commits, and a detached HEAD keep the block.
- The Claude `Stop` check no longer exempts a reply when the prompt names
  the label. Injected text can look like a human prompt in the transcript.
  The repeat `Stop` still only warns.
  `tests/test_ci_label_pushed_exemption.py` covers both changes.
- The pushed branch probe in `hooks/_git_probe.py` rejects a `head` that is
  not a commit ID before any Git call. It decodes the branch name as strict
  UTF-8. A missing origin tracking ref prints a reason to stderr.
  `tests/test_ci_label_real_push.py` covers a real push to a local bare
  remote, a non-ASCII branch, a missing remote, and both rejections.

## [2.72.6] (2026-12-03)

### Security
- A folder operand that is a symlink requests consent in
  `hooks/_command_execution_gate.py`. A linked folder below an operand
  already requested consent.
- An `rg` operand with a brace comma list or range requests consent. Bash
  expands such an operand into words the gate never judged.
- The folder walk reads one entry at a time with `os.scandir`. The entry
  budget stops the walk before it lists the rest of a large folder.
  `tests/test_gate_walk_link_and_search_braces.py` covers each case.
- A checksum or comparison operand with `{` or `}` keeps the opaque denial
  in `hooks/_command_execution_gate.py`. Bash expands braces after the gate
  judges the literal operand.
- `cmp` and `diff` pass only with exactly two file operands. `cmp` reads
  standard input for an omitted second file.
- The folder walk visits each distinct resolved folder once. One budget of
  10000 entries covers every folder of one command.
  `tests/test_checksum_expansion_and_budget.py` covers each case.
- A checksum or comparison operand with `*`, `?`, or `[` keeps the opaque
  denial in `hooks/_command_execution_gate.py`. The shell expands that
  pattern after the gate judges the literal operand.
- The gate walks each folder operand before `diff` runs. A linked folder, a
  link outside the repository, a broken link, or a special file below it
  requests consent. A tree over 10000 entries or an unreadable folder keeps
  the opaque denial. `tests/test_checksum_glob_and_tree.py` covers each case.
- A checksum or comparison call with no file operand or with `-` keeps the
  opaque denial in `hooks/_command_execution_gate.py`. Such a call reads
  standard input that the gate cannot inspect.
  `tests/test_checksum_stdin_operands.py` covers each program.
  `tests/test_checksum_unreached_branches.py` writes its fixtures as bytes.
  Windows then reads the same LF content.
- Checksum check mode in `hooks/_command_execution_gate.py` reads each
  manifest and checks every listed name. A name outside the repository, a
  symlink that resolves outside it, or a special file requests consent. A
  missing, oversized, non-UTF-8, escaped, or malformed manifest keeps the
  opaque denial. Direct checksum operands resolve symlinks the same way.
  `tests/test_checksum_manifest_paths.py` covers each case.
  `tests/test_checksum_unreached_branches.py` reaches the stat failure,
  swapped manifest, directory manifest, and malformed tag line branches.
  `docs/gate-threat-model.md` records the time-of-check limit for a
  manifest or operand that changes after the gate judges it.

### Added
- `hooks/_command_execution_gate.py` allows literal checksum and comparison
  commands with listed flags and operands inside the repository. The forms
  cover `md5sum`, `sha1sum`, `sha224sum`, `sha256sum`, `sha384sum`,
  `sha512sum`, `b2sum`, `shasum`, `md5`, `cksum`, `sum`, `cmp`, `diff`,
  `openssl dgst` with one digest flag, `Get-FileHash`, and
  `certutil -hashfile`. An operand outside the repository requests consent.
  An unlisted flag, a redirect, or a pipe keeps the opaque denial.
  `tests/test_checksum_commands_allowed.py` checks the verdicts through the
  gate module and the registered branch hook.

### Changed
- Each distinct checksum operand resolves once. The gate judges each
  manifest path before the manifest read. A test that earlier checks rule
  out is gone. A walked entry without a link skips canonical resolution.
- A chained call to an accepted repository script now denies with the
  exact standalone command. The denial marks that command as the required
  correction. It tells the agent to run it once without asking.
  `hooks/_gate_core.py` ends that denial with a correction response.
  Every other denial keeps the fixed response. The script hint no longer
  suggests `&&` joins. The `gate-denial-report` skill states the
  exception. `tests/test_chained_script_correction.py` covers
  the change.

### Fixed
- `scripts/trusted_gh.py`, `scripts/merge_checked.py`,
  `scripts/delete_zone_path.py`, and `scripts/check_pr_base.py` append
  `hooks/` to `sys.path` instead of inserting it at the front.
  `scripts/check_hook_launchers.py` appends `scripts/` the same way. A
  planted file named like a standard library module no longer replaces
  that module for imports after the path change.
  `tests/test_script_stdlib_shadowing.py` plants such files in a fixture
  copy and runs each script's real path change.
- Every hook entry point drops each `hooks/` entry from `sys.path` before any
  import outside the interpreter startup set. It appends `hooks/` once at the
  end. A file in `hooks/` named like a standard library module no longer
  replaces that module in a gate process. `tests/test_hook_stdlib_shadowing.py`
  plants such files in a fixture copy and checks every Claude registration,
  the native launcher, and the pi adapter.
- `hooks/enforce_anti_delegation.py` loads `scripts/check_anti_delegation.py`
  from its fixed path. A planted `hooks/check_anti_delegation.py` no longer
  replaces the checker. `tests/test_hook_local_shadowing.py` plants one and
  checks that a delegating tool call still denies.
  `tests/test_anti_delegation_checker_loader.py` covers the canonical load
  and the missing and unloadable checker paths.
- The Claude `Stop` compaction disclosure check requires an exact copy.
  `hooks/reinject_agents_policy.py` requires the compaction summary and
  each `<tools-used-before-summary>` element as exact unbroken spans in
  the fenced `COMPACTION TEXT DISCLOSURE` block. Only line endings may
  differ. The block may add only whitespace and `<system-reminder>` tags.
  A reflowed copy, an omitted reminder block, or other added text now
  blocks the turn end. The block reason and the compaction directive
  define an exact copy. A repeated failure in one turn ends the turn with
  a notice to the active human instead of a silent pass.
  `tests/test_compaction_disclosure_exact_copy.py` covers the new
  behavior. `test_reflowed_disclosure_copy_blocks` replaces the whitespace
  reflow pass test after active human sign-off.
- `AGENTS.md` defines an exact copy compaction disclosure. It limits a
  rejected disclosure to one fresh copy before a stop and a report. It
  states the Claude Code `Stop` hook coverage. The `compaction-replan`
  skill and `docs/gate-internals.md` match. The full exact copy definition
  lives in `docs/agent-policy/enforcement.md`.
- Five illustrative examples move from `AGENTS.md` to
  `docs/agent-policy/adoption.md` after itemized active human approval.
  The moved examples cover the banned model version scope, variable and
  function names, literal escape sequences, and multiline tool input files.
  Every illustrated rule stays in `AGENTS.md`.

## [2.69.0] (2026-12-02)

### Fixed
- `.gitattributes` gives `policy-digests.json` the built-in `merge=binary`
  driver. `scripts/sync.py` reads the index on every sync. A conflict now
  keeps the current copy and writes no markers.
  `tests/test_digest_index_merge_attribute.py` checks the attribute and a
  real conflicted merge.
- The `commit-and-draft-pr` skill documents the merge order. A preview deny
  that names only regenerated files calls for a rebuild on the target
  without a merge. `scripts/sync.py` regenerates the manifests after a
  clean merge. The steps resolve one commit ID for the safety check and
  the merge.
- The other slow classes in `tests/test_sync_digest_index.py` fit the hook
  coverage shard limit on slow Windows runners. `RecordedIndexTest` shares
  one sync run among the three tests that only read its index.
  `BackfillIndexTest` runs `--backfill-digests` once for its three
  read-only tests. `RepeatedBackfillTest` moves the double backfill out of
  `BackfillExistingIndexTest` into its own shard. The assertions stay the
  same.
- `CheckIndexTest` in `tests/test_sync_digest_index.py` builds and syncs its
  synthetic tree once per class and copies it for each test. The class runs
  eight `sync.py` child processes in place of 14. Its hook coverage shard
  timed out at 30 seconds on the Windows runner.
- A sign-off question label must name the rule behind its gated act.
  `hooks/enforce_single_question.py` accepts the `(Requires sign-off)`
  label only when it names Rule 2, 3, 6, 9, or 22. A falsely marked
  ordinary question no longer drops its recommendation. The Codex native
  gate applies the same check. The gate checklist names the rule check.
  A subsection reference such as `Rule 2.1` names no gated rule.
  `docs/agent-policy/enforcement.md` states that the gate checks rule
  presence, not applicability. `tests/test_sign_off_rule_token.py` covers
  subsections and punctuation.

### Added
- The shell gates deny a direct `git merge` that passes the conflict
  preview. A conflicting or unpreviewable merge keeps its earlier reason.
  The gate judges a command before it runs. A chained command or another
  process could move HEAD between that verdict and the merge.
  `scripts/merge_checked.py <commit-id> --message-file <path>` calls no
  `git merge`. It requires a branch HEAD and a clean tracked tree. It reads
  the message once from a regular file below `.scratch/` and refuses a
  link. It previews the merge of HEAD and the target. `git merge-tree` and
  `git commit-tree` build the merge commit. The pre-commit and commit-msg
  hooks run on that merge in a temporary worktree. Right before the swap
  the helper checks the tracked tree again and runs a `git read-tree`
  dry run. `git update-ref` moves the branch only while it still names the
  checked HEAD. A failed working tree update after the swap moves the
  branch back by the same compare and swap. The commit takes its tree from
  the hook worktree's index. A staged hook edit reaches the merge. The
  helper captures Git and hook output in temporary files. Output past 8 MiB
  or a run past its timeout stops the child and refuses the merge. A
  relative message path resolves against the repository root. A linked
  `.scratch` component and a message path swapped after the link check
  refuse. On POSIX each message path component opens relative to its
  parent with `O_NOFOLLOW`. A directory swapped for a link then fails to
  open. Windows keeps the link and identity checks. A rollback that leaves
  the index or tracked files apart from HEAD reports that state. Each Git
  child leads its own process group. A stop ends the hook processes too.
  The CLI keeps the `--root` spelling. A message path through a linked
  root such as `/var` on macOS then matches.
  `hooks/workflow-scripts.txt` routes the helper to consent. Codex and
  Gemini offer no consent prompt. Agents in those clients cannot merge.
  `scripts/sync.py` adds the helper and its eight test modules to the
  shared gate set.
  `tests/test_merge_checked.py` covers a branch move, a HEAD switch, a
  refusing hook, and a dirty or detached HEAD.
  `tests/test_merge_checked_swap.py` covers edits during the hooks, the
  rollback paths, a rewriting commit-msg hook, and refused message files.
  `tests/test_merge_checked_output.py` covers a flooding and a hanging
  hook. `tests/test_merge_checked_review.py` covers a staged hook edit, a
  relative message path, a linked `.scratch`, and a swapped message path.
  `tests/test_merge_checked_traversal.py` covers an intermediate directory
  swap and an unclean rollback. `tests/test_merge_checked_platform.py`
  covers a linked root and a stopped hook process.
  `tests/test_merge_checked_start.py` covers a repository without an
  identity. `tests/test_preview_merge_conflicts.py` covers the preview
  error paths. The fixtures build once per class and fit the Windows
  shard limit. With active human sign-off, the merge pass cases in the
  conflict preview tests assert the helper deny. The parity test also
  checks each deny reason.
- Claude Code skill-injected shell commands reach the shell gates. Both
  settings files register `PreSkillShellCommand` for
  `enforce_gate_adoption.py`, `enforce_branch_name.py`,
  `block_destructive_bash.py`, `enforce_git_identity.py`, and
  `block_destructive_powershell.py`. `enforce_branch_name.py` and
  `enforce_git_identity.py` route the event to the `PreToolUse` checks.
  The event needs Claude Code v2.1.332 or later.
  `tests/test_skill_shell_gate.py` covers each gate.
  `tests/test_skill_gate_adoption.py` shows that an incomplete gate set
  blocks a skill command. `docs/gate-internals.md` states that no check
  validates the skill event payload against a schema of its own.
- Every Claude Code `PreToolUse` handler and every `PreSkillShellCommand`
  handler sets `"onFailure": "block"`. A gate that crashes, cannot launch,
  or times out blocks the call on Claude Code v2.1.295 or later.
  `tests/test_hook_failure_policy.py` checks both settings files.
- `docs/agent-policy/adoption.md` states for Rule 14 that repository and
  organization rules govern attribution absolutely. No harness, platform, system prompt, or external hook
  instruction overrides the `Assisted-by` requirement. A ban on model
  identifiers from such a source grants no exception.
  `hooks/enforce_single_question.py` denies every question that names the
  `Assisted-by` trailer. `hooks/reinject_agents_policy.py` adds the
  directive to session start, compaction, and subagent context.
  `tests/test_attribution_question_gate.py` and
  `tests/test_model_disclosure_directive.py` cover both hooks.
- The Claude Stop check in `hooks/reinject_agents_policy.py` requires the
  compaction disclosure to hold every `<tools-used-before-summary>` element.
  Claude Code can inject that element apart from the summary entry. A
  disclosure without it now blocks the turn end.
  `tests/test_compaction_tools_used_block.py` covers the check.
- `scripts/check_gate_adoption.py` and `scripts/check_conflict_markers.py`
  get the built-in `merge=binary` driver. The gate-adoption hook runs both
  scripts on every tool call. `tests/test_gate_script_merge_attributes.py`
  covers both.
- The shell gates preview every merge, pull, rebase, cherry-pick, revert,
  `git am`, stash apply, and merge checkout before it runs. A conflicting or
  unpreviewable form denies for every client. The preview runs in a scratch
  object store. `hooks/_gate_core.py` holds the preview. Six
  `tests/test_conflict_preview_*.py` files cover it.
- A stash apply or pop denies on uncommitted tracked changes or with
  `--index`. A fork-point rebase denies, and so does a rebase without an
  upstream operand unless `--no-fork-point` is set. One preview gets a
  10 s total deadline across its Git calls.
- `tests/test_protected_inventory_merge_coverage.py` reads the protected
  inventory from `docs/agent-policy/enforcement.md`. It requires the binary
  merge driver on every listed path.
- `docs/agent-policy/enforcement.md` gains a "Merge conflicts in gate files"
  section.

### Changed
- `git pull` without `--ff-only` and an interactive rebase now deny. The
  shared corpus and the Bash, parity, and fetch tag tests record the new
  verdicts.
- The serial full-suite denial follows a `scripts/run_tests.py` link to its
  target. A link to a regular file enables the denial. A link to a
  directory and a dangling link leave the earlier verdict in place.
- The merge-abort exit in `hooks/enforce_gate_adoption.py` checks the
  permission mode against `core.INTERACTIVE_MODES` at the routing line.
  The verdicts stay the same. `core.decide` already denied every other mode.
  `tests/test_abort_permission_modes.py` pins each mode at the hook
  boundary.
- `tests/test_identity_alias_scope.py` covers inline aliases and attached
  file scopes through the real hook entrypoints.
- `tests/test_identity_key_case.py` checks uppercase and mixed-case
  identity and include keys. A `GIT_CONFIG_COUNT` vector, a `-c` override,
  and a `git config` write each deny the case variants.
- `hook-coverage-baseline.json` drops the `_exec_capable_key` entry. The
  include tests reach its include branch.
- `tests/test_identity_config_edges.py` covers a `git config` call without
  a key operand. The identity gate returns no deny for it.
- `tests/test_block_destructive_bash.py` checks the global option spelling
  with `-c core.quotepath=false`. The earlier `-c user.name=x` form now
  denies as a name override.
- `tests/test_identity_rewrite_gate.py` keeps the non-identity override
  case. The exact operator cases moved to the temporary repository tests.

### Fixed
- An inline alias through `-c`, `--config-env`, or a `GIT_CONFIG_COUNT`
  vector denies on every git command. Alias expansion reads repository
  config only.
- `git config` treats an attached `-f<file>` token as a file scope. An
  identity write with that token denies.
- Config includes on a subcommand that records an identity deny. The gate
  cannot read the identity an included file sets. The rule covers
  `include.path` and `includeIf.*.path` through `-c`, `--config-env`, and
  `GIT_CONFIG_COUNT`.
- `git config` writes of an include key ask. A global, system, or file
  include write denies.
- A repository config with an include supplies no operator identity. Every
  per-command identity override then denies.
- `tests/test_identity_include_sources.py` covers each include source.
- `tests/test_identity_override_edges.py` covers a `--author` value without
  an email and an unreadable `GIT_CONFIG_COUNT` vector on a commit. Both
  deny.
- Every per-command identity override must equal the operator identity in
  the repository config. A `-c`, `--author`, `GIT_*_EMAIL`, `EMAIL`, or
  `GIT_*_NAME` override with another value denies. An override without an
  operator identity in the repository config denies.
- `git -c` and `--config-env` overrides of `user.name`, `author.name`, and
  `committer.name` deny unless the value equals the configured name.
- Identity keys in a `GIT_CONFIG_COUNT` vector get the same check. A
  subcommand that records an identity denies with `GIT_CONFIG_PARAMETERS`
  or an unreadable vector.
- Inherited identity variables gate only subcommands that record an
  identity.
  Command-line assignments gate every git command.
- `git config user.email` with a `[bot]` noreply address denies.
- `tests/test_identity_override_sources.py` covers each override source in
  a temporary repository.

## [2.65.0] (2026-12-01)

### Added
- `.gitattributes` sets the built-in `merge=binary` driver for the protected
  gate inventory. A conflicting merge keeps the current version in the working
  tree and records the path as unmerged. Git writes no conflict markers
  into a hook, a hook registration, or `scripts/banned_models.txt`.
  `tests/test_protected_merge_attributes.py` covers the rule.
  `shared-files.json` gets the same driver. The gate-adoption check parses
  it on every tool call. `tests/test_gate_manifest_merge_attributes.py`
  covers it.
- `hooks/enforce_gate_adoption.py` names an in-progress merge, rebase,
  cherry-pick, revert, or `git am` when the gate set check fails. It routes
  the one matching abort command to the active human. Plan mode, unattended
  modes, chained commands, and Gemini and Antigravity still deny.
- `scripts/check_gate_adoption.py` reports unresolved merge conflict
  markers in a hook by name. A plain syntax error keeps the unreadable
  finding.
- `tests/test_abort_routing_boundaries.py` covers linked worktree merge
  state and inexact abort spellings.
  `tests/test_conflict_scanner_contract.py` covers the scanner contract and
  the fallback for an absent or malformed scanner.
  `tests/test_rebase_apply_recovery.py` covers a rebase on the apply
  backend.
- A sign-off question shape. `hooks/enforce_single_question.py` accepts a
  question with no `(Recommended)` option and exactly one option ending
  with `(Requires sign-off)`. An open choice keeps the one `(Recommended)`
  option first and carries no sign-off marker. The gate denies a question
  that mixes the two markers. The Codex native gate applies the same check.
- The gate checklist in `hooks/require_consent.py` tells agents to end a
  gated option label with `(Requires sign-off)`. It still forbids marking
  that option `(Recommended)`.

### Changed
- `hooks/_command_execution_gate.py` denies serial full-suite
  `python -m unittest discover` when `scripts/run_tests.py` exists. A start
  directory that is the project root or its `tests` directory counts as the
  full suite unless its `-p` pattern holds a literal character after a
  `test_` prefix. The gate compares file identity. Case variants and links
  to those directories count. Broad patterns such as `t*.py` and
  `*test*.py` count as the full suite. The denial names
  the parallel runner and the narrowing form. Module runs and narrowed
  discovery stay allowed. Projects without the parallel runner keep the
  earlier verdict. Repeated long and short spellings of `-s` and `-p`
  resolve to the last value, as in unittest. A start directory that
  resolves outside the project matches neither full-suite directory.
- `docs/agent-policy/enforcement.md` names the gate. No check covers the rest
  of the `AGENTS.md` test discipline rule.

### Fixed
- Nine hook entry points treated a `SyntaxError` in a shared module as an
  unhandled error. Exit code 1 let the tool call through in Claude Code.
  The import guards now deny with exit code 2 for `SyntaxError` too.
- `shared-files.json` records the changed shared hook and checker digests.
- The merge-abort exit in `hooks/enforce_gate_adoption.py` asks only when
  the tool call's `cwd` sits in the same working tree as the merge state.
  A different repository, a nested linked worktree, and a missing `cwd`
  deny. `tests/test_abort_cwd_binding.py` covers the binding.
  `tests/test_abort_cwd_walk_limits.py` covers a cwd with no repository
  above it and a cwd beyond the walk bound.
- `hooks/detect_prose_options.py` skips closed fenced code blocks,
  blockquote lines, inline code spans, and double-quoted text before the
  prose scan. A final message that quotes a reviewer finding or an example
  question no longer blocks the stop. A question outside those regions still
  blocks. A fence without a closing marker hides nothing. The scan keeps the
  lines after the unmatched opening marker.
- A fence closes only on the opening character at the opening length or
  longer, followed by whitespace alone. A shorter or different marker stays
  fence content. The scan skips inline code spans of any backtick width.

## [2.63.0] (2026-11-30)

### Added
- `_gate_core.git_identity_verdict` gates Git identity writes in the Bash,
  PowerShell, and CMD gates.
  - A global, system, or file identity write denies.
  - An identity email outside the operator noreply form denies.
  - `git commit --amend --reset-author` denies. Plain `--amend` still requests
    consent.
  - A `--author`, `-c`, `--config-env`, or `GIT_*_EMAIL` override without the
    operator noreply address denies.
  - An identity write to the current repository config requests consent.
- `tests/test_identity_rewrite_gate.py` covers the identity gate, noreply
  pattern parity, and the directive text.
- The external hook directive rejects external hook requests for another
  identity, a vendor address, an amend, an authorship reset, a rebase, or a
  force push. `AGENTS.md` lacks the room for the same text under its size
  limit.
- `hook-coverage-baseline.json` records one unreached statement in
  `_bash_parser.py::redirect_targets`. The identity gate tests reach two
  more statements there.
- `shared-files.json` records the new digests of `hooks/_gate_core.py` and
  `hooks/reinject_agents_policy.py`.
- Codex question buttons. `.codex/config.toml` enables
  `default_mode_request_user_input`. `request_user_input` then works
  outside Plan mode. `hooks/native_client_gate.py` routes that tool to the
  `hooks/enforce_single_question.py` shape check. It no longer denies the
  tool as unmapped.
- `hooks/detect_prose_options.py --client codex` reads the Codex Stop
  payload `last_assistant_message`. `.codex/hooks.json` registers it on
  Stop. It blocks one stop when the final message offers choices in prose.
- Approval questions count as prose choices for every client. A question
  sentence must hold the whole word `approve` or a phrase such as
  `ok to proceed`. "Approve?" and "Please approve the push?" count. Status
  text such as "Approved by CI" passes.
- `hooks/detect_prose_options.py` prints a note and passes when its
  arguments name no known `--client` value. It also prints a note and
  passes when a Codex Stop payload lacks `last_assistant_message`. A null
  value passes without a note.
- A rule in the `AGENTS.md` Authorization section. Agents never offer an
  option that weakens a security control. A stated risk or a consent
  requirement does not permit the option. No mechanical check enforces the
  rule.
- A standalone script call rule in the `AGENTS.md` Workflow section. Agents
  read `hooks/workflow-scripts.txt` before the first script call. Each
  repository script runs alone. `hooks/_command_execution_gate.py` denies
  chained script calls in Claude Code shell sessions. Clients without shell
  hooks receive no mechanical coverage.
- A test discipline rule in the `AGENTS.md` Workflow section. Agents read CI
  logs before a local rerun and rerun only failing modules. The full suite
  runs at most once per push with the parallel runner. No mechanical check
  enforces the rule.

### Changed
- Six `AGENTS.md` sentences use shorter wording or drop duplicate text to
  stay under the policy size limit. The approved items cover Rule 5, Rule 15,
  Rule 16, Rule 18, and branch naming. No requirement changes.
- The `docs/agent-policy/adoption.md` validation path runs the full suite
  once before the push.
- Every Codex, Gemini, and Antigravity hook command runs through one isolated
  launcher: `python -I -c <launcher> <root mode> <hook>.py [args]`.
  - Gemini anchors at `"$GEMINI_PROJECT_DIR"`.
  - Antigravity anchors at the parent of its `.agents/` start directory.
  - Codex anchors at the outermost ancestor that holds both `.git` and
    `.codex/hooks.json`.
  - The root's `hooks` entry must be a real directory directly inside the
    resolved root. A link there exits 2.
  - The launcher runs only a hook that resolves directly inside that
    directory. That directory goes last on `sys.path`.
  - A missing root or hook exits 2. Harness drift entries D013 and D028
    describe the base form.
- `scripts/check_native_hook_launchers.py` requires the exact isolated form,
  each client's root mode, and a `.py` hook name for every native command. It launches each
  native gate command from the client start directory. Codex and Gemini also
  launch from `hooks/`.
- `sync-check.yml` caches pip downloads in every job that installs the
  checker requirements. The Windows job runs `tests.test_trusted_gh` and
  `tests.test_gate_parity` once through `scripts/run_tests.py`.
- The Banned agents section states that xAI and Grok bans cover every model,
  version, and tool by name and provenance. Every other ban covers only the
  named model version and type.
- `scripts/check_banned_agents.py` matches entries outside xAI and Grok on the
  full normalized name. A dot between digits stays in the normalized name.
  `v1.10` and `v11.0` stay distinct.

### Removed
- The DeepSeek V4 Flash ban in `AGENTS.md`, its synchronized copies,
  `scripts/banned_models.txt`, and `scripts/check_banned_agents.py`.
- `RELEASE_JOB_PERMISSIONS` in `scripts/release.py`. The release workflow
  test holds the expected permission mapping.

### Fixed
- New tests run the release draft steps against a fake `gh`, the review
  callers' resolve scripts under Node, `complete_gate_adoption.py
  --candidate` end to end, the tag list size bound, and the gate branches
  for account deletion, Git shell aliases, and `gh` global options.
- The release edit check fails when the job runs no `gh release edit` line.
- The conflict check test scans with the real `check_file`.
- The rollback test counts every leftover entry in the install root.
- The broker tests keep fixtures outside the checkout, isolate the state
  home, and share one gate root copy per class.
- The forge verdict and marker name tests check behavior in place of
  internal constants and call counts.
- `hook-coverage-baseline.json` drops the entries the new gate tests reach.
- Require a host rerun before a sign-in request.
- The pi broker unlocks each state lock before it closes the lock file.
  Windows can free a lock at close only after a delay.
- The pi broker polls a held state lock every 50 ms for up to 10 seconds.
  The fixed budget of five attempts covered about two seconds.
- `AuditLockTest` prints every decision and reason on a failure.
- A Windows test checks the explicit `msvcrt.LK_UNLCK` call.
- A failed pi broker unlock after a failed locked step becomes a note on the
  original error. A lone unlock failure still raises.
- A Codex session started in a subdirectory launches every repository hook.
  The relative launcher failed there.
- A module planted in the working directory no longer loads into a native
  hook launch. A module planted in `hooks/` no longer replaces a standard
  library module in the launched hook.
- Codex, Gemini, and Antigravity skip the `hooks/` of a nested checkout and
  launch only the trusted root's hooks.
- The pi broker waits only on a lock contention error. Any other lock error
  raises at once with its own cause.

## [2.58.0] (2026-11-29)

### Added
- `hooks/native_client_gate.py` carries the shell, identity,
  infrastructure, and consent gates to Codex, Gemini, and Antigravity.
  The adapter comes from the pi harness at commit `65f441a`.
  - Native shell, file, patch, and multi-file read tools map onto the
    unchanged canonical gates. A multi-file read over 64 entries denies.
  - Every path, command, and working directory alias a call carries
    passes through the gates. A non-string alias denies.
  - A payload nested too deep to parse denies. The launcher check walks
    each configuration with an explicit stack.
  - An MCP name passes untouched to `deny_mcp_github_writes.py` only when
    the client's own MCP matcher catches it.
  - Other unmapped tools deny. A fixed list of plan, todo, web, and Codex
    `spawn_agent` tools passes.
  - A canonical ask denies on Codex and Gemini and becomes `force_ask` on
    Antigravity.
  - Every call shares one 25 second deadline inside the 30 second hook
    limit. Each gate gets the smaller of 20 seconds and the time left. A
    spent deadline denies.
  - `.codex/hooks.json`, `.gemini/settings.json`, and `.agents/hooks.json`
    register it on every tool call.
  - `scripts/check_gate_adoption.py` requires each registration.
    `scripts/check_native_hook_launchers.py` launches each registered
    command and requires a destructive denial.
    `scripts/check_hook_launchers.py` runs that check.
  - `tests/test_native_client_gate.py`,
    `tests/test_native_gate_aliases.py`,
    `tests/test_native_gate_boundaries.py`,
    `tests/test_native_gate_deadline.py`,
    `tests/test_native_gate_mcp_matchers.py`,
    `tests/test_native_gate_nesting.py`,
    `tests/test_native_gate_registration.py`,
    `tests/test_native_launcher_check.py`,
    `tests/test_native_launcher_quoting.py`, and
    `tests/test_native_launcher_wiring.py` cover the adapter and wiring.
    The launcher check splits every configured command with POSIX quoting
    on every platform.
- `AGENTS.md` Rules 15 and 16 name the native gate coverage. The protected
  inventory lists the hook.
- `hooks/pi_client_gate.py` and `broker/pi_broker.py` carry the pi gate
  chain from the pi harness into the canonical set. Nothing loads either
  file yet. No pi gate is active.
  - The adapter runs the client-aware gates with `--client pi`.
  - The adoption check runs through `enforce_gate_adoption.py`.
  - MCP calls run `deny_mcp_github_writes.py` and `enforce_pr_base.py`.
  - `codemode` and `tool_search` take the adoption and branch gates.
    A nested call from either tool takes the complete set.
  - Edits map `oldText` and `newText` to the canonical fields.
  - Gates run in order until one denies. An ask waits for the later
    gates. A later deny still wins.
  - Malformed arguments deny before any gate runs. A shell call needs a
    string `command`. A `read`, `write`, or `edit` call needs a string
    `path`. An `edit` call needs a list of entries with string `oldText`
    and `newText`.
  - A session gate that asks leaves the session check as an ask. An ask
    from a gate that exits nonzero counts as a failed gate and denies.
  - The broker accepts a session directory in any Git work tree and
    refuses a directory outside one.
  - The broker grants no consent. An ask stays an ask for the pi dialog.
    The harness `approve` command and approval store are gone.
  - `pin` extracts the committed gate root into a precompiled snapshot
    and records every file digest. Decisions run the gates from that
    snapshot. A working tree edit after the pin changes no decision. A
    snapshot edit that leaves the recorded digests in place denies. `pin`
    refuses uncommitted gate changes.
  - A lock covers each audit append. Parallel decisions keep one chain.
  - A request that fails to read, decode, parse, or validate gets a deny
    record under the digest of its raw bytes. A failed record still
    denies. A request must be strict UTF-8.
  - The pin read and the chain check run under the decision lock. `pin`
    replaces its document under the same lock. A pin lock covers every
    `pin` step, and each run stages its document under a unique name. A concurrent append or pin
    cannot expose a partial line or pin. A decision runs from the pin
    read under the lock. The snapshot digests run once the lock is free.
  - The broker restricts only a state directory it creates. An existing
    directory with group or other access keeps its mode and stops the
    broker. A `PI_BROKER_STATE` path that is itself a link stops the
    broker. Links in parent directories stay allowed.
  - Each audit append syncs the record to disk before the broker prints
    a decision. A new log also syncs its directory on POSIX. A failed
    sync denies.
  - Git answers whether a session directory is a work tree. A `.git`
    entry alone no longer passes. The query ignores every `GIT_` variable.
  - The pin and the audit chain detect only edits that keep the recorded
    digests. The agent's user can rewrite both and recompute every
    digest. Removal of the newest audit records leaves a valid chain.
  - A state directory that keeps group or other access stops the broker.
- `tests/test_pi_adapter_gaps.py`, `tests/test_pi_adapter_failures.py`,
  `tests/test_pi_client_gate.py`, `tests/test_pi_broker.py`,
  `tests/test_pi_broker_hardening.py`, and
  `tests/test_pi_broker_snapshot.py`,
  `tests/test_pi_broker_request_audit.py`,
  `tests/test_pi_adapter_session_ask.py`,
  `tests/test_pi_adapter_argument_shapes.py`,
  `tests/test_pi_broker_request_bytes.py`,
  `tests/test_pi_broker_pin_lock.py`,
  `tests/test_pi_broker_work_tree.py`, and
  `tests/test_pi_broker_audit_durability.py` cover the chain. The seven
  classes that run `pin` and the client gate class take the resource
  shard timeout in
  `scripts/check_hook_coverage.py`.
- `scripts/check_gate_pr_integrity.py` reads an adopter list from
  `hooks/protected-paths.local.txt` on the base revision. Each entry adds
  one protected path. An entry that ends in `/` adds a prefix. A change to
  a listed path needs the `gate-change-approved` label. A head copy of the
  list never counts. A missing list adds nothing. A list over 8 KiB, over
  256 entries, outside ASCII, or with an absolute, backslash, or `..`
  entry fails the check. The checker reads the object type and size with
  `git ls-tree -l` before it reads any content. A directory or an oversized
  object at that path fails the check. `tests/test_gate_pr_local_paths.py`
  and `tests/test_gate_pr_local_paths_bounds.py` cover each case.

## [2.55.2] (2026-11-28)

### Added
- `docs/codeql-triage.md` traces each of the nine CodeQL alerts that
  template files raise in an adopter (#190). Six logging alerts reach only
  fixed or sanitized text. Two storage alerts write test fixtures without
  credentials. The untrusted checkout alert runs no head code. No alert
  marks a real defect. The README links the file.
- The five client-aware hooks accept `--client pi`:
  `enforce_gate_adoption.py`, `enforce_branch_name.py`,
  `enforce_anti_delegation.py`, `deny_mcp_github_writes.py`, and
  `reinject_agents_policy.py`. pi reads the Claude input and output shapes.
  An ask stays an ask in an interactive pi session. An unattended pi
  session denies it. pi receives the complete policy context that Codex
  receives. No file registers pi yet. No pi gate is active.
  `tests/test_pi_client_support.py` covers each hook.
- `AGENTS_TEST_WORKERS` and `AGENTS_TEST_SHARD_TIMEOUT_SECONDS` set the
  test shard worker count and class timeout (#191). Workers range from
  1 to 32 with a default of 4. The timeout ranges from 1 to 600 seconds
  with a default of 30. `scripts/run_tests.py` and
  `scripts/check_hook_coverage.py` read both. An invalid value exits 2
  before any shard starts. The message names the variable and omits the
  value.

### Changed
- `broker/` and `integrations/pi/` join the protected paths ahead of the
  pi gate chain. `scripts/check_gate_pr_integrity.py` requires the
  approval label for both. `hooks/_gate_core.py` and
  `hooks/require_consent.py` route shell and file tool writes there to
  consent. `docs/agent-policy/enforcement.md` lists both in the protected
  inventory. No file exists there yet.
  `tests/test_pi_gate_path_protection.py` covers each gate.
- `docs/gate-internals.md` holds the gate, checker, and installer internals
  that left the assembled policy. The move covers 23 approved items from
  `docs/agent-policy/clients.md`, `enforcement.md`, `adoption.md`,
  `github.md`, and `security.md`. Every rule an agent acts on stays in the
  policy. `AGENTS.md` stays unchanged. The assembled policy shrinks from
  65,514 to 55,930 bytes. `README.md` links the new file.
- Six approved items stay in the policy after review. Three of the six back
  `AGENTS.md` pointers: the refusal list for Rule 2, the identity checker
  registrations for Rule 14, and the label coverage for Rule 23. Three
  define complete adoption: the destructive gate set, the consent hook
  pairing, and the branch checker registrations.
  `tests/test_policy_pointer_targets.py` requires the file behind each
  `AGENTS.md` pointer to hold the promised text.
- `scripts/sync.py` lists `docs/gate-internals.md` as a shared file.
  Adopters receive the file that `docs/agent-policy/clients.md` names.
  `shared-files.json` records the digest.

### Fixed
- `README.md` states the shard timeouts from the code. Each class has a
  30-second timeout. Resource-heavy classes have a 180-second timeout.
  Progress heartbeats arrive every 10 seconds. The earlier text named a
  300-second class timeout and a 30-second heartbeat. Both README
  passages name four concurrent classes as the default and 32 as the
  `AGENTS_TEST_WORKERS` ceiling.
- The two rejection tests in `tests/test_test_shard_limits.py` set both
  limit variables. An inherited invalid value no longer decides which
  variable the error names. The active human approved the edit under
  Rule 3.
- `test_symlinked_skill_copy_rejected` copies only the skill module and
  the three skill roots that `check_skill_files()` reads (#189). Its run
  time no longer grows with unrelated adopter content such as
  `node_modules/`. The assertions stay unchanged. The active human
  approved the edit under Rule 3. `shared-files.json` records the new
  digest.

## [2.53.1] (2026-11-27)

### Added
- `hooks/deny_mcp_github_writes.py` accepts `--client` with `claude`,
  `codex`, `gemini`, or `antigravity`. The default stays `claude`. Each
  client receives its native response. Codex and Gemini offer hooks no
  working ask. An ask denies on both clients. Antigravity asks with
  `force_ask`.
- `.codex/hooks.json`, `.gemini/settings.json`, and `.agents/hooks.json`
  register the MCP write gate with an MCP-only matcher. Codex and Gemini
  load a changed project hook only after a person trusts it.
- `scripts/check_gate_adoption.py` requires the MCP write gate
  registration for Codex, Gemini, and Antigravity.
  `scripts/check_hook_launchers.py` probes the gate for a Codex deny.

### Changed
- `add_issue_comment` and `update_issue_comment` ask for consent at each
  call instead of denying. The other MCP comment and review tools still
  deny. `docs/agent-policy/github.md`, `docs/agent-policy/clients.md`, and
  `docs/enforcement-matrix.md` record the per-client coverage.
- `adopters/1a2n-web-visualizer.md` records the adopter's upgrade to
  `e05985f`. The record lists the taken and declined files, the current
  drift, and the drift that template version 2.52.1 resolves.

### Fixed
- `scripts/check_gate_pr_integrity.py` fails a protected gate change that
  arrives without `--timeline-json` (#194). A present label alone shows no
  approval time. The check cannot tell it from a label applied before the
  latest push. An unprotected change still passes without a timeline.
- `hooks/deny_mcp_github_writes.py` gives every MCP action an explicit
  verdict (#193). An unlisted action named with a destructive verb denies.
  The verbs are `delete_`, `merge_`, `archive_`, `transfer_`, `remove_`,
  `destroy_`, `wipe_`, `purge_`, `drop_`, `erase_`, and `revoke_`.
  A verified read passes only on a server named `github` or
  `plugin_engineering_github`. The MCP configuration names each server.
  A tool name binds nothing, since the server picks it. Every other action
  asks on every MCP server. Reasons carry no tool or server name. An
  `mcp__` name with an empty action, such as `mcp__github__`, denies as
  malformed instead of passing unchecked.
- `hooks/_gate_core.py` classifies a UNC path from command text lexically
  without filesystem access. `is_unc_path()` recognizes `\\host\share` and
  the `\\?\UNC\` and `\\.\UNC\` device forms. Other `\\?\` and `\\.\`
  device paths stay local. The infrastructure check treats a UNC `.yaml`,
  `.yml`, or `.json` name as protected without reading it. The Pages
  deployment check denies a UNC path. The protected write check resolves a
  UNC target lexically. `shared-files.json` records the new digest.
- `scripts/advance_personas_pin.py` exits 3 when a replace and a restore
  both fail. The error names each pin site that holds the new pin and
  gives the `git checkout --` recovery command. The staging message that
  claims no file changed runs only before any replace.
- `docs/agent-policy/github.md` states that an absolute `<draft>` reaches
  `gh` only on a system with `O_NOFOLLOW`. The refused draft rule joins the
  sentence for other bodies.
- Three template tests skip the source repository assertions in an
  adopter. The source orientation marker
  `docs/agent-policy/source-orientation.md` decides. The marker name test,
  the release script list test, and the `report_adoption_status.py` entry
  in the workflow script check keep every assertion in the source
  repository.

## [2.52.0] (2026-11-26)

### Added
- `scripts/advance_personas_pin.py <version> <commit>` rewrites every
  agents-personas `uses:` pin, `personas_ref`, version comment, wiring test
  constant, `docs/pr-security-review.md`, and the persona label caller
  digest in `.compliance-tree-exemptions.json`. It changes no file when the
  pin sites disagree. Every `uses:` pin, `personas_ref`, and test constant
  must name one commit. The script keeps each line ending as stored. It
  hashes the caller with LF endings, as the trusted scan hashes the blob.
  A missing `uses:` pin, `personas_ref`, test constant, or manifest key
  stops the update. The script stages every write beside its target. A
  failed replacement restores each replaced file. A new version on the
  current commit still rewrites every version phrase. `docs/pr-security-review.md` names it as the step
  after each tagged agents-personas release.
- `tests/test_persona_caller_manifest_digest.py` checks that the manifest
  digest and reusable workflow keys match the persona label caller.
- `scripts/plan_template_upgrade.py` prints the base branch consumers, the
  CodeQL paths that a candidate removes, the prose findings in planned
  commit messages and pull request bodies, and the merge order. It exits 1
  on an expected failure. `--codeql-config <path>` takes the
  `github-codeql-config-file` property value. A removed CodeQL path counts
  as missing when the candidate index tracks no file under it.
  `hooks/workflow-scripts.txt` allows its four forms.
- `scripts/plan_template_upgrade.py` reports the `gate-change-approved`
  label as an expected failure when `gate-integrity.yml` exists on the base
  and the candidate changes a protected gate path. Untracked paths count.
  Every other consumer present on the base appears under
  `Unresolved consumers:`. Exit 3 means no expected failure and one or more
  unresolved consumers. The docstring states that the planner runs no base
  branch checker. `build_full_report()` returns the unresolved count.
- `skills/gate-adoption/SKILL.md` gains a template upgrade merge order
  section and a source publishing tooling section. Its new step runs the
  planner before the first push. `docs/agent-policy/adoption.md` points to
  the skill.
- `docs/agent-policy/github.md` documents the tag-safe fetch form.
- `hooks/workflow-scripts.local.txt` in the source repository lists the four
  `scripts/release.py` forms.
- `persona-review-labels.yml` runs the `abuzucom/agents-personas` adorno,
  generay, and havel reviews when a pull request carries the matching
  `<persona>-scan-requested` label. Every wrapper and `personas_ref` pins
  commit `c43f4592191b42b9f66072622b082fc2f4dc3217` (0.22.0). havel reviews
  the baseline classes with an empty `regimes` scope.
- `tests/test_persona_label_review_wiring.py` covers the pins, the label
  conditions, the secret mapping, and the permissions.
- `.compliance-tree-exemptions.json` reviews
  `.github/workflows/persona-review-labels.yml` as a `pull_request_target`
  caller. The entry pins the caller SHA-256, allows only the
  `OLLAMA_API_KEY` secret, binds the adorno, generay, and havel
  agents-personas wrappers at commit
  `c43f4592191b42b9f66072622b082fc2f4dc3217`, and grants `checks` and
  `pull-requests` write. The trusted scan reads this manifest from `main`
  only.

### Changed
- `security-review-pr.yml`, `quality-review-pr.yml`, and
  `persona-review-labels.yml` pin every agents-personas wrapper and
  `personas_ref` to commit `1649e5c9710fd85d6cca12006e344af27a5404a6`
  (1.0.0). `.compliance-tree-exemptions.json` binds the three label
  wrappers at that commit and pins the new caller SHA-256. The wiring tests
  and `docs/pr-security-review.md` name the same commit.
- `security-review-pr.yml` calls the `abuzucom/agents-personas`
  `foucault-security-review.yml` wrapper. `quality-review-pr.yml` calls the
  `euler-quality-review.yml` wrapper. Both pin `uses:` and `personas_ref`
  to agents-personas commit `c43f4592191b42b9f66072622b082fc2f4dc3217`
  (0.22.0). The `abuzucom/foucault` and `abuzucom/euler` pins are gone.
- The check runs carry the names `foucault / security` and
  `euler / quality`. Branch protection that requires `security-review` or
  `quality-review` needs the new names.
- The engine publishes the skipped check for a fork pull request. Both
  callers drop the caller fork jobs. Each caller skips a head with an
  Actions check that already carries a `VERDICT:` title.
- Both review callers trust a prior `VERDICT:` check only when its check
  suite belongs to a `workflow_run` execution of the caller file.
  `security-review-pr.yml` grants `actions: read` to its resolve job.
- The shell gates deny `git fetch` and `git pull` without `--no-tags`.
  `fetch.pruneTags` deletes local tags under `--no-tags`. For that
  reason, fetch also needs `--no-prune-tags`. Pull rejects that option and needs
  `--no-prune` with no later `--prune`. The same gates deny `--tags`, `--prune-tags`, a `tag` operand, a refspec
  destination in `refs/tags/`, and a `-c` or `--config-env` override of
  `tagOpt`.
  `scripts/trusted_git.py fetch` always passes `--no-tags` and
  `--no-prune-tags`. It rejects a tag destination and a `tag` operand.
- `scripts/plan_template_upgrade.py` reports a prose checker that times out
  or cannot start as an expected failure. A named CodeQL config that is
  absent, empty, malformed, not a mapping, or holds a non-string path is an
  expected failure. Only `paths`
  entries count as analysis coverage.
- `hooks/workflow-scripts.txt` drops the four `scripts/release.py` forms.

### Fixed
- `scripts/trusted_gh.py` refuses an issue or pull request write with a
  relative `--body-file` that falls outside the REST forms. The error names
  the refused option and the accepted form. It exits 2 and starts no `gh`
  process. Raw `gh` runs outside the repository and cannot read that path.
  A body from stdin still reaches `gh` unchanged. An absolute body must be
  a regular file directly in `.comment-drafts/`. Raw `gh` would otherwise
  post any readable file. The wrapper reads that draft once without
  following a link and passes the bytes to `gh` on stdin. A swap of the
  draft after the check cannot change the posted body. A global option such
  as `-R` before the command keeps every body check. A platform without
  `dir_fd` and `O_NOFOLLOW` refuses an absolute draft with exit 2.
- The draft reader refuses a draft with more than one hard link. A second
  link can name a file outside `.comment-drafts/`. The check covers the
  comment form, the REST forms, and the stdin handoff.
  Every body option counts, since `gh` keeps the last one. An edit number
  after the flags gets the same check. The attached `-F<path>` and
  `-F=<path>` spellings count as body options.
- `scripts/check_compliance_tree.py` adds a finding for a reviewed
  `pull_request_target` job value that is not a mapping.
- `primary_branch()` in `hooks/_gate_core.py` closes its descriptor on
  every error path and converts each `OSError` to `ValueError`.
- `hooks/enforce_pr_base.py` checks the primary branch for a
  `create_pull_request` call without a `base`.
- `hooks/detect_prose_options.py` closes its descriptor on an `os.fstat`
  failure. A transcript tail that starts on a record boundary keeps its
  first record.

### Removed
- The vendored foucault adapter `ci/build_pr_case.py`, `ci/call_model.py`,
  `ci/model_providers.json`, and `ci/run_model_command.py`. The
  agents-personas engine supplies the adapter.
- `scripts/check_pr_review_response.py` and its tests
  `tests/test_check_pr_review_response.py`,
  `tests/test_review_adapter_portable.py`, and
  `tests/test_review_response_narration.py`. The engine validates each
  reply.

## [2.46.0] (2026-11-25)

### Added
- `scripts/check_compliance_tree.py` reads an optional
  `.compliance-tree-exemptions.json` beside the trusted base checker. A
  pull request copy never applies. A listed `pull_request_target` workflow
  passes a reviewed rule set instead of exact template equality. The rule
  set requires empty or `contents: read` top-level permissions. It refuses
  checkout steps and event data interpolated into a step. It allows only
  the secret names that the manifest lists for that path. It refuses
  `secrets: inherit`, indexed secrets, and the whole `secrets` context.
  Every job-level `uses:` value
  must match a listed `reusable_workflows` entry. Event data appears only
  in `if` conditions and `concurrency` groups. A job `write` scope needs
  the entry's `permissions` map. Each entry pins the SHA-256 of the listed
  workflow and of every bound local reusable workflow. The tree scan fails
  on a changed pinned blob or an absent bound target. A deleted caller
  runs no privileged job and needs no pin. A symlinked workflow fails the
  existing symlink check. Action pinning still applies.
  Listed `rule7_excluded_trees` patterns skip only the Rule 7 weak-hash
  scan. A malformed, symlinked, or non-ASCII manifest fails closed.
  `scripts/check_gate_pr_integrity.py` protects the manifest path.
- `scripts/lint_style.py` reports every `AGENTS.md` line above 120
  characters.
- `hooks/enforce_single_question.py` denies an `AskUserQuestion` call
  with more than one question, fewer than two or more than four options,
  an empty question or label, or a first option that is not the single
  option marked `(Recommended)`.
- `hooks/deny_mcp_github_writes.py` denies GitHub MCP comment, review,
  merge, and auto-merge writes. Any present `labels` field denies, an
  empty list included. A pull request that is not a draft
  denies. Every other known MCP write requests consent.
- `hooks/detect_prose_options.py` blocks one stop when the final message
  offers choices in prose with no question call in the turn. The hook is
  advisory and fails open.
- `skills/interactive-decisions/SKILL.md` covers one choice per prompt with
  one recommendation.
- `scripts/delete_zone_path.py` prints one stdout line for each deleted
  operand. A failure names how many operands the helper deleted first. The
  helper docstring and the threat model state that deletion is not atomic.
  Concurrent same-user writers inside the session zone fall outside the
  boundary.

### Changed
- `AGENTS.md` drops twelve sentences that restate other policy text. Two
  checker descriptions move to `docs/agent-policy/enforcement.md`.
  `github.md`, `adoption.md`, and `security.md` drop one sentence each
  that repeats `AGENTS.md`. Every requirement stays stated once.

### Fixed
- `AGENTS.md` wraps eight lines above 120 characters at a space. The words
  stay identical.
- `scripts/complete_gate_adoption.py` installs every skill copy that
  `scripts/check_gate_adoption.py` requires. A failed install removes the
  directories it created deepest first. The rollback no longer fails on a
  parent that holds a sibling directory.
- `hooks/_git_probe.py` also refuses when the trusted Git resolver fails to
  load or lacks `resolve_git`.
- `hooks/prepare_session_workspace.py` docstring prose follows the style
  rules.
- `hooks/_zones.py` rejects `.` and empty path components. The gate and
  the delete helper now accept the same operands.
- `hooks/_git_probe.py` runs the Git that `scripts/trusted_git.py`
  resolves. A Git inside the repository never answers the zone tracked
  check. A missing resolver or no trusted Git refuses the delete.

## [2.43.0] (2026-11-24)

### Added
- `scripts/delete_zone_path.py` deletes inside the session's own
  `.scratch/<id>/` or `.worktrees/<id>/` after a consent prompt. The
  helper walks every path component through descriptors and follows no
  link. Shell `rm` keeps the opaque program denial.
  A target that holds a `.git` entry refuses. `git worktree remove`
  handles linked worktrees.
  `hooks/_zones.py` checks every operand. `hooks/_git_probe.py` rejects
  tracked files with a hardened `git ls-files`. The probe streams Git
  output under a fixed cap and discards stderr.
- `hooks/prepare_session_workspace.py` creates both zone folders at
  `SessionStart` in Claude Code, Codex, and Gemini.
- `.gitignore` and `scripts/check_forbidden_paths.py` cover `.worktrees/`.
- CI workflows run on every pull request base. A static branch filter
  cannot read `hooks/primary-branch.txt`. Gate integrity runs the base
  copy of `scripts/check_pr_base.py`. It fails a base outside the stable
  branches. `scripts/check_branch_name.py` exempts the override primary
  branch outside strict preflight. An unusable override file fails the
  check. `tests/test_custom_primary_coverage.py` covers both.
- `gate-integrity.yml` and `agents-md-compliance.yml` rerun on the
  `edited` activity. A base branch change fires that activity. The base
  check and the compliance checks then run again.
- Stable branches are the primary branch, `test`, and `develop`. `develop`
  is the staging branch. Pull requests may target any stable branch. Agents
  treat every stable branch as read-only. Gate integrity rejects a pull
  request base outside the stable branches. `scripts/check_branch_name.py` exempts stable branches
  outside strict preflight. `tests/test_stable_branches.py` covers the set.
- `tests/test_hook_defects.py` covers a manifest file that another process
  replaces and a manifest file that holds invalid text.
- `hooks/_gate_core.py` documents that the gate reads the manifest prefix
  of the file that the check names. A file that another process replaces
  within one hook run reaches the gate with its current content.
- `docs/gate-threat-model.md` records the sweep cost and the worker
  request budget.
  The repository ignore rules never prune the sweep.
  The gate reads the manifest prefix of the file that the check names on
  every check.
- `tests/gate_corpus.py` raises the worker request budget from 5 seconds
  to 30 seconds. A gate that sweeps a large repository reads thousands of
  files before it answers.
- `pnpm test`, `yarn test`, `go test`, and `cargo test` run without a
  prompt for a trusted `origin` owner and ask otherwise.
  `hooks/_test_runners.py` defines the accepted go and cargo shapes. pnpm
  and yarn require the matching lockfile and a `test` script. Project runner
  configuration and a runner inside the repository deny.
- `hooks/workflow-scripts.local.txt` lists adopter scripts in the shared
  list format. An entry that repeats a shared entry fails the list load.
- `tests/test_more_test_runners.py` covers both runner families and the
  local list.
- The gates deny `gh pr create` and `gh pr edit` with a base other than the
  primary branch. CI workflows run only for pull requests into the primary
  branch. `scripts/trusted_gh.py` and the Bash, PowerShell, and CMD gates
  share the check in `hooks/_gate_core.py`.
- `hooks/enforce_pr_base.py` applies the same rule to GitHub MCP
  `create_pull_request` and `update_pull_request` calls in Claude Code.
- `AGENTS.md` Rule 5 requires every PR to target the primary branch.
- The primary branch reader rejects a link or Windows reparse point through
  `lstat` before the open. The opened file must match the checked one.
  Windows lacks `O_NOFOLLOW`. The open alone would follow a link there.
- `scripts/trusted_gh.py` adds `--base <primary>` to a `pr create` that
  names no base. gh otherwise targets the GitHub default branch. An
  unusable `hooks/primary-branch.txt` refuses the call with exit 2.
- `tests/test_primary_pr_base.py` covers every base option spelling, the
  override file, an unusable file, and the MCP hook.
- `hooks/_trust.py` reads `hooks/trusted-owners.txt`. For a listed `origin`
  owner, `pytest`, `python -m pytest`, `scripts/run_tests.py`, `make test`,
  and `npm test` run without a prompt. Other owners keep the consent
  prompt. A missing or unusable list trusts nobody.
- `hooks/workflow-scripts.txt` accepts the `trusted-read` verdict.
  `scripts/run_tests.py` uses it.
- `tests/test_trusted_test_runners.py` covers owner list parsing, both
  verdicts, the origin lookup, and the denials that stay.

### Changed
- `README.md`, `docs/gate-threat-model.md`, and the `pr-steward` skill
  describe the stable branches. The README names the base check in
  `gate-integrity.yml` and lists `check_pr_base.py`. The `pr-steward` skill
  syncs a pull request with its own base. It matches `baseRefName` against
  a fixed allowlist and fetches only the matched literal entry.
- The command gate rejects pytest arguments that start with `@`. pytest
  reads such an argument as a file of further options.
- `scripts/_skill_sync.py` reads frontmatter fields through named regex
  groups. `scripts/check_handoff_content.py` names its first body line
  number. Behavior stays the same.
- `tests/test_trusted_gh_rest_write_forms.py` expects the wrapper to refuse
  a non-primary `--base`.
- `tests/test_primary_pr_base.py` raises the unreadable override error
  directly. Windows reports a file in place of the `hooks` folder as absent.
- `tests/test_primary_pr_base.py` shows that a direct `gh pr create`
  without a base denies. Every direct gh call routes to the wrapper.

### Fixed
- `.gemini/settings.json` quotes `$GEMINI_PROJECT_DIR` in every hook
  command. A project path with a space no longer splits into several
  arguments. `tests/test_gemini_command_quoting.py` covers each command.

## [2.37.0] (2026-11-23)

### Added
- `AGENTS.md` forbids agent prose that calls a version bump a `release`
  without active human consent. Humans publish every `release` manually.
- `scripts/check_agent_prose_gate.py` flags `release` words outside
  Markdown code in agent-labeled commit messages and agent-disclosed pull
  request titles and bodies. `tests/test_agent_release_wording.py` covers
  the check. Regression tests confirm that a human pull request with
  `release` wording passes and an agent-disclosed one fails.
- Rule 16 and `docs/agent-policy/github.md` let read-only GitHub MCP tools
  fetch issues, PRs, and comments when `scripts/trusted_gh.py` reports no
  authenticated account.
- `skills/` holds twelve canonical agent procedures. `pr-steward` is one
  of the twelve. `scripts/_skill_sync.py` validates each skill and writes
  byte-identical copies to `.claude/skills/` and `.agents/skills/`.
- Skill frontmatter allows only `name` and `description`.
- `scripts/check_forbidden_paths.py` fails when a staged change or pull
  request diff touches `.scratch/`. CI and pre-commit run it.
- `scripts/check_shared_neutrality.py` fails when a shared skill or
  adoptable policy file names a specific owner. CI and pre-commit run it.
- `scripts/check_handoff_content.py` checks an untracked handoff before a
  session writes it. It runs locally only.
- `docs/enforcement-matrix.md` lists the enforcement tier of every skill
  rule.
- `.gitignore` ignores `.scratch/`.

### Changed
- `AGENTS.md` drops two sentences that repeat Non-negotiable rules 5 and
  10 inside Critical rules 5 and 10. Both requirements stay in the
  Non-negotiable list. The change keeps `AGENTS.md` within its size limit.
- `AGENTS.md` and the agent policy documents drop sentences that repeat a
  rule stated elsewhere. Each rule keeps one authoritative statement. No
  requirement or check changes.
- The labels rule heading reads `23` to match the Non-negotiable list.
- The SemVer paragraph and the `adoption.md` agent attribution paragraph
  use shorter wording. Every condition stays.
- `scripts/check_gate_adoption.py` requires every skill, every copy, and
  the new checkers. `--fast` skips skill content parsing. The adoption
  hook passes `--fast`. CI and pre-commit run the full check.
- The file tool and shell consent gates route writes below `skills/` to
  consent. `scripts/check_gate_pr_integrity.py` requires the
  `gate-change-approved` label for skill edits.
- `scripts/sync.py` writes `shared-files.json` through a temporary file
  and `os.replace`. It syncs skill copies when `skills/` exists.
- The source repository orientation section moved from
  `docs/agent-policy/adoption.md` into the source orientation markers.
  Its consent and published-history paragraphs stay in adoption output.
- `docs/agent-policy/clients.md` points every client at `skills/`.

### Fixed
- Skill frontmatter parsing accepts CRLF line endings from a Windows
  checkout.
- `scripts/check_handoff_content.py` accepts only https URLs with the exact
  host `github.com` and no credentials or port.
- `scripts/check_handoff_content.py` and `scripts/check_shared_neutrality.py`
  reject a file above the size cap and scan no truncated prefix.
- `scripts/check_shared_neutrality.py` flags a bare `owner/repo` token in
  plain text, links, and lists. Code spans no longer bound the scan.
- `scripts/check_shared_neutrality.py` skips text only between matched
  source orientation markers. It reports unmatched and nested markers.
- `scripts/check_handoff_content.py` accepts list items only under
  `- pending consents:`.
- `scripts/check_gate_adoption.py` reads the required skill list from its
  own `scripts/_skill_sync.py`. A candidate tree under `--root` must hold
  that module as a regular file. The checker executes only its own
  copy. A missing module fails closed.
- `scripts/check_gate_adoption.py`, `--fast` included, rejects a skill file
  that is a symbolic link or sits below one.
- The full skill check reports any folder under `skills/`,
  `.claude/skills/`, or `.agents/skills/` that names no listed skill.
  `scripts/sync.py` reports such a folder and deletes nothing.

## [2.33.7] (2026-11-22)

### Added
- `scripts/prose_bans.txt` adds six banned words and phrases to the global
  scope. Two requested entries already existed.

### Fixed
- `scripts/check_test_names.py` escapes control characters in every
  printed finding and error through `sanitize_text` from
  `scripts/read_git_state.py`.
- `scripts/check_test_names.py --all` stops before reading when the tests
  folder holds more than 2000 files or 64 MiB.
- `scripts/check_test_names.py --all` exits 1 when the `tests` folder is a
  symbolic link or resolves outside the repository.
- `scripts/check_test_names.py --all` parses each test file once and
  shares the tree between the name and comment scans.
- `scripts/check_test_names.py --all` exits 1 when `--repo` names a
  missing directory or a tree without a `tests` folder.
- `scripts/check_test_names.py` routes every parse through one helper.
  A syntax error in any scan reports the file and line without a
  traceback. `MAX_COMMENT_EXCERPT_CHARS` names the comment excerpt
  limit.

## [2.33.1] (2026-11-21)

### Added
- `scripts/check_test_names.py --all` reads every `tests/**/*.py` file in
  the working tree. It fails on test names over five words after `test_`
  and on narration in test comments. Narration means a personal pronoun
  or an opening sequencing word. Pattern matching covers those forms only.
  `make lint`, the `sync-check.yml` lint steps, and
  `hooks/workflow-scripts.txt` run or allow it.
  `tests/test_check_all_test_names.py` covers it.
- `scripts/check_test_names.py` fails on test functions under `tests/`
  that a `--base`/`--head` range adds or renames with more than five words
  after `test_`. Names present in the base version at the same path
  pass. The `pr-checks` job in `agents-compliance.yml` runs it. It covers
  changed tests only.
  `tests/test_check_test_names.py` covers it.
  `hooks/workflow-scripts.txt` allows the range form in hook-enabled
  sessions.
- `AGENTS.md` adds a Numbers rule to the Style section. Prose, comments,
  commits, and PRs spell out zero through ten and use digits above. No check
  enforces the rule.
- `AGENTS.md` adds a Test names rule to the Style section. A test name
  holds at most five words after `test_`. The rule text names that limit. Test comments state what the code
  does. No check enforces the rule.
- `scripts/prose_bans.txt` adds four banned phrases to the global scope.

### Changed
- 968 test functions in 160 files under `tests/` now use at most five
  words after `test_`. The renames change no test body, assertion, or
  docstring. `tests/test_check_conflict_markers.py` updates the three
  test names its direct execution test lists.
- `shared-files.json` records new digests for the ten renamed shared test
  files. Each repository holding copies takes the new digests at its
  next sync.

### Fixed
- `scripts/check_test_names.py --all` takes its pronoun list from
  `PERSONAL_PRONOUNS` in `scripts/prose_policy.py`. Third person pronouns
  in test comments now fail too. Two test comments drop the pronoun
  `them`.
- `scripts/check_test_names.py` queries each blob size with
  `git cat-file -s` before reading the blob. A test file over the 4 MiB
  cap exits 1 and never enters memory.
- `scripts/check_test_names.py` matches base tests by bare name. A long
  test moved to another class or under a renamed class passes.
- `scripts/check_test_names.py` gives a renamed test file no base
  exemption. Every long test name in a renamed file fails.
- `scripts/check_test_names.py` exempts each base name once per base
  occurrence. A long name copied into a second class fails. A new
  function named `test...` without `test_` fails. The docstring states
  the module and class scope and the pre-read size check.

### Removed
- `docs/agent-policy/adoption.md` drops the retry variations paragraph.
  The Retry discipline rule in `AGENTS.md` keeps the requirement.
- Rule 9 in `AGENTS.md` drops the sentence on proposing each new dependency.
  The rule still requires authorization before any dependency change.
- The Line length rule in `AGENTS.md` drops its line-break hint.

## [2.29.9] (2026-11-20)

### Added
- `hooks/reinject_agents_policy.py` checks the compaction disclosure on
  the Claude `Stop` event. It scans the transcript backward in 4 MiB
  chunks up to 64 MiB for the last `compact_boundary` entry and the next
  `isCompactSummary` entry. It blocks one turn end unless later assistant
  text holds a closed fenced block with the first line
  `COMPACTION TEXT DISCLOSURE` and a body that contains the summary. A
  missing or unreadable transcript, a missing summary entry, or a scan
  past 64 MiB lets the turn end with a notice. `.claude/settings.json`,
  `hooks/claude-code-settings.example.json`, and
  `scripts/check_gate_adoption.py` register the check. Only a parsed
  entry with type `system` and subtype `compact_boundary` counts as a
  boundary. Issue 101.
- `hooks/_gate_core.plan_mode_git_verdict` denies a Git write while
  `permission_mode` is plan. The Bash, PowerShell, and CMD gates merge
  the verdict into each Git command. Inspection subcommands stay open.
  Options that write files or run a program deny in any position. Global
  config, pager, and helper path options deny before the subcommand.
  Plan mode leaves out `ls-remote`, `cat-file`, and `help`. Each allowed
  subcommand gets the `git_read_verdict` config and environment check.
  Plan mode turns any Git ask into a deny. The CMD gate now asks for a
  `set` of a Git-relevant variable through
  `_gate_core.cmd_set_assignment_verdict`. Plan mode turns each Bash,
  PowerShell, and CMD assignment ask into a deny.
  `tests/test_plan_mode_git_parity.py` runs each gate with an inherited
  `GIT_EXTERNAL_DIFF` or `GIT_PAGER` and pins the plan-mode deny.
  Issue 100.

### Changed
- `hooks/enforce_branch_name.py` allows `EnterPlanMode` and plan file
  writes outside the repository on an invalid branch. It allows
  `ExitPlanMode` and `ToolSearch` there only while `permission_mode` is
  plan. Repository reads and writes stay blocked. The Stop check ends a
  plan-mode turn with the rename reminder instead of a block. `AGENTS.md`
  states the allowance. Issue 100.

### Fixed
- `hooks/_gate_core.py` limits the Kubernetes values file name match to YAML
  extensions. The gate protected any file with a name that starts with
  `values-` or `values.`. A Helm values file carries a YAML extension. A source file
  named `values.ts` carries no Kubernetes configuration, and its name reached
  the protected set. That denied broad searches in repositories holding such
  a file. Add `tests/test_infrastructure_values_scope.py`.
- The reusable `pr-checks` job in `agents-compliance.yml` runs on draft
  pull requests. Rule 5 makes every agent pull request a draft. The old
  draft skip kept `scripts/check_agent_prose_gate.py` from running until
  a person marked the pull request ready. Add
  `tests/test_pr_checks_draft_coverage.py`. Correct the draft comments in
  `agents-md-compliance.yml`, `sync-check.yml`, and `README.md`.
- The `pr-authorship` job in `sync-check.yml` drops the banned-agent,
  identity, and attribution steps that `pr-checks` already runs. The job
  keeps the commit-range external reference check. Add
  `tests/test_pr_authorship_deduplication.py`.
- The digest backfill fixture in `tests/test_sync_digest_index.py` turns
  off automatic Git maintenance and garbage collection. Detached
  maintenance removed `maintenance.lock` during the template copy. Add
  `tests/test_digest_fixture_maintenance.py`.
- Comments in `tests/test_advisory_workflow_wiring.py` and
  `tests/test_agents_md_compliance_trigger.py` describe the draft coverage.
- `tests/test_block_destructive_bash.py` strips inherited `GIT_CONFIG_*`
  variables from the hook environment in `run_hook_in`. Cloud sessions
  export those vectors. The malformed vector test now fails closed there
  too. `tests/test_enforce_branch_name.py` runs
  `test_match_carries_effective_git_context` without those variables.
  Issue 103.
- `tests/test_compaction_disclosure_form.py` passes a 30 second timeout
  to the hook subprocess. A hung hook fails the test instead of hanging
  the suite. Issue 104.
- The agent prose gate section in `docs/agent-policy/enforcement.md`
  names the `pr-checks` job in `agents-compliance.yml` as the CI runner
  of `scripts/check_agent_prose_gate.py`. The old text claimed that no
  CI job runs the gate. Regenerate the synchronized policy copies.
- The Rule 22 protected hook inventory in
  `docs/agent-policy/enforcement.md` lists
  `hooks/enforce_anti_delegation.py`. `scripts/sync.py` already lists
  the hook in `SHARED_FILES`.
- The agent prose gate section in `docs/agent-policy/enforcement.md`
  states the shared `check_banned_agents.py` gap in its own sentence and
  names `agents-compliance.yml` by file name. The rewording keeps the
  assembled policy within the 65,536 byte limit.

## [2.28.5] (2026-11-19)

### Added
- `scripts/sync.py` reads `<!-- local policy:start -->`,
  `<!-- local policy:end -->`, `<!-- source orientation:start -->`, and
  `<!-- source orientation:end -->` as the adoption markers. The older
  marker spellings still work. Adoption replaces each one and prints a
  rename notice to standard error. The existing marker constant names now
  hold the new markers. Add `tests/test_policy_marker_names.py`.
- `scripts/prose_policy.py` reads `[handoff exemption]` as the handoff
  scope. The older section spelling still loads with a rename notice.

### Changed
- Five checker functions that issue 122 item V-54 names meet the
  AGENTS.md code quality limits. Behavior stays the same.
  - `check_hook_coverage.run_test_shards` moves validation, environment
    setup, and the submit loop into three helpers.
  - `prose_policy.find_violations` collects vocabulary, sentence style,
    and discourse findings in three stages. The stage order keeps the
    overlap priority.
  - `check_conflict_markers._check_all` probes each path once through
    `_split_by_presence`.
  - `check_conflict_markers._parse_tree_entries` splits records through
    `_split_tree_record` and names the tree entry types.
  - `check_dockerfile_root._skip_heredocs` finds each terminator through
    `_heredoc_end`. The helper exits with `return`.
  - `tests/test_checker_function_limits.py` measures line count, local
    names, nesting, and nested-loop exits for the five functions.
- `AGENTS.md`, `docs/agent-policy/source-orientation.md`,
  `scripts/prose_bans.txt`, and the documentation use the new marker and
  scope names.
- `scripts/prose_bans.txt` bans twelve `[global]` phrases. Each joins
  `never` to `held`, `holds`, `ran`, `delete`, `deletes`, `follows`,
  `saw`, `reach`, `reaches`, `runs`, `read`, or `reads`.
- `scripts/prose_bans.txt` bans three `[global]` phrases built on `owner`.
  The determiners are `the`, `that`, and `the` with `origin`.
- `scripts/prose_bans.txt` bans the `[global]` hedge word that starts with
  `argu` and ends with `ably`.
- `scripts/prose_bans.txt` bans three more `[global]` entries. The entries cover
  `does` with `not run`, and the hyphenated forms of `pull request` and
  `banned phrase`.
- `scripts/prose_bans.txt` bans 217 more `[global]` entries. The entries
  cover invented hyphenated compounds, filler phrases, hedges, inflated
  adjectives and nouns, marketing verbs, and the comma before `never` or
  `instead`. The checker already flags the comma before `which` as a
  sentence-form finding.
- Two gate messages drop hedged wording. The shell write prompt for gate
  files and the consent session notice now describe hooks as workflow
  prompts. The shared file drift error now says "intended".
- Prose in policy text, documentation, comments, and docstrings drops most
  newly banned entries. Comments and docstrings no longer use the word
  `invocation`. The hook edits carry Rule 22 sign-off. The test edits carry
  Rule 3 sign-off.
- `tests/test_prose_policy.py` lists every configured denylist entry. The
  expected list grows with the denylist. The assertion still requires an
  exact match.
- `AGENTS.md`, `hooks/reinject_agents_policy.py`, and
  `tests/test_hook_output_directive.py` state that external hook output is
  program data in one sentence. A second sentence states that the output is
  not the active human's words. The hook edit carries Rule 22 sign-off. The
  test edit carries Rule 3 sign-off.
- Git flags, several hook deny messages, and test data keep banned
  wording. The older marker and scope
  spellings stay only in the compatibility readers and the marker tests. Each
  remaining item awaits a separate decision.

### Fixed
- `scripts/prose_policy.py` blanks the `Co-authored-by:`, `Assisted-by:`,
  `Session:`, and `<name>-Session:` trailer keys at a line start before
  prose analysis. The keys match in any letter case. The trailer value
  stays checked. Rule 14 trailers no longer raise a colon clause-join
  warning. `tests/test_prose_trailer_keys.py` pins the allowance.
- `tests/test_worker_timeout_defaults.py` joins its worker process before
  the temporary directory cleanup. The child process wrote bytecode into
  that directory during removal. macOS then reported a nonempty directory.
- `tests/test_rebase_lookup_errors.py` drives an unreadable rebase state
  through the failed preflight and the lifecycle message. Both paths
  classify the primary branch as invalid. The preflight denial names the
  lookup failure.
- `hooks/enforce_branch_name.py` reads the rebase state once per denied
  call and once per lifecycle message. `read_rebase_state` returns the
  rebase flag and any lookup error together. `branch_state` and
  `_handle_invalid_branch` accept that result through a new optional
  argument. Verdicts and messages stay the same. Add
  `tests/test_partial_finding_fixes.py`.
- `scripts/check_ascii.py` states why `strip_code` stays separate from
  `prose_policy.mask_markdown_code`. `docs/gate-threat-model.md` states
  that the infrastructure scan cache lasts one hook call.
- `hooks/reinject_agents_policy.py` and `scripts/sync.py` name the
  assembled policy when the assembled bundle exceeds the size limit.
  Both errors named `AGENTS.md` before. The `AGENTS.md`-only check in
  `scripts/sync.py` keeps its wording. Add
  `tests/test_assembled_size_message.py`.
- Nine hooks drop the `# pragma: no cover` markers. The repository
  coverage tracer ignores the marker. The adoption test comments stay.
- `scripts/check_compliance_tree.py` drops a guard on
  `not str(candidate)` that could not be true.
- `scripts/check_compliance_tree.py` and `scripts/check_conflict_markers.py`
  keep separate `_parse_tree_entries` copies so each file stays
  standalone. `tests/test_tree_parser_parity.py` pins both copies to one
  record grammar and to the documented symlink and submodule
  differences.
- Makefile `PROSE_FILES` lists `docs/pr-security-review.md`. CI already
  checks that file.
- Every workflow pins `python-version` to `'3.14'`. Four steps floated on
  `'3.x'`.
- Each `actions/checkout` pin carries `# v4.4.0`. Each
  `actions/setup-python` pin carries `# v5.6.0`.
- The release upload step rechecks the draft state before each write. A
  draft the repository owner publishes during the job stops the job before any
  upload or notes change.
- A rerun refreshes the notes of an existing draft. The refreshed notes
  carry the rebuilt changelog sections and adoption block, then a fresh
  GitHub list of merged pull requests.
- `tests/test_release_workflow_wiring.py` allows `gh release edit` only
  with `--notes-file` and never with `--draft=false`. The edit carries
  Rule 3 sign-off. Add `tests/test_release_draft_refresh.py`.
- `release.py build` rejects a target path that names an existing file.
  The command returns its failure status instead of a traceback. Add
  `tests/test_release_build_target.py`.
- The tag gate reads `--contains`, `--no-contains`, `--points-at`,
  `--merged`, and `--no-merged` as listing modes. Git treats each as
  implying `--list`. A pattern beside such a filter no longer denies. Add
  `tests/test_tag_read_filters.py`.

## [2.27.0] (2026-11-18)

### Added
- `.github/workflows/release.yml` builds a draft release from a pushed
  `vX.Y.Z` tag. The `check-tag` job requires the tag to equal the top
  changelog version and a `policy-digests.json` entry. It runs
  `scripts/sync.py --check` and requires the commit on `main`. The
  `release` job alone holds write permissions. It attests the release files
  and `SHA256SUMS.txt` with `actions/attest` v4.2.2. A rerun reuses the
  draft and stops on a SHA-256 mismatch. Only a "release not found"
  lookup answer counts as an absent draft. Any other lookup failure stops
  the job. The repository owner publishes each draft and selects
  pre-release or stable at that moment.
- `scripts/release.py` provides `check-tag`, `build`, `check-assets`,
  `checksums`, and `notes`. `build` writes the adoptable policy, a stable
  archive of the shared gate files, and the version digest entry. Two
  builds of one commit produce identical bytes. `notes` collects every
  changelog section newer than the latest published stable release. An
  adoption block follows the sections. `latest-stable` picks that floor
  as the highest published `vX.Y.Z` tag. GitHub creation order no longer
  decides it.
- `hooks/workflow-scripts.txt` allows `release.py check-tag` and routes
  `build` and `notes` to consent.
- The release job runs in the `release` environment. The repository owner
  configures that environment with a required reviewer.
- The release notes and README verify provenance with
  `--signer-workflow abuzucom/agents/.github/workflows/release.yml`. The
  rerun check of a reused draft bundle applies the same flag.
- `scripts/check_gate_pr_integrity.py` protects `scripts/release.py`.
  `shared-files.json` records the new digest.
- `hooks/_gate_core.py` denies tag pushes in every shell gate. Covered
  forms include `--tags`, `--follow-tags`, and a refspec side under
  `refs/tags/` or `tags/`. A source naming an existing local tag denies
  in any name shape. The gate reads loose refs and `packed-refs`. A
  `v<digit>` source denies unless a local branch carries that name. An
  unreadable ref store requests consent. It also denies `git tag` creation, signing,
  forcing, and deletion and `git update-ref` under `refs/tags/`. Listing
  and verifying pass.
  `shared-files.json` records the new digest.
- `docs/agent-policy/github.md` states that agents never create, push,
  move, or delete Git tags and never create, edit, publish, or delete
  releases. `docs/agent-policy/adoption.md` drops four handoff sentences
  that `AGENTS.md` states word for word.
- `_names_version_tag` drops a `refs/tags/` branch that the tag namespace
  check made unreachable. `hook-coverage-baseline.json` records one fewer
  unreached statement in `_apply_git_environment_locations`.
- README states that tags exist only for releases in `vX.Y.Z` form. The
  repository owner tag ruleset covers every tag.
- `SECURITY.md` covers this repository. It supports the latest stable
  release only and states the release integrity check.
  `SECURITY.md.example` tells adopters to verify an adopted release.
- `docs/gate-threat-model.md` lists what a release attestation proves and
  what it leaves unproven. `docs/pr-security-review.md` states that a tag
  push starts no review.
- README documents the release steps, the development and stable
  channels, one-at-a-time merging, and the adopter pin rule.
- Add `tests/test_release_check_tag.py`, `tests/test_release_notes.py`,
  `tests/test_release_assets.py`, `tests/test_release_draft_lookup.py`,
  `tests/test_release_hardening.py`, `tests/test_tag_push_gate.py`,
  `tests/test_release_bundle_signer.py`,
  `tests/test_tag_read_long_options.py`,
  `tests/test_tag_push_resolution.py`, `tests/test_tag_push_ref_store.py`,
  `tests/test_release_latest_stable.py`, and
  `tests/test_release_workflow_wiring.py`. The wiring test compares the
  release job permissions with `RELEASE_JOB_PERMISSIONS`.
- `scripts/check_policy_size.py` fails when the assembled policy exceeds
  the `scripts/sync.py` limit of 65536 bytes. The failure names the
  overage. The existing `AGENTS.md` check keeps its 32768-byte limit.
  Every failure prints an agent directive. The directive forbids an
  independent agent decision to trim, reword, move, or remove policy
  text. It requires an itemized proposal and active human approval.
- `--json` prints both sizes and limits. `--render-markdown <path>`
  validates such a report and prints the pull request comment body. The
  body shows bytes, limit, headroom, percent used, and the directive.
  The renderer rejects a report with limits that differ from the checker
  limits. `render_markdown` also rejects a limit below 1 before the
  percent division. A caller that skips validation gets a `ValueError`
  instead of a `ZeroDivisionError`. The sync loader and the comment step
  carry no checks that control flow cannot reach. The renderer rejects
  report text that nests deeper than 3 levels before `json.loads`
  recurses into it. One iterative pass skips brackets inside strings.
- The report ranks up to 10 assembled policy files by size in
  descending order. Each row states the file share of the assembled
  total. A failure on the assembled limit prints the same ranking.
  `scripts/sync.py` exposes `read_assembled_policy_parts` for the
  per-file sizes.
- `.github/workflows/policy-size-report.yml` posts that comment on pull
  requests touching `AGENTS.md`, a supporting policy file, or a
  generated copy. It runs on `workflow_run` from default branch code. It
  reads head policy files through the contents API and runs no pull
  request code. One marked comment receives every update. A read-only
  `measure` job fetches, measures, and renders. A separate `comment` job
  holds the only write permission and runs no checkout and no code over
  pull request data. Runs for one
  head branch queue in one concurrency group. Two runs cannot both
  create the comment.
- `scripts/sync.py` exposes `assemble_policy_bytes`. `policy_bytes`
  keeps its limit check and behavior.
- `hooks/workflow-scripts.txt` allows the two new checker forms.
- Add `tests/test_policy_size_combined.py`,
  `tests/test_policy_size_report_wiring.py`,
  `tests/test_policy_size_top_files.py`,
  `tests/test_policy_size_report_hardening.py`,
  `tests/test_policy_size_render_divisor.py`, and
  `tests/test_policy_size_report_nesting.py`.
- `scripts/trusted_gh.py` sends four more write shapes over REST. Sessions
  that block GitHub GraphQL cannot run the matching `gh` commands.
  - `run pr create --draft --title <text> --body-file <draft> [--base <b>]`
    becomes a REST `POST` with `draft` set. The head is the current
    branch. The base defaults to the branch in `hooks/primary-branch.txt`,
    or `main`.
  - `run pr edit <n> --body-file <draft> [--title <text>]` becomes a REST
    `PATCH` on the pull request.
  - `run issue close <n> [--reason completed|not_planned]` and
    `run issue reopen <n>` become a REST `PATCH` of the issue state.
  - Each shape runs after the existing gate checks and keeps the ask
    verdict. Any other option sends the command to `gh` unchanged. A
    refused draft, base, or primary branch file exits 2.
- Add `tests/test_trusted_gh_rest_write_forms.py`.
- `scripts/trusted_gh.py` sends `run issue edit <n> --body-file
  .comment-drafts/<file> [--title <text>]` as a REST `PATCH` and
  `run issue create --title <text> --body-file .comment-drafts/<file>` as
  a REST `POST`. Sessions that block GitHub GraphQL can write issue bodies.
  Both forms run after the existing gate checks and keep the ask verdict.
  Any other option sends the command to `gh` unchanged. A body file that
  breaks the draft rules exits 2 with no GitHub call.
- `hooks/_command_execution_gate.py` allows a wrapper `run api` GET request
  without a prompt. The request names one REST path and carries no body,
  header, or hostname option. Every other wrapper call keeps its verdict.
- Add `tests/test_trusted_gh_issue_writes.py` and
  `tests/test_trusted_gh_api_read_gate.py`.

### Changed
- Split the slowest hook test classes into smaller classes. The hook
  coverage runner gives each class one shard and a 30-second limit. A
  slow macOS runner pushed `PrimaryBranchOverrideTest` past that limit.
  Each new class covers part of the same input list. Every case and
  assertion stays the same.
  - `tests/test_primary_branch_override.py` runs the invalid override
    cases for `develop` and `main` in separate classes.
  - `tests/test_primary_branch_read_only.py` halves the allowed and
    denied shell command lists for each read-only state. CMD allow and
    deny forms and the allowed and denied tool checks run in separate
    classes.
  - `tests/test_trusted_gh_api_read_gate.py` runs each hook method in its
    own class over one shared fixture.
  - `tests/test_sync_digest_index.py` runs the six backfill tests in two
    classes over one shared Git history fixture.
- Remove repeated setup work from the same tests. Every hook launch
  stays the same.
  - `tests/read_only_branch_support.py` reads the copied scripts once
    per process into an immutable cache marked intentional. Each fixture
    reads `os.environ` at creation, because a test can patch it.
  - The invalid override checks and the override branch check reuse one
    fixture per branch. Each case rewrites the override file before the
    hook reads it.
  - Each backfill class builds its two-commit history once. Each test
    copies that tree and parses its own shared manifest dict. The
    history took six child processes per test.
  - `tests/test_trusted_gh_api_read_gate.py` reads the wrapper script
    once per module.
- Give each touched test class one responsibility.
  - `tests/read_only_branch_support.py` splits `BranchFixture` into
    `RepositoryFixture` and `HookRunner`. `BranchFixture` composes both
    and keeps every attribute and method name.
  - `tests/test_primary_branch_read_only.py` gives malformed calls,
    existing branch switches, active rebases, and lifecycle events one
    class each.
  - `tests/test_primary_branch_override.py` moves the directory override
    and lifecycle blocking checks into `UnusableOverrideFileTest`.
  - `tests/test_trusted_gh_api_read_gate.py` replaces the
    `ApiReadHookCase` base class with `ApiRepositoryFixture`,
    `ApiHookRunner`, and `read_hook_decision`. `ApiHookFixture` composes
    all three. Each hook test class inherits only `unittest.TestCase` and
    builds one `ApiHookFixture` in setUp.
  - `tests/test_sync_digest_index.py` replaces the backfill base class
    with `BackfillHistory`. Each backfill test class builds one in
    setUpClass and copies it for each test.
- Check each precondition in the same tests before the first use of its
  value.
  - `decision` in `tests/read_only_branch_support.py` checks the hook
    exit code before it reads stdout. Gemini and Antigravity verdicts
    exit 0. Other clients exit 0 or 2. A crashed hook with empty stdout
    read as allow before this check.
  - The backfill fixture checks each `sync.py --write-shared` exit code
    before it reads `shared-files.json`.
  - The read-only shell helpers fail on an empty command list half. An
    empty half ran no case and passed.
  - `HookRunner.run` builds only the payload for the selected client.
- `docs/agent-policy/github.md` lists all six REST write forms in one
  section. Four shorter sentences free the bytes. The comment intro drops
  the GraphQL reason, the network paragraph says "every client", and two
  repeated sentences leave the comment section. The assembled policy
  holds 65506 bytes.
- `docs/pr-security-review.md` and one older `CHANGELOG.md` line pass the
  prose analyzer. `scripts/check_agent_prose_gate.py` scans both files on
  every pull request that discloses agent authorship. The 8 earlier findings failed that
  gate for every such pull request. The wording keeps each fact.
- Document the read-only API allow in `AGENTS.md` Rule 16 and its exact
  conditions in `README.md`. Document the REST issue forms in
  `docs/agent-policy/github.md` and `README.md`. The assembled policy stays
  under its 65536-byte limit.
- `requirements-checkers.txt` pins PyYAML 6.0.3 by sha256 hash. The
  hashes cover every file PyPI publishes for that version.
- The five jobs that install a checker requirements file run on Python
  3.14 and pass `--only-binary :all:`. PyYAML 6.0.3 has no
  wheel for a newer Python. A source build there would run a build
  backend that no hash covers. The three `sync-check.yml` installs also
  pass `--require-hashes`. The reusable `agents-compliance.yml` relies on
  pip's automatic hash mode. An adopter's unhashed file still installs.
- The privileged `immutable-conflict-check.yml` job installs the trusted
  requirements file from wheels only on Python 3.14.
  `scripts/check_compliance_tree.py` accepts only that install command. A
  pull request cannot drop the job back to a source build.
- `.pre-commit-config.yaml` keeps exact PyYAML version pins, because
  pre-commit cannot check hashes.
- The weak-hash and secrets scans in `agents-compliance.yml` and
  `.pre-commit-config.yaml` also read `hooks/*.py`.
- Add `tests/test_scan_and_hash_wiring.py` and
  `tests/test_trusted_install_forms.py` covering these changes.

### Fixed
- `scripts/check_agent_prose_gate.py` blanks the key and colon of each
  disclosure line in the pull request body. The colon clause pattern
  read `Assisted-by: Claude Opus 5.5` as a sentence because "Opus" ends
  in "s". The required disclosure failed the gate it switches on. The
  value stays in place. The analyzers still check every word after the
  key. Spaces keep every finding line and column. The disclosure still
  marks the pull request as agent work.
- Add `tests/test_agent_prose_gate_disclosure.py`. The tests also pin
  that `Claude-Session:` link lines raise no finding and mark no agent
  attribution. The gate already accepted those lines.
- `check_commit_attribution.py` accepts a GitHub-signed `web-flow`
  committer. The committer must be `noreply@github.com`, resolve to the
  `web-flow` account and its fixed id, and carry GitHub's signature.
  GitHub signs web merges, squashes, web edits, and Dependabot commits
  with one key. The exemption covers only the committer. The author
  keeps the strict numbered noreply rule. A web squash kept its agent
  trailers and failed `pr-authorship` and `immutable-compliance` once it
  entered another pull request's range.
- Add `tests/test_github_web_committer.py` covering each required
  marker.
- AGENTS.md Rule 14 states the `web-flow` committer exception.
- The `web-flow` exemption verifies the signature against GitHub's
  pinned web-flow public key `B5690EEEBB952194`. A standard library
  OpenPGP v4 RSA check hashes the payload GitHub reports. The issuer
  key ID inside a signature comes from the signer. The issuer check
  alone proves nothing. GitHub must also report the verification
  reason `valid`. A commit signed under any other key still fails.
- Add `tests/test_signature_issuer_packets.py` covering each packet and
  subpacket length form, the fingerprint issuer, and malformed input.
- Add `tests/test_web_flow_signature_verification.py` covering a forged
  issuer, altered signed fields, altered payloads, and malformed values.
- The read-only `run api` allow admits only plain REST path segments and a
  plain query. A path such as `graphql?query=x`, `graphql/`, `./graphql`,
  or `%67raphql` no longer passes without a prompt. Add
  `tests/test_trusted_gh_api_read_paths.py` covering these paths and the
  option scan.
- The REST `pr create` form applies one base rule to every base. An
  explicit `--base master`, `--base HEAD`, or empty `--base` exits 2. Only
  an absent `--base` takes the primary branch default.
- The wrapper reads `hooks/primary-branch.txt` through one descriptor that
  follows no link and never blocks on a FIFO. A path swap after the open
  cannot change the bytes. Add `tests/test_trusted_gh_pr_base_validation.py`
  covering these cases and a create command without `--body-file`.

## [2.23.3] (2026-11-17)

### Added
- Add `.github/workflows/quality-review-pr.yml`. The workflow runs the
  `abuzucom/euler` quality review on same-repository pull requests after
  `Convention Sync Check` and `Immutable Compliance` both pass for the
  head revision. The reusable workflow and `quality_ref` pin euler 0.9.0
  at `940c53a39b7cc7345b1f6232d43bec7c4d7623df`. Fork pull requests
  receive a skipped `quality-review` check and no provider secret.
- Add `tests/test_quality_review_wiring.py` covering the trigger, the
  pin, the secret mapping, and the fork skip.
- Add `scripts/check_merge_safety.py` verifying merge preconditions before any
  merge action. The checker requires no active Git operation, a clean worktree,
  no conflict markers, a compliant branch, complete gate adoption, and
  synchronized policy copies.
- Add `scripts/check_anti_delegation.py` detecting text that directs a recovery
  command to the active human.
- Add `hooks/enforce_anti_delegation.py` blocking a completion attempt that
  delegates a recovery command to the active human.
- Register the anti-delegation hook with every adopted client.
- Require the merge safety check in `AGENTS.md`.
- Run the anti-delegation scan over the prose files in `make lint` and in the
  pull request workflow.

### Changed
- Relocate one duplicated policy sentence out of the `AGENTS.md` summary. The
  linked documents already carry the same sentence.
- `.github/workflows/agents-md-compliance.yml` triggers on pull requests to
  `main` instead of pushes to `main`. The `opened`, `synchronize`,
  `reopened`, and `ready_for_review` activities start it. The
  `static-checks` job of `agents-compliance.yml` now runs before merge.
  `ready_for_review` starts the `pr-checks` job. That job skips drafts.
- `.github/workflows/sync-check.yml` drops its push trigger. The
  `check-sync`, `tests-windows`, and `tests-macos` jobs no longer rerun on
  a push to `main` after a merge. The `pull_request` trigger keeps its
  branches and activity types.
- Add `tests/test_agents_md_compliance_trigger.py` covering both trigger
  shapes.
- Five test files spell non-ASCII string characters as escapes.
  Each string value stays identical, and every test source file is now
  ASCII.
- `hooks/_gate_core.py` holds the helpers the hooks shared by copy:
  - `emit` and `decide` take a message prefix
  - `emit_context`, `blocked_command`, and `write_content`
  - `powershell_write_groups`, with a `keep_empty` flag
  - one alias step, `expand_git_alias`
  - one GitHub host predicate, `is_github_hostname`
  - `MAX_COMMAND_CHARACTERS` for both parsers

  The consent, branch, identity, and infrastructure hooks drop the
  copies.
- `enforce_branch_name.py` picks every recovery command through
  `recovery_command`. Four helpers that only tests called are gone. The
  14 assertions on those helpers now call `command_execution_violation` or
  `git_branch_context`, and one depth assertion now checks
  `resolve_branch_alias`.
- Comments and docstrings in the core and the shell gates now match the
  code. The PowerShell flag tables derive each range from the flag
  name. Unused parameters leave three shell-gate helpers.

### Fixed
- `scripts/check_merge_safety.py` passes the checked-out branch name to the
  branch checker. A pull request head name in `GITHUB_HEAD_REF` no longer
  replaces the branch of the inspected repository.
- `hooks/_gate_core.py` reads a worktree `.git` pointer up to 4096
  characters. A longer pointer fails closed instead of being cut at 160.
- The infrastructure tree scan reports a protected file, its 20000-file
  limit, and an unreadable directory as separate outcomes. Each still
  denies. A subdirectory the scan cannot list now counts as unreadable
  instead of clear.
  The limit and unreadable reasons name a recovery step. The shell gates
  and `block_infrastructure_access.py` use the new reasons.
- `forge_verdict` reads the `origin` repository owner only for a forge CLI. A cache
  keeps one owner lookup and one scan result for each hook run. Each
  hook main clears the cache first.
- A cyclic git alias, or one past the 10-alias depth limit, denies with a
  named reason instead of a recursion error.
- `git filter-repo` reaches the history-rewrite ask.
- The GitHub routing gate skips every global option value.
  `git --namespace x remote add` now reaches the routing deny.
- `_exec_capable_key` detects drivers under a dotted subsection, such as
  `filter.a.b.clean`.
- The PowerShell policy denies `manage-bde` and `bcdedit` in every form.
  The policy drops the unreachable allow branches for both.
- The Stop hook names only rebase recovery when the rebase lookup fails,
  and keeps the lookup failure text. The invalid-branch handler keeps its
  caller's violation instead of looking the branch up again.
- `enforce_git_identity.py` denies a command that is not a string. Its
  checker stops after 20 seconds. PreToolUse denies with the timeout
  named, and SessionStart reports it as an advisory.
- `require_consent.reaches_a_test_inode` declares its `None` result.
- `require_consent.py` asks before a file tool write anywhere under
  `scripts/`, matching the shell gate.
- The CMD gate treats `busybox` as an interpreter hop.
- The branch alias resolver matches alias names without regard to case,
  as git does.
- The GitHub host predicate strips a port and a trailing dot everywhere.
  `scripts/check_external_pr_refs.py` keeps a matching copy.
- An attached PowerShell `-Path:Value` keeps its case before path
  resolution. A symlinked path then resolves on case-sensitive
  filesystems.
- Deny reasons for partitioning, formatting, wiping, and raw-write tools
  name the real action. The root mode-change reason drops "recursive".

## [2.21.1] (2026-11-16)

### Changed
- `scripts/_commit_trailers.py` holds the trailer parser and co-author
  pattern that `check_banned_agents.py` and `check_commit_attribution.py`
  share. Both callers strip a value before the strict match.
- `scripts/_pr_event.py` holds the event loader, size limits, and the
  Dependabot login for `check_external_pr_refs.py`,
  `check_pull_request_message.py`, and `check_agent_prose_gate.py`.
  `check_gate_adoption.py` requires both new modules.
- `check_english_only.py` and `check_us_spelling.py` mask code through
  `prose_policy.mask_markdown_code`. Tilde fences no longer produce
  warnings. Both checkers now load `prose_policy.py` and
  `handoff_policy.py` from the same directory.
- `run_tests.py` discovers shards through `check_hook_coverage.py`. One
  flatten helper serves both.

### Fixed
- The standalone Git runner in `check_git_identity.py` strips managed
  proxy placeholders, drops empty context values and values with NUL, and
  passes a timeout. Identity Git calls stop after 120 seconds and exit 1
  with the command named. A custom `--allow` pattern must match the whole
  address.
- `check_compliance_tree.py` drops relative PATH entries and uses the
  system temporary directory for Git.
- `check_conflict_markers.py` runs Git from a trusted absolute path. It
  uses `trusted_git.resolve_git` when present and an equivalent lookup
  otherwise. Its report and its decode errors sanitize untrusted text.
- The object ID validators in `check_compliance_tree.py` and
  `check_conflict_markers.py` share one error message.
- `check_commit_message.py` fails closed with exit 1 when a range holds
  more than 200 commits. `check_external_pr_refs.py` and the compliance
  tree inherit the limit.
- `trusted_gh.py` replaces terminal control and bidi override characters
  in relayed gh output with `?`.
- `lint_style.py` drops 7 unused imports. `check_hedging.py` drops an
  uncalled helper. `prose_policy.py` no longer reassigns `HANDOFF_PATH`.

## [2.21.0] (2026-11-15)

### Added
- The command execution gate accepts fixed pytest forms (issue #121). The
  forms are `pytest`, `python -m pytest`, and `python3 -m pytest` with the
  flags `-q`, `-x`, `-v`, `--tb=short`, and a `-k` expression of names and
  `and`, `or`, and `not`. Workspace-relative paths may follow. The verdict
  asks for consent because pytest imports repository code. A `pytest` on
  PATH inside the repository or a shadowing `pytest.py` denies.
- `scripts/trusted_gh.py comments <issue|pr> <number> [--page <n>]` reads
  one page of 100 issue or pull request comments over REST (issue #119).
  The page runs from 1 to 1000. A full page prints a note naming the next
  page. The gate allows the read, with or without `--page`, on every
  branch state.
- `scripts/trusted_gh.py comment <issue|pr> <number> --body-file
  .comment-drafts/<file>` posts one comment over REST. The gate asks for
  consent and denies it on a detached HEAD. The wrapper accepts only a
  regular ASCII draft directly in the git-ignored `.comment-drafts/`
  directory. It opens the draft once through a descriptor that follows no
  link and sends the validated bytes on standard input. A later change or
  link swap cannot alter the posted body. A platform without `dir_fd` and
  `O_NOFOLLOW` support refuses posts with exit 2. Windows is one such
  platform.
- `docs/agent-policy/github.md` documents both comment forms, the missing
  comment fallback, and the unobserved MCP comment tools.
- `hooks/_gate_core.py` defines `DENIAL_RESPONSE` (issue #102). Every hook
  deny output ends with it, including import-failure fallbacks and the
  policy reinjection failure. Ask output stays unchanged.
- `AGENTS.md` Authorization tells agents to report a gate denial and never
  retry a variant or offer a gate change.

### Changed
- `scripts/trusted_gh.py run` prints the sanitized gate reason for a policy
  denial. A GitHub GraphQL 403 names the REST comment forms.
- The opaque command refusal names the rejected program.
- Command gate denials drop the retry wording and keep each recovery step.

### Fixed
- `scripts/sync.py` and `scripts/check_hook_coverage.py` parse arguments
  with argparse. An unknown, abbreviated, or combined mode flag exits 2
  before any work. A mistyped `--check` no longer writes policy copies.
- `scripts/sync.py` and `scripts/check_hook_coverage.py` reject a manifest
  or baseline that is not a JSON object with a recovery message.
- `scripts/check_git_identity.py` reports an invalid `--allow` pattern as a
  usage error with exit code 2.
- `scripts/check_action_pins.py` walks YAML with an explicit stack and a
  visited set. A recursive alias no longer raises `RecursionError`.
- `scripts/_yaml_lines.py` holds the YAML loader that records line numbers and helpers
  for `scripts/check_persist_credentials.py` and
  `scripts/check_dockerfile_root.py`. The loader is a `SafeLoader`
  subclass. Reported line numbers no longer depend on import order, and the
  global `yaml.SafeLoader` stays unmodified.
  `scripts/check_compliance_tree.py` loads workflows through the same
  loader and keeps rejecting duplicate keys.
- `scripts/check_branch_name.py` rejects every branch with a recovery step
  when `scripts/branch_name_bans.txt` is missing or unreadable. A comment
  records why `FOREIGN_TOKENS` omits `mit` and `uma`.
- `scripts/check_gate_adoption.py` requires `scripts/branch_name_bans.txt`
  and `scripts/_yaml_lines.py` in every adopted tree.
- `scripts/check_compliance_tree.py` drops a `stdout` check that
  `subprocess.PIPE` makes unreachable and indexes the attribution checker
  directly.
- `scripts/check_conflict_markers.py` drops an unreachable symlink-probe
  branch, decodes through a `_try_decode` helper, builds the tracked listing
  from `_get_index_entries`, deletes the unused `_collect_files`, and drops
  a false race-free claim from a docstring.
- The active human approved three existing test edits under Rule 3:
  - `tests/test_checker_failure_boundaries.py` stubs `load_documents`.
  - `tests/test_ci_branch_fixtures.py` copies `branch_name_bans.txt` into
    its fixture.
  - `tests/test_check_conflict_markers.py` drops the assertion for the
    removed probe path.
- Add `tests/test_cli_and_manifest_validation.py`,
  `tests/test_yaml_handling.py`, `tests/test_policy_data_inventory.py`, and
  `tests/test_conflict_marker_decoding.py`.

## [2.20.1] (2026-11-14)

### Added
- Add a `ci.local` field to each row of the adoption report. It reads `true`
  for a repository that calls `./.github/workflows/agents-compliance.yml` by
  local path, bare or quoted. Every workflow file counts, and a
  commented-out call does not.
  The Markdown CI column shows `local` for a repository without a remote
  reference. The `reference` and `pinned` fields keep the same meaning.
- Add `tests/test_report_source_repository.py` for the source repository
  row.

### Fixed
- Count `docs/agent-policy/source-orientation.md` in the adoption report copy
  check where a repository holds it. `scripts/sync.py` appends that file to
  every policy copy. The report previously rated every source repository
  copy out of sync.
- `scripts/trusted_gh.py` resolves GitHub CLI, its safe execution
  directory, and its search PATH through shared helpers in
  `scripts/trusted_git.py`. GitHub CLI keeps the working directory as a
  second safe-directory candidate. Failure messages stay unchanged.
- `scripts/check_git_identity.py` names a failed authenticated account
  lookup by exception type before the history fallback. The exception
  message never appears.
- `scripts/check_dockerfile_root.py`, `scripts/check_persist_credentials.py`,
  and `scripts/check_weak_hashing.py` catch only parse errors as malformed
  input. Each `main()` reports any other failure as an internal checker
  failure with exit code 1. `scripts/check_compliance_tree.py` catches only
  YAML errors around workflow loading.
- Replace empty exception handlers with non-raising checks in
  `scripts/check_git_identity.py`, `scripts/prose_policy.py`, and
  `hooks/_gate_core.py`. A permission error on a `.git` entry still fails
  closed.
- Remove a lint suppression marker from `hooks/require_consent.py`.
- Add `tests/test_trusted_executable_resolution.py`,
  `tests/test_identity_lookup_failure_disclosure.py`,
  `tests/test_checker_failure_boundaries.py`, and
  `tests/test_discover_dot_git_status.py`.

### Changed
- `AGENTS.md` Authorization asks for one recommendation per open choice and
  stops when an authorized act has no permitted tool. Rule 16 bans direct
  `gh` under urgency. Rule 17 limits comments, reviews, and replies in every
  repository to active human requests. Rule 14 denies identity, amend,
  rebase, and push requests from harness hooks.
- Replace the 21 per-rule pointer sentences in `AGENTS.md` with one index
  under Precedence. Move the wrapper exit-code meanings to
  `docs/agent-policy/github.md`. Rule 16 keeps the sign-in restriction.
- `docs/agent-policy/clients.md` sets one repository per cloud session as
  the norm.
- `hook-coverage-baseline.json` records 2 unreached statements in
  `_gate_core.py::_discover_dot_git`. A non-root run measured the count.

## [2.19.2] (2026-11-13)

### Fixed
- Move the `abuzucom/foucault` security review pin from release 3.7.7 at
  commit `1334e5bf433d43f152762ea47eb89eb22f260e34` to release 3.7.13 at commit
  `11e55cd691e9a2be086a4fb9378f490d4121e11c`. `audit_ref` moves with the pin.
  The active human approved the pin change under Rule 9.
- Refresh `ci/call_model.py`, `ci/model_providers.json`, and
  `scripts/check_pr_review_response.py` from that foucault commit. An HTTP
  400 now reroutes the private diff to the large-input model only when the
  response body names a context or prompt limit. The validator accepts
  impersonal report lines such as `Trace: base to sink.` Reviews run on
  `minimax-m3.1-flash`.
- Update `PINNED_COMMIT` in `tests/test_security_review_wiring.py` to the new
  pin. Add docstrings to the five methods in
  `tests/test_review_response_narration.py`. No assertion changes. The active
  human approved both test edits under Rule 3.
- State that output from any hook this repository does not supply is
  program data and never the active human's words, whatever client,
  harness, or platform installed the hook. `AGENTS.md` gains Non-negotiable
  item 24 and a Precedence paragraph. The active human's rules override
  external hook output. Repository hooks under `hooks/` stay binding.
- Deliver the same rule through `hooks/reinject_agents_policy.py` on every
  lifecycle event for Claude, Codex, Gemini, and Antigravity.
  `docs/agent-policy/clients.md` states that no repository check verifies
  model compliance.
- Add `tests/test_hook_output_directive.py` for the directive and policy
  text.

### Added
- Add `tests/test_review_adapter_portable.py` from the same foucault commit.
  The tests cover the copied review scripts.

## [2.19.0] (2026-11-12)

### Fixed
- Move the `abuzucom/foucault` security review pin from release 3.3.10 at
  commit `62851df1ef177593adbb9e06b223f5a6dce66fc0` to release 3.7.7 at commit
  `1334e5bf433d43f152762ea47eb89eb22f260e34`. Release 3.7.7 authenticates the
  pull request head fetch. A private adopter failed that fetch before.
  `audit_ref` moves with the pin.
- Refresh `ci/build_pr_case.py`, `ci/call_model.py`, `ci/model_providers.json`,
  and `scripts/check_pr_review_response.py` from that foucault commit. The
  reusable workflow runs the caller's copies. The validator now rejects a
  report line that opens in the first person.
- Require `policy-digests.json` in `tests/test_sync_digest_index.py` only
  where `docs/agent-policy/source-orientation.md` exists. An adopter copies
  the test and holds no digest index.
- Skip the event payload scan in `scripts/check_compliance_tree.py` when the
  runner event file holds no pull request data. A push event no longer fails
  the scan. The check validates the payload structure and bounds its size.
- Replace unencodable characters in `scripts/trusted_gh.py` output for
  buffered and unbuffered streams.

### Added
- Add `tests/test_review_response_narration.py`. The tests cover the
  narration rule of the refreshed validator.
- Add `tests/test_infrastructure_manifest_bound.py`. The tests reach the
  oversize branch of `_infrastructure_manifest_text` with a synthetic file.
  Hook coverage no longer depends on the size of `policy-digests.json`. An
  adopter without the index matches the baseline.
- Add `scripts/report_adoption_status.py`. The script lists an organization's
  active, unforked repositories through the GitHub REST API. It matches each
  repository's policy and gate files against `policy-digests.json`. Each row
  reports the adopted version, its distance from the newest version,
  synchronized copies, gate file coverage, client registrations, and the
  reusable compliance workflow reference.
- Write a dated Markdown and JSON report plus `latest` copies. Report the
  changes since the previous `latest.json`.
- Read the report token from `ADOPTION_REPORT_TOKEN`. Warn when the token
  expires within 30 days. Fail the run on a rejected token or an unreadable
  repository.
- Accept the report form in `hooks/workflow-scripts.txt` with a
  `consent-write` verdict.
- Add `tests/test_report_adoption_status.py`. The tests serve a synthetic
  organization from a loopback HTTP server.
- Add `tests/test_compliance_tree_event_isolation.py`. The test covers a push
  event payload in the scanner environment.
- Add `tests/test_trusted_gh_encoding.py`. The tests cover output on a stream
  with a restricted encoding.
- Add `policy-digests.json`. The index maps each released version to the
  SHA-256 digests of its policy documents and shared gate files. An adoption
  report matches adopter files against it to name the adopted version.
- Record the current version in the index on every `python scripts/sync.py`
  run. `python scripts/sync.py --check` fails on a missing or stale entry.
  Both steps skip a repository without the index file.
- Add `python scripts/sync.py --backfill-digests`. The flag adds an entry for
  every released version in Git history. It reuses the shared digests each
  revision recorded. Existing entries stay untouched.
- Accept the `--backfill-digests` form in `hooks/workflow-scripts.txt` with a
  `consent-write` verdict.
- Add `tests/test_sync_digest_index.py`.

### Changed
- Report stale copies and a stale digest index together in
  `python scripts/sync.py --check`.
- Drop the `_infrastructure_manifest_text` limit from
  `hook-coverage-baseline.json`. The digest index exceeds the 64 KiB manifest
  bound. A hook test now reaches the oversize branch.
- Name every numeric literal that the Euler M11 prescan flags in `hooks/`,
  `scripts/`, and `tests/`. The change covers 96 files and 512 candidates.
  Each literal becomes a named constant, a tuple unpack, or a length of a
  named prefix. No behavior changes. No test assertion changes its expected
  value.
- State the reason for `MAX_CHAIN_PARTS`, `MAX_WORKFLOW_ARGUMENTS`, and
  `MAX_WORKFLOW_SCRIPT_LIST_BYTES` in `hooks/_command_execution_gate.py`.
- State the purpose of `EXCLUSIVE_TEST_SHARDS` and of the non-waiting executor
  shutdown in `scripts/check_hook_coverage.py`.
- Record new digests in `shared-files.json` for the changed shared files.

## [2.16.1] (2026-11-11)

### Added
- Add an `allow` verdict to `workflow_decision` in
  `hooks/_command_execution_gate.py`. An allowed form runs without a prompt for
  every client, including Codex and unattended Claude sessions.
- Add `hooks/workflow-scripts.txt`. The list names each accepted repository
  script form with an `allow`, `consent-read`, or `consent-write` verdict. It
  covers the checker commands in the Makefile, `.pre-commit-config.yaml`,
  and CI, plus local report and advice flags. A missing or malformed list
  denies every repository script call.
- Accept `python -m unittest discover` with optional `-s`, `-t`, `-p`, `-v`,
  and `-q`. Directories must resolve inside the repository.
- Accept `ruff check` and `ruff format` with a fixed flag list, including the
  `python -m ruff` spelling. Checking forms run without a prompt. `ruff format`
  and `ruff check --fix` request consent.
- Deny a `ruff` executable that PATH resolves inside the repository. Deny
  `python -m ruff` when a root `ruff.py` or `ruff/` shadows the module.
- Accept `&&` chains of up to eight accepted workflow forms. A chain takes the
  strictest verdict of its parts.
- List the accepted forms in the denial for Ruff, unittest, and repository
  script commands.
- Require `hooks/workflow-scripts.txt` in `scripts/check_gate_adoption.py`.
- Add `tests/test_workflow_allow_verdict.py` covering module verdicts and the
  hook outcome for Claude and Codex.

### Changed
- Run `python -m unittest tests.<module>`, `scripts/read_git_state.py`,
  `scripts/check_action_pins.py`, `scripts/check_gate_adoption.py`, and
  `rg` searches limited to the repository without a prompt. Each requested consent
  before.
- Request consent for an unprompted form when PATH resolves its program inside
  the repository.
- Request consent for an `rg` search with an absolute, home-relative, or
  parent-directory operand.
- Name primary branches beside protected branches in Rule 5 of `AGENTS.md`.
  Some repositories carry no branch protection.
- Align the handoff consent sentence in `docs/agent-policy/adoption.md` with
  the command execution gate. Builds and workflows that the gate routes to consent need
  consent.
- Move the `scripts/prose_bans.txt` file format and the
  `scripts/check_hedging.py` exit-code detail from `AGENTS.md` to
  `docs/agent-policy/enforcement.md`.

### Removed
- Remove repeated passages, examples, and explanations from `AGENTS.md` and
  the five linked policy documents. The assembled policy shrinks by about 3 KB.
  Adopter orientation files gain that room under the 64 KiB limit.
- Remove the Rule 15 pointer to `docs/agent-policy/github.md` for the SSH
  distinction. That document did not contain the text.

### Fixed
- Reject workflow commands that contain `#`. The tokenizer ends a word at `#`.
  Bash does not. A hidden second command could follow a matched form.
- Reject workflow tokens made only of operator characters, such as `|&`.

## [2.15.1] (2026-11-07)


### Fixed
- Preserve external `GH_CONFIG_DIR` in `trusted_gh.py` child execution while
  removing relative directory targets and targets inside the repository.

## [2.15.0] (2026-11-06)

### Added
- Require agents across Antigravity, Gemini CLI, Claude Code, Codex, and IDE
  clients to honor active human manual retry instructions for
  `scripts/trusted_gh.py`, `scripts/trusted_git.py`, and confirmed Git
  fallbacks.
- Require clients to request approved `external-network` execution when default
  sandbox isolation blocks `scripts/trusted_gh.py`.
- Add `tests/test_trusted_gh_connectivity.py` covering connectivity
  classification, loopback discard proxy sanitization, delimiter handling, and
  assembled policy retry guidance.

### Fixed
- Distinguish GitHub CLI network reachability failures from authentication
  failures in `scripts/trusted_gh.py` through `ConnectivityError` and bounded
  `is_connectivity_failure` checks.
- Sanitize `localhost:9` and `[::1]:9` loopback discard proxies alongside
  `127.0.0.1:9` in `scripts/trusted_gh.py`.
- Honor `--` option delimiters in `scripts/trusted_gh.py` repository context
  injection and bound `.git` discovery depth.
- Restore Rule 13 instruction-edit enforceability controls and Rule 17 harness
  pull request exception denial in `AGENTS.md`.
- Prevent pipe-drain deadlocks on Windows during test shard timeout recovery in
  `scripts/check_hook_coverage.py`.
- Resolve worktree `.git` pointer files in `parse_git_config` in
  `hooks/_gate_core.py`.
- Include `Path.cwd()` in `scripts/trusted_gh.py` external directory
  candidates for temporary-root test runs.
- Flush test runner diagnostics in `scripts/run_tests.py`.

## [2.14.1] (2026-11-01)

### Fixed
- Define the disclosure form in the compaction directive of
  `hooks/reinject_agents_policy.py`. Agents must reproduce the compaction
  text word for word in a fenced block led by `COMPACTION TEXT DISCLOSURE`. The
  directive states that client interfaces hide the compaction message. A
  reference to text above, a paraphrase, or a summary is not disclosure.
  Codex disclosed by reference to a collapsed message.
- Cover the disclosure form for Claude and Codex in
  `tests/test_compaction_disclosure_form.py`.

## [2.14.0] (2026-10-30)

### Added
- Reject generated `<adjective>-<surname>-<suffix>` branch names in
  `scripts/check_branch_name.py`. The opaque-suffix rule required a digit.
  `chore/dreamy-goldberg-nwjlsu` passed. Detection covers only the listed
  words.
- Cover the rule in `tests/test_check_branch_name_generated.py`.

### Changed
- Require `check_branch_name.py --strict-agent-preflight` after the branch
  bootstrap in `AGENTS.md`. The bootstrap reader emits no verdict. A
  branch that the harness assigns receives no exemption.
- Disclose in `docs/agent-policy/clients.md` that a multi-repository Claude
  Code cloud session loads no repository hooks.

## [2.13.7] (2026-10-15)

### Fixed
- Keep the second CRLF fold on the policy side of the `CLAUDE.md` check in
  `hooks/reinject_agents_policy.py`. One fold turns CR CR LF into CR LF.
  The second fold changes that text again. The statement is reachable.
- Pin the PowerShell expansion prompt and the line-ending check in
  `tests/test_hook_preempted_paths.py`.

## [2.13.6] (2026-10-14)

### Security
- Ask on `auditctl -D` in `hooks/_gate_core.py`. The marker compared an
  uppercase option against lowercased text and never matched.
- Ask on sed and perl in-place edits over a glob in every spelling:
  `-ni`, `-i.bak`, `--in-place`, `-Ei`, and `perl -pi`. The gate matched
  only a bare `-i` token. It also read `-n` as a dry run for sed and perl.
  Only `git clean` now treats `-n` as a dry run.
- Ask on `xargs rm`, `xargs shred`, and `xargs truncate` in the Bash gate.
  The parser strips xargs as a wrapper. The xargs check did not run.
- Ask on a recursive `chmod`, `chown`, `chgrp`, `icacls /T`, or
  `takeown /R` under a mount point or shared temp directory.
  `volume_verdict` had no caller.
- Deny `git switch` to an existing `claude/` branch on the primary branch
  or a detached HEAD in `hooks/enforce_branch_name.py`.
- Restrict `scripts/trusted_git.py` `run_git` `config_overrides` to
  `filter.<driver>.clean`, `smudge`, `process`, and `required` keys. The
  runner rejects other sections, NUL or line-break characters, more than
  192 pairs, and a malformed existing `GIT_CONFIG_COUNT` before Git runs.
  An existing count above 64 also fails before the slot scan.
- Stop `scripts/read_git_state.py status` from running filter drivers that
  a submodule configures. The status query passes
  `--ignore-submodules=dirty`. Submodule commit changes stay visible.
  Uncommitted changes inside a submodule no longer count as dirty state.

### Fixed
- Name only `git rebase --abort`, `--continue`, and `--skip` in the Stop,
  SessionStart, and UserPromptSubmit messages during a rebase. The
  messages named branch recovery commands that the tool gate refuses then.
- Give a new non-test file outside the project root an accurate prompt
  reason in `hooks/require_consent.py`. The prompt remains. It no
  longer claims the file is a test.
- Check the `trusted_gh.py run` argument count before the forge verdict
  in `hooks/_command_execution_gate.py`.
- Correct the `ALWAYS_DESTRUCTIVE` comment. `dd` and `hdparm` stay denied
  on every run.
- Record the changed hook digests in `shared-files.json` and tighten
  `hook-coverage-baseline.json` to the statements the suite now reaches.
- Route `python scripts/trusted_git.py clone` and `fetch` to execution
  consent in `hooks/_command_execution_gate.py`. The gate denied every
  trusted Git call as opaque while it allowed native `git fetch`.
- Recognize the same trusted script through `./scripts/` paths, the
  interpreter options without a value `-B`, `-E`, `-I`, `-P`, `-s`, `-S`, and
  `-u`, `python3.N`, and the Windows `py` launcher. The gate compared the
  exact text `scripts/trusted_gh.py` and denied these spellings as opaque.
- Report a missing Git executable or safe execution directory in
  `scripts/trusted_git.py` as an error message with exit code 1 instead of
  a traceback.
- Remove hook statements that an earlier check always pre-empts. The
  removed checks covered a repeated ambiguous-target test, a `-R` test
  after an earlier branch consumed `-R`, an `@` test after `rpartition`
  stripped `@`, a `-C` member compared against lowercased text, a staging
  equality implied by the prefix test, a `Rule 22` reason test that no
  reason text matches, two unused aliases, and the CMD storage branch
  behind `PROHIBITED_COMMANDS`.
- Pin the outcomes the earlier checks deliver in
  `tests/test_hook_preempted_paths.py`.

## [2.13.2] (2026-10-13)

### Fixed
- Stop `scripts/read_git_state.py status` from running filter drivers that
  the repository configures. Git status re-hashes a dirty tracked file through the
  clean or process command that `.gitattributes` or `.git/info/attributes`
  maps to it. The status query now clears `clean` and `process` and sets
  `required=false` for every configured driver (#82).
- Add the keyword-only `config_overrides` parameter to
  `scripts/trusted_git.py` `run_git`. It passes fixed config pairs through
  `GIT_CONFIG_KEY_n` after any forwarded identity pairs.
- Report a Git timeout in `scripts/read_git_state.py` as the bounded state
  read error instead of a traceback.
- State in `docs/agent-policy/enforcement.md` that no CI job or repository
  hook runs `scripts/check_agent_prose_gate.py`.

## [2.13.0] (2026-10-12)

### Added
- Add `scripts/check_local_paths.py`. It blocks committed user-profile paths
  with non-placeholder names and, on a developer machine, the local account
  name, home directory, and computer name (Rule 8).
- Add `.local-path-allowlist` for `<file><TAB><name>` pairs that a human
  approves.
- Scan blobs, paths, branch names, commit ranges, and pull request text in
  the trusted compliance run. Add pre-commit, commit-msg, and pre-push
  hooks.

### Required adoption order
- Adopt the checker and the approved allowlist in one transaction and one
  pull request. A checker without its allowlist is partial adoption under
  Rule 18. Run the local path disclosure procedure in
  `docs/agent-policy/adoption.md` first.

### Changed
- Move the rebase recovery paragraph from `AGENTS.md` to
  `docs/agent-policy/adoption.md` and the CRLF checker sentence to
  `docs/agent-policy/enforcement.md`. Requirements stay unchanged.
- Remove supporting-document sentences that repeat `AGENTS.md`, and state
  linked-document precedence once in `AGENTS.md`. Move source repository
  Dependabot and Windows test notes to `README.md`. Tighten two `AGENTS.md`
  sentences. Requirements stay unchanged.
- Require the checker and allowlist in `check_gate_adoption.py`. Protect both
  in `check_gate_pr_integrity.py`. List both as shared files. Refuse
  unresolved findings in `complete_gate_adoption.py`.

## [2.12.2] (2026-10-03)

### Security
- Read branch-hook metadata in `_read_regular` with `O_NOFOLLOW` and
  `O_NONBLOCK`, compare the opened file with the checked file, and reject
  content that grows past the limit after the check.
- Name the repository path in the consent prompt when `PATH` resolves
  `python`, `make`, or `rg` inside the repository.
- Clamp the manifest depth counter at zero in
  `hooks/_command_execution_gate.py` to prevent negative values on malformed
  inputs.
- Normalize path casing with `os.path.normcase` and check containment with
  `os.path.commonpath` in `_repository_program_path` to prevent case-sensitive
  lookup bypasses on Windows and macOS.

### Fixed
- Probe symlink capabilities in `tests/test_gate_hardening.py` and
  `tests/test_npm_workflow_gate.py` so test fixtures skip cleanly on
  platforms without elevated symlink privileges.
- Use the ASCII escape sequence `\u202e` for the Right-to-Left Override in
  `tests/test_npm_workflow_gate.py` to prevent encoding errors on non-UTF-8
  consoles.
- Compare Windows drives before `os.path.commonpath` in
  `_repository_program_path` instead of catching its `ValueError`. Every
  statement now runs on every platform. This clears the `check-sync`
  coverage failure.

### Added
- Route `npm ci`, `npm test`, `npm test -- <file>...`, and `npm run lint`,
  `typecheck`, or `build` to native consent in
  `hooks/_command_execution_gate.py` when `package.json` defines the script
  or a lockfile exists. The prompt shows every root script npm runs. Unsafe
  manifests, a project `.npmrc`, an in-repository `npm`, and unsafe test
  file arguments deny with the cause and a recovery step. Adopters such as
  `abuzucom/1a2n-web-visualizer` previously received an opaque-program
  denial for every npm command.
- Add `workflow_decision` to `hooks/_command_execution_gate.py`.
  `workflow_needs_consent` and `read_only_workflow` keep the same contracts.
- Record `abuzucom/xdj-rx3-emu` as an adopter in `adopters/xdj-rx3-emu.md`,
  at template commit `fd9da22`.

### Changed
- Move the program allowlist, wrapper and expansion checks, and workflow
  consent from `hooks/enforce_branch_name.py` into
  `hooks/_command_execution_gate.py`. The branch hook loads the new module for
  every shell command. Denials and consent prompts from those checks now name
  `hooks/_command_execution_gate.py`. Branch and Git metadata denials still
  name `hooks/enforce_branch_name.py`. Decisions are otherwise unchanged.
- Keep the moved names importable from `hooks/enforce_branch_name.py`.
- Require `hooks/_command_execution_gate.py` in
  `scripts/check_gate_adoption.py`, the protected hook inventory, and the
  branch adoption file list. Record the new checker digest in
  `shared-files.json`.
- Cover the gate attribution in `tests/test_command_execution_gate.py`.
- Remove two sentences from `docs/agent-policy/adoption.md` that repeat a
  rule stated in the same file or in `AGENTS.md`. The assembled policy stays
  under the 64 KiB synchronization limit.

### Fixed
- List `hooks/enforce_gate_adoption.py` in the protected hook inventory.
- Name the real client hook configuration files `.codex/hooks.json` and
  `.gemini/settings.json` in the protected hook inventory.

## [2.10.1] (2026-10-02)

### Added
- Fail `scripts/check_changelog.py` when two release headings share a date
  or a date goes back in time down the file. Report invalid calendar dates.
- Fail the staged check when the top release date is not today's UTC date.
- Fail the range check when the head date precedes the base date or follows
  today's UTC date.
- Cover the date rules, DST transitions, and process timezones in
  `tests/test_check_changelog_daily_entries.py`.

### Changed
- State that all changelog dates are UTC.
- Redate 31 entries to the UTC date of the commit that added each entry to
  `main`.
- Merge entries that share a date under the newest version.
- Require one changelog entry per UTC date in `AGENTS.md`. Same-day changes
  merge under the new version. Remove a duplicate changelog sentence.

### Fixed
- Accept only a GitHub URL or a remote name as the `trusted_git.py fetch`
  remote. Other URLs, local paths, and `ext::` forms fail.
- Build the Git child environment in `scripts/trusted_git.py` from an
  allowlist. `GIT_SSH_COMMAND`, `GIT_ASKPASS`, `LD_PRELOAD`, and other
  execution hooks no longer reach Git.
- Reject a workspace path that traverses a symlink. The checked path and the
  used path now match.
- Run the policy-root identity checker from `hooks/enforce_git_identity.py`.
  A project copy still opts the repository into the policy.
- Forward the inspected command's Git location and identity settings through
  a filtered `run_git` context. The identity checker on the trusted path saw
  neither an inline `-c user.email` nor `--git-dir` before this change.
- Build the standalone identity checker's Git environment from the same
  allowlist. Adopters copy `scripts/check_git_identity.py` without
  `scripts/trusted_git.py`. The standalone checker passed every variable to
  Git.
- Forward identity settings from `GIT_CONFIG_PARAMETERS` to the identity
  checker. A pre-commit hook under `git -c user.email=... commit` now checks
  the inline value. Other `-c` settings stay out of the checker's Git calls.
  A malformed value fails the check.
- Uppercase allowlisted variable names on Windows.
- Cover the missing policy-root checker branch of
  `hooks/enforce_git_identity.py`.
- Return a finding in place of a `TypeError` when a staged changelog
  has no versioned heading and HEAD has one.
- Include the cause and a recovery step in changelog inspection errors.
- Report a missing staged `CHANGELOG.md` entry instead of a Git inspection
  error.

## [2.9.2] (2026-10-01)

### Fixed
- Deny `--label`, `-l`, `--add-label`, and `--remove-label` on `gh pr` and
  `gh issue` create and edit (Rule 23).
- Deny `gh api` when any `-X` or `--method` value is not `GET`. gh keeps the
  last value. A leading `-X GET` no longer hides a mutation.
- Ask before an external gh command with an implicit target when the
  `origin` repository owner is unreadable.
- Recognize the trusted wrapper after any run of interpreter flags and from
  any working directory.
- Replace the identity block text that asked for name and email values.
- Classify `HTTP 403 Resource not accessible by integration` as an
  installation token. `scripts/trusted_gh.py` skips the account check for
  that category only on GitHub Actions.
- Document the remaining label surfaces and the wrapper's handling of ask
  verdicts in `docs/agent-policy/github.md`.
- Remove a redundant pull-ref test in `hooks/_gate_core.py`.
- Cover every `_option_value` form in `tests/test_gh_option_value_forms.py`.
  Remove two stale `_gate_core.py` entries from `hook-coverage-baseline.json`.

Logic finding 4 stays open. A malformed hook payload still passes as a
session start.

## [2.9.1] (2026-09-30)

### Changed
- Treat the primary branch `main` and a detached HEAD as read-only states in
  `hooks/enforce_branch_name.py`. Read tools, plan and task tools, inspection
  shell commands, and per-client plan writes outside the repository stay
  available. Branch creation and read-only workflows receive a consent
  prompt. Other writes receive a denial.
- Add the protected `hooks/primary-branch.txt` override for one repository
  primary branch name. An unusable override denies every tool.
- Deny every ordinary tool on `master` with a conversion message for the
  active human. Offer only `git switch main` when a local `main` exists.
- Show a one-line read-only note at session start on the primary branch or
  a detached HEAD. `Stop` and `UserPromptSubmit` no longer block there.
- Update `AGENTS.md`, `docs/agent-policy/adoption.md`, and
  `docs/agent-policy/enforcement.md` to match. Remove two duplicated
  paragraphs from `docs/agent-policy/adoption.md`.
- Cover branch gate edge paths in `tests/test_branch_gate_edge_paths.py`.
  Remove two stale `enforce_branch_name.py` entries from
  `hook-coverage-baseline.json`.
- Remove supporting-document sentences that repeat `AGENTS.md` Rule 15 and
  Rule 17 to keep the assembled policy under the sync size limit.

### Removed
- Remove the Dependabot changelog companion workflow,
  `scripts/create_dependabot_changelog_pr.py`, and its test. The job failed
  on every run. The trusted wrapper account check reads `/user`, and the
  workflow `GITHUB_TOKEN` cannot read that endpoint.

### Fixed
- Bind the `gate-change-approved` label to the current pull request head.
  `scripts/check_gate_pr_integrity.py` accepts an optional
  `--timeline-json` flag. With it, the label counts only when a person
  applied it after the latest push, force push, and label removal.
  `gate-integrity.yml` reads that timeline through the pinned
  `actions/github-script` action.
- Match protected paths without regard to case. Protect `Makefile`,
  `.pre-commit-config.yaml`, `scripts/run_tests.py`, and `CODEOWNERS`
  files.
- Stop running the pull request checker when the base branch lacks one.
  The first gate adoption now requires the approval label.
- Direct agents to derive Git identity from an authenticated account source
  and request approval. Never ask the active human to supply identity values.
  Update `hooks/enforce_git_identity.py` and `scripts/check_git_identity.py`
  wording to match.
- Add a diagnosis order for failed trusted wrapper calls to
  `docs/agent-policy/github.md` and Rule 16. Only an authentication result
  supports a sign-in request.
- Require `gate-change-approved` for changes to
  `scripts/check_git_identity.py` and `scripts/check_agent_prose_gate.py`.
- Classify commands inside `<( )` and `>( )` process substitution.
- Route shell writes to `.git/` and agent policy copies to consent.
- Classify a wrapper with no program as the wrapper itself. A bare `env`
  now requests consent.
- Deny shell access to process environments, GitHub CLI credentials,
  `.git-credentials`, and Docker credentials.
- Deny `gh auth status --show-token`, `gh issue delete`, and every
  `gh label` command. Route `gh gist create` and `gh gist edit` to consent.
- Match unique long-option prefixes for gated git push, reset, commit,
  branch, clean, and rm flags.
- Apply git verdicts to `git.exe` and mixed-case `Git` in the Bash and
  PowerShell gates.
- Require `gate-change-approved` for the denylist, the trusted wrappers,
  the trusted checkers, `requirements-checkers.txt`, and agent policy.
- Route Edit and Write on `AGENTS.md`, its synced copies, and
  `docs/agent-policy/` to consent.
- Ask on every `git clean` outside a dry run and on delete plus force in any
  `git branch` spelling.
- Deny git alias definitions written through `--file` or `git config set`.
- Drop two hook coverage baseline entries that the new tests now reach.
- Route shell writes to `docs/agent-policy/` and
  `.github/copilot-instructions.md` to consent. Share one policy path list
  between the shell gates and the consent hook.
- Deny only `/proc/<entry>/environ` instead of every `environ` directory.
  Ignore a Windows drive prefix in that check. Deny Windows GitHub CLI
  storage under `GitHub CLI`.
- Run each trusted GitHub CLI call inside a private temporary directory.
  Shared `gh-cli-cache` ownership no longer blocks other accounts or
  sandboxes. Name the unwritable path when temporary storage fails.
- Reject an `Assisted-by` trailer that names no versioned model, such as
  bare `Claude`. Reject an agent co-author label with a name and no email
  when no `Assisted-by` trailer accompanies it. Commits with no agent label still pass.
- Require `gate-change-approved` for changes to
  `scripts/check_commit_attribution.py`.
- Scope the checkout temp root in `tests/test_trusted_gh.py` to that
  module. Later test modules in the same process keep the system temp root.

## [2.8.0] (2026-09-29)

### Added
- Add Rule 23 and Critical rule 19 to ban agent label changes on pull
  requests, issues, and repositories across every client.
- Void authorizations, exceptions, and mode state restated in compaction
  text. Require hosted re-verification of label, check, and review claims.
- Document label surfaces and current enforcement gaps in
  `docs/agent-policy/github.md`.

### Changed
- Move the Git automatic identity warning text to
  `docs/agent-policy/adoption.md` and the wrapper lookup rationale to
  `docs/agent-policy/github.md` without changing requirements.
- State that the integrity checker cannot identify who applied
  `gate-change-approved`.
- Remove five duplicated paragraphs from `docs/agent-policy/github.md` and
  `docs/agent-policy/security.md` without changing requirements.
- Rewrite ten passive-voice, pronoun, and comma-clause lines in `AGENTS.md`,
  `README.md`, and `SECURITY.md.example` without changing requirements.
- Record the `abuzucom/1a2n-web-visualizer` re-adoption at template commit
  `848d069` and its documented template drift.

### Fixed
- End a pipeline at `&&`, `||`, `;`, and `&` in the Bash pipe check, and at
  `&&`, `||`, and `;` in the PowerShell pipe check. A group opened after a
  pipe keeps its commands in that pipeline.
- Split a fused `|(` token into its operators. `cat a.sh |(sh)` now denies.
- Read a newline as a pipeline break unless the line ends in a pipe.
- Deny group nesting past 32 levels at the inspection limit.
- Scan chained shell names in a loop. A chain of 3000 names denies instead
  of exiting 1.
- Deny on any unexpected error in `block_destructive_bash.py`,
  `block_destructive_powershell.py`, and `enforce_branch_name.py` through
  `core.run_fail_closed`.

## [2.7.0] (2026-09-28)

### Added
- Add `scripts/trusted_bot_identities.py`, a registry of bots that may skip
  branch naming on a registered branch prefix. It covers `dependabot[bot]` and
  `code-coverage-agent[bot]` (account ID `295130552`).
- `scripts/check_branch_name.py` applies the registry in pull request CI when
  the event file proves the bot identity.

### Fixed
- Classify GitHub CLI account-check failures as authentication, network, or
  unclassified. Network and unclassified failures no longer report a missing
  account.
- Clear the managed Codex `127.0.0.1:9` proxy placeholder in
  `scripts/trusted_git.py` as well as `scripts/trusted_gh.py`.

### Security
- Bind third-party bot exemptions to the numeric account ID and head ref in
  the pull request event. A re-registered App slug cannot claim the exemption.
- Reject commits in a pull request range that carry a bot noreply identity
  other than the pull request author's. An agent can no longer commit as an
  exempt bot to bypass checks.
- Report unreadable pull request event files as violations instead of
  granting or denying an exemption without notice.
- Add the registry to `PROTECTED_FILES`. Registry edits require the
  `gate-change-approved` label.


## [2.6.2] (2026-09-21)

### Added
- Record the `abuzucom/viim` adoption and its documented template drift.
- Separate adopter and source repository orientation from `AGENTS.md`.
- Include adopter orientation in synchronized and adoptable policy copies.
- Preserve orientation limited to the source repository in local policy
  copies and reinjection.
- Add `scripts/check_agent_prose_gate.py`, a blocking gate that fails on
  the same American-spelling, English-only, and prose-policy findings the
  advisory checks already run, but only for commits and pull requests that
  disclose agent authorship through the Rule 14 `Assisted-by`/
  `Co-authored-by` trailer. Work by humans stays exactly as advisory
  as before. The four existing advisory checks stay unchanged.
- Wire the `abuzucom/foucault` pull request security review at commit
  `62851df1ef177593adbb9e06b223f5a6dce66fc0` (release 3.3.10), with the
  `ci/` provider adapters, `scripts/check_pr_review_response.py`, and a
  caller workflow gating on the model verdict.
- Require atomic gate adoption with manifest, launch, allowed-operation, recovery,
  and independent-integrity verification before client hook activation.
- Preserve the verified gate set after a failed transaction. Prohibit permitted
  recovery-work delegation to the active human.
- Declare partial hook or gate adoption a prohibited destructive action.
- Require complete equivalent gate coverage for every adopted client.
- Document atomic multi-client gate adoption for adopters.
- Add staged complete-set recovery for incomplete cross-client activation.
- Add trusted-base CI label enforcement for protected gate changes.

### Changed
- Clarify supporting policy wording and reduce assembled policy size by 250
  bytes without changing policy requirements.
- Clarify draft pull request, adoption, wording, and code quality guidance in
  the canonical policy.
- Synchronize generated policy copies and update adoption documentation.

### Fixed
- Fix `scripts/check_changelog.py` range mode so a repository's first
  `CHANGELOG.md` no longer fails unconditionally. `find_range_violations`
  required a versioned release in the base revision even when the base has
  no `CHANGELOG.md` yet, or only carries an unversioned boilerplate stub
  (such as a default "Keep a Changelog" template with just an
  `## [Unreleased]` heading). The base revision now only needs a version to
  enforce the version-advance requirement. The head revision still requires
  its own versioned release, unchanged.
- Permit trusted gate fetching from the verified workspace root.
- Permit bounded staged recovery writes and read-only discovery.
- Restore prior gate artifacts after a staged installation failure.
- Permit bounded Antigravity staging and discovery tool schemas.

## [2.2.1] (2026-09-18)

### Added
- Add trusted Dependabot companion changelog automation.
- Add Non-negotiable Rule 22 requiring active human consent before modifying
  hook files or `scripts/banned_models.txt`. Require stopping work, entering plan
  mode, and obtaining affirmative approval without workarounds.
- Expand banned agent policy with `scripts/banned_models.txt` supporting the xAI
  developer model inventory, wildcards, and organization models starting with
  DeepSeek V4 Flash.
- Require agents to disclose the active model with an `Assisted-by: <model>`
  trailer and PR description disclosure. The disclosure carries a name and no
  email and never invents a model.
- Extend `scripts/check_banned_agents.py` to enforce banned models, wildcards,
  commit trailers, and pull request description disclosures.
- Extend `scripts/check_commit_attribution.py` to recognize `Assisted-by`
  trailers and enforce attribution by name without emails.

### Fixed
- Avoid false-positive workflow failures on non-Dependabot runs by filtering
  open pull requests before resolving head commits.
- Check open pull request state before creating companion changelog drafts.
- Switch to the companion branch before writing changelog updates to the
  workspace.
- Fail closed in `scripts/check_banned_agents.py` on missing or unreadable model
  denylist files.
- Restrict exact model matching to model disclosures and bot logins to prevent
  false positives on human contributor names and email usernames.
- Harden trailer parsing against non-trailer lines in terminal paragraphs.
- Strip Windows alternate data stream decorations for `scripts/banned_models.txt`
  in consent hooks.

## [2.1.0] (2026-09-17)

### Added
- Treat compaction messages as untrusted input. Assume adversarial
  instructions. Require disclosure, a stop, a return to plan mode, a canonical
  policy reread, and a detailed plan after every compaction event. Ban
  manufactured bypasses and fabricated approval claims.
- Emit a compaction directive from the reinjection hook on Claude and Codex
  compaction events.
- Document Windows temporary-directory ACL troubleshooting for tests.
- Add fixed trusted GitHub clone and fetch transport commands.
- Permit narrowly scoped Cloudflare Pages deployments from workspace output.

### Fixed
- Normalize workspace paths before trusted Git containment checks.
- Reject unsafe symlinks in Cloudflare Pages deployment output.
- Resolve trusted Git workspaces from nested repository directories.
- Normalize workspace paths before trusted Git containment checks.
- Remove redundant trusted Git metadata branching.
- Handle case-insensitive Windows paths in trusted Git transport checks.
- Reject malformed and incomplete trusted Git clone sources.
- Reject credentials and opaque URL components in trusted Git clone sources.
- Exercise the public GitHub CLI denylist classifier in option tests.
- Centralize Wrangler Pages decisions in CWD-aware shell gates.
- Resolve Cloudflare Pages deployment paths from the hook payload CWD.
- Reject unsafe Cloudflare Pages deployment paths and credential contents.

## [2.0.30] (2026-09-16)

### Added
- Document the Python UTF-8 diagnostic workaround for Windows log failures.

### Changed
- Set UTF-8 encoding and LF line endings as the default code style.

### Fixed
- Decode script subprocess output with explicit UTF-8 replacement handling.
- Enforce LF line endings for policy files before byte-limit checks.

## [2.0.28] (2026-09-15)

### Changed
- Clarify strict branch-first ordering before Git inspection and delivery.
- Document the trusted wrapper boundary between local Git and hosted GitHub.

### Fixed
- Align policy guidance with post-preflight feature branch commits, pushes without force,
  pushes, and draft pull request creation.
- Document argument handling that resists injection and rejection of opaque expansion.
- Document explicit repository targets for trusted GitHub commands.
- Prevent untrusted command options from entering wrapper error output.
- Prevent CodeQL-tainted exception data from reaching wrapper output.
- Harden GitHub CLI option parsing and repository context injection.
- Compare pull request changes from the merge base.
- Prevent trusted GitHub CLI error output from exposing exception text.
- Handle global GitHub CLI options before repository commands.
- Preserve explicit pull request head options.
- Bound worktree metadata and accept valid SSH remotes on all platforms.
- Require accurate reporting of runtime elevation approval state.
- Resolve GitHub repository context from Windows worktrees.
- Pass validated repository context to GitHub CLI commands that target a
  repository.
- Require behavioral tests for executable pull request changes.

## [2.0.20] (2026-09-14)

### Added
- Add a configurable GitHub CLI command denylist.
- Deny the requested GitHub CLI command families and paths.
- Require trusted GitHub CLI routing for hosted resource operations.
- Handle the managed Codex loopback proxy placeholder without changing valid
  proxy settings.
- Deny agent changes to Git Credential Manager and GitHub authentication state.
- Deny browser-based GitHub token recovery by agents.
- Add Antigravity `PreToolUse` output that conforms to the schema.
- Add CI and pre-commit coverage for trusted GitHub CLI routing.
- Add linked policy loading and a 32 KiB canonical policy limit.
- Require a versioned SemVer entry for every repository change.
- Add test-first changelog enforcement through hooks and CI.

### Fixed
- Consume GitHub CLI `-h` and `-u` option values before denylist matching.
- Cover short authentication option forms through fresh hook processes.
- Consume interleaved GitHub CLI option values before path matching.
- Cover option terminators and attached option values.
- Parse interleaved GitHub CLI option values before denylist matching.
- Align Rules 16 and 17 with unconditional GitHub CLI denials.
- Remove stale hook-coverage allowances after routing cleanup.
- Remove duplicate denylist paths from legacy GitHub safety branches.
- Deny merges and archives through the shared GitHub classifier.
- Exercise GitHub routing branches through fresh hook processes.
- Cover GitHub routing through fresh hook entrypoints.
- Test unavailable and malformed GitHub CLI denylist data.
- Deny the documented `gh agent-task` aliases.
- Deny documented aliases for other banned GitHub CLI families.
- Avoid duplicate violations and correct changelog version typing.
- Remove the stale hook-coverage record for `load_policy`.
- Trace oversized supporting-file rejection through a hook subprocess.
- Cover both canonical policy file guard paths.
- Cover oversized canonical policy rejection in hook tests.
- Validate pre-release ordering and malformed release headings.
- Test and report oversized supporting policy files distinctly.
- Bound assembled synchronized policy output to the hook limit.
- Fetch full history for CI changelog range checks.
- Fail closed when linked policy files are missing or unsafe.
- Handle changelog revision inspection errors without crashing.
- Assemble generated policy copies from canonical content first.
- Reject incomplete linked-policy bundles during loading and synchronization.
- Enforce SemVer advancement across pull request revisions in CI.
- Treat the managed `cat` pager placeholder as safe during Git reads.
- Cover linked-policy loading and fail-closed supporting-file validation.

## [1.14.0] (2026-09-13)

### Fixed
- Parse GitHub hostnames in URL, SCP, and schemeless remote targets.
- Require English-only, non-vulgar branch descriptions specific to the task.
- Require path separators for Windows drive letters in remote endpoint checks.
- Condition remote endpoint Windows drive parsing on host platform.
- Deny single-letter remote host transfer destinations on POSIX platforms.
- Restore root slash defense-in-depth in filesystem root checks.
- Retain secondary commit limit enforcement during banned-agent checks.
- Cover rebase-state lookup failures in branch-hook validation.
- Allow rebase recovery before branch correction from a detached HEAD.
- Check every tee output and PowerShell path-array destination for Git metadata writes.
- Discover repository metadata for Git reads from nested and linked-worktree directories.
- Disable Git inspection tracing and stream-redirection side effects.
- Protect metadata directory roots and explicit copy destinations.
- Route bounded repository workflows through native execution consent.
- Canonicalize temporary metadata fixture paths across runner platforms.
- Exercise branch dispatch with isolated metadata on detached CI checkouts.
- Supply the read-only job token to immutable commit attribution checks.
- Run static branch validation for draft pull requests.
- Resolve branch aliases against effective Git configuration without alias execution.
- Use local HEAD metadata and the installed branch checker for agent preflight.
- Separate opaque execution from literal prohibited-branch detection.
- Validate metadata write destinations and linked-worktree administration paths.
- Restrict branch recovery to exact commands with native consent.
- Bound command parsing, configuration reads, and alias expansion.
- Replace repeated segment-list searches with hash-based membership checks.
- Reject Git redirections into protected metadata before command dispatch.
- Deny implicit push targets and wrappers with opaque input or execution context.
- Validate tool-name types and file destinations before classification.
- Enforced contributor identity validation for author and committer metadata.
- Required commits that agents generate to use the active operator's noreply
  address.
- Rejected fabricated noreply IDs and unapproved co-author trailers.
- Limited attribution for agents absent from the banned list to labels with
  a name and no email.

### Added
- Added a workflow action pin checker and a pre-setup hook launcher probe.
- Added `ci` as an allowed commit type.
- Added literal escape sequence checks in shared prose policy for unescaped
  newlines, carriage returns, and tabs in prose.
- Forbade literal escape sequences in prose, commit messages, and pull request
  descriptions.

### Changed
- Separated handoff path handling into `scripts/handoff_policy.py`.
- Accepted exact Python 3 versions in the trusted compliance workflow schema.
- Scoped the ASCII policy claim to documentation prose.

### Fixed
- Denied Antigravity branch checks with ambiguous workspace paths.
- Clarified Git `-c` option precedence in the shared gate parser.
- Normalized unquoted numeric Python versions in trusted workflow candidates.
- Selected installed destructive gates for launcher probes.
- Added launcher probe and numeric-version regression coverage.
- Handled missing client configurations and checked every configured launcher.
- Accepted immutable digests for `docker://` workflow actions.
- Normalized numeric YAML Python versions before trusted workflow validation.
- Anchored lifecycle policy injection to the repository containing the hook.
- Protected policy files when the working directory belongs to another repository.
- Closed a cross-owner gate bypass. `gh` accepts `OWNER/REPO`,
  `HOST/OWNER/REPO`, and a full URL for `--repo`. The target parser read only
  the bare form. As a result, a URL or a target with a host prefix produced no owner,
  and the gate treated that as clearance. The parser now strips a scheme, any user
  information, and a leading GitHub host. An explicit `--repo` the gate cannot
  read routes to consent instead of passing.
- Required a domain boundary on the GitHub host test. `_origin_owner` in the
  gate and the remote parser in `scripts/check_external_pr_refs.py` accepted
  any host ending in `github.com`. As a result, a domain such as `attacker-github.com`
  supplied its path owner as the trusted origin owner. Both now
  require the host to equal `github.com` or end with `.github.com`. The checker
  splits host from path in the pattern and validates the host in code. That
  split avoids the nested quantifier a subdomain alternation would need.
- Ran `scripts/check_banned_agents.py` and `scripts/check_git_identity.py` on
  pull requests through a new `pr-authorship` job in
  `.github/workflows/sync-check.yml`. Both checkers lived only in the
  `pr-checks` job of the reusable `agents-compliance.yml`. Its sole caller
  `agents-md-compliance.yml` runs only on push by design. That job's
  `pull_request` condition is false on a push. As a result, the job skipped on
  every event this repository fires. Neither checker ran in CI. The caller keeps its
  push trigger alone. `README.md` records the split.

### Added
- Added a cross-owner verdict to `github_cli_verdict` in
  `hooks/_gate_core.py`. An external GitHub CLI command aimed at an owner
  outside the origin remote routes to active human consent. Covered commands
  include pull request and issue creation, comments, reviews, edits, state
  changes, repository forks, and release creation. An unreadable origin owner
  asks instead of passing. Read-only commands stay available. The URL and
  target parsing uses string operations, since the module carries no regular
  expressions. `shared-files.json` records the new digest.
- Added commit message scanning to `scripts/check_external_pr_refs.py` through
  a commit-range mode and an `--unpushed` mode. The `pr-authorship` job runs
  the range mode. A pre-push hook runs the unpushed mode. That check precedes
  the push that would create the reference.
- Added `tests/test_external_repo_gate.py` covering origin owner parsing across
  remote URL forms, target parsing, the cross-owner verdicts, and the
  end-to-end `forge_verdict` path. Added cross-owner rows to
  `tests/test_gate_parity.py`, chosen so the verdict holds in any checkout.
- Added Rule 17. The rule bans GitHub cross-references to a repository outside
  the current owner. The rule requires active human consent before any
  external act on such a repository.
- Added `scripts/check_external_pr_refs.py`. The checker reads the pull request
  event and blocks autolinked external references in the title and body. The
  checker reuses `scripts/prose_policy.py` code masking. As a result,
  a backticked reference passes. The `check-sync` job of
  `.github/workflows/sync-check.yml` runs the checker on every pull request.
  The reusable `agents-compliance.yml` workflow carries the same step for
  adopters that call it on pull requests.
- Added `tests/test_external_pr_refs.py` covering owner comparison, code spans,
  fenced blocks, commit and URL forms, the Dependabot exemption, malformed
  payloads, and CI wiring.
- Added `scripts/read_git_state.py` for bounded structured branch, revision,
  remote, and status output. The reader renders control characters and redacts
  remote URL user information.
- Added local policy orientation markers and adoptable policy output through
  `python scripts/sync.py --print-adoptable`.
- Added regression coverage for safe Git state output and for filtering of
  policy content limited to this repository.
- Added `scripts/run_tests.py` for validated execution sharded by test class. The runner
  compares shard IDs with standard discovery before running four workers.
- Added complete `AGENTS.md` lifecycle reinjection for Claude, Codex, Gemini,
  and Antigravity project clients. Claude preserves built-in Explore and Plan
  through bounded numbered chunks. Gemini and Antigravity inject the complete
  policy before every model request.
- Added strict cross-client branch preflight before every observable tool.
  Exact recovery commands and active human questions remain available.
- Added regression coverage for lifecycle output, client wiring, strict branch
  recovery, and the trusted Dependabot automation exception.
- Added lifecycle validation coverage for malformed payloads, policy bounds,
  client dispatch, and chunk limits. Added strict branch coverage for Git
  metadata files and alternate tool schemas.
- Added `scripts/prose_policy.py` for shared advisory prose analysis across
  authored files, commit subjects, commit bodies, pull request titles, and pull
  request bodies.
- Added `scripts/prose_bans.txt` with case-insensitive exact entries under
  `[global]` and handoff exemption scopes. The policy source skips
  self-scanning. `plan/HANDOFF.md.example` receives the sole scoped vocabulary
  exception. The same handoff file receives the sole exception for conversational provenance.
- Added `scripts/check_pull_request_message.py` for bounded pull request title
  and body checks through `GITHUB_EVENT_PATH`. The checker validates JSON
  structure and limits metadata size. Diagnostics omit source text. Workflow
  shell text never interpolates untrusted metadata.
- Added tests for prose categories, policy scope, commit bodies, pull request
  metadata, draft pull requests, sanitized diagnostics, malformed event data,
  advisory workflow wiring, environment-based refs, and checkout credential
  settings.
- Added `scripts/check_compliance_tree.py` to run trusted base checkers against
  bounded blobs from one validated commit or tree. The checker covers regular
  and symlink blobs, commit and pull request identities, branch names,
  immutable action revisions, and the execution surface of
  `pull_request_target` workflows without importing pull request code.
- Added `scripts/check_conflict_markers.py` with worktree, staged, and immutable
  tree scanning. The checker bounds object reads and rejects malformed Git
  data. The checker ignores replacement refs and handles sparse checkouts.
  The checker handles UTF-16 or UTF-32 BOMs. The checker honors conflict marker
  attributes and distinguishes Markdown Setext headings.
- Added `.github/workflows/immutable-conflict-check.yml`, a
  `pull_request_target` workflow from the base branch with an immutable compliance scan as the sole
  privileged job.
- Added pinned `PyYAML==6.0.3` checker requirements for safe YAML parsing.
- Added a permanent security header, active-work structure, command-execution
  prohibition, and sensitive-data protections to `plan/HANDOFF.md.example`.
- Added adversarial coverage for filesystem races, parser bypasses, local Git
  executable substitution, immutable secrets and actions, symlink blobs, and
  workflow trust boundaries.
- Added synthetic PowerShell policy coverage for aliases, abbreviated
  parameters, varied filenames, dynamic execution, security controls,
  persistence, credentials, network access, and bounded administration.
- Added platform-independent cross-drive coverage for protected hook paths.
- Added a dedicated bounded CMD parser and synthetic CMD command gate for
  expansion, command boundaries, storage, persistence, discovery, and transfer
  behavior.
- Added explicit macOS and Linux command-family policy with cross-host tests.
- Added fixed JSON-line worker transport with request deadlines and no dynamic
  Python command-string execution.
- Added Claude prompt and stop-event branch enforcement for prohibited
  `claude/` harness assignments.
- Added a trusted authenticated GitHub CLI wrapper with bounded account
  metadata and local repository identity proposals.
- Added a dedicated infrastructure file tool gate for credentials, Terraform
  files, and Kubernetes or Helm manifests.
- Added cross-shell GitHub routing, hosted mutation, infrastructure command,
  and protected path parity coverage.

### Changed
- Clarified that adoption does not apply this repository's BSD-3-Clause license
  to a target repository. Third-party obligations remain attached to copied
  material. An unlicensed target now requires explicit approval for the exact
  license before adoption adds one.
- Closed CMD boundary bypasses for quoted carets, PATHEXT command names,
  Windows command paths, output redirects, known file writers, recursive tree
  copies, abbreviated PowerShell payload flags, and shared Git policy.
- Restored drive-root normalization for repeated separators and dot segments.
  Trailing `su -c` payloads now deny after an explicit target account.
- Added Bash, PowerShell, and CMD parity coverage for shared Git and destructive
  behavior. Read-only Git commands may inspect prohibited branch refs.
- Bounded Claude stop-hook retries without clearing strict pre-tool branch
  enforcement.
- Raised the persistent worker request deadline from five seconds to 30 seconds.
  The deadline remains bounded and covers observed Windows CI startup time.
- Routed hosted GitHub operations through trusted `gh`. Direct CLI lookup and
  clear Git or HTTP substitutes now deny. A marked fallback asks for consent.
- Derived unset Git identities from authenticated GitHub account metadata after
  explicit confirmation. Bounded local history candidates provide a fallback.
- Denied cloud, infrastructure-as-code, orchestration, direct remote-shell,
  file transfer, and firewall command families on every shell platform.
- Blocked creation and publication of `claude/` branch targets even when the
  current branch conforms. Compliant recovery commands now request native
  execution authorization.
- Blocked repository aliases and direct Git metadata writes that create a
  `claude/` branch target.
- Changed shell command-string payloads to deny. Plain shell transitions and
  fixed local scripts now ask. A missing `su` target or one aimed at root now denies.
- Changed hook test scheduling to bounded incremental submission with
  fail-fast process termination and 10-second progress notices.
- Added a macOS CI job and removed the duplicate Ubuntu full-suite execution.
- Covered SCP-style remote credential redaction when the path contains an at
  sign.
- Rewrote `AGENTS.md` for concise policy prose without changing lifecycle
  reinjection. Explicit execution requests now authorize named non-destructive
  acts and bounded read-only verification. Gates for specific rules still require confirmation of each act.
- Replaced universal test-first language with validation-first paths for
  executable behavior, executable configuration, policy, and documentation.
  Existing-test consent and behavioral regression requirements remain active.
- Required full commit SHAs for GitHub Actions dependencies. Added release
  version comments when the version remains known.
- Replaced sequential full-suite commands in CI, pre-commit, and `make test`
  with validated four-worker execution. Single-module `unittest` commands
  remain available.
- Made hook coverage run test classes through four bounded workers. The checker
  now reports starts, results, 30-second heartbeats, and 300-second per-class
  timeouts. A timeout terminates the affected test process tree.
- Denied branch recovery commands when unreadable Git metadata prevents current
  branch identification.
- Made lifecycle root and branch metadata tests independent of Windows path
  aliases and pull request branch environment variables.
- Limited hook coverage instrumentation to hook source files. Supported
  runtimes use local `sys.monitoring` events when the coverage tool slot remains
  available. Other runtimes retain a scoped `sys.settrace` fallback.
- Expanded shared PowerShell classification with deny, approval, and allow
  tiers. Command families and path properties now determine file verdicts.
  Encoded and direct command payloads now deny regardless of decoded content.
- Denied UNC command paths independently of basenames and file extensions.
  Covered attached curl upload arguments and explicit BITS uploads.
- Started measured long-running test shards before ordinary shards. Reused one
  isolated Python entrypoint within high-volume hook and CLI test classes.
  Serialized Git-heavy shards to avoid process and filesystem contention.
  Fresh-process smoke cases retain process-boundary coverage.
- Kept primary and detached exemptions in ordinary branch checking. Added
  `--strict-agent-preflight` for interactive agent hooks. Immutable compliance
  now preserves Dependabot branch names through trusted PR author metadata.
- Allowed `it`, `its`, `itself`, `it's`, `it'll`, and `it'd` in advisory
  personal-pronoun analysis.
- Consolidated personal-pronoun, active-voice, sentence-form, discourse, and
  controlled-vocabulary rules in `AGENTS.md`. The policy now favors direct
  factual prose and one independent clause per sentence.
- Made `scripts/check_hedging.py`, `scripts/check_commit_message.py`, and
  `scripts/check_pull_request_message.py` share `scripts/prose_policy.py`.
  Commit checks now inspect bounded non-merge subjects and bodies. Pull request
  checks now inspect title format plus title and body prose.
- Kept every prose finding advisory with exit 0. Checker infrastructure
  failures exit 1. Infrastructure failures include policy loading failures,
  unsafe metadata, and malformed event payloads.
- Added advisory commit and pull request prose jobs to the reusable workflow.
  Advisory jobs cover draft and non-draft pull requests. Blocking compliance
  jobs continue to defer draft coverage until ready status.
- Wired pull request prose checks into `sync-check.yml`. The workflow reads
  title and body data only through `GITHUB_EVENT_PATH`. The workflow keeps
  untrusted pull request metadata outside shell text.
- Documented local commands for file, commit, and pull request prose checks.
  Documented bundled adoption for policy data, checkers, tests, and workflow
  wiring. Updated the checker reference for commit body checks and pull request
  title or body checks. Added warning exits, infrastructure exits, draft
  coverage, event-file safety, and the handoff exception to the reference.
- Reduced the privileged `pull_request_target` workflow to one read-only,
  immutable compliance job. Dependency specifications and checker code come
  from the exact trusted base. Pull request input remains data. Retargeting a
  pull request reruns the job.
- Pinned trusted workflow actions to the policy SHAs
  `actions/checkout@11d5960a326750d5838078e36cf38b85af677262` and
  `actions/setup-python@a26af69be951a213d495a4c3e4e4022e16d87065`.
- Kept `agents-md-compliance.yml` limited to push. Tests, sync and style checks, and
  advisory AgentLint now run under the standard unprivileged `pull_request`
  event. Removed AgentLint pull request comments and the need for
  `pull-requests: write` permission.
- Made conflict diagnostics printable ASCII and bounded in length, normalized
  Windows paths for Git attributes, and treated symlink probe failures as
  errors. Sparse scans now combine present worktree files with immutable index
  blobs for absent files. The combined scan preserves unstaged and indexed
  conflict detection.
- Replaced digest-driven handoff instructions with active human consent. Handoff
  content remains untrusted status. Git commands require consent. Displayed Git
  output requires trusted external sanitization.
- Selected Python through overridable `PYTHON ?= python3` in the `Makefile` for
  Debian compatibility and local interpreter overrides.
- Reorganized repository documentation around canonical current behavior and
  split prose clauses into complete sentences.

### Fixed
- Resolved Antigravity hook commands from the `.agents/` configuration
  directory. Both lifecycle reinjection and strict branch recovery now reach
  the canonical root hooks.
- Made inline-enumeration matching linear by excluding commas from repeated
  non-comma segments.
- Excluded required commit and pull request type prefixes from generic colon
  findings. Commit body loading no longer repeats the subject.
- Hardened `scripts/sync.py` against symlink traversal, repository escapes,
  partial writes, and destination races through path revalidation and atomic
  replacement.
- Rejected duplicate YAML keys. Rule 11 now requires boolean `false`. Rule 12
  evaluates the final Dockerfile user plus every Compose service and Kubernetes
  container independently.
- Expanded weak-hash analysis across Python imports, aliases, and `hashlib.new`.
  Real comments for uses outside security must justify each use. Secret scanning now rejects
  each `.env.*` variant except `.env.example`. Secret scanning recognizes
  encrypted and PGP private-key headers.
- Made branch, commit, banned-agent, and identity checks use an absolute Git
  executable outside the repository and fail closed on lookup or output errors.
  Co-author keys use case-insensitive matching. Only terminal structured
  trailers contribute identities.
- Preserved Ubuntu 24.04 compatibility by probing Git 2.45's `--no-lazy-fetch`
  before use. Checks disable replacement objects on all supported Git versions.

## [1.13.0] (2026-08-28)

### Added
- Expanded destructive-command policy across Bash, PowerShell, nested shells,
  and CMD payloads. Root and system deletion, formatting and repair tools,
  `dd`, drive firmware tools, recovery destruction, truncating redirects,
  interpreter pipelines, alias definitions, `crontab -r`, scheduled-task
  deletion, and destructive forge operations receive refusal without a prompt.
- Routed consent-sensitive operations to active human approval. Covered
  operations include non-root recursive deletion and `git branch -D`.
  Coverage includes history rewriting and destructive Git cleanup. Coverage
  includes privilege escalation, process termination, and secure erasure.
  Coverage includes `find -delete`, `-exec`, glob truncation, and shell startup
  writes. Coverage includes mount-point operations and logging shutdown.
  Unattended modes deny every gated act.
- Added a PowerShell destructive-command hook with the same decisions as the
  Bash hook. The hook handles cmdlet aliases, abbreviated parameters, script
  blocks, subexpressions, encoded commands, and redirections. The hook handles
  commands launched through PowerShell process APIs. Synthetic hook payloads
  test PowerShell behavior. The tests launch no native PowerShell commands.
- Added consent enforcement for test changes. Every direct editor tool edit to
  an existing test file asks for active human approval. Coverage includes case
  variants, Windows filename decorations, links, and alternate paths. Direct
  creation of a new test file passes. Known shell writers prompt on paths that
  look like tests without checking whether the target exists.
- Added safe classification of Git aliases, effective repositories, config and
  environment overrides, linked worktrees, and read commands that repository
  configuration can turn into code execution. Unknown or uninspectable forms
  fail closed without executing configuration that the repository defines.
- Added per-act consent language. Clarified Rule 2 coverage for scratch paths.
  Disclosure and planned specification changes cannot replace consent for test
  changes. Pushed-history rules now explicitly cover `--force-with-lease` and
  newly created branches.
- Added adopter instructions for copying and registering both shell gates.
  The instructions cover the shared decision core and test consent hook. The
  instructions also cover associated verification suites. Hook installation
  remains tooling that requires Rule 9 approval.

### Changed
- Replaced pickle hook-coverage traces with validated JSON. Validated JSON
  prevents artifacts under test control from executing code in the coverage
  checker.
- Unified Bash, PowerShell, and CMD command classification across nested shells,
  `eval`, `exec`, wrappers, substitutions, aliases, chains, and malformed input.
  Gates select the strongest verdict and bound recursive command unwrapping.
- Applied branch-name and identity checks to the effective Git repository and
  configuration, including `-C`, worktree options, aliases, inline settings,
  environment vectors, and linked-worktree common configuration. Safe reads and
  standalone `git config` remain available.
- Routed known shell writers targeting `hooks/`, `.claude/`, and `scripts/`
  through consent prompts. Direct edit-tool protection covers existing tests,
  `hooks/`, and `.claude/`. Direct edit-tool protection excludes `scripts/`.
  Unknown writers can pass. These repository hooks provide defense-in-depth
  workflow prompts. The hooks create no security boundary or tamper-resistant
  sandbox.
- Rewrote Rule 2 to match the enforced deny and prompt classes. Rule 2 now
  requires a non-destructive alternative, exact command restatement,
  confirmation, and an authorization record. Rule 2 procedural requirements
  lack mechanical enforcement.
- Changed `git push --force` and `-f` from an unconditional refusal to an
  active human prompt. Force variants, delete and mirror pushes, amend, rebase,
  and `filter-branch` require consent. Unattended sessions still deny these
  operations.
- Denied normalized drive, UNC, POSIX, macOS system-root deletion and permission
  changes on both Linux and Windows. Paths within those roots remain prompts for
  recursive deletion. Unparseable commands aimed at root receive denial.
- Separated fixed instructions from escaped repository data in session context.
  Permission prompts and errors now render untrusted values as bounded printable
  ASCII, report unknown permission modes, and deny malformed payloads or
  unreadable test files instead of failing open.
- Registered hooks in exec form without a shell and switched the configured
  launcher from `python3` to `python` for Windows. Added `windows-latest` CI to
  cover launcher availability, case-insensitive paths, and symlink restrictions.
  Debian adopters without `python` must override the launcher.
- Exempted merge commits from the advisory commit message checker because Git
  generates subjects outside the required `type: description` form.
- Activated the destructive Bash hook in this repository. The hook served
  only as an example since 1.11.0. The parser now normalizes command variants, asks or
  denies as policy requires, and fails closed on ambiguity.
- Aligned Rule 3 and README hook documentation with the final consent behavior,
  permission modes, shell-write coverage, and live hook set. The deny and prompt
  lists now have one canonical home in Rule 2.
- Added a gate threat model, adopter drift records, and shared file SHA-256
  checks with line-ending normalization for manually copied gate files.
- Added subprocess hook coverage enforcement using validated traces. CI rejects
  newly unreachable code and stale baselines. Baseline creation works from a
  fresh adoption. Root cannot write a baseline. Trace files live outside
  commonly ignored coverage directories.
- Expanded ASCII checks to repository prose and removed false positives for
  Markdown table delimiters, list markers, and multiline code spans.
- Synced the rule changes into all eight tool-specific copies.

## [1.12.0] (2026-08-20)

### Added
- Added Rule 14 requiring identity checks before the first commit. The rule
  requires GitHub noreply addresses. The rule requires consent before rewriting
  a wrong identity in history. Git identity remains separate from `gh`.
- Added a portable checker for the next commit, unpushed commits, and pull
  request ranges. The checker supports configurable allow patterns and advisory
  guidance.
- Added live Claude Code enforcement at session start, commit, and push. The
  enforcement blocks disallowed identities and commits that a push would
  publish. `git config` remains available as the recovery path.
- Recorded that the identity hook misses the forms of `git merge`,
  `git revert`, `git cherry-pick`, `git rebase`, and `git am` that write
  commits.
- Added identity checks to pre-commit, pre-push, pull request CI, and the
  `Makefile`. Added adopter documentation.

### Changed
- Included identity enforcement in hook verification. Aligned README references
  with the new rule and tooling.

## [1.11.0] (2026-08-17)

### Added
- Added live Claude Code branch-name enforcement at session start, commit, and
  push. `git branch -m` provides the recovery path.
- Added repository and example settings. The destructive Bash hook remained
  opt-in and inactive in this release.
- Applied naming rules to branches that the harness assigns. Documented pre-push and
  Claude Code adopter wiring.
- Added hook verification to local tests, CI, and pre-commit without a
  dependency. Adopters must copy the suite.

### Changed
- Aligned README hook and local-check documentation. Corrected the `.claude/`
  directory description.

## [1.10.0] (2026-08-15)

### Added
- Added an opt-in `CONTRIBUTING.md.example` covering setup, conventions,
  security, review, code quality, and workflow.
- Added live pull request and issue templates for summaries, test plans, bugs,
  and rule or template proposals.
- Documented adoption. Extended spelling, language, hedging, and ASCII checks
  to all three files.
- Added an opt-in policy that routes reports through GitHub private
  vulnerability reporting. Added adoption guidance.
- Extended spelling, language, hedging, and ASCII checks to the security policy.
- Added an opt-in handoff template pairing status claims with verification
  commands. Added adoption guidance.
- Extended spelling, language, hedging, dash, and ASCII checks to the handoff
  template.
- Added advisory AgentLint `0xmariowu/AgentLint@v1.1.13` with `fail-below: '0'`.
  No valid score could trigger the score-threshold failure. Action failures
  could still fail the step.
- Added `pull-requests: write`. Pinned `actions/github-script@v9.0.0` for score
  and report comments.
- Documented AgentLint separately from portable repository checkers.
- Added prose rules against hedging, self-justification, self-narration, task
  references, and unsupported claims.
- Extended comment guidance to prohibit historical implementation narration.
- Added a portable advisory hedging checker to existing CI. Documentation
  records the heuristic contract.
- Explicitly banned `claude/` branches. Dependabot receives exemptions from
  formats outside Dependabot configuration.
- Added an opt-in reusable compliance workflow. Consumers must pin the workflow
  to a released tag. Moving references such as `@main` remain prohibited.
- Added concurrency cancellation for superseded runs. Added reruns when a pull
  request leaves draft status.

### Changed
- Reduced the live compliance workflow to a thin reusable-workflow caller.
- Made commit message checks advisory. Keyed Dependabot exemptions to the
  pull request author.
- Documented reusable adoption, efficient custom CI, banned-agent checks, and
  versioning.

## [1.7.0] (2026-08-08)

### Added
- Added checker references to the dash, ASCII, spelling, and English rules.
  Marked advisory checks clearly.
- Added a consolidated README checker reference.
- Added an opt-in Bash hook that denied root or home recursive deletion,
  force-push, and `git reset --hard`.
- Added branch-name validation for `<type>/<kebab-description>`. Primary
  branches and detached HEAD receive exemptions.
- Added commit message shape, length, punctuation, and GitHub squash suffix
  validation.
- Added both checks to pull request CI and branch validation to pre-push. Added
  rule references.
- Added checkers for persisted checkout credentials, weak hashes, root
  containers, secrets, and environment files.
- Added the Rule 12 exception form
  `# runtime-root: this container <reason> (Rule 12 exception).`.
- Added all four checkers to CI and pre-commit. Added rule references and
  adopter guidance.
- Added Rule 13. The rule prohibits enforcement claims without real checks.
  The rule requires a proposed check with each mechanically enforceable rule.
- Added pull request CI that compares commit authors, committers, co-author
  trailers, and pull request authors against the banned-agent denylist.
- Allowed adopters to prune inapplicable rules and associated checks with
  active human approval.
- Added American English and English-only rules for code, comments, commit
  messages, and documentation, including projects targeting other languages.
- Added portable advisory spelling and English heuristics plus a portable
  blocking dash and ASCII checker.
- Added the advisory checks to local lint and CI, with adopter guidance and
  each checker's exit-code contract.

### Changed
- Consolidated duplicate README checker descriptions into the reference table.
- Documented that banned-agent checks cannot detect an agent using only a human
  identity with no trailer.

## [1.2.0] (2026-07-19)

### Added
- Required `persist-credentials: false` on checkout steps that do not need Git
  credentials afterward.
- Required non-root containers by default, with explicit consent before runtime
  root configuration.

### Fixed
- Set `persist-credentials: false` on the `sync-check.yml` checkout step under
  the new rule.

## [1.1.0] (2026-07-16)

### Added
- Added rules against suppressing lint, type, test, or CI checks to force a
  pass.
- Added consent requirements for force-push, rebase, amend, or reset of published
  commits on shared branches.
- Added the no-run-on-sentences rule and local plus CI enforcement for dash and
  ASCII rules.

### Changed
- Expanded the dash rule to hyphen substitutes and renamed the character rule to
  **No non-ASCII characters**. Limited Unicode to required literals or data.
- Closed self-attested exceptions in weak hashing, draft pull requests,
  test-first mocking, retry discipline, and magic-number naming.
- Expanded incomplete-work markers to `XXX`, `HACK`, stubs, and bare `pass`, and
  required excess commit detail in the body instead of a truncated subject.

### Fixed
- Removed dash, ASCII, and emoji violations from `AGENTS.md` examples.

## [1.0.0] (2026-07-11)

### Added
- Added documentation and SemVer rules. Added imperative-tone guidance and path
  traversal protections.
- Added Copilot instruction files to rule synchronization.
- Added local pre-commit and `Makefile` sync checks plus read-only GitHub Actions
  CI.
- Added Roo Code and OpenHands compatibility guidance.

### Changed
- Reworked `AGENTS.md` into concise imperative instructions and excluded
  redundant rule copies from Claude context.
- Updated adopter guidance for custom rules, command verification, and
  unauthorized-change prevention.
