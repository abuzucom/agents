# Gate coverage and limits

This document records exercised hook behavior and known limits. Repository
hooks provide advisory controls. The documented controls lack a security
boundary.

## Covered

A model acts through supported tools on POSIX or Windows. Covered attempts
include the following actions:

- The gates classify recursive deletes against every target. Drive roots deny.
  UNC share roots deny. System directories deny. All other targets ask.
- The gates classify filesystem formatting, repair, and raw device writes.
  Covered programs include `mkfs`, `diskpart`, `fdisk`, `fsck`, `dd`, and
  `hdparm`. Coverage also includes a redirect onto a device.
- The gates detect truncating redirects without a delete in the line. Examples
  include `> file` and `cat /dev/null > file`.
- The gates detect pipes into interpreters. Sources include downloads and shell
  history. List operators end a pipeline. A group opened after a pipe stays in
  that pipeline. Group nesting past 32 levels denies at the inspection limit.
- The gates classify history rewrites and published-ref deletion. Covered forms
  include `--force`, `--force-with-lease`, `--mirror`, `--delete`, `--prune`, a
  forced or empty refspec, `--amend`, `rebase`, `filter-branch`, `reset --hard`,
  `branch -D`, and `clean -fdx`.
- The gates deny tag pushes across Bash, PowerShell, and CMD. Covered forms
  include `--tags`, `--follow-tags`, and a refspec side under `refs/tags/` or
  `tags/`. A source that names an existing local tag denies in any name shape.
  The gates read loose refs and `packed-refs` for that check. A source shaped
  `v<digit>` denies unless a local branch carries that name. A reftable store,
  an unreadable or oversized `packed-refs`, and a name that leaves the refs
  directory ask. The gates also deny `git tag` creation, signing, forcing, and
  deletion and `git update-ref` under `refs/tags/`. Listing, verifying, and
  commit filters such as `--contains` and `--merged` pass.
  `git push --mirror` asks and pushes every tag after consent.
- The gates classify privilege escalation, process termination, alias
  definition, shell profile writes, schedule destruction, and forge deletion.
- The gates deny cloud, infrastructure-as-code, orchestration, direct SSH,
  file transfer, and firewall client families across Bash, PowerShell, and CMD.
- Test runners allow without a prompt only when `hooks/trusted-owners.txt`
  names the `origin` owner. Covered forms include `pytest`,
  `python -m pytest`, `scripts/run_tests.py`, `make test`, and `npm test`.
  Each runs repository code such as `conftest.py`, a Makefile, or package
  scripts. Every other owner keeps the consent prompt. A missing, oversized,
  non-ASCII, or malformed list trusts nobody. The shadow module, repository
  PATH, `.npmrc`, missing script, and pytest argument file denials still
  apply to trusted owners.
- The gates deny `gh pr create` and `gh pr edit` with a base outside the
  stable branches. The stable branches are the primary branch, `test`, and
  `develop`. The trusted
  wrapper and the shell gates share that verdict. In CI, `gate-integrity.yml`
  runs the base branch copy of `scripts/check_pr_base.py` on every pull
  request and on each base change. In Claude Code, `hooks/enforce_pr_base.py` also checks GitHub MCP
  pull request tools. Other clients expose no MCP tool calls to repository
  hooks. A session that loads no repository hooks keeps only the wrapper
  check.
- `pnpm test`, `yarn test`, `go test`, and `cargo test` follow the trusted
  owner rule. Other owners keep the consent prompt. A trusted owner's
  `.cargo/config.toml`, `build.rs`, and go toolchain downloads run without
  a prompt. A project `.npmrc` denies pnpm. A project `.yarnrc` or
  `.yarnrc.yml` denies yarn, since `yarnPath` runs a repository file. A
  missing lockfile, a missing `test` script, a missing or linked go or
  cargo manifest, and a runner PATH resolves inside the repository deny
  or stay unmatched.
