# From candidate notes to a reviewed part

Use this pass for detailed transcription, performance TAB, or a correction. Keep files in a private job folder. Use the actual SK directory and the Python selected by doctor. Replace the example part ID, paths, tuning and times with the job's values.

## Establish the clock and instrument

1. Align all sources first. For each offset use **media time minus score time** in seconds. For cuts or drift, split or map the media first. Do not carry one offset across an edit. Keep a log of source, interval, anchors and unresolved gaps.
2. Separate sounding pitch, assignment to the player and physical fingering. Check instrument identity, transposition, string count and sounding open pitches. Use effective fret zero after any capo. Number strings from 1 in the supplied order, including re-entrant and alternate tunings. Only use this fret model for semitone frets. If tuning is unknown, keep pitches and ask only if the requested TAB needs the missing information.
3. Sample early, middle, late, fast and apparently easy passages. Check the phrase before and after each suspect note. When the user corrects a passage, use it as a local anchor. Find comparable occurrences and check each ending independently. Preserve genuine variations.

## Draft and collect evidence

```sh
python "SK/scripts/arrange.py" take.mp4 draft --part line=bass --stem line=bass.wav --strings line=43,38,33,28 --frets 20 --polyphonic line
python "SK/scripts/verify.py" draft --review
python "SK/scripts/review.py" draft --part line --stem bass.wav --mix take.mp4 --label first
python "SK/scripts/hand_frames.py" take.mp4 frames --queue draft/line-review-first.json
python "SK/scripts/hand_frames.py" take.mp4 detail --at 12.46 --at 12.72
```

- Use `--polyphonic ID` only when expanding the default dominant-pitch search for bass, doublebass, voice or vocals. Other pitched instruments already retain overlapping candidates. For a single isolated performance use `--solo` and skip the separate mix check. If a stem or video is unavailable, record that evidence gap.
- The bounded search reserves strings through note tails and scores whole grips and nearby moves. Each assignment must reproduce the input MIDI. An open string may ring under a higher hand. Notes outside the tuning, excluded by a window or without a free string remain in the score with `positionIssue`. Check the context or leave them unresolved. Never shorten notes to satisfy the search.
- The frame tool writes local JPEGs and an index of requested times. By default it selects up to eight cues from the queue, including apparently playable passages, and samples before, at and after each. Use `--at` for a specific location, `--offset` for a constant alignment shift and a new folder for each pass. Inspect additional frames on either side of cuts, motion blur and occlusion. It does not recognize fingers.
- Inspect fret markers, nut, headstock, orientation and adjacent hand movement. Record the narrowest supported region. A hand region alone cannot establish the exact string, finger or note. A bend, slide, open pedal or harmonic needs separate evidence. No visible hand means no video constraint.

## Constrain positions without changing pitch

Save observations in a local file such as `regions.json`. Use one object per part. Windows must be ordered, non-overlapping and half-open in score seconds. This example gives a hand region, then an independently specified string set.

```json
{
  "windows": [
    {"start": 12.3, "end": 13.1, "minFret": 7, "maxFret": 10, "source": "video", "frames": [12.46, 12.72]},
    {"start": 18.0, "end": 18.8, "minFret": 4, "maxFret": 7, "strings": [1, 2], "source": "user", "allowOpen": true}
  ]
}
```

- Use `video` with supporting frame times, `user` with direct observations, or `phrase` for an explicitly tentative hypothesis. Only constrain `strings` if the evidence supports that restriction. `allowOpen: true` permits open strings outside both bounds for a verified drone. Avoid storing media paths, free text or identities in windows. Compare competing interpretations with separate review labels.
- On an existing bundle use `review.py draft --part line --positions regions.json --stem bass.wav --mix take.mp4 --output listening --label checked`. It reports conflicts and, where possible, equal-pitch alternatives without rewriting the score. If a source starts elsewhere, pass `--stem-offset` and/or `--mix-offset` independently. Use `--output DIR` to keep the input directory unchanged. `--reference` and `--focus` are for aligned **playback** files already inside the output directory, which defaults to the bundle. Use `--lang zh` for Chinese.
- For a new generated draft add `--positions line=regions.json` alongside `--strings` to arrange.py. Store the validated windows in the part. The output is still a suggestion. Only assign exact fingering after checking both sound and physical feasibility. For imported TAB, edit a copy with stable IDs. Do not copy inferred fingering into observed fields.

## Review voicings, attacks and physical continuity

- Read the compact counts first. The initial priority list combines unique events with check flags or pitch conflicts. Other filter counts can overlap. Where a shape conflicts with an observed region, the candidate pitches remain available and the contradictory fingering is withheld. Open the queue or inspect rows by stable ID. A warning requests a decision. Absence of warnings establishes no accuracy level. Document the inspected ranges, decision, uncertainty and evidence. Mark unresolved events using `review` or `q` and `reviewReason`.
- With an isolated stem the queue checks ordinary single notes for period agreement. A second pass groups short strums, examines chords, gestures and harmonics, and compares local shapes including upper voices without bass doubling. It tests shifts of up to five semitones within four seconds at multiple window lengths. Look at `voicing.fromId`, `shift`, `pitches`, optional string/fret pairs, peak frequencies and available `mixPitches`. For pitched instruments without frets compare pitches and timing only. Never use harmonic overtones alone to assert another voice. A root, fifth and octave can match the second, third and fourth partials of one lower pitch. When that fundamental is missing, inspect `harmonicQuestion` separately. An immediately repeated shape may just be ringing into the next attack. Both cues call for listening without committing a new chord.
- Recheck a proposed shape in the raw mix and the isolated stem, ideally at slow speed. Compare the earlier attack, intervening bass, exact onset and release. A shifted shape may imply a real pitch change. Keep independent voices only when they sound together. Check for transients, arpeggiation, slide noise, octave partials, bleed and sustained tails. The mix and its separated stem are correlated. Missing peaks, nearby patterns and `related` times cannot confirm a note.
- Very short or clipped attacks, heavy distortion, detuning and dense mixtures often defeat this test. Review skipped intervals and at least one unflagged example of each repeated phrase. Count attacks separately from pitches. Compare two short triggers against pick noise and visible motion before merging or deleting either one. Preserve real repeated notes, rolls and drum flams.
- Check same-string overlaps, stretches, rapid jumps, hammer-on and pull-off direction and finger order. A detected exception may be intentional. For other instruments review hand crossings, articulation, breath, pedal or other applicable constraints. Percussion retains its onset review.

## Prove what changed

```sh
python "SK/scripts/verify.py" edited --review --against draft --part line --positions-only
python "SK/scripts/verify.py" corrected --review --against edited --part line
```

Use a copy and retain event IDs. Compare a position-only revision before any musical corrections. The strict check rejects changed sounding pitch multisets (including unisons), timing, tuning, event membership or tracked gestures. It cannot audit arbitrary text or establish which fingering was played. For intentional chord, timing or articulation edits run the second form and reconcile changed IDs against the decision log. Report counts by category, which can overlap. Do not compare freshly redetected IDs as if they were stable.

Regenerate the score-derived MIDI, TAB, player, technique tips and review queue. Check the same moments again, including seeks, loops and playback at reduced speed. Keep aligned media, reference frames, waveforms and annotations outside public skill packages. Distinguish checked passages, inferred details and remaining uncertainties in the handoff.
