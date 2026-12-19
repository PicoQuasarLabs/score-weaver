# Running the tools

Run commands in a new job folder. Replace SK with the absolute directory containing SKILL.md. Quote paths. Use an isolated Python 3.11 environment, FFmpeg and ffprobe on PATH or in the managed runtime. Keep model cache outside the skill and reuse across jobs. Set PYTHONDONTWRITEBYTECODE=1 for read-only installations. The runtime is Python and CLI tools, independent of the agent host.

## Automatic setup

On Apple Silicon use native arm64 Python and Homebrew FFmpeg. Add --allow-brew to install missing FFmpeg via the existing /opt/homebrew/bin/brew when approved. Intel Macs and Rosetta are unsupported. On macOS use python3 instead of python when appropriate.

Use `python -B "SK/scripts/bootstrap.py" --models` from an installed skill. It uses uv (or installs it privately via pip), creates a CPU runtime under SCORE_WEAVER_CACHE/runtime-120 (default ~/.cache/score-weaver/runtime-120), and uses a private ffmpeg-binaries-compat wheel on Windows when necessary. If the platform lacks a bundled build, install FFmpeg with ffprobe using the platform package manager. With only uv, prefix the command with `uv run --no-project --python 3.11`. No shell activation is required. Keep the same cache setting across calls. Respect the third-party terms below.

The final JSON contains the Python executable. Use that path to run scripts/bootstrap.py --check for offline runtime validation. This checks dependencies, not model availability. Rerun with --models to verify weights. A setup-120.lock directory protects the shared environment. Only remove an empty stale lock after checking that setup has stopped. Existing unmanaged runtimes are protected.

## Select the runtime

Run the doctor with Python 3.8+ in the current shell. Its optional --venv DIR adds a trusted environment. Use --require core for detection and transcription, core,split for separation, url for URL intake or core,split,url for all. Repeat --require or use commas.

```text
python "SK/scripts/doctor.py" --require core,split,url --deep --json
```

The doctor scores whole interpreters. It checks an explicit environment, the managed CPU runtime, the shared venv, the optional cpu-111 environment and the current interpreter. It prefers a complete match with the most capabilities, then the tested Python 3.11 line. --deep imports the requested packages in isolated subprocesses and can fall back to another interpreter. A nonzero exit and null python with an explicit requirement mean no single runtime matched. Inspect missing, interpreters and setup. A successful import does not prove GPU memory, model availability or URL access. If needed run URL intake separately from analysis. Never treat a missing optional package as a blocker for a different capability.

In examples below, python means the selected interpreter. Keep models in SCORE_WEAVER_CACHE (default ~/.cache/score-weaver) under models/. Override using --models DIR. Demucs respects TORCH_HOME, then a preexisting standard checkpoint, then the shared torch/ subfolder. Use a writable user or job cache with the user's own permissions.

## Environment setup when needed

Use the existing interpreter if possible. For a new environment replace ENV with a new path, e.g. ~/.cache/score-weaver/venv. Do not recreate an occupied environment. PY is its bin/python on POSIX or Scripts/python.exe on Windows.

```text
uv venv --python 3.11 "ENV"
uv pip install --python "PY" -r "SK/scripts/requirements-parts.txt"
```

Without uv use python3.11 -m venv on POSIX or py -3.11 -m venv on Windows, then run the environment's python -m pip install -r with the same file. For Windows PowerShell invoke a quoted interpreter with the call operator (&). Set PYTHONUTF8=1 for legacy consoles. On Bash use the quoted executable path directly. The tested dependencies target Python 3.11, so do not force them into a newer system Python.

## Dependencies