- A standalone `npm view`, `npm info`, or `npm show` allows without a
  prompt for every owner. It reads registry metadata and runs no package
  script. Only one registry package name and fields from `NPM_VIEW_FIELDS`
  pass. Free text field output would reach the agent without a prompt.
  Those fields stay denied. `--json` may appear in any position and more
  than once. npm reads it as a flag wherever it sits. A `.npmrc` in the
  shell directory or any ancestor up to the file system root denies. That
  includes a `.npmrc` above the home directory. The home `.npmrc` alone
  passes. Every Bash, PowerShell, CMD, or file tool write that names a
  `.npmrc` in its literal target text asks first, including the home copy. The same holds for shell startup
  files such as `~/.bashrc`. A shell write to a target with an unresolved
  expansion, such as `~/$NPMRC`, also requests consent. The Bash parser
  emits an unquoted backtick substitution as its own token and keeps no
  record of the word it joins. A quoted word holds the backtick inside one
  token. The gate matches a backtick at any position in any argument. A
  Bash write command with a backtick substitution in any word requests
  consent, a source word included. That rule adds prompts for a write with
  a literal target, such as `` cp `pwd`/src.txt notes.txt ``. A `$`
  expansion in a source word alone still passes. In Bash the rule reads redirect targets and the write operand of
  `tee`, `sed`, `cp`, and `mv`. An unresolved write by another program,
  such as `rsync` or `install`, stays unchecked. CMD denies a `%VAR%` path
  outright. An npm program file in the shell directory and a repository npm
  on PATH also deny. A chain or pipeline keeps the opaque denial. A nested
  shell directory requests consent. The package name still reaches the registry without
  a prompt. The allowed fields `repository`, `repository.url`, `license`,
  `bin`, `main`, `exports`, and `dist.tarball` carry text the package
  author writes.
- `hooks/workflow-scripts.local.txt` adds adopter script entries. It stays
  out of the shared set. An entry that repeats a shared entry, a malformed
  line, or an oversized file denies every repository script call.
- `scripts/delete_zone_path.py --session <id>` asks when every operand sits
  strictly below the session's own `.scratch/<id>/` or `.worktrees/<id>/`.
  The id must equal the hook payload `session_id`. Every shell `rm` and
  every other helper call keep the opaque denial. The check refuses the zone root, the session folder
  itself, another session's folder, a `..` escape, a glob, a trailing
  slash, a link out of the zone, a tracked file, and an unknown Git state.
  The helper opens every component through its parent descriptor with no
  link follow and deletes descriptor-relative. A swap after the gate check
  refuses the delete. Platforms without `dir_fd` support refuse the helper.
  The tracked check runs the Git that `scripts/trusted_git.py` resolves.
  A Git inside the repository never answers it.
  A target that holds a `.git` entry refuses. A linked worktree keeps its
  own index. `git worktree remove` handles worktrees and refuses a dirty
  tree.
  Each check runs before the delete, not atomically with it. A concurrent
  writer that runs as the same user inside the session zone falls outside
  the boundary. That writer can stage a file with `git add -f` or plant a
  `.git` entry after the check. That writer can also delete the same files
  directly. For that reason, the helper takes no index lock. A long delete would
  otherwise block every other session's commits. A file staged inside the
  window keeps its staged content in Git.
- The helper deletes one operand at a time. Each deleted operand prints a
  line on stdout. A failure names how many operands the helper deleted first.
- `hooks/prepare_session_workspace.py` creates both zone folders at
  session start through parent descriptors that follow no link. It
  creates nothing on a platform without `dir_fd` support.
- The infrastructure file tool gate denies direct reads and writes to protected
  credentials, Terraform files, and Kubernetes or Helm manifests. Broad Glob
  and Grep requests scan a bounded tree and deny when protected files appear.
- Hosted GitHub operations require `scripts/trusted_gh.py`. The wrapper resolves
  GitHub CLI outside the repository and verifies a fixed authenticated account
  request. Hosted deletions, API writes, GraphQL mutations, administrative
  merges, public visibility, token output, and broad scopes deny.
- Normal merges, repository archives, private visibility changes, and ordinary
  authentication changes ask. Local Git and normal fetch, pull, and push remain
  available. Clear Git and HTTP substitutes for hosted operations deny.
- The gates classify recovery destruction through `vssadmin`, `wbadmin`,
  `wmic shadowcopy`, and `bcdedit`.
- The consent hook gates direct editor tool writes to existing tests. The same
  hook gates direct editor tool writes to protected paths under `hooks/` and
  `.claude/`.
- The shell gates classify writes with a recognized redirect or writer target
  that has a path resembling a test path. This classification ignores target existence.
- The shell gates classify known Bash and PowerShell writers that target
  `hooks/`, `.claude/`, or `scripts/`. PowerShell named path and destination
  parameters accept valid unambiguous prefixes. The parser reads each parameter
  independently of order.
