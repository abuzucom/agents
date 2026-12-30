/**
 * Exercise the pi extension against the policy broker.
 *
 * The test drives the extension the way pi does. It supplies a tool call and
 * a session directory, and it reads the block decision the extension returns.
 * The broker and the canonical gates run for real. Each pin starts an empty
 * broker state directory. Fixture repositories sit below `.gate-staging/`,
 * because the broker can refuse a session directory outside its repository.
 */
import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join } from "node:path";
import test from "node:test";
import { fileURLToPath } from "node:url";
import type { ExtensionAPI } from "@earendil-works/pi-coding-agent";
import agentsGate from "./agents-gate.ts";

const ROOT = join(dirname(fileURLToPath(import.meta.url)), "..", "..");
const BROKER = join(ROOT, "broker", "pi_broker.py");
const PYTHON = process.env.PI_POLICY_PYTHON || "python";

type ToolCallHandler = (event: unknown, ctx: unknown) => Promise<unknown>;

const STAGING = join(ROOT, ".gate-staging");
const OVERLONG_BRANCH_COUNT = 600;
const fixtures: string[] = [];

test.after(() => {
	for (const fixture of fixtures) {
		rmSync(fixture, { recursive: true, force: true });
	}
});

function createFixtureDirectory(parent: string, prefix: string): string {
	const directory = mkdtempSync(join(parent, prefix));
	fixtures.push(directory);
	return directory;
}

function runGit(repository: string, ...arguments_: string[]): void {
	execFileSync("git", arguments_, { cwd: repository, stdio: "pipe" });
}

function createRepository(): string {
	mkdirSync(STAGING, { recursive: true });
	const repository = createFixtureDirectory(STAGING, "pi-gate-");
	runGit(repository, "init", "-q", "-b", "main");
	runGit(repository, "config", "user.name", "Test User");
	runGit(repository, "config", "user.email", "test@example.com");
	writeFileSync(join(repository, "README.md"), "# Fixture\n");
	runGit(repository, "add", "README.md");
	runGit(repository, "commit", "-q", "-m", "feat: add fixture");
	runGit(repository, "checkout", "-q", "-b", "feat/pi-adapter-test");
	return repository;
}

function pinBroker(): void {
	process.env.PI_BROKER_STATE = createFixtureDirectory(tmpdir(), "pi-broker-test-");
	execFileSync(PYTHON, [BROKER, "pin"], { cwd: ROOT, stdio: "pipe" });
}

interface FakePi {
	on(name: string, handler: ToolCallHandler): void;
}

function registerExtension(): { handlers: Map<string, ToolCallHandler>; notifications: string[] } {
	const handlers = new Map<string, ToolCallHandler>();
	const notifications: string[] = [];
	const pi: FakePi = {
		on(name: string, handler: ToolCallHandler): void {
			handlers.set(name, handler);
		},
	};
	agentsGate(pi as unknown as ExtensionAPI);
	return { handlers, notifications };
}

function context(cwd: string, notifications: string[]): unknown {
	return {
		cwd,
		hasUI: true,
		mode: "tui",
		ui: {
			notify: (message: string): void => {
				notifications.push(message);
			},
			confirm: async (): Promise<boolean> => true,
		},
	};
}

test("the extension blocks a destructive shell command", async () => {
	const repository = createRepository();
	pinBroker();
	const { handlers } = registerExtension();
	const handler = handlers.get("tool_call");
	assert.ok(handler);
	const result = await handler({ toolName: "bash", input: { command: "rm -rf /" } }, context(repository, []));
	assert.equal((result as { block?: boolean }).block, true);
});

test("the extension allows an ordinary shell command", async () => {
	const repository = createRepository();
	pinBroker();
	const { handlers } = registerExtension();
	const handler = handlers.get("tool_call");
	assert.ok(handler);
	const result = await handler({ toolName: "bash", input: { command: "echo hello" } }, context(repository, []));
	assert.equal(result, undefined);
});

test("the extension blocks a tool with no canonical inspection path", async () => {
	const repository = createRepository();
	pinBroker();
	const { handlers } = registerExtension();
	const handler = handlers.get("tool_call");
	assert.ok(handler);
	const result = await handler({ toolName: "web_search", input: { query: "anything" } }, context(repository, []));
	assert.equal((result as { block?: boolean }).block, true);
});

test("the session start reports a compliant branch", async () => {
	const repository = createRepository();
	pinBroker();
	const { handlers, notifications } = registerExtension();
	const handler = handlers.get("session_start");
	assert.ok(handler);
	await handler({ reason: "startup" }, context(repository, notifications));
	assert.deepEqual(notifications, []);
});

interface Dialog {
	prompts: string[];
	answer(): boolean;
}

interface AskFixture {
	repository: string;
	event: { toolName: string; input: Record<string, unknown> };
	handler: ToolCallHandler;
}

/** Return a session whose write to an existing test makes the consent gate ask. */
function createAsk(content = "changed\n"): AskFixture {
	const repository = createRepository();
	mkdirSync(join(repository, "tests"));
	for (const name of ["test_first.py", "test_second.py"]) {
		writeFileSync(join(repository, "tests", name), "def test_one():\n    pass\n");
	}
	pinBroker();
	const handler = registerExtension().handlers.get("tool_call");
	assert.ok(handler);
	const path = join(repository, "tests", "test_first.py");
	return { repository, event: { toolName: "write", input: { path, content } }, handler };
}

