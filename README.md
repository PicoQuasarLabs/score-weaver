<h1 align="center">ScoreWeaver</h1>

<p align="center">
  <a href="README.zh-CN.md" lang="zh-Hans">简体中文</a> · <strong>English</strong>
</p>

<p align="center">
  <strong>Multi-part scores</strong> · Claude Code Skill · v1.4.0<br>
  Turn a recording or video into time-aligned parts, a multi-track MIDI file and a practice player.
</p>

<p align="center">
  <a href="#install-with-claude-code">Install</a> ·
  <a href="#first-transcription">Examples</a> ·
  <a href="#review-notes-by-ear">Review</a> ·
  <a href="#output-files">Output</a> ·
  <a href="#platforms-and-separate-setup">Platforms</a> ·
  <a href="#license-and-privacy">License</a>
</p>

Choose an instrument or let Claude Code identify several parts. Listen to individual notes in the recording before you use a draft for arranging or teaching.

<p align="center">
  <img src="docs/assets/score-weaver.gif" width="932" alt="Scrolling guitar TAB with current frets in lime and the next fingering in teal">
  <br>
  <em>Two original bars at 96 BPM in a custom ScoreWeaver player. The fretboard previews the next fingering as the TAB scrolls.</em>
</p>

**New in v1.4.0** · [Compare hand positions and chord shapes](#review-notes-by-ear) · [Revision checks](score-weaver/references/review.md#prove-what-changed) · [Upstream release notes (Codex edition)](https://github.com/PicoQuasarLabs/score-weaver/releases/tag/v1.4.0)

## Install with Claude Code

This edition lives on the `claude-code` branch. The `main` branch and the releases are the Codex edition. Send this line to Claude Code in a session with network and local terminal access. Claude Code can handle the download and Python setup.

```text
Install and set up the Claude Code edition of ScoreWeaver from https://github.com/PicoQuasarLabs/score-weaver/tree/claude-code
```

Already installed? Ask Claude Code to upgrade. Recognized upgrades retain a backup and reuse a compatible runtime.

```text
Upgrade ScoreWeaver from the claude-code branch of https://github.com/PicoQuasarLabs/score-weaver and verify the installation and models.
```

With a local checkout (`git clone -b claude-code https://github.com/PicoQuasarLabs/score-weaver`), you can also open that folder in Claude Code and ask it to install ScoreWeaver from this folder.

You can also run `python -B install.py --models` at the root yourself. See [manual installation](#platforms-and-separate-setup) below.

<details>
<summary>Installation details</summary>

- The skill is installed at `~/.claude/skills/score-weaver` for the current user (`CLAUDE_CONFIG_DIR/skills` when that variable is set), or at `PROJECT/.claude/skills/score-weaver` with `--project DIR`. Replaced copies are backed up to `~/.claude/.score-weaver-backups`.
- The installer prepares a separate Python 3.11 environment for CPU source separation, instrument detection, MIDI, URL intake and FFmpeg. It verifies model files with SHA-256. Leave several GB free for the first download. Claude Code asks for permission according to your permission mode.
- A complete runtime reports `true` for `core`, `split` and `url`. Preloading the models also returns `models_checked: true`. Use `/score-weaver` on the next turn, or describe the task in plain language. Restart Claude Code if `/score-weaver` is not listed yet.
- The installer never edits `settings.json` and grants no tool permissions. Bash and file writes still follow Claude Code's permission mode.
- The Codex edition (`~/.agents/skills` or `~/.codex/skills`) is left untouched. Both editions can share the same runtime cache.
- Downloading models and accessing media sites requires a network connection and appropriate permissions.

**For Claude Code** · Read [CLAUDE.md](CLAUDE.md), check out the `claude-code` branch and run `python -B install.py --models` at its root. Check the skill path and all three capabilities. If you copied only `score-weaver/`, run `scripts/bootstrap.py --models` from that directory. Complete the setup for the user.

</details>

## First transcription

On the next turn, attach a recording you have permission to process. Try a 10 to 30 second excerpt first.

You can also include an accessible URL for a single performance.

**Identify instruments**

```text
/score-weaver Identify the instruments. Export JSON and MIDI for each separable part and make one synchronized player with a part selector.
```

**Select a part**

```text
/score-weaver Extract only the bass. Suggest positions in standard four-string tuning and mark notes to review.
```

**Combine both**

```text
/score-weaver Keep the lead guitar and detect the other instruments. List any parts you cannot separate.
```

## Review notes by ear

```text
/score-weaver Review the live TAB against the video and isolated part. Check repeated endings for moved chord shapes and separate same-pitch fingering edits from pitch changes.
```

The [review workflow](score-weaver/references/review.md) checks overlapping notes against the actual tuning. A visible hand region can narrow possible string positions. A second pass compares simultaneous peaks with earlier voicings, including passages labeled as harmonics. Compare the two fingerings string by string, audition a candidate and listen to the previous attack. Keep uncertain notes flagged. Only a reviewed edit changes the score.

```text
/score-weaver Check single notes against the bass stem. Put pitch disagreements first in a listening queue. Export the ensemble MIDI using any supplied performance beats.
```

1. **Check the timeline.** For two recordings of the same performance, ScoreWeaver can compare waveform samples, estimate an offset and flag possible edits or drift. Verify both ends before using an alternate stem.
2. **Listen in context.** Choose an event, slow down the loop and compare synthesized tones for the written and estimated pitches. Optionally switch between the mix and a synchronized stem. Overtones, ringing strings and bleed can confuse pitch detection. Polyphonic passages have a separate spectral check. Percussion retains its onset cues.
3. **Save your decisions.** Mark a note as Keep, Recheck or Unsure. Export your notes before clearing browser data. The source score stays intact.

Limit a part to confirmed playing intervals when you know where it rests. Relax or disable quiet filtering if soft notes disappear. A complete beat map drives the MIDI tempo changes. With incomplete timing data, the export preserves onset times in seconds. See [commands and options](score-weaver/references/commands.md#verify-and-preview).

Parts are reviewed one after another by default. If you ask for parallel work, Claude Code reviews parts or time windows in [subagents](score-weaver/references/hosts.md#parallel-review) and then reconciles the results.

## Output files

| File | Purpose |
| --- | --- |
| `ensemble.json` | Part index, duration and processing status |
| `<part>/part.json` | Instrument, source and event count |
| `<part>/score.json` | Events with start times and durations in seconds for further editing |
| `<part>/preview.mid` | MIDI preview when events are available |
| `index.html` | Optional synchronized player with speed control, section jumps, A/B loops, part selection and a fretboard for supported parts |
| `performance.mid` | Optional ensemble or single-part MIDI export with a name you choose |
| `<part>-review.html` | Optional listening queue with local annotations and export |
| `<part>-review.json` | Event IDs, timings, review categories and available pitch evidence |
| `score-review.json` | Decisions and notes exported from the queue, keyed to the score hash |

> [!NOTE]
> Automatic transcriptions are drafts. Detection does not guarantee separation. Two guitars may share a track. Drum estimates use frequency bands, and string positions are suggestions. Filtering the displayed parts leaves the audio mix unchanged. See [notation conventions](score-weaver/references/parts.md).

## Platforms and separate setup

| Platform | Automatic setup | Audio input |
| --- | --- | --- |
| Windows x64 | Python 3.11, FFmpeg, CPU separation | Mix, solo or stems |
| macOS 14+ · Apple Silicon | Native arm64 Python and CPU separation | Mix, solo or stems |

Use a native arm64 terminal on an M-series Mac. Intel Macs are unsupported. If FFmpeg is missing, Claude Code can use `--allow-brew` with your approval to install it through an existing Homebrew installation. The installer does not install Homebrew.

You can copy the skill and prepare the runtime separately. For an existing skill, run `python3 -B scripts/bootstrap.py --models` inside its directory. On Windows use `python`. To copy only the skill files, run `python -B score-weaver/scripts/install_skill.py --target claude` at the package root. Keep the runtime out of version control.

<details>
<summary>Manual installation, upgrades and diagnostics</summary>

Run these commands at the package root, the folder that contains `install.py`. On Windows x64 without Python or uv, run `& .\install.ps1` in PowerShell. It downloads a dedicated copy of uv and checks its hash. Otherwise use Python 3.10+ with pip or an existing uv installation. The installer leaves global Python packages, system PATH and Claude Code's `settings.json` and permissions unchanged.

```sh
python -B install.py --models
python -B install.py --check
```

- Omit `--models` to defer model downloads. This package contains no model weights or recordings.
- If only uv is available, use `uv run --no-project --python 3.11 python -B install.py --models`.
- Use `python -B install.py --models --upgrade` to upgrade. Backups go to `~/.claude/.score-weaver-backups`. Add `--project <directory>` for a project installation in `<directory>/.claude/skills`. Choose either user or project scope.
- [Skill paths and rollback](score-weaver/references/hosts.md) · [Runtime and commands](score-weaver/references/commands.md)

</details>

## Verification

Use the Python interpreter reported by the installer and run these checks at the package root. The last check needs preloaded models. It generates six seconds of audio and serves it over local HTTP without uploading the recording.

```sh
python -B tests/setup_test.py
python -B tests/performance_test.py
python -B tests/review_test.py score-weaver
python -B tests/regress.py score-weaver
python -B tests/smoke.py score-weaver
```

The suite includes installation checks, audio and review tests, synthetic position and voicing tests and regression checks. The end-to-end example covers local and URL input, CPU separation, MIDI, the player and the listening queue. Real performances still need a listening pass.

## License and privacy

A listening queue can include waveform data, filenames or local audio references. The `--media` option copies the recording into the output folder. Check audio, scores and exported notes before sharing. Obtain permission before recording system audio, which can include other apps.

ScoreWeaver’s own code and documentation use the [MIT License](LICENSE). Copyright PicoQuasar. Keep the copyright and permission notices when distributing copies or substantial portions.

Only process material you have permission to use. URL access depends on the site and extractor. The analysis scripts run locally. Media and model downloads need a network connection. Check recordings, filenames and source details before sharing a result.

Automatic detection uses Discogs-EffNet and MTG Jamendo Instrument from MTG. The [MTG model terms](https://essentia.upf.edu/models.html) specify [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/). Contact the rights holders about commercial use. The code license does not cover the weights.

This project does not bundle performances, model weights or third-party runtimes. Keep frame samples and listening notes private. Review the separate terms for [Essentia models](https://essentia.upf.edu/models.html), [Basic Pitch](https://github.com/spotify/basic-pitch), [Demucs](https://github.com/facebookresearch/demucs) and [yt-dlp](https://github.com/yt-dlp/yt-dlp).

---

PicoQuasar Labs · Created by PicoQuasar
