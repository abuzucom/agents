# pi policy adapter

`agents-gate.ts` is a pi extension. It routes every pi tool call through the
canonical policy gates in `hooks/pi_client_gate.py`.

Load the extension by path.

```text
pi -e integrations/pi/agents-gate.ts
```

A checkout can also list the extension in `.pi/settings.json`. pi reads that
file only after project trust. The first session asks the operator for trust
unless `defaultProjectTrust` or a saved decision answers first. A trusted
checkout then loads the extension without `-e`.

Some sessions skip that entry and run no pi gate:

- an untrusted project
- a session with `--no-approve`
- a session with `--no-extensions`

An explicit `-e` path still loads in these sessions.

The extension runs the broker with the first `python` on the path outside the
repository. Set `PI_POLICY_PYTHON` to `python3` to select that name. The
variable accepts no other value and no path. Any other value blocks every call.

Each request carries a fresh identifier. The extension blocks an allow or an
ask that does not return it. Update the broker and the extension together.

A gate can put an act to a person. The extension then shows the act in a
dialog at the pi terminal interface. The act runs after an accept and a second
broker decision. Sessions without the terminal interface block the act.

See `docs/pi-policy.md` for the gate mapping and the coverage limits.
