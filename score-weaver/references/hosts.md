# ScoreWeaver in Claude Code

This edition is maintained for Claude Code. Keep the score-weaver directory intact. Install at ~/.claude/skills/score-weaver for the current user (CLAUDE_CONFIG_DIR/skills when that variable is set) or PROJECT/.claude/skills/score-weaver for a project. Choose one scope. If `/score-weaver` is not listed after installing or upgrading, start a new Claude Code session. Invoke `/score-weaver` with a file or URL and the desired parts, or describe the task in plain language. Installation grants no tool permissions: Bash and file writes still follow the session's permission mode.

## Install and upgrade

Use [the claude-code branch](https://github.com/PicoQuasarLabs/score-weaver/tree/claude-code) for this edition. Check `metadata.hosts` in `SKILL.md` for `claude-code` before installing. The [other edition](https://github.com/PicoQuasarLabs/score-weaver/tree/codex) has its own installer and upgrade history. A matching version number alone does not identify the edition.

Use the root install.py from this package for a new installation. It configures the managed runtime before publishing the skill. With an existing installation, the same command verifies matching files. For a requested version change, or to replace an older ScoreWeaver copy in the same place, add --upgrade. Use --project DIR for a project-only copy.

```text
python -B install.py --models
python -B install.py --models --upgrade
```

When installed from a skill-only ZIP, extract it and run the copy-only installer below from its parent. Skip the copy step for a skill already placed in a Claude Code skills folder. From the installed skill directory run bootstrap.py with Python 3.10+ and pip or with uv. Use the reported Python path for all subsequent scripts.

```text
python score-weaver/scripts/install_skill.py --target claude
python -B scripts/bootstrap.py --models
uv run --no-project --python 3.11 python -B scripts/bootstrap.py --models
```

The last two commands are alternatives. If model fetching is blocked, omit --models and explain the pending first-use downloads. Verify the runtime with scripts/bootstrap.py --check. The copy-only installer limits `--target all` to this edition. It rejects the other app’s standard skills directories, including when given via `--dest`.

- During upgrades, inspect the dry run (`--dry-run`) before committing. `--force` accepts only existing ScoreWeaver installations. The installer stages and compares file content, saves replaced directories in a timestamped .score-weaver-backups directory next to the skills folder (for example ~/.claude/.score-weaver-backups), outside Claude Code's skill discovery, then verifies installed bytes. On caught errors it restores changed targets. A power failure can still require manual recovery.
- The Codex edition lives under ~/.agents/skills or ~/.codex/skills and is not touched by this installer. Both editions can share the same runtime cache (SCORE_WEAVER_CACHE).
- To restore the previous release, save any further edits and move the matching backup directory back to its exact original location with Claude Code closed. Keep development link sources (`--link`) intact. Do not install two active copies of the same name in user and project scope.
- The installer never edits settings.json. To reduce permission prompts, the user may add allow rules for the managed interpreter themselves.

## Parallel review

Only when the user asks for parallel work: first complete intake and separation once in the main session. Then launch Claude Code subagents with the Agent tool, one per part ID with the applicable source offset, or one per separate time window with overlap. Each prompt must give the absolute SK path, the selected interpreter, the job folder and the files that worker may write, because subagents start without this conversation. Workers edit only their own outputs. Keep models read-only for workers. The coordinator reconciles overlaps in source seconds, updates part.json and ensemble.json counts, regenerates changed MIDI, runs verification, and writes one summary. The same checks apply in serial mode.