function dialogContext(cwd: string, dialog: Dialog, overrides: Record<string, unknown> = {}): unknown {
	const confirm = async (_title: string, message: string): Promise<boolean> => {
		dialog.prompts.push(message);
		return dialog.answer();
	};
	return { cwd, hasUI: true, mode: "tui", ui: { notify: (): void => {}, confirm }, ...overrides };
}

function readRecords(): { decision: string; request: string }[] {
	const log = readFileSync(join(process.env.PI_BROKER_STATE ?? "", "decisions.jsonl"), "utf8");
	return log
		.trim()
		.split("\n")
		.map((line) => JSON.parse(line));
}

function assertBlocked(result: unknown, reason: RegExp): void {
	const blocked = result as { block?: boolean; reason?: string } | undefined;
	assert.equal(blocked?.block, true);
	assert.match(blocked?.reason ?? "", reason);
}

test("an accepted act runs after a second decision", async () => {
	const { repository, event, handler } = createAsk();
	const dialog: Dialog = { prompts: [], answer: () => true };
	const result = await handler(event, dialogContext(repository, dialog));
	assert.equal(result, undefined);
	assert.equal(dialog.prompts.length, 1);
	const records = readRecords();
	assert.deepEqual(
		records.map((record) => record.decision),
		["ask", "ask"],
	);
	assert.equal(records[0].request, records[1].request);
});

test("a declined act stays blocked", async () => {
	const { repository, event, handler } = createAsk();
	const dialog: Dialog = { prompts: [], answer: () => false };
	assertBlocked(await handler(event, dialogContext(repository, dialog)), /test_first\.py/);
	assert.equal(dialog.prompts.length, 1);
});

test("a session without an interface blocks an ask", async () => {
	const { repository, event, handler } = createAsk();
	const dialog: Dialog = { prompts: [], answer: () => true };
	const session = dialogContext(repository, dialog, { hasUI: false, mode: "print" });
	assertBlocked(await handler(event, session), /terminal interface/);
	assert.equal(dialog.prompts.length, 0);
});

test("a program cannot accept an act in RPC mode", async () => {
	const { repository, event, handler } = createAsk();
	const dialog: Dialog = { prompts: [], answer: () => true };
	assertBlocked(await handler(event, dialogContext(repository, dialog, { mode: "rpc" })), /terminal interface/);
	assert.equal(dialog.prompts.length, 0);
});

test("a deny after the accept blocks the act", async () => {
	const { repository, event, handler } = createAsk();
	const dialog: Dialog = {
		prompts: [],
		answer: () => {
			runGit(repository, "checkout", "-q", "main");
			return true;
		},
	};
	assertBlocked(await handler(event, dialogContext(repository, dialog)), /branch/);
	assert.equal(readRecords().at(-1)?.decision, "deny");
});

test("arguments that change during the dialog block the act", async () => {
	const { repository, event, handler } = createAsk();
	const dialog: Dialog = {
		prompts: [],
		answer: () => {
			event.input.path = join(repository, "tests", "test_second.py");
			return true;
		},
	};
	assertBlocked(await handler(event, dialogContext(repository, dialog)), /changed after/);
});

test("the dialog shows the act with hidden characters as codes", async () => {
	const { repository, event, handler } = createAsk("first line\nsecond \u202e\u001b[2K line\n");
	const dialog: Dialog = { prompts: [], answer: () => false };
	await handler(event, dialogContext(repository, dialog));
	const [prompt] = dialog.prompts;
	assert.ok(prompt.includes("Tool: write"));
	assert.ok(prompt.includes(`Directory: ${repository}`));
	assert.ok(prompt.includes(`  | ${event.input.path}`));
	assert.ok(prompt.includes("  | first line\n  | second <U+202E><U+001B>[2K line"));
	assert.doesNotMatch(prompt, /[\u202e\u001b]/);
});

test("the dialog marks file content that it cuts", async () => {
	const { repository, event, handler } = createAsk("x".repeat(5000));
	const dialog: Dialog = { prompts: [], answer: () => false };
	await handler(event, dialogContext(repository, dialog));
	assert.match(dialog.prompts[0], /content \(cut: first 4000 of 5000 characters\):/);
});

test("the dialog shows a shell command whole", async () => {
	const { repository, handler } = createAsk();
	const dialog: Dialog = { prompts: [], answer: () => false };
	const command = "git branch -D spare";
	assertBlocked(
		await handler({ toolName: "bash", input: { command } }, dialogContext(repository, dialog)),
		/git branch -D/,
	);
	assert.ok(dialog.prompts[0].includes(`  | ${command}`));
});

test("an overlong shell command blocks without a dialog", async () => {
	const { repository, handler } = createAsk();
	const dialog: Dialog = { prompts: [], answer: () => true };
	const branches = Array.from({ length: OVERLONG_BRANCH_COUNT }, (_value, index) => `spare-${index}`);
	const command = `git branch -D ${branches.join(" ")}`;
	assertBlocked(
		await handler({ toolName: "bash", input: { command } }, dialogContext(repository, dialog)),
		/too long to show/,
	);
	assert.equal(dialog.prompts.length, 0);
});