- The gates classify a git read command in a repository where the effective config
  declares a key naming a program that git runs. Covered read commands include
  `status`, `diff`, `log`, `show`, `blame`, and `grep`. The classifier accounts
  for ordered `-c` settings and leading environment assignments. The classifier
  also accounts for config vectors, path overrides, `GIT_DIR`,
  `GIT_COMMON_DIR`, `-C`, `--git-dir`, `--work-tree`, gitfiles, and
  linked-worktree common config. Repository discovery walks upward from an
  effective `-C` directory on the same device. A depth bound limits discovery.
  `GIT_CONFIG_PARAMETERS` triggers fail-closed handling.
- The gates classify persistent Bash exports and PowerShell environment
  assignments that can make a later git read execute a pager, external diff,
  or configured program. Covered forms include `export`, `declare -x`,
  `typeset -x`, plain PowerShell environment references, braced PowerShell
  environment references, `Set-Item`, and `Set-Variable`.
- The gates classify git commit, git push, and aliases that resolve to those
  operations. The gates read aliases from the effective repository and inline
  config without executing the aliases. Identity checks pass the effective Git
  cwd, repository locations, and inline settings into the checker subprocess.
  Branch checks select checker code from the installed policy root.
  The checks inspect every commit and
  push in a chained command. The checks also inspect every alias that resolves
  to either operation. A possible alias creates ambiguity for an unknown
  subcommand. Unavailable alias sources preserve that ambiguity.
- Strict branch preflight reads bounded Git `HEAD` metadata without launching
  Git. The gate stops each observable ordinary tool on an invalid branch.
  Active human question tools remain available. The agent selects one compliant
  correction command. The client requests execution authorization for that
  command. Chaining, wrappers, substitutions, and redirects prevent correction
  clearance. Creation and publication of a `claude/` target also deny from a
  conforming current branch. Bounded repository alias expansion and direct
  writes to `HEAD`, `packed-refs`, branch refs, or linked-worktree metadata also
  deny when the command names that target. Claude stop events block one
  completion attempt on strict failure. An active stop-hook retry allows
  termination without clearing any repository tool.
- Local branch preflight ignores `GITHUB_HEAD_REF`. The optional CI reader
  rejects conflicting named local and environment branches. The fixed branch
  bootstrap remains available from the installed policy root.
- Branch alias inspection runs trusted Git with a fixed configuration-read
  operation. Native Git resolves includes and configuration precedence.
  Per-run settings travel through argument arrays and environment values.
  The config reader accepts only required environment fields. Trace and stream
  redirection controls do not reach Git. Fixed environment values disable Trace2
  destinations from Git configuration.
  The inspection never executes an alias. Reads stop at 256 KiB or five seconds.
  Alias expansion stops after ten steps. Unknown and shell aliases deny.
- The command execution gate in `hooks/_command_execution_gate.py` denies
  opaque interpreters and unlisted scripts. The branch gate loads it for every
  shell command. The branch gate denies unresolved branch arguments. Commands
  require an explicit inspectable program name.
  Incomplete parsing receives a syntax denial. Only recovered Git commands
  create ambiguous Git-write contexts. Parsing stops at 65,536 characters.
  Bounded repository workflows that write request native consent. Unsupported
  consent responses and unattended Claude sessions deny those workflows.
  Inspecting workflows run without a prompt for every client. Inspecting
  workflows cover `allow` entries in `hooks/workflow-scripts.txt`, unittest runs, Ruff checking
  forms, and `rg` searches bound to the repository. Listed scripts and tests
  execute repository code without a human checkpoint. Repository writers
  control that code and the list. The route accepts `&&` chains of accepted
  forms. It rejects wrappers, other operators, `#`, redirection, and shell
  expansion. A program that resolves inside the repository turns an unprompted form into a
  consent request.
- Checksum and comparison commands run without a prompt when every operand
  resolves inside the repository. Check mode applies the same check to every
  name a manifest lists. The gate walks every folder operand and checks each
  entry below it. The walk reads one entry at a time and stops at the entry
  budget. A linked folder operand requests consent. A glob or brace operand
  keeps the opaque denial. An `rg` brace list or range requests consent. The gate judges paths and manifest bytes before the
  command runs. A concurrent process can replace a manifest or swap an operand
  for a symlink after that judgment. The command then reads the new target.
  A pre-execution hook cannot bind execution to the inspected bytes. Plain
  `cat` already reads paths outside the repository without a prompt. As a
  result, the race opens no read beyond the existing inspection commands.
