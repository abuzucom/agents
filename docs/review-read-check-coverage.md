# Review read check coverage

Issue 292 tracks review read check coverage on Antigravity, Pi, and Gemini.
This record lists the inputs each client exposes to a check. It also states
the gaps that remain.

## Status

`main` holds no review read check. Pull request 293 added
`hooks/check_review_reads.py` and the AGENTS.md Review comments rule. That
pull request closed without a merge on 2026-12-14. Its branch no longer
exists. Every extension in this record depends on a later change that adds
the check again. No repository check enforces the Review comments rule today.

## Inputs the check reads

The pull request 293 design reads these inputs:

- the final reply text
- each GitHub fetch command and its complete output
- each file read and grep result that a reply cites
- the human prompts that hold a quoted decision
- a session id for per-session records

## Client inputs

| Client | End-of-turn event | Reply text | Tool output | Human prompt | Session id |
|---|---|---|---|---|---|
| Claude Code | `Stop` | transcript | transcript | transcript | yes |
| Codex | `Stop` | transcript | transcript | transcript | yes |
| Gemini | `AfterAgent` | `prompt_response` | `AfterTool` `tool_response` | `BeforeAgent` `prompt` | yes |
| Antigravity | none | none | none | none | no |
| Pi | `agent_before_settle` | session entries | `tool_result` | `input` | session file |

## Gemini

The repository registers Gemini `SessionStart`, `BeforeModel`,
`BeforeTool`, `PreCompress`, and `AfterAgent` hooks. Pull request 293 stated
that Gemini hooks see no transcript. The Gemini CLI hook reference at
`https://geminicli.com/docs/hooks/reference/` lists `transcript_path` in the
base input of every hook. The same reference documents these fields:

- `AfterTool` carries `tool_name`, `tool_input`, and `tool_response`.
- `BeforeAgent` carries `prompt`.
- `AfterAgent` carries `prompt`, `prompt_response`, and `stop_hook_active`.

An `AfterTool` registration can record each fetch output below
`.scratch/<session id>/`. A `BeforeAgent` registration can record each human
prompt in the same place. The `AfterAgent` check can then run the full
section, count, and decision checks. A `transcript_path` read can replace
both records if the transcript holds tool outputs. No test in this
repository confirms the transcript format. Verify it against a running
Gemini CLI before the check reads it.

## Antigravity

`.agents/hooks.json` registers `PreInvocation` and `PreToolUse` only.
Antigravity passes no session id. The repository documents no event after a
reply. A `PreToolUse` hook sees tool input before execution. It sees no tool
output and no reply. No review read check can run on Antigravity with these
events. Register the check when Antigravity exposes an event after a reply.

## Pi

Pi runs repository gates through `broker/pi_broker.py` and
`hooks/pi_client_gate.py`. The extension at `abuzucom/pi-neapple-pizza`
commit `65f441a5f3f872fddaee7dd72d06fe15bdcfc17b` under `integrations/pi/`
subscribes to `session_start` and `tool_call` only. The broker log
`decisions.jsonl` records the tool name, decision, and reason of each call.
It holds no tool output.

The Pi extension API in `packages/coding-agent/docs/extensions.md` of that
commit offers more events:

- `input` fires with the text of each human prompt.
- `tool_result` fires with each tool result. `tool_execution_end` fires for
  every finalized call.
- `message_end` fires for every message, including the assistant reply.
- `agent_before_settle` is the last actionable boundary of a run. A handler
  can append session entries and request one continuation.
- `ctx.sessionManager` holds the session entries.

A Pi check fits this shape:

1. The extension handles `agent_before_settle`.
2. It sends the reply text, the fetch outputs, and the human prompts of the
   run to the broker as one request.
3. The broker runs `hooks/pi_client_gate.py --event reply`. The gate runs
   the review read check with `--client pi`.
4. A failing check returns a reason. The extension appends a hidden custom
   message with that reason and requests one continuation.
5. A second failure in the same run passes with a note. That limit follows
   the one block per stop of the Claude Code check.

This shape needs changes in three places:

- a new `--event reply` mode in `hooks/pi_client_gate.py`
- a broker request type in `broker/pi_broker.py`
- an `agent_before_settle` handler in the extension repository

The `hooks/pi_client_gate.py` change edits a protected file under Rule 22.
The extension change needs a pin update in this repository.

## Remaining limits

- Antigravity exposes no event for this check.
- The Gemini design depends on documented payload fields. No repository test
  covers a live Gemini payload.
- The Pi design depends on extension events at the pinned commit. A later
  Pi release can change those events.
- The pull request 293 check matches phrases. A reply that avoids the
  trigger terms skips the check on every client.
