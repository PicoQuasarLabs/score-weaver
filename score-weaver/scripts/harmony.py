"""Conservative multi-voice listening cues. These never change the score."""
from collections import deque
from math import log2
from statistics import median

import numpy as np
from scipy.fft import rfft

RATE = 16000
FFT = 8192


def attacks(rows):
    """Group a short strum or a keyboard attack without flattening its note offsets."""
    groups = []
    for row in rows:
        if not row["p"] and not row.get("tab"):
            continue
        # Treat an explicit TAB event as an entire attack, including dead notes.
        if (not groups or row["t"] - groups[-1][0]["t"] > .032 or
                "tab" in row and "tab" in groups[-1][0] and
                set(s for s, f in row["tab"]) & set(s for s, f in groups[-1][0]["tab"])):
            groups.append([])
        groups[-1].append(row)
    for group in groups:
        notes = []
        for r in group:
            tab = [pair for pair in r.get("tab", []) if pair[1] >= 0]
            notes.extend((p, tab[i] if i < len(tab) else None) for i, p in enumerate(r["p"]))
        notes.sort(key=lambda x: x[0])
        if len(notes) > 1 and len(group) > 1:
            for r in group:
                if r["p"]:
                    r.update(status="chord", group=[n[0] for n in notes], groupLeader=group[0]["i"])
        yield group, notes


def spectrum(x, start, length, threshold):
    """Return prominent resolved peaks by MIDI number, with frequency and linear amplitude."""
    i, n = round(start * RATE), round(length * RATE)
    if i < 0 or i + n > len(x) or n < .055 * RATE:
        return {}
    v = x[i:i+n]
    mag = abs(rfft((v - v.mean()) * np.hanning(n), FFT)) / n
    band = mag[round(45 * FFT/RATE):round(2600 * FFT/RATE)]
    floor = max(.00020, threshold * band.max(), 3.0 * np.median(band))
    locs = np.flatnonzero((mag[1:-1] > mag[:-2]) & (mag[1:-1] >= mag[2:]) & (mag[1:-1] >= floor)) + 1
    peaks = {}
    for j in locs:
        if not 45 <= j * RATE / FFT <= 2600:
            continue
        a, b, c = np.log(mag[j-1:j+2] + 1e-12)
        hz = (j + .5 * (a-c) / min(-1e-12, a - 2*b + c)) * RATE / FFT
        pitch = 69 + 12 * log2(hz / 440)
        key = round(pitch)
        if abs(pitch - key) < .41 and (key not in peaks or peaks[key][1] < mag[j]):
            peaks[key] = (float(hz), float(mag[j]))
    return peaks


def one_series(freqs, peaks, written, missing=True):
    """Don't infer a moved shape from a harmonic stack with a plausible single root."""
    roots = [f for f, _ in peaks.values() if f <= min(freqs) * 1.015]
    roots.extend(440 * 2 ** ((p - 69) / 12) for p in written)
    # Include plausible missing fundamentals for low-order partials.
    if missing:
        roots.extend(min(freqs)/n for n in (2, 3) if min(freqs)/n >= 32)
    for f in roots:
        ratios = [v/f for v in freqs]
        if all(1 <= round(r) <= 12 and abs(r - round(r)) <= .016 * r for r in ratios):
            return True
    return False


def templates(notes):
    """Include upper voices if a bass note drops out of a repeated voicing."""
    if 3 <= len(notes) <= 8:
        yield notes
        if len(notes) >= 4:
            yield notes[1:]
        if len(notes) >= 5:
            yield notes[-3:]


def sample(x, t, length, threshold=.105):
    """Look beyond pick noise, using short and long windows bounded by the next onset."""
    length = min(length, .225)
    width = min(.12, length * .71)
    if width < .055 or t < 0 or t + length > len(x)/RATE + .0001:
        return None
    spans = [(.006, width), ((length-width)*.45, width), ((length-width)*.85, width),
             (length*.09, length*.86), (length*.02, length*.92)]
    frames = [spectrum(x, t+dt, size, threshold) for dt, size in spans]
    stable = {}
    hits = {}
    for p in set().union(*frames):
        ids = {i for i, frame in enumerate(frames) if p in frame}
        if len(ids) < 2:
            continue
        center = median(frames[i][p][0] for i in ids)
        ids = {i for i in ids if abs(frames[i][p][0] - center) < max(2., .019*center)}
        if len(ids) >= 2:
            freqs, levels = zip(*(frames[i][p] for i in ids))
            stable[p] = (median(freqs), median(levels))
            hits[p] = ids
    if not stable:
        return None
    prior = spectrum(x, t - width, width, threshold/2)
    rising = {p for p, (_, level) in stable.items() if level > 1.4 * prior.get(p, (0, 0))[1]}
    return stable, rising, hits


