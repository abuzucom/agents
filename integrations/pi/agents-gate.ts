/**
 * Route pi tool calls through the policy broker.
 *
 * The adopted policy registers gates for Claude, Codex, Gemini, and
 * Antigravity. pi runs in this repository as an agent client, and no
 * registration covers it. This extension closes that gap by asking the
 * broker in `broker/pi_broker.py` for a decision before every pi tool call
 * runs.
 *
 * The broker runs the unchanged canonical gates outside the repository. It
 * pins the digest of every gate in the decision path and records every
 * decision in an append-only log.
 *
 * The extension holds no policy of its own. It forwards the call, reads the
 * decision, and blocks the call when the decision denies it. A decision that
 * needs an answer from a human reaches the operator through a terminal
 * dialog that shows the act. The extension asks the broker again after the
 * operator accepts. The act runs only when the broker still does not deny it
 * and the request did not change. The log records each ask and holds no
 * record of the answer.
 *
 * Load the extension without a project resource directory:
 *
 *     pi -e integrations/pi/agents-gate.ts
 *
 * The repository does not adopt a `.pi` directory, so the extension ships in
 * the repository tree and the operator names it on the command line.
 */
import { spawn } from "node:child_process";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import type {
	ExtensionAPI,
	ExtensionContext,
	ToolCallEvent,
	ToolCallEventResult,
} from "@earendil-works/pi-coding-agent";

const ROOT = join(dirname(fileURLToPath(import.meta.url)), "..", "..");
const BROKER_SCRIPT = join(ROOT, "broker", "pi_broker.py");
const BROKER_TIMEOUT_MS = 120000;
const MAX_OUTPUT_CHARACTERS = 1048576;
const MAX_DIAGNOSTIC_CHARACTERS = 4096;
const DEFAULT_PYTHON = "python";
const MAX_DISPLAY_CHARACTERS = 2000;
const MAX_ARGUMENT_CHARACTERS = 4000;
const MAX_ARGUMENT_LINES = 60;
const MAX_ACT_CHARACTERS = 16000;
const TERMINAL_MODE = "tui";
const CODE_POINT_RADIX = 16;
const SHELL_TOOLS: ReadonlySet<string> = new Set(["bash", "powershell"]);
// These characters print nothing, reorder the text around them, or look like
// an ordinary space. U+2800 is a blank Braille cell.
const HIDDEN_CHARACTERS = /[\p{C}\p{Zl}\p{Zp}\p{Default_Ignorable_Code_Point}\u2800]|(?! )\p{Zs}/gu;

export interface BrokerDecision {
	decision: "allow" | "deny" | "ask";
	reason?: string;
	context?: string;
	warning?: string;
	approval?: string;
	record?: string;
}

interface PolicyRequest extends Record<string, unknown> {
	tool: string;
	arguments: Record<string, unknown>;
	cwd: string;
}

function pythonExecutable(): string {
	return process.env.PI_POLICY_PYTHON || DEFAULT_PYTHON;
}

/**
 * Run one broker command for one request.
 *
 * The extension sends only `decide`. The signature keeps `approve` for
 * callers that import this function. The broker runs the canonical gates and
 * records the outcome. Every failure path denies, because a call the policy
 * cannot clear must not reach the operating system.
 */
