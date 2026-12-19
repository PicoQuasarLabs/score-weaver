# ScoreWeaver in Codex

This release is maintained and tested for Codex. Keep the score-weaver directory intact, including agents/openai.yaml. Install at ~/.agents/skills/score-weaver for the current user or PROJECT/.agents/skills/score-weaver for a project. Choose one scope. Open a new session after upgrading and invoke `$score-weaver` with a file or URL and the desired parts. Installation grants no tool permissions.

## Install and upgrade

From an independent extracted copy replace SK with its absolute path. Use the first pair for a fresh install, or the second pair to upgrade and migrate an older Codex installation. Check the dry run before committing. Append --project "PROJECT" for a project install.

```text
python "SK/scripts/install_skill.py" --target codex --dry-run
python "SK/scripts/install_skill.py" --target codex
python "SK/scripts/install_skill.py" --target codex --force --migrate-legacy --dry-run
python "SK/scripts/install_skill.py" --target codex --force --migrate-legacy
```

Use only --target codex for this workflow. Legacy installer targets are retained for existing scripts and are outside this release's support scope.

- During upgrades, inspect the dry run before committing. `--force` accepts only existing ScoreWeaver installations. The installer stages and compares file content, saves replaced directories in a timestamped .score-weaver-backups directory outside each host's skills tree, then verifies installed bytes. On caught errors it restores changed targets. A power failure can still require manual recovery.
- For an older user install under CODEX_HOME/skills or ~/.codex/skills, run from a separate package with `--target codex --force --migrate-legacy` after checking the dry run. For project migration add `--project DIR`. The previous entry is archived only after staging the new copy. Confirm there is a single active catalog entry. The installer never rewrites the host's settings.
- To restore the previous release, save any further edits and use the matching backup directory as the installation source or restore the archived folder to its exact original location with the host closed. Keep development link sources intact. Do not install two active copies of the same name.

## Parallel review

If the task and current host authorize parallel workers, first complete intake and separation once. Give each worker one part ID and the applicable source offset, or a separate time window with overlap. Workers edit only their own outputs. Keep models read-only for workers. The coordinator reconciles overlaps in source seconds, updates part.json and ensemble.json counts, regenerates changed MIDI, runs verification, and writes one summary. The same checks apply in serial mode.