def find_move(recent, measured, written, limit):
    peaks, rising, hits = measured
    if len(rising) < 2 or (len(written) >= 3 and len(written & peaks.keys()) >= 2):
        return None
    choices = []
    ambiguous = None
    seen = set()
    for start, voices in reversed(recent):
        for shape in templates(voices):
            pitches = tuple(p for p, _ in shape)
            if len(set(pitches)) < 3 or pitches in seen:
                continue
            seen.add(pitches)
            for delta in (0, 1, -1, 2, -2, 3, -3, 4, -4, 5, -5):
                target = [p + delta for p in pitches]
                if set(target) <= written or not set(target) <= peaks.keys() or len(set(target) & rising) < 2:
                    continue
                common = set.intersection(*(hits[p] for p in target))
                # A long FFT can collect an entire arpeggio. Require compatible
                # evidence across the shorter windows for the voices resolved there.
                short = [hits[p] & {0, 1, 2} for p in set(target) if min(hits[p]) <= 2]
                if len(common) < 2 or len(short) < 2 or not set.intersection(*short):
                    continue
                freqs = [peaks[p][0] for p in target]
                if one_series(freqs, peaks, written):
                    # A fifth plus octave can mimic partials 2, 3 and 4. If the root
                    # is absent, request a comparison without promoting a chord.
                    if (delta and not ambiguous and len(common) >= 3 and
                            not one_series(freqs, peaks, (), missing=False)):
                        ambiguous = dict(fromId=start["id"], fromTime=start["t"], shift=delta,
                                         pitches=target, peaksHz=[round(hz, 1) for hz in freqs],
                                         ambiguous=True)
                    continue
                # Prefer the closest literal voicing over a fuller, earlier bass doubling.
                # A missing third of a dyad should retain the notes already there.
                rank = (len(set(target) & written), start["t"], len(common),
                        len(set(target) & rising), len(set(target)), min(peaks[p][1] for p in target),
                        -abs(delta))
                best = dict(fromId=start["id"], fromTime=start["t"], shift=delta, pitches=target,
                            sharedWindows=len(common), peaksHz=[round(hz, 1) for hz in freqs])
                if all(pos for _, pos in shape):
                    original = sorted([list(pos) for _, pos in shape])
                    moved = [[s, f + delta] for s, f in original]
                    if (len({s for s, f in moved}) == len(moved)
                            and all(f >= 0 and (limit is None or f <= limit) for s, f in moved)):
                        best.update(fromTab=original, tab=moved)
                choices.append((rank, best))
    if choices:
        choices.sort(key=lambda v: v[0], reverse=True)
        best = choices[0][1]
        for rank, other in choices[1:]:
            if not (set(other["pitches"]) & set(best["pitches"])):
                best["competing"] = other["pitches"]
                break
        return best
    return ambiguous


def new_cluster(measured, written):
    """Without a template, only surface isolated, simultaneous, non-harmonic peaks."""
    peaks, rising, hits = measured
    if len(written) > 1 or len(rising) < 3 or len(peaks) > 7:
        return None
    # Restrict this fallback to sparse, well resolved spectra. A dense mix needs a template.
    reliable = sorted(p for p in peaks if p in rising and p >= 40 and len(hits[p]) >= 4)
    if not 3 <= len(reliable) <= 6:
        return None
    loud = max(peaks[p][1] for p in reliable)
    tones = []
    for p in reliable:
        hz, level = peaks[p]
        if level < .45*loud or any(abs(hz/peaks[q][0] - round(hz/peaks[q][0])) < .019*hz/peaks[q][0] for q in tones):
            continue
        tones.append(p)
    if len(tones) < 3 or tones[-1] - tones[0] > 22 or len(set.intersection(*(hits[p] for p in tones))) < 4:
        return None
    freqs = [peaks[p][0] for p in tones]
    if not one_series(freqs, peaks, written):
        return dict(pitches=tones, peaksHz=[round(f, 1) for f in freqs])
    return None


