# Optional AutoResearchClaw × Codex workbench

These scripts and configs reproduce the literature search, ACP integration, and
model-assisted synthesis recorded during Round 1. The benchmark package and CLI
run locally with their scientific Python dependencies.

Run workbench commands from the repository root. On Windows,
`workbench/scripts/setup.ps1 -Python <Python 3.12 interpreter>` installs the
pinned upstream checkout into `.local/upstream` and its Python environment into
`.local/workbench-venv`. Add `-WithAcp` to install the pinned ACP tools with
Node.js and pnpm. Model-assisted scripts require a Codex CLI session signed in
through ChatGPT. The `workbench` package extra provides the standalone literature
client dependencies.

See the [Round-1 integration record](../docs/integration.md) for provenance and
the recorded scope of each check.