export function runBroker(command: "decide" | "approve", request: Record<string, unknown>): Promise<BrokerDecision> {
	return new Promise<BrokerDecision>((resolve) => {
		const child = spawn(pythonExecutable(), ["-E", "-s", BROKER_SCRIPT, command], {
			cwd: ROOT,
			stdio: ["pipe", "pipe", "pipe"],
		});
		let stdout = "";
		let diagnostics = "";
		let settled = false;
		const finish = (decision: BrokerDecision): void => {
			if (settled) {
				return;
			}
			settled = true;
			clearTimeout(timer);
			resolve(decision);
		};
		const timer = setTimeout(() => {
			child.kill();
			finish({ decision: "deny", reason: "the policy broker did not answer within the time bound" });
		}, BROKER_TIMEOUT_MS);
		child.stdout.setEncoding("utf8");
		child.stdout.on("data", (chunk: string) => {
			stdout += chunk;
			if (stdout.length > MAX_OUTPUT_CHARACTERS) {
				child.kill();
				finish({ decision: "deny", reason: "the policy broker response exceeded the inspection bound" });
			}
		});
		child.stderr.setEncoding("utf8");
		child.stderr.on("data", (chunk: string) => {
			diagnostics = (diagnostics + chunk).slice(0, MAX_DIAGNOSTIC_CHARACTERS);
		});
		child.on("error", (error: Error) => {
			finish({ decision: "deny", reason: `the policy broker could not run: ${error.message}` });
		});
		child.on("close", (code: number | null) => {
			if (settled) {
				return;
			}
			const parsed = parseDecision(stdout);
			if (!parsed) {
				const detail = diagnostics.trim();
				finish({
					decision: "deny",
					reason: detail || `the policy broker returned no readable decision (exit ${code})`,
				});
				return;
			}
			finish(parsed);
		});
		child.stdin.on("error", () => {
			// The broker can exit before reading the request.
		});
		child.stdin.end(JSON.stringify(request));
	});
}

function parseDecision(stdout: string): BrokerDecision | undefined {
	const text = stdout.trim();
	if (!text) {
		return undefined;
	}
	let parsed: unknown;
	try {
		parsed = JSON.parse(text);
	} catch {
		return undefined;
	}
	if (!parsed || typeof parsed !== "object") {
		return undefined;
	}
	const candidate = parsed as BrokerDecision;
	if (candidate.decision !== "allow" && candidate.decision !== "deny" && candidate.decision !== "ask") {
		return undefined;
	}
	return candidate;
}

function denialText(decision: BrokerDecision): string {
	return [decision.reason, decision.context].filter((part) => Boolean(part)).join("\n\n");
}

/**
 * Replace each character a person cannot see with its code point.
 *
 * The dialog echoes text that came from the tool arguments. A hidden
 * character could otherwise make one act look like another.
 */
function visibleText(text: string): string {
	return text.replace(HIDDEN_CHARACTERS, (character) => {
		const codePoint = character.codePointAt(0) ?? 0;
		return `<U+${codePoint.toString(CODE_POINT_RADIX).toUpperCase().padStart(4, "0")}>`;
	});
}

/** Reduce broker output to bounded visible text before it reaches the dialog. */
function displayText(text: string): string {
	return text.slice(0, MAX_DISPLAY_CHARACTERS).split("\n").map(visibleText).join("\n");
}

/** Return one argument as marked lines, or undefined for an oversized shell argument. */
function describeArgument(tool: string, name: string, value: unknown): string | undefined {
	const text = typeof value === "string" ? value : (JSON.stringify(value) ?? String(value));
	const shown = text.slice(0, MAX_ARGUMENT_CHARACTERS).split("\n").slice(0, MAX_ARGUMENT_LINES);
	const shownCharacters = shown.join("\n").length;
	const oversized = shownCharacters < text.length;
	if (oversized && SHELL_TOOLS.has(tool)) {
		return undefined;
	}
	const cut = oversized ? ` (cut: first ${shownCharacters} of ${text.length} characters)` : "";
	// The line marker keeps argument text from posing as dialog text.
	const lines = shown.map((line) => `  | ${visibleText(line)}`);
	return [`${visibleText(name)}${cut}:`, ...lines].join("\n");
}

/**
 * Describe the act that a person is about to accept.
 *
 * The result is undefined when the dialog cannot show enough of the act. A
 * shell command must fit whole, because its end can change what it does.
 */
