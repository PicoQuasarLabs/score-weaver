<h1 align="center">ScoreWeaver</h1>

<p align="center">
  <a href="README.zh-CN.md" lang="zh-Hans">简体中文</a> · <strong>English</strong>
</p>

<p align="center">
  <strong>Multi-part scores</strong> · Codex Skill · v1.2.0<br>
  Turn a recording or video into time-aligned parts, MIDI files and a practice player.
</p>

<p align="center">
  <a href="https://github.com/PicoQuasarLabs/score-weaver/actions/workflows/install.yml"><img alt="Clean installation" src="https://github.com/PicoQuasarLabs/score-weaver/actions/workflows/install.yml/badge.svg?branch=main"></a>
</p>

<p align="center">
  <a href="#install-with-codex">Install</a> ·
  <a href="#first-transcription">Examples</a> ·
  <a href="#output-files">Output</a> ·
  <a href="#platforms-and-separate-setup">Platforms</a> ·
  <a href="#license-and-privacy">License</a>
</p>

Select instruments or let Codex identify them. Keep the timing of the performance for editing, arranging and teaching.

<p align="center">
  <img src="docs/assets/score-weaver.gif" width="932" alt="Scrolling guitar TAB with current frets in lime and the next fingering in teal">
  <br>
  <em>Two original bars at 96 BPM in a custom ScoreWeaver player. The fretboard previews the next fingering as the TAB scrolls.</em>
</p>

## Install with Codex

Send this line to Codex in a session with network and local terminal access. Codex can handle the download and Python setup. If you already asked to install a skill, you can send just the URL. In a new conversation, include the installation request.

```text
Install and set up https://github.com/PicoQuasarLabs/score-weaver
```

<details>
<summary>Installation details and upgrades</summary>

- The installer prepares a separate Python 3.11 environment for CPU source separation, instrument detection, MIDI, URL intake and FFmpeg. It verifies model files with SHA-256. Leave several GB free for the first download. Codex may request permission.
- A complete runtime reports `true` for `core`, `split` and `url`. Preloading the models also returns `models_checked: true`. Use `$score-weaver` on the next turn. Open a new session if the skill list has not refreshed.
- To upgrade, tell Codex explicitly. The installer backs up a recognized earlier copy before replacing it and reuses an identical installation.
- Downloading models and accessing media sites requires a network connection and appropriate permissions.

**For Codex** · Read [AGENTS.md](AGENTS.md), fetch the repository and run `python -B install.py --models` at the root. Check the skill path and all three capabilities. If you copied only `score-weaver/`, run `scripts/bootstrap.py --models` from that directory. Complete the setup for the user.

</details>

## First transcription

On the next turn, attach a recording you have permission to process. Try a 10 to 30 second excerpt first.

You can also include an accessible URL for a single performance.

**Identify instruments**

```text
$score-weaver Identify the instruments and create JSON, MIDI and a synchronized player for each part.
```

**Select a part**

```text
$score-weaver Extract only the bass. Suggest positions in standard four-string tuning and mark notes to review.
```

**Combine both**

```text
$score-weaver Keep the lead guitar and detect the other instruments. List any parts you cannot separate.
```

## Output files

| File | Purpose |
| --- | --- |
| `ensemble.json` | Part index, duration and processing status |
| `<part>/part.json` | Instrument, source and event count |
| `<part>/score.json` | Events with start times and durations in seconds for further editing |
| `<part>/preview.mid` | MIDI preview when events are available |
| `index.html` | Optional local player with speed control, seeking, A/B looping and part filtering |

> [!NOTE]
> Automatic transcriptions are drafts. Detection does not guarantee separation. Two guitars may share a track. Drum estimates use frequency bands, and string positions are suggestions. Filtering the displayed parts leaves the audio mix unchanged. See [notation conventions](score-weaver/references/parts.md).

## Platforms and separate setup

| Platform | Automatic setup | Audio input |
| --- | --- | --- |
| Windows x64 | Python 3.11, FFmpeg, CPU separation | Mix, solo or stems |
| macOS 14+ · Apple Silicon | Native arm64 Python and CPU separation | Mix, solo or stems |

Use a native arm64 terminal on an M-series Mac. Intel Macs are unsupported. If FFmpeg is missing, Codex can use `--allow-brew` with your approval to install it through an existing Homebrew installation. The installer does not install Homebrew.

You can copy the skill and prepare the runtime separately. For an existing skill, run `python3 -B scripts/bootstrap.py --models` inside its directory. On Windows use `python`. To copy only the skill files, run `python -B score-weaver/scripts/install_skill.py --target codex` at the repository root. Keep the runtime out of version control.

<details>
<summary>Manual installation, upgrades and diagnostics</summary>

Run these commands at the repository root. On Windows x64 without Python or uv, run `& .\install.ps1` in PowerShell. It downloads a dedicated copy of uv and checks its hash. Otherwise use Python 3.10+ with pip or an existing uv installation. The installer leaves global Python packages, system PATH and Codex permissions unchanged.

```sh
python -B install.py --models
python -B install.py --check
```

- Omit `--models` to defer model downloads. This repository contains no model weights or recordings.
- If only uv is available, use `uv run --no-project --python 3.11 python -B install.py --models`.
- Use `python -B install.py --models --upgrade` to upgrade. Add `--project <directory>` for a project installation. Choose either user or project scope.
- [Skill paths and rollback](score-weaver/references/hosts.md) · [Runtime and commands](score-weaver/references/commands.md) · [Release downloads](https://github.com/PicoQuasarLabs/score-weaver/releases/latest)

</details>

## Verification

Use the Python interpreter reported by the installer and run these checks at the repository root. The last check needs preloaded models. It generates six seconds of audio and serves it over local HTTP without uploading the recording.

```sh
python -B tests/setup_test.py
python -B tests/regress.py score-weaver
python -B tests/smoke.py score-weaver
```

On Windows x64, v1.2.0 passed 12 installation tests and 27 regression tests. The end-to-end test covers URL intake, model inference, source separation, MIDI and player generation. It does not measure transcription accuracy.

## License and privacy

ScoreWeaver’s own code and documentation use the [MIT License](LICENSE). Copyright PicoQuasar. Keep the copyright and permission notices when distributing copies or substantial portions.

Only process material you have permission to use. URL access depends on the site and extractor. The analysis scripts run locally. Media and model downloads need a network connection. Check recordings, filenames and source details before sharing a result.

Automatic detection uses Discogs-EffNet and MTG Jamendo Instrument from MTG. The [MTG model terms](https://essentia.upf.edu/models.html) specify [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/). Contact the rights holders about commercial use. The code license does not cover the weights.

This project does not bundle performances, model weights or third-party runtimes. Review the separate terms for [Essentia models](https://essentia.upf.edu/models.html), [Basic Pitch](https://github.com/spotify/basic-pitch), [Demucs](https://github.com/facebookresearch/demucs) and [yt-dlp](https://github.com/yt-dlp/yt-dlp).

---

PicoQuasar Labs · Created by PicoQuasar
