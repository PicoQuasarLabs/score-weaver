<h1 align="center">ScoreWeaver for Claude Code</h1>

<p align="center"><a href="README.zh-CN.md" lang="zh-Hans">简体中文</a> · <strong>English</strong> · <a href="https://github.com/PicoQuasarLabs/score-weaver/blob/main/README.md">Project home</a></p>

<p align="center">Turn a recording or video into timed parts and MIDI. Follow the score and check individual notes against the audio.</p>

| App | Source | Setup and examples | Invoke |
| --- | --- | --- | --- |
| **Claude Code** | [`claude-code`](https://github.com/PicoQuasarLabs/score-weaver/tree/claude-code) | [Claude Code guide](docs/claude-code/README.md) · [ZIP](https://github.com/PicoQuasarLabs/score-weaver/archive/refs/heads/claude-code.zip) | `/score-weaver` |
| **Codex** | [`codex`](https://github.com/PicoQuasarLabs/score-weaver/tree/codex) | [Codex guide](https://github.com/PicoQuasarLabs/score-weaver/blob/codex/docs/codex/README.md) · [ZIP](https://github.com/PicoQuasarLabs/score-weaver/archive/refs/heads/codex.zip) | `$score-weaver` |

This checkout installs **Claude Code** only. For Codex, switch to [`codex`](https://github.com/PicoQuasarLabs/score-weaver/tree/codex).

<p align="center">
  <img src="docs/assets/score-weaver.gif" width="932" alt="Guitar TAB scrolls with the music. Lime marks the current frets and teal previews the next fingering.">
  <br>
  <em>Two original bars at 96 BPM. Slow down, loop a phrase or display one part at a time.</em>
</p>

## Installation

Copy the matching request into a session with network and local terminal access. Allow several GB for the first setup. Supported platforms are Windows x64 and macOS 14+ on Apple Silicon.

### Install with Claude Code

```text
Install the Claude Code edition of ScoreWeaver from https://github.com/PicoQuasarLabs/score-weaver/tree/claude-code and verify the skill path and models.
```

Use the same `claude-code` branch for upgrades. The [v1.4.0 release](https://github.com/PicoQuasarLabs/score-weaver/releases/tag/v1.4.0) is for Codex only.

For manual setup, extract the Claude Code ZIP above and run `python -B install.py --models` in the folder containing `install.py`.

## First transcription

Attach a recording you have permission to use. Try a 10 to 30 second excerpt first.

```text
/score-weaver Extract only the bass. Export MIDI and a synchronized player. Flag uncertain pitches for listening.
```

You can also ask for automatic instrument detection or select the lead guitar and have ScoreWeaver find the remaining parts.

## Review notes by ear

Loop a phrase and compare the mix, the isolated part and the written pitches. Check chord shapes and string positions before accepting edits. Automatic transcriptions are drafts. Two guitars may share a track. See [review examples](docs/claude-code/README.md#review-notes-by-ear) and [output files](docs/claude-code/README.md#output-files).

## License and privacy

Analysis runs locally. Check media, filenames, video frames and listening notes before sharing. The [MIT license](LICENSE) covers the code and documentation. [Separate terms](docs/claude-code/README.md#license-and-privacy) apply to models and third-party dependencies.

[Setup and troubleshooting](docs/claude-code/README.md#platforms-and-separate-setup) · [Branches and contributions](https://github.com/PicoQuasarLabs/score-weaver/blob/main/CONTRIBUTING.md) · [Installation tests](https://github.com/PicoQuasarLabs/score-weaver/actions/workflows/install.yml?query=branch%3Aclaude-code)

PicoQuasar Labs · Created by PicoQuasar
