"""Fretted instruments in string-number order. No inference of exact fingers from audio."""
import json
import math
import re
from bisect import bisect_right
from pathlib import Path

# v1 scores round start and length independently to 0.1 ms.
TIME_EPS = .0003


def open_pitch(value):
    if type(value) is int:
        pitch = value
    else:
        m = re.fullmatch(r"([A-Ga-g])([b#♭♯]?)(-?\d+)", str(value))
        if not m:
            raise ValueError("Need scientific pitch with octave or MIDI integer for every open string")
        note, acc, octave = m.groups()
        pitch = 12 * (int(octave) + 1) + [0, 2, 4, 5, 7, 9, 11]["CDEFGAB".index(note.upper())]
        pitch += int(acc in ("#", "♯")) - int(acc in ("b", "♭"))
    if not 0 <= pitch <= 127:
        raise ValueError("Open string outside MIDI range")
    return pitch


def profile(part, score):
    """Return effective open pitches and optional physical limit. Never assume standard tuning."""
    tab = score.get("tuningHighToLow")
    declared = part.get("openMidiFromString1")
    if tab is None and declared is None:
        return [], None
    if tab is not None and (not isinstance(tab, list) or not tab):
        raise ValueError("Invalid TAB tuning")
    if declared is not None and (not isinstance(declared, list) or not declared or
                                 any(type(v) is not int for v in declared)):
        raise ValueError("Invalid openMidiFromString1")
    opens = list(map(open_pitch, tab or declared))
    other = (score.get("metadata") or {}).get("tuningMidiHighToLow")
    if any(x is not None and x != opens for x in (declared, other)):
        raise ValueError("Conflicting TAB tuning")
    limit = part.get("maxFret", score.get("maxFret"))
    if limit is not None and (type(limit) is not int or not 0 <= limit <= 127):
        raise ValueError("Invalid maxFret")
    return opens, limit


def positions(value, opens, limit, duration):
    """Validate local observations. Keep only timing, constraints and provenance in a bundle."""
    if isinstance(value, (str, Path)):
        value = json.loads(Path(value).read_text("utf-8-sig"))
    if not isinstance(value, dict) or set(value) != {"windows"} or not opens:
        raise ValueError("Expected a windows object and a known string tuning")
    windows = value["windows"]
    if not isinstance(windows, list) or not windows:
        raise ValueError("Expected nonempty position windows")
    last = 0.
    fields = {"start", "end", "minFret", "maxFret", "strings", "source", "frames", "allowOpen"}

    def seconds(x):
        return type(x) in (int, float) and math.isfinite(x) and 0 <= x <= duration + .0001

    for w in windows:
        if not isinstance(w, dict) or set(w) - fields:
            raise ValueError("Invalid position window fields")
        a, b, lo, hi = (w.get(k) for k in ("start", "end", "minFret", "maxFret"))
        if not (seconds(a) and seconds(b) and last <= a < b):
            raise ValueError("Use ordered non-overlapping windows in source seconds")
        last = b
        if type(lo) is not int or type(hi) is not int or not 0 <= lo <= hi <= (127 if limit is None else limit):
            raise ValueError("Invalid window fret range")
        strings = w.get("strings", [1])
        if (not isinstance(strings, list) or not strings or
                any(type(s) is not int or not 1 <= s <= len(opens) for s in strings)
                or len(set(strings)) != len(strings)):
            raise ValueError("Invalid window string numbers")
        if w.get("source") not in ("video", "user", "phrase") or type(w.get("allowOpen", False)) is not bool:
            raise ValueError("Specify a window source (video, user or phrase) and optional boolean allowOpen")
        frames = w.get("frames", [])
        if (not isinstance(frames, list) or any(not seconds(f) or not a <= f < b for f in frames)
                or (w["source"] == "video" and not frames)):
            raise ValueError("Video windows need supporting frame times inside the window")
    return windows


def lookup(windows):
    starts = [w["start"] for w in windows]

    def at(t):
        i = bisect_right(starts, t) - 1
        return windows[i] if i >= 0 and t < windows[i]["end"] else None
    return at


def allowed(w, s, f):
    if not w or f < 0 or (f == 0 and w.get("allowOpen")):
        return True
    return (w["minFret"] <= f <= w["maxFret"] and
            ("strings" not in w or s in w["strings"]))