- Local intake needs only Python and ffprobe. URL intake also uses yt-dlp on PATH or the Python module. Use a fresh filename for each manifest.
- For detection and score generation, install the tested package set with `python -m pip install -r "SK/scripts/requirements-parts.txt"`. If exact pins are unavailable use compatible numpy, scipy, onnxruntime and mido. Verification and player generation need mido only for MIDI.
- Only separation requires compatible torch and torchaudio plus demucs 4.0.1 and soundfile. CPU is supported. For CPU-only use --device cpu. A fresh CPU environment can use matching torch 2.8.0+cpu and torchaudio 2.8.0+cpu from the official PyTorch CPU index, then demucs 4.0.1 and soundfile 0.14.0. With --device auto the coordinator retries a failed split once on one CPU thread if it has no published output. Allow disk space for temporary 44.1 kHz stereo PCM and stems. A failed native process may leave .sw-split-* scratch folders in its job. On low-memory hosts process excerpts with overlap and preserve each excerpt's offset. Do not reuse partially written WAV files.
- Python HTTPS falls back to system curl for ONNX downloads. Hash-checked files use independent temporary names and atomic publication. First detection downloads [Discogs-EffNet and MTG Jamendo Instrument](https://essentia.upf.edu/models/) and pitched transcription downloads [Basic Pitch](https://github.com/spotify/basic-pitch). Supply --models CACHE for these ONNX files. Their downloads are hash checked. [Demucs](https://github.com/facebookresearch/demucs) uses TORCH_HOME. Respect the applicable model and media licenses. Do not send recordings to third-party inference services without authorization.

## Source

```text
python "SK/scripts/media_input.py" "recording.mov" local.json
python "SK/scripts/media_input.py" "URL" probe.json
python "SK/scripts/media_input.py" "URL" source.json --fetch
```

Substitute an actual authorized URL. The second command only probes. The third retrieves an accessible single item next to source.json. Do not guess the extension, read its file field. A platform login may not grant CLI access. Use a supplied alternative if permitted. For local files retain the original path privately. Select the correct audio stream first for multilingual or multitrack sources. Use FFmpeg to trim requested ranges and store original start seconds in a separate source map. Use the same cut for all inputs.

## Choose the relevant command

```text
python "SK/scripts/detect_parts.py" input.mp4 candidates.json
python "SK/scripts/arrange.py" input.mp4 auto-result --split
python "SK/scripts/arrange.py" input.mp4 selected --part bass=bass --strings bass=43,38,33,28 --part kit=drums --split
python "SK/scripts/arrange.py" input.mp4 hybrid --part lead=electricguitar --stem lead=lead.wav --auto --split
python "SK/scripts/arrange.py" input.mp4 duo --part first=violin --stem first=one.wav --part second=violin --stem second=two.wav
python "SK/scripts/arrange.py" solo.wav solo-result --part line=erhu --solo
python "SK/scripts/arrange.py" box.wav hits --part kit=cajon:percussion --solo
```

- Use only one appropriate run. No --part means automatic. Adding --auto to named parts selects hybrid. Without --split, --stem, --stems, --score or --solo the result is a planning inventory only. Resolve missing audio before claiming a transcription.
- Use unique lowercase ASCII keys, e.g. lead or violin2. Label values may be custom names. For automatic routing use electricguitar, acousticguitar, guitar, piano, bass, drums or voice. Supply --stems DIR to reuse aligned WAVs named after the key or stem family. --stem key=FILE explicitly assigns isolated media. Explicit stems take priority. Do not feed the full mix to every part.
- --score key=FILE imports an existing aligned score with duration and events. --timeline FILE imports shared duration, sections and measures from an aligned performance. The 80 ms length check alone does not prove alignment. Supply actual measured beat and section anchors for synchronization requests. Do not invent a regular beat map for a free intro.
- --strings key=43,38,33,28 sets MIDI open pitches in string order, highest first in standard four-string bass tuning. Use the recording's actual tuning. --frets N limits suggested positions on a monophonic line. For polyphony assign simultaneous notes jointly and save the result as explicit TAB. scripts/export_score.py converts the older six-string project format only.
- Detection uses 40 audio labels, including instrument families. --threshold defaults to 0.2 mean score. Use short excerpts to check low-ranked but audible solos. Listen windows provide evidence anchors, not definitive presence intervals. Surface missing instruments or ambiguous same-family parts explicitly.
- For confidential recordings avoid logging identifying metadata. For very long sources process sections separately, reconcile duplicate events in overlaps and merge using source seconds.

## Verify and preview

```text
python "SK/scripts/verify.py" auto-result
python "SK/scripts/player.py" auto-result --media input.mp4 --title "Live session"
```

The player generator writes index.html inside the bundle. Use browser-playable media. If absent the viewer can choose a local recording. The optional --media flag copies the given file into the bundle for local playback. Omit it for an export that should not contain the original. Use --offset when a trimmed bundle is played against the untrimmed original. Test the actual media and track selector. Treat has_events=false as a valid inventory only. A validation error requires correction or a disclosed limitation.