- A POSIX shell tool runs strict read program forms without a prompt. The
  forms cover `date`, `stat`, `grep`, `egrep`, `fgrep`, `file`, `nl`, `od`,
  `hexdump`, `strings`, `readlink`, `realpath`, `basename`, `dirname`, and
  extra `diff` flags. Each form lists exact flag tokens. GNU getopt accepts
  unique abbreviations such as `--se` for `date --set`. An exact match keeps
  every abbreviation outside the form. A `diff` short group expands letter by
  letter. A group with `l` keeps the opaque denial, because `diff -l` starts
  the `pr` program. File operands pass the checksum operand check. A
  `basename` or `dirname` operand is a name that opens no file. Those
  operands skip the operand check. The
  tokenizer drops quotes. As a result, a glob or brace character in any token
  requests consent. Flags that write, set the clock, load a file
  as configuration, or recurse stay outside the forms. `rgrep` and `grep -r`
  ignore `.gitignore` and could read `.env` files and credentials in
  `.git/config`. CMD and PowerShell bind `date` and `diff` to other commands.
  Those tools receive none of the forms. A POSIX read pipeline starts with
  grep, rg, a listed read form, or a checksum call. Each later stage is
  `head`, `tail`, `wc`, or a grep with no file operand. Relative operands
  resolve from the shell working directory. A working directory outside the
  repository turns each allow into a prompt.
- Metadata checks classify the write destination separately from reference
  content. Linked worktrees use resolved administration paths. Unresolved
  directory-root writes deny. Copy options that name a target directory identify destinations.
  Copy and move destinations cannot contain protected administration directories.
  Unresolved metadata writes deny without claiming a literal prohibited-branch match.
  Git reads receive the same output-redirection checks. A POSIX parse turns
  a quoted or escaped angle bracket into a private-use stand-in. No
  redirection check reads the stand-in as an operator. PowerShell and CMD
  quote and escape differently. In those shells quoted redirection
  operators receive a separate inspection denial. A heredoc body stays out
  of the segments only when every command on its line is a listed data
  reader and no `xargs` appears. Any other receiver keeps the body as
  commands. A line that holds `<<` beside arithmetic, a test, or a parameter
  expansion fails the parse. Implicit push targets and
  wrappers with opaque input or execution context also deny.
- Lifecycle hooks read bounded canonical `AGENTS.md` content. Claude injects
  numbered chunks into built-in Explore and Plan agents. Codex injects complete
  context at session and subagent lifecycle events. Gemini and Antigravity
  inject complete context before each model request.
- The gates classify commands that one shell passes to another shell. Each
  gate reads both interpreter names. The Bash gate denies `powershell -Command
  'Remove-Item -Recurse -Force /etc'`. The PowerShell gate denies `bash -c 'rm
  -rf /etc'`. The shared core contains POSIX, PowerShell, and CMD delete
  readings. The classifier tries all three readings together.
- The PowerShell gate classifies commands inside script blocks such as
  `& { ... }`. The gate also classifies commands that programs pass through
  `Start-Process -ArgumentList`. Wrapper unwrapping has a bound. Commands past
  the bound deny.
- The PowerShell gate classifies `EncodedCommand` under every supported
  abbreviation and alias. Base64 decoding applies strict validation. UTF-16LE
  decoding also applies strict validation. Every encoded payload denies.
  Missing payloads deny. Malformed payloads deny. Command payloads deny.
- The shared PowerShell policy classifier normalizes recognized aliases and
  parameter forms. File verdicts use path roots, destinations, UNC locations,
  ambiguity, wildcard use, and recursion. Tests vary names and extensions.
  Fixture basenames have no policy meaning.
- The PowerShell policy denies recognized arbitrary execution, remote
  execution, security tampering, credential extraction, persistence, sensitive
  system writes, executable transfer, and outbound data transfer forms.
- A UNC path in command position denies from its remote location. The verdict
  does not depend on the command basename or file extension.
- Upload utilities deny from the selected operation. Curl upload flags support
  separate and attached values. BITS transfer direction distinguishes uploads
  from downloads. Source names and remote endpoints have no policy meaning.
- The PowerShell policy asks for fixed local scripts and process launches.
  It also asks for module operations, bounded administration, broad file
  operations, web reads, credential prompts, and network enumeration.