def compare(groups, stem, offset=0., mix=None, mix_offset=0., limit=None):
    """Compare each local ending separately, including bends, harmonics, dead notes and chords."""
    recent = deque()
    stats = dict(checked=0, limited=0, candidates=0, mixSupported=0, writtenChords=0,
                 harmonicQuestions=0, possibleTails=0)
    for i, (group, notes) in enumerate(groups):
        row = group[0]
        t = row["t"]
        while recent and t - recent[0][0]["t"] > 4:
            recent.popleft()
        gap = groups[i+1][0][0]["t"] - t if i+1 < len(groups) else .3
        length = min(.225, max(r["d"] + r["t"] - t for r in group) + .022, gap)
        written = {p for p, _ in notes}
        if t + offset < 0 or t + offset + length > len(stem)/RATE or length < .078:
            stats["limited"] += 1
        else:
            stats["checked"] += 1
            measured = sample(stem, t + offset, length)
            if len(written) > 1:
                stats["writtenChords"] += 1
                row["supportedPitches"] = sorted(written & measured[0].keys()) if measured else []
            cue = None
            if measured:
                cue = find_move(recent, measured, written, limit)
                if not cue and written and length >= .125:
                    cue = new_cluster(measured, written)
            if cue and cue.get("ambiguous"):
                stats["harmonicQuestions"] += 1
                row["harmonicQuestion"] = cue
                row.setdefault("checks", []).append("harmonic_or_shape")
                cue = None
            if cue and i and len(written) <= 1:
                earlier, sounding = groups[i-1]
                last = earlier[0]
                sounding = last.get("voicing", {}).get("pitches", [p for p, _ in sounding])
                if (set(cue["pitches"]) <= set(sounding) and t-last["t"] < .36 and
                        t <= last["t"] + max(e["d"] for e in earlier) + .065):
                    stats["possibleTails"] += 1
                    row["related"] = [last["t"]]
                    row.setdefault("checks", []).append("tail_or_attack")
                    cue = None
            if cue:
                stats["candidates"] += 1
                if mix is not None:
                    other = sample(mix, t + mix_offset, length, threshold=.05)
                    common = sorted(set(cue["pitches"]) & other[0].keys()) if other else []
                    cue["mixPitches"] = common
                    if set(common) == set(cue["pitches"]):
                        stats["mixSupported"] += 1
                row["voicing"] = cue
                reason = ("multiple_peaks" if "shift" not in cue else
                          "moved_shape" if cue["shift"] else "missing_voice")
                row.setdefault("checks", []).append(reason)
        if len(written) >= 3:
            recent.append((row, notes))
    return stats


def link_endings(groups):
    """Point to comparable, unresolved endings. No audio claim or propagated chord."""
    patterns = {}
    for group, notes in groups:
        row = group[0]
        cue = row.get("voicing")
        if not cue or not cue.get("shift") or len(notes) > 2:
            continue
        origin = tuple(p - cue["shift"] for p in cue["pitches"])
        key = (origin, tuple(p for p, _ in notes))
        refs = patterns.setdefault(key, [])
        if not refs or row["t"] - refs[-1][1] > .5:
            refs.append((row["t"] - cue["fromTime"], row["t"]))
    if not patterns:
        return
    seen = {}
    for group, notes in groups:
        row = group[0]
        t = row["t"]
        if len(notes) >= 3:
            for shape in templates(notes):
                seen[tuple(p for p, _ in shape)] = t
        elif notes and not row.get("voicing") and not row.get("related") and not row.get("harmonicQuestion"):
            for (origin, written), refs in patterns.items():
                if tuple(p for p, _ in notes) != written or origin not in seen:
                    continue
                close = [at for gap, at in refs if abs(t - seen[origin] - gap) < .18 and abs(t-at) > .5]
                if len(close) >= 2:
                    row["related"] = close[:3]
                    row.setdefault("checks", []).append("similar_ending")
                    break