def options(pitch, opens, limit):
    return [(s, pitch - base) for s, base in enumerate(opens, 1) if 0 <= pitch - base <= limit]


def tab_positions(events, opens, limit, windows=(), beam=48):
    """Jointly place timed pitches. Keep attacks, durations and MIDI intact, even on failure.

    Each state holds occupied strings (including open drones), last fretted hand center
    and most recent string. Keep several alternatives across a strum. A rest releases
    position memory. An open note alone never drags the hand back to the nut.
    """
    at = lookup(windows)
    empty = ((), None, None)
    states = {empty: (0, 0., None)}
    prev_t = last_end = -math.inf
    pending = []

    def finish():
        if not pending:
            return
        _, _, link = min(states.values(), key=lambda v: v[:2])
        for e, missing in reversed(pending):
            pos, link = link
            if pos is None:
                e["positionIssue"] = missing
                if missing == "out_of_range":
                    e["rangeWarning"] = True
            else:
                e["suggestedPosition"] = dict(string=pos[0], fret=pos[1])
        pending.clear()

    for e in events:
        t = e["t"]
        if t < prev_t:
            raise ValueError("Unordered fretted events")
        if t - last_end > 1.3:
            finish()
            states = {empty: (0, 0., None)}
        for key in ("positionIssue", "rangeWarning", "suggestedPosition"):
            e.pop(key, None)
        all_pos = options(e["midi"], opens, limit)
        w = at(t)
        in_region = [pos for pos in all_pos if allowed(w, *pos)]
        usable = ([e["_fixed"]] if "_fixed" in e else
                  [pos for pos in in_region if pos[0] not in e.get("_reserved", ())])
        missing = "out_of_range" if not all_pos else "outside_window" if not in_region else "occupied"
        pending.append((e, missing))
        pool = {}

        def keep(key, missed, cost, pos, parent):
            old = pool.get(key)
            if not old or (missed, cost) < old[:2]:
                pool[key] = (missed, cost, (pos, parent))

        for (held, hand, prev), (missed, cost, parent) in states.items():
            held = tuple(h for h in held if h[2] > t + TIME_EPS)
            busy = {h[0] for h in held}
            pressed = [f for _, f, _ in held if f]
            if "_fixed" not in e or not usable or usable[0][0] in busy:
                keep((held, hand, prev), missed + 1, cost, None, parent)
            for s, f in usable:
                if s in busy:
                    continue
                grip = pressed + ([f] if f else [])
                center = (max(grip) + min(grip)) / 2 if grip else hand
                span = max(grip) - min(grip) if grip else 0
                shift = abs(hand - center) if hand and center else 0
                travel = 0 if prev is None or t - prev_t < .035 else abs(s - prev)
                # Physical span dominates string travel. No flat preference for the first position.
                add = (1.9 * max(0, span - 4) ** 2 + .17 * span +
                       (.18 * shift + .95 * max(0, shift - 4)) / (1 + 3 * (t - prev_t)) +
                       .16 * travel + (.13 if f == 0 else 0))
                active = tuple(sorted(held + ((s, f, t + max(e["d"], 2*TIME_EPS)),)))
                keep((active, center, s), missed, cost + add, (s, f), parent)
        states = dict(sorted(pool.items(), key=lambda kv: kv[1][:2])[:beam])
        prev_t = t
        last_end = max(last_end, t + e["d"])
    finish()


def fingering(event):
    if "n" in event:
        return event["n"]
    pos = event.get("suggestedPosition")
    return [[pos["string"], pos["fret"]]] if pos else []


def pitches(event, opens):
    if "n" in event:
        return [opens[s-1] + f for s, f, *_ in event["n"] if f >= 0]
    return [event["midi"]] if "midi" in event else []