- The shared classifier applies through Bash, PowerShell, and CMD entry points.
  The strongest nested verdict wins.
- The dedicated CMD parser uses a bounded linear scan for quoting, caret
  escapes, expansion, tokens, and command boundaries. Dynamic expansion and
  malformed syntax deny. Carets inside quotes remain literal. The policy covers
  storage destruction, recursive deletion, redirects, known file writers, Git,
  services, scheduled tasks, interpreters, discovery, and transfer direction.
  PATHEXT names and Windows command paths normalize before classification.
  Tests use synthetic payloads and never launch CMD.
- The platform classifier covers macOS and Linux command families. Tests pass
  the platform explicitly. Each host executes every policy branch. Covered
  operations include storage destruction, persistence, security controls,
  credentials, packages, orchestration, discovery, and transfer direction.

Editor tool handling resolves the named target with `realpath`. The handler
checks the raw name and resolved name. The handler also checks test inodes that
share hard links. The handler gates targets resembling test paths outside the project root. The
shell gates parse command text instead. The shell test-path check uses lexical
analysis. The check handles case variants and alternate data streams. The check
also handles trailing dots or spaces. Shell handling canonicalizes known
targets on protected paths. Shell handling omits the editor gate's inode scan.
General shell handling of symlinks, hard links, and short 8.3 names remain outside the
documented coverage.

The destructive and consent gates deny malformed top-level JSON. The same gates
deny non-object payloads. Branch and identity hooks treat malformed input as an
empty `SessionStart` payload. Applicable tools deny a non-object tool input.
Applicable tools also deny a non-string command or non-null non-string editor
path. A null editor path counts as absent. Existing-test editor paths ask in an
interactive mode. An unrelated malformed field leaves the verdict unchanged.
Examples include a null or numeric `old_string`. An unrecognized
`permission_mode` changes a gated verdict from ask to deny. Calls without a
gated verdict ignore an unrecognized `permission_mode`.

The shared reason builders apply `sanitize` to displayed Git subcommands,
permission modes, environment names, selected program and target names, editor
target basenames, and file-open errors. The function bounds text. The function
renders non-printable and non-ASCII characters visibly. Branch and identity
`SessionStart` warning builders sanitize checker output before placement in
`additionalContext`. Universal output sanitization remains outside the
guarantee. Import-error text remains untrusted output. Checker stderr from
other paths also remains untrusted output.

## Release integrity

`.github/workflows/release.yml` attests each release file and
`SHA256SUMS.txt` with `actions/attest`. A verified attestation proves that the
release workflow built the file from the tagged commit. Verify with
`--signer-workflow abuzucom/agents/.github/workflows/release.yml`. A check
with `--repo` alone accepts a signature from any workflow in the repository.

The attestation leaves these facts unproven:

- A human reviewed the tagged commit.
- The repository owner pushed the tag.
- A valid signature covers the tag. The workflow does not verify tag
  signatures.
- The repository owner chose the right channel at publication.

Three repository settings carry the remaining controls. A tag ruleset on
every tag limits tag creation, moves, and deletion to the repository owner. The ruleset
also rejects the tags a consented `git push --mirror` would carry. The `release` environment
requires owner approval before the release job receives its write token.
Immutable releases lock a published release. Repository files cannot enforce
or verify these settings.

## Explicit non-goals

Repository hooks operate inside the writable repository. A repository writer
can alter hook source and registration. Tamper resistance requires an external
harness, filesystem isolation, or server-side controls. The template omits
those controls.

Windows Defender Application Control or AppLocker can place PowerShell in
Constrained Language Mode. That operating-system control can restrict dynamic
.NET and COM access outside these hooks. This repository does not configure or
enforce Constrained Language Mode.

- The classifier lacks visibility into commands behind aliases to shell
  functions. The classifier also lacks visibility into wrapper scripts on
  `PATH` and variables holding program names. Unknown writers remain heuristic
  gaps. Write programs with unrecognized parameter shapes remain heuristic
  gaps. Commands with program names hidden in variables remain heuristic gaps.
  A detectable shape fails closed to `ask`. An undetectable shape passes
  unseen.
- Per-call hooks lack telemetry for rate and volume analytics. Examples include
  "N deletions in M minutes" and correlation with an anomalous login. Each gate
  reads one command shape.
