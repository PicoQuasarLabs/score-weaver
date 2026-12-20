# Maintaining ScoreWeaver

[简体中文](CONTRIBUTING.zh-CN.md) · [Back to ScoreWeaver](README.md)

## Pick the branch first

| Change | Base branch and pull request target | Installation instructions | Guide |
| --- | --- | --- | --- |
| Codex or the repository landing page | [`main`](https://github.com/PicoQuasarLabs/score-weaver/tree/main) | [AGENTS.md](AGENTS.md) | [Codex](docs/codex/README.md) |
| Claude Code | [`claude-code`](https://github.com/PicoQuasarLabs/score-weaver/tree/claude-code) | [CLAUDE.md](https://github.com/PicoQuasarLabs/score-weaver/blob/claude-code/CLAUDE.md) | [Claude Code](https://github.com/PicoQuasarLabs/score-weaver/blob/claude-code/docs/claude-code/README.md) |

Each branch ships a complete `score-weaver/` directory, installer and tests. The two branches can advance independently. For a change that helps both, port the relevant change and test it on each branch. Merging the whole branch would replace host-specific instructions, registration and upgrade behavior.

For simultaneous local development, use separate checkouts. From an existing clone on `main` with an up-to-date `origin/claude-code`, create a working branch for Claude Code in a sibling directory.

```sh
git worktree add -b fix/claude-example ../score-weaver-claude origin/claude-code
```

## What goes where

- Keep the two root READMEs short and link to the other edition by branch. Update the English and Chinese guides under `docs/<edition>/` together. Use relative links within a checkout.
- Keep `score-weaver/` independently installable. Ship its license, scripts, references and HTML assets. Keep tests, installers and repository guides outside the skill archive. Codex uses `agents/openai.yaml`. Claude Code uses its own frontmatter and path handling.
- Change installation defaults, user paths and backup behavior only in the relevant edition. Do not add a second registration to the other app. Compatible runtimes may share a cache.

## Check a change

From the checkout root, run `python -B tests/check_edition.py` for documentation, metadata and registration checks. For installer or transcription changes, use the [verification commands](docs/codex/README.md#verification) in the matching branch’s guide ([Claude Code](https://github.com/PicoQuasarLabs/score-weaver/blob/claude-code/docs/claude-code/README.md#verification)). Keep test installs in a temporary project. A real upgrade test should preserve the other edition byte for byte.

## Release identity

Check `metadata.hosts` and `metadata.version` in the source and archive. The existing tags `v1.1.1`, `v1.2.0`, `v1.3.0` and `v1.4.0` identify Codex builds. Keep them and their assets intact. For future releases, qualify new tags and archive names by edition, for example `codex-vX.Y.Z` and `claude-code-vX.Y.Z`. A release in one edition does not require a release in the other. Link to the exact branch or tag instead of the repository-wide latest release.

Package only tracked sources. Exclude recordings, model caches, credentials, generated scores and local settings.
