# ScoreWeaver setup from Claude Code

This is the `main` overview. It contains no skill or installer. For review and development, leave the user's installation unchanged and see [the branch guide](CONTRIBUTING.md).

For an installation or upgrade, honor the requested app. A request to install ScoreWeaver in this Claude Code session defaults to Claude Code. If the app is unclear, clarify it. A link alone is insufficient installation intent.

- **Claude Code** — Use the [`claude-code` branch](https://github.com/PicoQuasarLabs/score-weaver/tree/claude-code) or its [source ZIP](https://github.com/PicoQuasarLabs/score-weaver/archive/refs/heads/claude-code.zip). Follow [CLAUDE.md](https://github.com/PicoQuasarLabs/score-weaver/blob/claude-code/CLAUDE.md) in that checkout. Check that `metadata.hosts` is `claude-code` in `score-weaver/SKILL.md`.
- **Codex** — Use the [`codex` branch](https://github.com/PicoQuasarLabs/score-weaver/tree/codex) and follow [AGENTS.md](https://github.com/PicoQuasarLabs/score-weaver/blob/codex/AGENTS.md) in that checkout.

Use a separate temporary directory for the requested source. Never switch a user's current working branch for setup. Locate `install.py` next to the `score-weaver/` directory, verify the edition before running anything, and follow its installation and verification steps. Keep the other app's registration intact.

Old instructions may refer to `main` for Codex. Use `codex` for current Codex installs and upgrades. The historical tags through `v1.4.0` still identify Codex snapshots. For a requested tag, honor that tag and verify the edition and version first.
