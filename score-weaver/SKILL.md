---
name: score-weaver
description: Transcribe musical performances from user-provided audio, video, or URLs. Detect instruments, separate requested parts and export timed scores, MIDI, optional synchronized playback or TAB. Also use for ScoreWeaver setup, dependency repair and diagnostics. 适用于自动识别乐器、多声部扒谱、分谱和同步看谱。For speech transcription or music recommendations, use other workflows.
metadata:
  version: "1.3.0"
  hosts: "codex"
---

# ScoreWeaver · 多声部扒谱

In Codex, use `$score-weaver 自动识别这段视频中的乐器，分别生成同步谱和 MIDI。` For one part, use `$score-weaver 只提取贝斯，生成同步谱和 MIDI。` See [Codex setup](references/hosts.md) for installation and upgrades.

Produce reusable, source-timed music resources. Use the user's language. Do not request learner level or embed individual practice plans. If explicitly asked for teaching, derive it separately from the exported performance.

## Locate the tools

SK is the directory containing this SKILL.md. Use the actual path loaded by Codex, independent of the working directory. Substitute the absolute path in quoted commands. For a read-only question about this skill, no media analysis or environment setup is needed.

For installation or environment setup, run `python -B "SK/scripts/bootstrap.py" --models` from the installed copy and verify the reported interpreter with `-B "SK/scripts/bootstrap.py" --check`. This also works after Codex's skill-installer copied only this directory. See [setup](references/hosts.md) for the uv alternative and download failures. Do not create another registration.

On Apple Silicon use native arm64 Python. If FFmpeg is missing and Homebrew installation is authorized, add --allow-brew to bootstrap.py. Intel Macs are unsupported.

Use a shell, FFmpeg and an isolated Python runtime (3.11 tested). On a new machine or after a dependency change run `python "SK/scripts/doctor.py" --require core --deep --json`. Add `,split` for Demucs or `,url` for webpage intake. Use the returned interpreter. If no interpreter meets the requested capabilities on a media job, run `python -B "SK/scripts/bootstrap.py"` once, then retry doctor with the returned Python. If blocked, check each requested capability independently. See [commands](references/commands.md) for fallbacks, optional packages and model cache. Cached models work offline.

## Decide what to extract

- Honor the exact recording, range and requested part identities. Default to the whole clip when no range is given. Ask only about unresolved choices that materially affect the result.
- **Specified**: process only named parts, regardless of detection rank. Map natural-language instrument names to canonical labels. Keep player roles as separate IDs.
- **Automatic**: if no parts are named, rank audio candidates. Check for missed brief parts by listening across sections and matching visible attacks where available. Avoid counting both a family and its subtype. Never infer that a visible instrument is playing continuously.
- **Hybrid**: preserve requested parts and add distinct supported candidates when the user asks for both.
- Match scope: identification alone needs only a ranked list with evidence. For scores, continue through generation and verification. Do not stop at a classification report.

## Execute

1. Work in a fresh job directory outside this skill. Read [commands](references/commands.md) for setup and the chosen mode. Use available equivalent tools if a dependency is unavailable. Keep matrices, images and logs in job files. Report compact counts and suspect time ranges. Save the source map, stems and beat grid once. Reuse them on subsequent passes when alignment and inputs are unchanged.
2. Start from a readable source or use the URL intake helper. Distinguish successful playback, metadata retrieval and actual decoded audio. Keep the requested URL and the analyzed version distinct. Confirm an alternate source is authorized and matches the requested performance. Ask before system audio capture because other apps may be audible. Never request passwords or exported sessions. Never expose private URLs, signed parameters or browser sessions in the deliverable.
3. Prefer provided isolated stems. Otherwise separate supported instruments, or use solo analysis only for genuinely isolated recordings. When two players share a stem, retain an unresolved entry for each until distinguishable. A quiet or missing part is a legitimate outcome.
4. Preserve actual seconds and tempo changes. For excerpts keep source offset and any edit map. For multiple versions run scripts/align_audio.py, then compare early, middle and late attacks and check for unmatched edges or cuts. Check a representative difficult passage before scaling. Use [part conventions](references/parts.md) for pitch, percussion, tablature and specialist notation. Treat automatic events as drafts. Use audio, video and musical constraints to correct errors when accuracy is requested.
5. Check the quiet filter against soft entrances and confirmed rests. Use --active for verified intervals only. Run scripts/verify.py with --review on the final bundle. Recheck after edits. For detailed listening, scripts/review.py can compare single notes against an isolated stem and produce a local review queue. Use its compact summary before inspecting individual flagged events. For a combined MIDI or a TAB performance with a supplied beat map use scripts/render_midi.py. For synchronized playback use scripts/player.py and test start, seek, speed and loop. For requested engraved or other formats use appropriate available renderers and validate outputs. Keep format-specific limitations explicit.
6. Deliver the requested resources, usually a bundle containing ensemble.json and one directory per part. Summarize source, processed range, which tracks are imported, drafted, reviewed or unresolved, and any limitations. Separate timing checks from musical accuracy. No private model caches or original media in public shares.

## Parallel work (optional)

For large jobs with authorized host-native workers, follow [parallel review](references/hosts.md#parallel-review). Otherwise review parts sequentially. Keep execution within the current host. Never infer cross-host or persistent tool permissions from an installation.