function describeAct(request: PolicyRequest): string | undefined {
	const parts = [`Tool: ${visibleText(request.tool)}`, `Directory: ${visibleText(request.cwd)}`];
	for (const [name, value] of Object.entries(request.arguments)) {
		const described = describeArgument(request.tool, name, value);
		if (described === undefined) {
			return undefined;
		}
		parts.push(described);
	}
	const act = parts.join("\n");
	return act.length > MAX_ACT_CHARACTERS ? undefined : act;
}

/** Copy the call, because another extension can change `event.input` in place. */
function copyRequest(event: ToolCallEvent, ctx: ExtensionContext): PolicyRequest {
	return {
		tool: event.toolName,
		arguments: structuredClone(event.input) as Record<string, unknown>,
		cwd: ctx.cwd,
	};
}

function blockCall(reason: string): ToolCallEventResult {
	return { block: true, reason };
}

/**
 * Put one ask to the person at the terminal and return a block, or undefined
 * to let the act run.
 *
 * RPC mode also offers dialogs, but the connected program answers them. Only
 * the terminal interface carries an answer from a person.
 */
async function askPerson(
	event: ToolCallEvent,
	ctx: ExtensionContext,
	request: PolicyRequest,
	decision: BrokerDecision,
): Promise<ToolCallEventResult | undefined> {
	const gateReason = denialText(decision) || "the act needs an answer from the active human";
	if (!ctx.hasUI || ctx.mode !== TERMINAL_MODE) {
		return blockCall(`${gateReason}\n\nOnly a person at the pi terminal interface can accept this act.`);
	}
	const act = describeAct(request);
	if (act === undefined) {
		return blockCall(`${gateReason}\n\nThe act is too long to show whole. Split it into shorter calls.`);
	}
	const accepted = await ctx.ui.confirm(
		"The policy broker needs an answer from you",
		`Allow this act?\n\n${act}\n\n${displayText(gateReason)}`,
	);
	if (!accepted) {
		return blockCall(gateReason);
	}
	return checkAcceptedAct(event, ctx, decision);
}

/**
 * Ask the broker again after a person accepted the act.
 *
 * The branch, the gates, or the arguments can change while the dialog is
 * open. A deny still blocks. A new request digest means that the person saw
 * another act.
 */
async function checkAcceptedAct(
	event: ToolCallEvent,
	ctx: ExtensionContext,
	shown: BrokerDecision,
): Promise<ToolCallEventResult | undefined> {
	const current = await runBroker("decide", copyRequest(event, ctx));
	if (current.decision === "deny") {
		return blockCall(denialText(current) || "the policy broker denied the accepted act");
	}
	if (!shown.record || current.record !== shown.record) {
		return blockCall("the act changed after the person accepted it. Run the call again");
	}
	return undefined;
}

/**
 * Register the pi policy broker client.
 *
 * The session start reports the branch preflight and the identity advisory.
 * Every tool call asks the broker for a decision, and a denial blocks the
 * call before it reaches the operating system. A decision that needs an
 * answer from a human reaches the operator through a terminal dialog.
 */
export default function agentsGate(pi: ExtensionAPI): void {
	pi.on("session_start", async (_event, ctx) => {
		const decision = await runBroker("decide", { cwd: ctx.cwd });
		if (decision.decision === "deny") {
			if (ctx.hasUI) {
				ctx.ui.notify(`pi policy gate blocked this session.\n${denialText(decision)}`, "warning");
			}
			return;
		}
		if (decision.warning && ctx.hasUI) {
			ctx.ui.notify(decision.warning, "warning");
		}
	});

	pi.on("tool_call", async (event, ctx) => {
		const request = copyRequest(event, ctx);
		const decision = await runBroker("decide", request);
		if (decision.decision === "allow") {
			return undefined;
		}
		if (decision.decision === "ask") {
			return askPerson(event, ctx, request, decision);
		}
		return blockCall(denialText(decision) || "the policy broker denied this call");
	});
}
