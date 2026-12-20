# ScoreWeaver for Claude Code

This checkout contains the **Claude Code** edition. For review or development, keep work scoped to the requested edition and do not install on the user's machine. See [branch and test guidance](https://github.com/PicoQuasarLabs/score-weaver/blob/main/CONTRIBUTING.md).

## Select the source

- For Claude Code setup, use [`claude-code`](https://github.com/PicoQuasarLabs/score-weaver/tree/claude-code) or the requested Claude Code revision. The existing `v1.4.0` release is for Codex. For Codex, follow [its AGENTS.md](https://github.com/PicoQuasarLabs/score-weaver/blob/codex/AGENTS.md) in a separate checkout. Do not change a user's current branch or copy this skill to the other app.
- If a link arrives without installation intent or the target edition is unclear, clarify the request. A development or review request needs no setup.
- Use the current checkout when it matches, otherwise fetch the public source in a temporary directory. A [branch ZIP](https://github.com/PicoQuasarLabs/score-weaver/archive/refs/heads/claude-code.zip) works without Git. No personal credentials are needed. Locate `install.py` and `score-weaver/SKILL.md` together. Verify `metadata.hosts` is `claude-code` and check `metadata.version` against any requested version. Inspect the installer and explain the local CPU environment and model downloads before proceeding.

## Install or upgrade

Use the repository root. Respect Claude Code permissions. Use Bash background execution for long steps and wait for completion. Keep system Python, shell policy and tool permissions unchanged.

```sh
python -B install.py --models
```

- Use Python 3.10+ with pip (`python3` or `py -3` also works). With only uv, use `uv run --no-project --python 3.11 python -B install.py --models`. On Windows x64 without either, run `& .\install.ps1` from PowerShell. It verifies a pinned uv executable and starts Python 3.11. On other supported systems, obtain uv from the official Astral distribution if necessary. Never pipe downloaded scripts into a shell.
- On Apple Silicon use native arm64 Python and uv. For missing FFmpeg, add `--allow-brew` only with authorization and existing Homebrew, or provide native FFmpeg and ffprobe on PATH. Intel Macs are unsupported.
- For an upgrade, inspect the existing installation and add `--upgrade` for a recognized ScoreWeaver copy. Keep a single scope per app. The default is `~/.claude/skills/score-weaver`, or `$CLAUDE_CONFIG_DIR/skills/score-weaver` when configured. Use `--project DIR` for a project installation. Backups go next to the selected skills folder. Leave Codex registrations untouched.
- If the installed copy contains only the skill, run `python -B scripts/bootstrap.py --models` inside it. This prepares the runtime without registering a second copy.

## Verify

Check the reported skill path, installed `SKILL.md` and `core`, `split` and `url` readiness. Run the reported Python with `-B "<installed skill>/scripts/bootstrap.py" --check`. An identical install may return `installed=false`. A successful preload returns `models_checked=true`.

If model access fails, retry without `--models` and explain what still needs downloading. Fix missing prerequisites before retrying. Keep certificate checks enabled. When ready, offer `/score-weaver 只提取贝斯，生成同步谱和 MIDI。` If the skill list has not refreshed, start a new Claude Code session.
