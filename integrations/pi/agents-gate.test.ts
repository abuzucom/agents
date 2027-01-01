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
import { copyFileSync, existsSync, mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { delimiter, dirname, join, relative } from "node:path";
import test from "node:test";
import { fileURLToPath, pathToFileURL } from "node:url";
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
	assert.deepEqual(summarizeRecords(), [["bash", "allow"]]);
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
	assert.deepEqual(summarizeRecords(), [["session", "allow"]]);
});

test("the session start reports a broker deny", async () => {
	const repository = createRepository();
	runGit(repository, "checkout", "-q", "main");
	pinBroker();
	const { handlers, notifications } = registerExtension();
	const handler = handlers.get("session_start");
	assert.ok(handler);
	await handler({ reason: "startup" }, context(repository, notifications));
	assert.equal(notifications.length, 1);
	assert.match(notifications[0], /pi policy gate blocked this session/);
	assert.deepEqual(summarizeRecords(), [["session", "deny"]]);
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

function readRecords(): { decision: string; request: string; tool: string }[] {
	const log = readFileSync(join(process.env.PI_BROKER_STATE ?? "", "decisions.jsonl"), "utf8");
	return log
		.trim()
		.split("\n")
		.map((line) => JSON.parse(line));
}

/** Return the tool and the decision of every broker record. */
function summarizeRecords(): string[][] {
	return readRecords().map((record) => [record.tool, record.decision]);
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

const ALLOWED_CALL = { toolName: "bash", input: { command: "echo hello" } };
// The stub broker replaces this text with the identifier of the request it read.
const REQUEST_ID_MARK = "REQUEST-ID";
const STUB_BROKER = `import json, pathlib, sys
request = json.loads(sys.stdin.read())
answer = (pathlib.Path(__file__).parent / "answer.txt").read_text(encoding="utf-8")
print(answer.replace("${REQUEST_ID_MARK}", str(request.get("requestId"))))
`;

/** Return the tool call handler of an extension copy whose broker prints a fixed answer. */
async function createStubHandler(answer: string, broker = STUB_BROKER): Promise<ToolCallHandler> {
	const root = createFixtureDirectory(tmpdir(), "pi-stub-broker-");
	const extension = join(root, "integrations", "pi", "agents-gate.ts");
	mkdirSync(dirname(extension), { recursive: true });
	mkdirSync(join(root, "broker"));
	writeFileSync(join(root, "package.json"), '{"type":"module"}\n');
	writeFileSync(join(root, "broker", "pi_broker.py"), broker);
	writeFileSync(join(root, "broker", "answer.txt"), answer);
	copyFileSync(join(ROOT, "integrations", "pi", "agents-gate.ts"), extension);
	const copy = (await import(pathToFileURL(extension).href)) as { default: typeof agentsGate };
	const handlers = new Map<string, ToolCallHandler>();
	const pi: FakePi = {
		on: (name, handler): void => {
			handlers.set(name, handler);
		},
	};
	copy.default(pi as unknown as ExtensionAPI);
	const handler = handlers.get("tool_call");
	assert.ok(handler);
	return handler;
}

/** Run one body with changed environment variables and restore them afterwards. */
async function withEnvironment(changes: Record<string, string>, body: () => Promise<void>): Promise<void> {
	const previous = Object.keys(changes).map((name): [string, string | undefined] => [name, process.env[name]]);
	Object.assign(process.env, changes);
	try {
		await body();
	} finally {
		for (const [name, value] of previous) {
			if (value === undefined) {
				delete process.env[name];
			} else {
				process.env[name] = value;
			}
		}
	}
}

/** Create a directory whose Python files cannot run as an interpreter. */
function createBrokenInterpreters(parent: string): string {
	const directory = createFixtureDirectory(parent, "pi-broken-python-");
	for (const name of ["python", "python3", "python.exe", "python3.exe"]) {
		writeFileSync(join(directory, name), "no interpreter\n", { mode: 0o755 });
	}
	return directory;
}

function prependPath(directory: string): Record<string, string> {
	return { PATH: `${directory}${delimiter}${process.env.PATH ?? ""}` };
}

test("an answer that names the request allows the call", async () => {
	const handler = await createStubHandler(`{"decision":"allow","requestId":"${REQUEST_ID_MARK}"}`);
	assert.equal(await handler(ALLOWED_CALL, context(ROOT, [])), undefined);
});

test("an answer that names another request blocks the call", async () => {
	const handler = await createStubHandler('{"decision":"allow","requestId":"another-request"}');
	assertBlocked(await handler(ALLOWED_CALL, context(ROOT, [])), /another request/);
});

test("an answer that names no request blocks the call", async () => {
	const handler = await createStubHandler('{"decision":"allow"}');
	assertBlocked(await handler(ALLOWED_CALL, context(ROOT, [])), /another request/);
});

test("an ask that names another request shows no dialog", async () => {
	const handler = await createStubHandler('{"decision":"ask","record":"r","requestId":"another-request"}');
	const dialog: Dialog = { prompts: [], answer: () => true };
	assertBlocked(await handler(ALLOWED_CALL, dialogContext(ROOT, dialog)), /another request/);
	assert.equal(dialog.prompts.length, 0);
});

test("a deny keeps its reason without a request identifier", async () => {
	const handler = await createStubHandler('{"decision":"deny","reason":"the stub denied the call"}');
	assertBlocked(await handler(ALLOWED_CALL, context(ROOT, [])), /the stub denied the call/);
});

test("an unreadable broker answer blocks the call", async () => {
	const handler = await createStubHandler("no decision");
	assertBlocked(await handler(ALLOWED_CALL, context(ROOT, [])), /no readable decision/);
});

test("a broker that fails blocks the call with its error", async () => {
	const handler = await createStubHandler("", 'raise SystemExit("the stub broker failed")\n');
	assertBlocked(await handler(ALLOWED_CALL, context(ROOT, [])), /the stub broker failed/);
});

test("a broker without a pin blocks the call", async () => {
	const repository = createRepository();
	process.env.PI_BROKER_STATE = createFixtureDirectory(tmpdir(), "pi-broker-test-");
	const handler = registerExtension().handlers.get("tool_call");
	assert.ok(handler);
	assertBlocked(await handler(ALLOWED_CALL, context(repository, [])), /pin/);
});

test("an interpreter outside the fixed names blocks the call", async () => {
	const repository = createRepository();
	pinBroker();
	const handler = registerExtension().handlers.get("tool_call");
	assert.ok(handler);
	for (const value of [process.execPath, "node", "./python", "python "]) {
		await withEnvironment({ PI_POLICY_PYTHON: value }, async () => {
			assertBlocked(await handler(ALLOWED_CALL, context(repository, [])), /PI_POLICY_PYTHON/);
		});
	}
	assert.equal(existsSync(join(process.env.PI_BROKER_STATE ?? "", "decisions.jsonl")), false);
});

test("an interpreter below the repository never runs the broker", async () => {
	const repository = createRepository();
	pinBroker();
	const handler = registerExtension().handlers.get("tool_call");
	assert.ok(handler);
	const planted = createBrokenInterpreters(STAGING);
	for (const directory of [planted, relative(ROOT, planted)]) {
		await withEnvironment(prependPath(directory), async () => {
			assert.equal(await handler(ALLOWED_CALL, context(repository, [])), undefined);
		});
	}
	assert.deepEqual(summarizeRecords(), [
		["bash", "allow"],
		["bash", "allow"],
	]);
});

test("a path without an interpreter blocks the call", async () => {
	const handler = await createStubHandler(`{"decision":"allow","requestId":"${REQUEST_ID_MARK}"}`);
	await withEnvironment({ PATH: createFixtureDirectory(tmpdir(), "pi-empty-path-") }, async () => {
		assertBlocked(await handler(ALLOWED_CALL, context(ROOT, [])), /no Python interpreter/);
	});
});
