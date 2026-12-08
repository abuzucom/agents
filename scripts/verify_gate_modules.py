#!/usr/bin/env python3
"""Verify statically that every gate module in one tree resolves its names.

The verifier parses source and never imports or runs it. A candidate below
.gate-staging is agent-written code. Running that code during verification
would run unreviewed code before the consent-gated install.

A module fails when Python cannot parse it or when a name it reads has no
binding. That covers a renamed definition with stale readers, a stale global
inside a function body, an attribute read from a sibling gate module that
the sibling no longer defines, and a rebound sibling alias. Sibling names
resolve across the hooks and transaction-script groups.

The check covers syntax and name resolution only. A module that raises at
import for another reason, such as a failed file read at module scope,
passes. The transaction's post-install checks run the installed hooks.
"""
import argparse
import ast
import builtins
import re
import symtable
import sys
from pathlib import Path

HOOKS_DIRECTORY = "hooks"
# These scripts run the transaction. A broken copy blocks the only route that
# changes gate files, so the verifier covers them with the hooks.
TRANSACTION_SCRIPTS = (
    "scripts/check_gate_adoption.py",
    "scripts/complete_gate_adoption.py",
    "scripts/verify_gate_modules.py",
)
MODULE_FILE_NAME = re.compile(r"[A-Za-z0-9_]{1,64}\.py")
MAX_SOURCE_BYTES = 4 * 1024 * 1024
MAX_FINDING_CHARACTERS = 200
PRINTABLE_LOW = 32
PRINTABLE_HIGH = 127
MODULE_DUNDERS = frozenset({
    "__annotations__", "__builtins__", "__cached__", "__debug__", "__dict__",
    "__doc__", "__file__", "__loader__", "__name__", "__package__", "__path__",
    "__spec__",
})
KNOWN_NAMES = frozenset(dir(builtins)) | MODULE_DUNDERS
FUNCTION_NODES = (ast.FunctionDef, ast.AsyncFunctionDef)
NAMESPACE_NODES = (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)


class Module:
    """One parsed module and the names it binds at module scope."""

    def __init__(self, label: str, tree: ast.Module, table: symtable.SymbolTable) -> None:
        self.label = label
        self.tree = tree
        self.table = table
        self.bindings = module_bindings(table)


def bounded_finding(text: str) -> str:
    """Return one printable ASCII finding within the length bound.

    Findings reach the model that runs the transaction. Candidate source is
    agent-written, so every character outside printable ASCII is replaced.
    """
    printable = "".join(character if PRINTABLE_LOW <= ord(character) < PRINTABLE_HIGH
                        else "?" for character in " ".join(text.splitlines()))
    return printable[:MAX_FINDING_CHARACTERS]


def module_bindings(table: symtable.SymbolTable) -> frozenset:
    """Return every name a module binds, including globals set in functions."""
    names = {symbol.get_name() for symbol in table.get_symbols()
             if symbol.is_assigned() or symbol.is_imported() or symbol.is_namespace()}
    stack = list(table.get_children())
    while stack:
        child = stack.pop()
        stack.extend(child.get_children())
        names.update(symbol.get_name() for symbol in child.get_symbols()
                     if symbol.is_declared_global() and symbol.is_assigned())
    return frozenset(names)


def eager_children(node: ast.AST) -> list:
    """Return the child nodes Python evaluates when the parent statement runs.

    A function or lambda body runs at call time. Its decorators and default
    values run at definition time. Annotations are skipped because postponed
    evaluation leaves them unevaluated.
    """
    if isinstance(node, (*FUNCTION_NODES, ast.Lambda)):
        arguments = node.args
        children = list(arguments.defaults)
        children.extend(default for default in arguments.kw_defaults if default is not None)
        if isinstance(node, FUNCTION_NODES):
            children.extend(node.decorator_list)
        return children
    if isinstance(node, ast.AnnAssign):
        return [child for child in (node.target, node.value) if child is not None]
    if isinstance(node, ast.arg):
        return []
    return list(ast.iter_child_nodes(node))


def eager_nodes(statement: ast.stmt) -> list:
    """Return every node one module statement evaluates when it runs."""
    nodes = []
    stack = [statement]
    while stack:
        node = stack.pop()
        nodes.append(node)
        stack.extend(eager_children(node))
    return nodes