- The marked GitHub fallback asks for confirmation. The gate lacks persistent
  cross-process state. Human review enforces the limit of one use after a failed
  trusted wrapper operation.
- Gate registration defines tool coverage. Unregistered tools bypass the gates.
- Codex hosted tools bypass local `PreToolUse` hooks. Claude does not document
  aggregate ordering for parallel subagent policy chunks. Gemini and
  Antigravity do not document hook inheritance for every subagent
  implementation.
- Project hooks require client trust where supported. Client controls can
  disable project hooks. Repository writers can modify every committed hook.
- Hooks cannot enforce Rule 4. A hook sees the proposed action. The hook
  receives the action without a scope statement. The missing scope prevents
  classification of in-scope and out-of-scope changes.
- Content filtering remains outside the goal. The shared gate values above
  receive character rendering and length bounds. Other checker output can
  remain untrusted. Displayed wording never determines authorization.

## Modes and limits

Plan mode denies Git writes in every shell gate. `plan_mode_git_verdict` in
`hooks/_gate_core.py` keeps inspection subcommands open. It denies options
that write files or run a program in any position:

- `--output`, `--output-directory`, `-o`, `-O`
- `--open-files-in-pager`, `--ext-diff`, `--textconv`

Before the subcommand it also denies `-c`, `--config-env`, `-p`,
`--paginate`, and `--exec-path`. In plan mode `git grep -o` denies too.
Plan mode leaves out `ls-remote`, `cat-file`, and `help`. Each one can run
a transport helper, a filter, or a help viewer. Every allowed subcommand
gets the config and environment check of `git_read_verdict`. A configured
external diff, driver, pager, or `GIT_PAGER` value turns the ask into a
deny in plan mode. An approved ask would still run that program.

An in-command assignment of a Git-relevant variable asks in every mode. The
Bash gate reads `export` and `declare -x`. The PowerShell gate reads `$env:`
assignments. The CMD gate reads `set`. Plan mode turns each of those asks
into a deny through `plan_mode_harden`.

On an invalid branch `EnterPlanMode` passes in every mode. `ExitPlanMode`
and `ToolSearch` pass only while `permission_mode` is plan.

The disclosure check parses each line that holds the raw boundary token.
Only an entry with type `system` and subtype `compact_boundary` counts. A
tool argument with the same text never hides the real boundary.

The Claude `Stop` registration of the reinjection hook checks the compaction
disclosure. The check reads the transcript backward in 4 MiB chunks up to
64 MiB. It finds the last `compact_boundary` entry and the next
`isCompactSummary` entry. It blocks one turn end unless later assistant text
holds a closed fenced block with the first line `COMPACTION TEXT DISCLOSURE`.
The block body must contain the summary text after whitespace normalization.
These cases let the turn end with a notice:

- a missing or unreadable transcript
- a boundary with no summary entry
- a scan that reaches 64 MiB without a boundary

The check covers only the disclosure. It cannot verify the stop, plan mode,
or continuation claims. Codex exposes no assistant output to a stop hook.
Codex disclosure stays unverified.

The check blocks once per turn end. Claude sets `stop_hook_active` on the
retry, and the check then lets the turn end. As a result, the retry can end
without a disclosure. Every Stop hook here keeps that guard. A check without
it would trap a session that cannot produce the disclosure.

`INTERACTIVE_MODES` lists the `permission_mode` values in which a person can
answer a gated prompt. An unrecognized value denies a gated verdict. The
current behavior correctly handles `bypassPermissions`. A future interactive
mode would also deny. A legitimate gated action would then fail closed. Review
the list when Claude Code adds a mode.

A broad read command triggers an infrastructure scan of up to 20000 files.
Each hook call starts a new process. As a result, the scan cache lasts one hook
call. A second broad read in a later call scans again.

The editor tool inode walk for tests with hard links runs only when `st_nlink > 1`.
The walk skips `.git`, `node_modules`, `.venv`, and `__pycache__`. The walk
carries a budget.
Budget exhaustion returns an incomplete result. The caller gates an incomplete
result conservatively. Directory traversal errors also return an incomplete
result. Candidate stat errors produce the same result. An incomplete result
prevents write clearance.

The Python classifiers receive synthetic hook payloads for PowerShell and CMD
coverage. Coverage lacks exercised live PowerShell and CMD tool calls.

