<h1 align="center">ScoreWeaver</h1>

<p align="center"><a href="README.zh-CN.md" lang="zh-Hans">简体中文</a> · <strong>English</strong></p>

<p align="center">
  <strong>Multi-part transcription and synchronized practice</strong><br>
  Turn a recording or video into timed parts and MIDI. Follow the score and check individual notes against the audio.
</p>

## Choose your edition

| App | Invoke | Guide | Source branch | Manual download |
| --- | --- | --- | --- | --- |
| **Codex** | `$score-weaver` | [Codex guide](https://github.com/PicoQuasarLabs/score-weaver/blob/codex/docs/codex/README.md) | [`codex`](https://github.com/PicoQuasarLabs/score-weaver/tree/codex) | [Codex ZIP](https://github.com/PicoQuasarLabs/score-weaver/archive/refs/heads/codex.zip) |
| **Claude Code** | `/score-weaver` | [Claude Code guide](https://github.com/PicoQuasarLabs/score-weaver/blob/claude-code/docs/claude-code/README.md) | [`claude-code`](https://github.com/PicoQuasarLabs/score-weaver/tree/claude-code) | [Claude Code ZIP](https://github.com/PicoQuasarLabs/score-weaver/archive/refs/heads/claude-code.zip) |

`main` is the project home. Its default ZIP contains documentation and maintenance files only. **Choose an edition above to install.** Both editions can coexist and upgrade independently.

<p align="center">
  <img src="docs/assets/score-weaver.gif" width="932" alt="Guitar TAB scrolls with the music. Lime marks the current frets and teal previews the next fingering.">
  <br>
  <em>Two original bars at 96 BPM. Slow down, loop a phrase or display one part at a time.</em>
</p>

## Installation

Send the matching request to a session with network and local terminal access. Allow several GB for the first setup. Supported platforms are Windows x64 and macOS 14+ on Apple Silicon.

### Install with Codex

```text
Install the Codex edition of ScoreWeaver from https://github.com/PicoQuasarLabs/score-weaver/tree/codex and verify the skill path and models.
```

### Install with Claude Code

```text
Install the Claude Code edition of ScoreWeaver from https://github.com/PicoQuasarLabs/score-weaver/tree/claude-code and verify the skill path and models.
```

**Manual setup** — Extract the matching ZIP and run `python -B install.py --models` in the folder containing `install.py`.

**Existing users** — Codex installations from the former `main` still work. For your next upgrade, get a fresh `codex` checkout and run `python -B install.py --models --upgrade` with the same installation scope. For a project install, include the original `--project DIR`. Claude Code stays on `claude-code`. The historical [v1.4.0 release](https://github.com/PicoQuasarLabs/score-weaver/releases/tag/v1.4.0) is for Codex only.

## First transcription

Attach a recording you have permission to use. Try a 10 to 30 second excerpt first.

**Codex · Select one part**

```text
$score-weaver Extract only the bass. Export MIDI and a synchronized player. Flag uncertain pitches for listening.
```

**Claude Code · Identify instruments**

```text
/score-weaver Identify the instruments. Export a score and MIDI for each separable part and make one synchronized player with a part selector.
```

Both requests work in either edition. Use the invocation prefix for your app.

## Review notes by ear

Loop a phrase and compare the mix, the isolated part and the written pitches. Check chord shapes and string positions before accepting edits. Automatic transcriptions are drafts. Two guitars may share a track. You can export your listening notes separately.

[Review in Codex](https://github.com/PicoQuasarLabs/score-weaver/blob/codex/docs/codex/README.md#review-notes-by-ear) · [Review in Claude Code](https://github.com/PicoQuasarLabs/score-weaver/blob/claude-code/docs/claude-code/README.md#review-notes-by-ear)

## License and privacy

Analysis runs locally. Check audio, filenames, video frames and listening notes before sharing. The [MIT license](LICENSE) covers the code and documentation. See the separate terms for models and dependencies in the [Codex guide](https://github.com/PicoQuasarLabs/score-weaver/blob/codex/docs/codex/README.md#license-and-privacy) and [Claude Code guide](https://github.com/PicoQuasarLabs/score-weaver/blob/claude-code/docs/claude-code/README.md#license-and-privacy).

[Branches and contributions](CONTRIBUTING.md) · [Codex installation tests](https://github.com/PicoQuasarLabs/score-weaver/actions/workflows/install.yml?query=branch%3Acodex) · [Claude Code installation tests](https://github.com/PicoQuasarLabs/score-weaver/actions/workflows/install.yml?query=branch%3Aclaude-code)

PicoQuasar Labs · Created by PicoQuasar