def node_bindings(node: ast.AST) -> list:
    """Return the names one node binds in the scope that evaluates it."""
    if isinstance(node, ast.Name) and not isinstance(node.ctx, ast.Load):
        return [node.id]
    if isinstance(node, ast.alias):
        return [(node.asname or node.name).split(".")[0]]
    if isinstance(node, NAMESPACE_NODES):
        return [node.name]
    if isinstance(node, ast.ExceptHandler) and node.name:
        return [node.name]
    if isinstance(node, (ast.MatchAs, ast.MatchStar)) and node.name:
        return [node.name]
    if isinstance(node, ast.MatchMapping) and node.rest:
        return [node.rest]
    return []


def module_scope_findings(module: Module) -> list:
    """Return reads at module scope of names no earlier statement bound."""
    findings = []
    bound = set(KNOWN_NAMES)
    for statement in module.tree.body:
        nodes = eager_nodes(statement)
        own = {name for node in nodes for name in node_bindings(node)}
        for node in nodes:
            is_read = isinstance(node, ast.Name) and isinstance(node.ctx, ast.Load)
            if is_read and node.id not in bound and node.id not in own:
                findings.append(f"{module.label}: line {node.lineno}: module scope reads "
                                f"unbound name {node.id}")
        bound.update(own)
    return findings


def function_scope_findings(module: Module) -> list:
    """Return global reads inside functions that no module binding satisfies."""
    findings = []
    known = module.bindings | KNOWN_NAMES
    stack = list(module.table.get_children())
    while stack:
        table = stack.pop()
        stack.extend(table.get_children())
        for symbol in table.get_symbols():
            name = symbol.get_name()
            if symbol.is_global() and symbol.is_referenced() and name not in known:
                findings.append(f"{module.label}: line {table.get_lineno()}: "
                                f"{table.get_name()} reads unbound global {name}")
    return findings


def unsupported_findings(module: Module) -> list:
    """Return constructs whose names the verifier cannot resolve statically."""
    findings = []
    for node in ast.walk(module.tree):
        if isinstance(node, ast.ImportFrom) and any(alias.name == "*" for alias in node.names):
            findings.append(f"{module.label}: line {node.lineno}: star import is not allowed "
                            "in a gate module")
    for statement in module.tree.body:
        if isinstance(statement, FUNCTION_NODES) and statement.name == "__getattr__":
            findings.append(f"{module.label}: line {statement.lineno}: module __getattr__ "
                            "is not allowed in a gate module")
    return findings


def sibling_name(dotted: str, siblings: dict):
    """Return the sibling a plain or package-qualified module name refers to, or None."""
    if dotted in siblings:
        return dotted
    package, separator, name = dotted.rpartition(".")
    if separator and package == HOOKS_DIRECTORY and name in siblings:
        return name
    return None