The infrastructure sweep reads the manifest prefix of the file that the
check names, on every check.
A cached prefix would classify a file by content the file no longer holds.
The gate reads the file each time.
The cost falls on the corpus worker instead.
`tests/gate_corpus.py` allows thirty seconds for one request, because a
sweep over a large repository reads thousands of files before it answers.
The repository ignore rules never prune the sweep.
A repository author controls those rules, and the rules must not decide
which files the sweep reads.

### Single route for gate files

The shell gate catch-all treats a program as a reader of the gate files it
names only under these conditions:

- The program name is on the reader list.
- The name carries no path.
- The shell resolves it as a builtin, or PATH finds it in a system
  directory: `/bin`, `/usr/bin`, `/sbin`, `/usr/sbin`, the Windows
  `System32` folder, or the Git for Windows binary folders. The directory
  that holds the PATH entry decides. A link there counts. A link elsewhere
  does not, wherever it points.

A reader found anywhere else, or not found, counts as a writer. The shell
can see another PATH than the hook. A system directory holds the same
program under both. A shell alias or function named like a system reader
escapes the check, as does one that the same command defines earlier.

A leading `PATH` or `PATHEXT` assignment voids the reader exemption for its
command. An export of either variable asks in Bash and CMD. PowerShell
`Set-Item` on either requests consent. A `$env:` assignment already denies as a
dynamic command name. A change that a sourced script or a profile makes
escapes these checks.

A candidate may add gate inventory entries. The transaction refuses a
candidate that drops one. The candidate route text must equal the live
route text exactly. Only a direct edit by a person changes it.

A candidate may remove workflow declarations and add `consent-read` or
`consent-write` lines in either workflow list. The transaction refuses an
added or changed line with any other verdict. Only a direct edit by a
person adds a workflow that runs without a prompt.

An interpreter that runs a gate file denies unless the whole command is a
declared workflow in `hooks/workflow-scripts.txt`. An inspect-only workflow
treats every operand as a read. That list is a gate file. Only the
staging transaction changes it. Inline code after `-c`, `-e`, or `--eval`
denies on a plain substring match of an inventory entry. A path that the
code builds at run time escapes the match.

`scripts/verify_gate_modules.py` checks syntax and name resolution only. It
also reports a simple module statement that reads its own unbound target
and an import of a module that neither the tree nor the standard library
holds. A module that raises at import for another reason passes the
verifier. The
transaction's post-install checks run the installed hooks.

`hooks/enforce_staged_gate_edits.py` holds the one copy of the gate
inventory and the route text. `hooks/_gate_core.py` reads both as literal
data. An unreadable copy denies every gate file check.

A platform without a no-follow file open, such as Windows, has no route to
change gate files. The transaction refuses there and names escalation to the
active human.

## Coverage baseline

The suites run each gate as a subprocess. Tracing uses a `sitecustomize` module
on `PYTHONPATH`. Supported runtimes use local `sys.monitoring` line events when
the coverage tool slot remains available. Other runtimes use a `sys.settrace`
fallback limited to the target. Both implementations record only hook source lines.
The baseline records unreached statements by function. Each entry requires a
reason.

- The `_bash_parser` entries and the Bash and PowerShell parser entries retain
  malformed branches and missing-operand branches. The entries also retain
  alternate `env -S`, direct-caller, and maximum-depth branches. Subprocess
  entry points reject some branches earlier. Other branches require syntactic
  forms outside the regression corpus.
- The Git config and repository discovery helpers, including
  `_apply_git_config_argument`, `_apply_git_path_argument`,
  `_environment_config`, `_parent_repository_dir`, and
  `_read_invocation_configs`, retain bounds and missing optional files. The
  helpers also retain invalid-key and filesystem-error arms. The suite exercises
  representative fail-closed classes and executable settings. Equivalent arms
  remain outside coverage.
- The commit and push context helpers,
  `_alias_write_label`, and both enforcement handlers retain malformed global
  options. The same functions retain alias-cycle and alias-depth variants.
  Absent config sources and error-reporting arms also remain.
  `tests/test_gate_core_unreached_branches.py` reaches every statement of
  `_shell_alias_write_label`, `_account_delete_command`, and
  `_github_command_args`.
- `_is_system_root`, `_mentions_device`,
  `device_write_verdict`, `forge_verdict`,
  `logging_verdict`, `mass_operation_verdict`, `posix_delete_verdict`,
  `remote_execution_verdict`, `schedule_verdict`, and `unparseable_verdict`
  retain platform, device, mount, and uncommon-program arms.
  Corpus rows exercise representative outcomes. The corpus avoids building
  real devices or mounts.
