# ScoreWeaver in Codex

This release is maintained and tested for Codex. Keep the score-weaver directory intact, including agents/openai.yaml. Install at ~/.agents/skills/score-weaver for the current user or PROJECT/.agents/skills/score-weaver for a project. Choose one scope. Open a new session after upgrading and invoke `$score-weaver` with a file or URL and the desired parts. Installation grants no tool permissions.

## Install and upgrade

Use [the codex branch](https://github.com/PicoQuasarLabs/score-weaver/tree/codex) for this edition. Check `metadata.hosts` in `SKILL.md` for `codex` before installing. The [other edition](https://github.com/PicoQuasarLabs/score-weaver/tree/claude-code) has its own installer and upgrade history. A matching version number alone does not identify the edition.

Use the root install.py from a fresh checkout for a new installation. It configures the managed runtime before publishing the skill. With an existing installation, the same command verifies matching files. For a requested version change add --upgrade. Existing copies under CODEX_HOME/skills or ~/.codex/skills are updated in place. Resolve duplicate copies first. Use --project DIR for a project-only copy.

```text
python -B install.py --models
python -B install.py --models --upgrade
```

When installed from a skill-only ZIP, extract it and run the copy-only installer below from its parent. Skip the copy step for a skill already installed by Codex. From the installed skill directory run bootstrap.py with Python 3.10+ and pip or with uv. Use the reported Python path for all subsequent scripts.

```text
python score-weaver/scripts/install_skill.py --target codex
python -B scripts/bootstrap.py --models
uv run --no-project --python 3.11 python -B scripts/bootstrap.py --models
```

The last two commands are alternatives. If model fetching is blocked, omit --models and explain the pending first-use downloads. Verify the runtime with scripts/bootstrap.py --check. The copy-only installer limits `--target all` to this edition. It rejects the other app’s standard skills directories, including when given via `--dest`.

- During upgrades, inspect the dry run before committing. `--force` accepts only existing ScoreWeaver installations. The installer stages and compares file content, saves replaced directories in a timestamped .score-weaver-backups directory outside each host's skills tree, then verifies installed bytes. On caught errors it restores changed targets. A power failure can still require manual recovery.
- For an older user install under CODEX_HOME/skills or ~/.codex/skills, run from a separate package with `--target codex --force --migrate-legacy` after checking the dry run. For project migration add `--project DIR`. The previous entry is archived only after staging the new copy. Confirm there is a single active catalog entry. The installer never rewrites the host's settings.
- To restore the previous release, save any further edits and use the matching backup directory as the installation source or restore the archived folder to its exact original location with the host closed. Keep development link sources intact. Do not install two active copies of the same name.

## Parallel review

If the task and current host authorize parallel workers, first complete intake and separation once. Give each worker one part ID and the applicable source offset, or a separate time window with overlap. Workers edit only their own outputs. Keep models read-only for workers. The coordinator reconciles overlaps in source seconds, updates part.json and ensemble.json counts, regenerates changed MIDI, runs verification, and writes one summary. The same checks apply in serial mode.