def import_aliases(module: Module, siblings: dict) -> dict:
    """Return each local access path bound to a sibling module.

    `import _x as y` and `from hooks import _x as y` bind `y`. A dotted
    `import hooks._x` binds the access path `hooks._x`.
    """
    aliases = {}
    for node in ast.walk(module.tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                target = sibling_name(alias.name, siblings)
                if target is not None:
                    aliases[alias.asname or alias.name] = target
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            for alias in node.names:
                target = sibling_name(f"{node.module}.{alias.name}", siblings)
                if target is not None and node.module not in siblings:
                    aliases[alias.asname or alias.name] = target
    return aliases


def access_path(node: ast.AST):
    """Return the dotted text of a Name or Attribute chain, or None."""
    parts = []
    while isinstance(node, ast.Attribute):
        parts.append(node.attr)
        node = node.value
    if not isinstance(node, ast.Name):
        return None
    parts.append(node.id)
    return ".".join(reversed(parts))


def imported_name_findings(module: Module, node: ast.ImportFrom, siblings: dict) -> list:
    """Return names a `from <sibling> import` reads that the sibling does not bind."""
    target = siblings[node.module]
    return [f"{module.label}: line {node.lineno}: {target.label} does not define {alias.name}"
            for alias in node.names
            if alias.name != "*" and alias.name not in target.bindings]


def rebinding_findings(module: Module, aliases: dict) -> list:
    """Return module-scope assignments that rebind a sibling module alias."""
    findings = []
    for statement in module.tree.body:
        for node in eager_nodes(statement):
            is_store = isinstance(node, ast.Name) and not isinstance(node.ctx, ast.Load)
            if is_store and node.id in aliases:
                findings.append(f"{module.label}: line {node.lineno}: rebinds sibling "
                                f"alias {node.id}")
    return findings


def sibling_findings(module: Module, siblings: dict) -> list:
    """Return reads of sibling module names that the sibling does not bind."""
    aliases = import_aliases(module, siblings)
    findings = rebinding_findings(module, aliases)
    for node in ast.walk(module.tree):
        if isinstance(node, ast.ImportFrom) and node.level == 0 and node.module in siblings:
            findings.extend(imported_name_findings(module, node, siblings))
            continue
        if not (isinstance(node, ast.Attribute) and isinstance(node.ctx, ast.Load)):
            continue
        prefix = access_path(node.value)
        if prefix not in aliases:
            continue
        target = siblings[aliases[prefix]]
        if node.attr not in target.bindings:
            findings.append(f"{module.label}: line {node.lineno}: {prefix}.{node.attr} "
                            f"is not defined in {target.label}")
    return findings


def parse_module(path: Path, label: str) -> tuple:
    """Return one parsed module and an empty list, or None and its findings."""
    if path.is_symlink() or not path.is_file():
        return None, [f"{label}: not a regular file"]
    if path.stat().st_size > MAX_SOURCE_BYTES:
        return None, [f"{label}: source exceeds the verification size bound"]
    try:
        source = path.read_bytes().decode("utf-8")
        tree = ast.parse(source, filename=label)
        table = symtable.symtable(source, label, "exec")
    except UnicodeDecodeError:
        return None, [f"{label}: source is not UTF-8"]
    except SyntaxError as error:
        return None, [f"{label}: line {error.lineno}: syntax error"]
    except (RecursionError, MemoryError, ValueError):
        return None, [f"{label}: source cannot be parsed within the verification bounds"]
    return Module(label, tree, table), []


def directory_modules(root: Path, relative_paths: list) -> tuple:
    """Parse every named module and return modules by name plus findings."""
    modules = {}
    findings = []
    for relative in relative_paths:
        module, problems = parse_module(root / relative, relative)
        findings.extend(problems)
        if module is not None:
            modules[Path(relative).stem] = module
    return modules, findings


def gate_module_groups(root: Path) -> tuple:
    """Return the module path groups to verify plus naming findings.

    Each group shares one import namespace. Hooks import hooks. The
    transaction scripts import each other.
    """
    hooks = root / HOOKS_DIRECTORY
    if hooks.is_symlink() or not hooks.is_dir():
        return [], [f"{HOOKS_DIRECTORY}: not a regular directory"]
    findings = []
    hook_paths = []
    for path in sorted(hooks.iterdir()):
        if path.suffix != ".py":
            continue
        if not MODULE_FILE_NAME.fullmatch(path.name):
            findings.append(f"{HOOKS_DIRECTORY}: module file name is not supported")
            continue
        hook_paths.append(f"{HOOKS_DIRECTORY}/{path.name}")
    scripts = [relative for relative in TRANSACTION_SCRIPTS if (root / relative).exists()]
    return [hook_paths, scripts], findings


def verify_tree(root: Path) -> list:
    """Return every finding for the gate modules below one tree root."""
    groups, findings = gate_module_groups(Path(root))
    parsed_groups = []
    for relative_paths in groups:
        modules, problems = directory_modules(Path(root), relative_paths)
        findings.extend(problems)
        parsed_groups.append(modules)
    every_module = {}
    for modules in reversed(parsed_groups):
        every_module.update(modules)
    for modules in parsed_groups:
        # A module's own group wins a name clash with the other group.
        siblings = {**every_module, **modules}
        for module in modules.values():
            findings.extend(unsupported_findings(module))
            findings.extend(module_scope_findings(module))
            findings.extend(function_scope_findings(module))
            findings.extend(sibling_findings(module, siblings))
    return [bounded_finding(item) for item in findings]


def main(argv: list) -> int:
    """Print each finding and return 1 when any gate module fails."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--root", required=True)
    options = parser.parse_args(argv)
    root = Path(options.root)
    if not root.is_dir():
        print("verification root is not a directory", file=sys.stderr)
        return 1
    findings = verify_tree(root)
    for finding in findings:
        print(finding, file=sys.stderr)
    if findings:
        print("gate module verification failed. Fix every finding inside the staged "
              "candidate, then run the transaction again.", file=sys.stderr)
        return 1
    print("gate modules verified")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
