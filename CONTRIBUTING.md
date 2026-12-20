# Maintaining ScoreWeaver

[简体中文](CONTRIBUTING.zh-CN.md) · [Project home](README.md)

## Choose the base for your pull request

| Change | Target branch | Where to start |
| --- | --- | --- |
| Project overview, installation routes, shared navigation checks | [`main`](https://github.com/PicoQuasarLabs/score-weaver/tree/main) | [README](README.md), [AGENTS.md](AGENTS.md), [CLAUDE.md](CLAUDE.md) |
| Codex skill, setup, examples and tests | [`codex`](https://github.com/PicoQuasarLabs/score-weaver/tree/codex) | [AGENTS.md](https://github.com/PicoQuasarLabs/score-weaver/blob/codex/AGENTS.md) · [Guide](https://github.com/PicoQuasarLabs/score-weaver/blob/codex/docs/codex/README.md) |
| Claude Code skill, setup, examples and tests | [`claude-code`](https://github.com/PicoQuasarLabs/score-weaver/tree/claude-code) | [CLAUDE.md](https://github.com/PicoQuasarLabs/score-weaver/blob/claude-code/CLAUDE.md) · [Guide](https://github.com/PicoQuasarLabs/score-weaver/blob/claude-code/docs/claude-code/README.md) |

`main` is the default branch and contains no installer. The former Codex history continues on `codex`. For existing clones, keep any work on its own branch before updating. Start Codex changes from `origin/codex`, even if you used `main` before.

Develop each edition separately. Port relevant fixes to the other edition when needed. Merging one whole branch into another can overwrite registration, setup and release instructions. Verify the target branch when opening a pull request.

## Working on both editions

From a clean clone on `main` with a remote named `origin`, use separate worktrees. These example paths are also used by the navigation check.

```sh
git fetch origin
git worktree add -b work/codex ../score-weaver-codex origin/codex
git worktree add -b work/claude-code ../score-weaver-claude-code origin/claude-code
python -B .github/scripts/check_navigation.py ../score-weaver-codex ../score-weaver-claude-code
```

Keep the project READMEs and language switchers on `main` aligned. Link to the exact branch for source, ZIPs and detailed guides. Each edition owns its `docs/<edition>/` guides, installer and complete `score-weaver/` directory. Keep its license, scripts, references and HTML assets in the skill archive. Codex includes `agents/openai.yaml`. Claude Code uses its own skill metadata.

## Validation

- The [navigation workflow](https://github.com/PicoQuasarLabs/score-weaver/actions/workflows/edition.yml) checks the changed revision against the two other branches. It verifies links, anchors and installation routes. Each edition also runs `python -B tests/check_edition.py` from its own root to check local links and a temporary registration.
- [Clean installation](https://github.com/PicoQuasarLabs/score-weaver/actions/workflows/install.yml) runs on Windows and Apple Silicon for installer, package and test changes on the edition branches. Run it manually on `main` to check both editions, or on an edition branch to check that edition. Test upgrades in a temporary project and compare the other installation byte for byte.
- [Codex verification](https://github.com/PicoQuasarLabs/score-weaver/blob/codex/docs/codex/README.md#verification) · [Claude Code verification](https://github.com/PicoQuasarLabs/score-weaver/blob/claude-code/docs/claude-code/README.md#verification)

## Releases

Tag the tested commit on its edition branch. Check `metadata.hosts` and `metadata.version` in both source and archive. Keep the historical Codex tags `v1.1.1`, `v1.2.0`, `v1.3.0` and `v1.4.0` intact. For new releases use distinct tags such as `codex-vX.Y.Z` and `claude-code-vX.Y.Z`, and include the edition in archive names. Each edition can release on its own schedule.

Package only tracked sources. Exclude credentials, recordings, model caches, generated scores and local settings.