def scan(events, opens=(), limit=None, windows=()):
    """Return per-index cues. An alert is a listening prompt, not a rejected performance."""
    at = lookup(windows)
    report = {}
    previous = {}
    hand = None
    last_attack = {}
    for i, e in enumerate(events):
        t, k = e["t"], e.get("k") or ""
        w = at(t)
        notes = fingering(e)
        checks = []
        if e.get("positionIssue"):
            checks.append(e["positionIssue"])
        elif e.get("rangeWarning"):
            checks.append("out_of_range")
        if w and any(not allowed(w, s, f) for s, f, *_ in notes):
            checks.append("position_conflict")
        frets = [f for _, f, *_ in notes if f > 0]
        sounding = [f for end, f, *_ in previous.values() if f > 0 and end > t + .001]
        if frets:
            grip = frets + sounding
            if max(grip) - min(grip) > 5:
                checks.append("wide_grip")
            if (hand and t - hand[0] <= .23 and "slide" not in k.lower() and
                    not e.get("slidePath") and not hand[2] and
                    min(abs(a - b) for a in hand[1] for b in frets) > 5):
                checks.append("fast_shift")
            hand = (t, frets, "slide" in k.lower() or bool(e.get("slidePath")))
        for s, f, *rest in notes:
            old = previous.get(s)
            finger = rest[0] if rest and type(rest[0]) is int and 1 <= rest[0] <= 4 else 0
            if f >= 0 and old and old[1] >= 0 and old[0] > t + .001:
                checks.append("string_overlap")
            if f == 0 and (k in ("pinch", "bend", "PH") or re.fullmatch(r"b[0-9½]+", k)):
                checks.append("open_gesture")
            if k in ("h", "p") and f >= 0:
                sign = 1 if k == "h" else -1
                if not old or t - old[0] > .5 or old[1] < 0 or (f - old[1]) * sign <= 0:
                    checks.append("check_legato")
                elif old[1] and f and finger and old[2] and (finger - old[2]) * sign <= 0:
                    checks.append("finger_order")
            if f >= 0 and len(notes) == 1:
                if s in last_attack:
                    onset, other = last_attack[s]
                    if f == other and .012 < t - onset < .071:
                        checks.append("rapid_repeat")
                last_attack[s] = (t, f)
            else:
                last_attack.pop(s, None)
            previous[s] = (t + e["d"], f, finger)
        if checks:
            report[i] = list(dict.fromkeys(checks))
    return report


def annotate(rows, events, opens, limit, windows=()):
    """Attach alternatives only to conflicting regions. Freeze voices outside them."""
    for i, checks in scan(events, opens, limit, windows).items():
        rows[i]["checks"] = checks
    if not opens:
        return
    at = lookup(windows)
    starts = [x["start"] for x in windows]
    last_sample = -math.inf
    work, owners = [], []
    solve = False
    for i, (row, event) in enumerate(zip(rows, events)):
        w = at(row["t"])
        notes = [(s, f) for s, f, *_ in fingering(event) if f >= 0]
        if w:
            row["window"] = bisect_right(starts, row["t"]) - 1
            if "position_conflict" in row.get("checks", ()):
                solve = True
        # Sample ambiguous phrases even if the current position is perfectly playable.
        if not w and notes and row["t"] - last_sample >= 6 and not event.get("slidePath"):
            if any(len(options(p, opens, limit if limit is not None else 12)) > 1 for p in row["p"]):
                row["samplePosition"] = True
                last_sample = row["t"]
        if windows:
            for j, pitch in enumerate(row["p"]):
                voice = dict(t=row["t"], d=row["d"], midi=pitch)
                if notes and (not w or allowed(w, *notes[j])):
                    voice["_fixed"] = notes[j]
                work.append(voice)
                owners.append(i)
    if not solve:
        return
    # Only the written positions and explicitly supplied windows set the search range.
    cap = limit if limit is not None else max([w["maxFret"] for w in windows] +
                                             [f for e in events for _, f, *_ in fingering(e)])
    # Avoid colliding with already valid positions, including later notes and muted strings.
    protected = {s: [] for s in range(1, len(opens) + 1)}
    for e in events:
        for s, f, *_ in fingering(e):
            if allowed(at(e["t"]), s, f):
                protected[s].append((e["t"], e["t"] + e["d"]))
    for v in work:
        if "_fixed" not in v:
            a, b = v["t"], v["t"] + v["d"]
            v["_reserved"] = {s for s, spans in protected.items()
                              if any(first < b - TIME_EPS and last > a + TIME_EPS for first, last in spans)}
    tab_positions(work, opens, cap, windows)
    for i, v in zip(owners, work):
        row = rows[i]
        if "position_conflict" not in row.get("checks", ()):
            continue
        if "positionIssue" in v:
            row["alternativeIssue"] = v["positionIssue"]
        else:
            pos = v["suggestedPosition"]
            row.setdefault("alternativeTab", []).append([pos["string"], pos["fret"]])
    for row in rows:
        if row.get("alternativeIssue"):
            row.pop("alternativeTab", None)