- `_protected_path` uses an explicit `ntpath` cross-drive case. This case lets Linux
  and Windows reach the same defensive `ValueError` branch.
- `_pages_deployment_path_verdict` and the added path-validation statements in
  `cloudflare_pages_verdict` retain four statements the tracer misses. The
  Cloudflare regression tests exercise these branches through direct verdicts,
  persistent shell gates, and a fresh Bash subprocess. The coverage runner
  still records no trace for these four statements. Keep the measured limit in
  the baseline until the subprocess tracer can attribute this import path.
- `is_test_path` retains alternate Windows path-component and drive-relative
  arms. Representative test paths and ordinary paths cover each verdict.
- `is_protected_infrastructure_path` retains two unreached statements.
  The Kubernetes values file name match reaches the protected set only for a
  YAML extension.
  `tests/test_infrastructure_values_scope.py` covers the protected YAML names
  and the unprotected source names.
- `su_target_verdict` retains malformed option sequences, unsupported option
  operands, and direct-caller token shapes. Corpus rows cover missing, root,
  fixed non-root, dynamic, and command-payload targets.
- `_cmd_parser` functions retain arms for empty segments, terminal carets,
  unmatched expansion, the size limit, and malformed direct callers. Synthetic CMD rows
  cover complete, dynamic, malformed, empty, and bounded command parsing.
- `_platform_policy` functions retain alternate endpoint syntax and uncommon
  macOS or Linux program-family arms. Cross-host tests cover every verdict and
  representative programs without invoking native platform tools.
- `block_destructive_cmd` classifiers retain missing operands, alternate curl
  flags, service query forms, and direct-caller parse states. Synthetic payloads
  cover destructive, persistence, discovery, transfer, and interpreter paths.
- The PowerShell `_interpreter_verdict` retains an uncommon parser state after
  a recognized interpreter. Shared corpus rows cover fixed scripts, command
  payloads, dynamic targets, and plain shell transitions.
- Branch enforcement retains malformed lifecycle payloads and uncommon Git target positions in
  `handle_context_event` and `_run`.
  Hook tests cover every lifecycle event and client consent response.
  Tests also cover exact recovery, aliases, metadata, and branch publication.
- `read_payload`, `resolved_under`, and `sanitize` retain defensive exceptions
  and direct-caller bounds. Hook entry points reject those states earlier.
- `_branch_from_git_directory` retains the post-resolution containment check for a replaced
  or linked `.git/HEAD`. A portable test cannot create that filesystem race.
- `load_policy` retains the post-read size check for policy growth after
  `lstat`. A deterministic test cannot create that filesystem race.
- The consent entries retain cross-drive path handling, absent path fields, and
  the top-level exception boundary. Narrow OS-boundary tests cover out-of-tree
  paths and open errors. The tests also cover the hard link budget and ordinary
  denial paths.

CI runs `scripts/check_hook_coverage.py`. The script compares the run against
`hook-coverage-baseline.json`. Per-function counts prevent churn from edits
above a function. The script fails when a function gains unreached statements.
Such statements represent new code outside test coverage. The script also fails
when a function loses unreached statements. Such a loss marks a stale baseline.
The checker runs each test class in a separate process. Up to four workers run
concurrently. The scheduler submits only enough shards to fill active workers.
It stops submission after the first failure. It terminates active process trees
before joining workers. Measured long-running shards start first. Resource-heavy
shards run alone. Ordinary shards use every worker after that lane completes.
Classifier-heavy suites reuse one hook process within each isolated class
process. Selected CLI suites reuse one loaded entrypoint and restore argv,
stdin, cwd, and environment after every request. Fresh-process smoke cases
retain coverage of the process entry point. Start notices, completion notices, and
10-second heartbeats expose progress. A 30-second ordinary per-class timeout
and a 180-second resource-heavy timeout terminate the process tree and fail the
check. Coverage comparison starts only after every worker succeeds.

Every baseline entry requires a reason in this document. An unexplained entry
represents untested code. A recorded exception requires an explanation.

The baseline tool conservatively refuses baseline writes as root.
Tests of permission modes use real files. Narrow patches at `os.open` and `os.stat`
exercise error boundaries independently of account privileges. As a result,
Windows and Linux record the same consent-hook branches.
