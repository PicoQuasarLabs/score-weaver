# Codex requests in a Claude Code checkout

This branch (`claude-code`) contains the **Claude Code** build. For review or development, work on the requested edition without installing anything. Keep both editions independent.

- For a Codex install or upgrade, use a separate checkout of [`codex`](https://github.com/PicoQuasarLabs/score-weaver/tree/codex) and follow [its AGENTS.md](https://github.com/PicoQuasarLabs/score-weaver/blob/codex/AGENTS.md). Verify `metadata.hosts` is `codex` in `score-weaver/SKILL.md` before running that checkout’s installer. Do not run this checkout’s installer for Codex or switch a user's working branch.
- For an explicit Claude Code setup, follow [CLAUDE.md](CLAUDE.md) here.
- A repository link alone does not authorize installation. If the requested edition is ambiguous, confirm it first.
