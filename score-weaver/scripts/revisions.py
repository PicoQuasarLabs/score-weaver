"""Revision audit keyed by stable note IDs. No editing, alignment guesses or audio dependencies."""
from collections import Counter

from fretted import fingering, pitches, profile


def compare(old_part, old_score, part, score):
    """Count pitch, timing and playing changes independently, including simultaneous unisons."""
    def index(data):
        result = {}
        for e in data["events"]:
            key = e.get("id")
            if type(key) not in (int, str) or key == "" or key in result:
                raise ValueError("Revision comparison needs a unique stable ID on every event")
            result[key] = e
        return result
    old, new = index(old_score), index(score)
    before, _ = profile(old_part, old_score)
    after, _ = profile(part, score)
    counts = Counter()
    samples = {}

    def record(code, key):
        counts[code] += 1
        if counts[code] <= 6:
            samples.setdefault(code, []).append(key)

    def sound(e, opens):
        return sorted(pitches(e, opens)), e.get("midiHint")

    def position(e):
        return sorted((s, f) for s, f, *_ in fingering(e))

    def fingers(e):
        return sorted((s, n) for s, _, *n in fingering(e))

    def gesture(e):
        return (e.get("k"), e.get("p"), e.get("z"), e.get("slidePath"),
                sum(f < 0 for s, f, *_ in fingering(e)), e.get("band"))

    for key, a in old.items():
        if key not in new:
            record("removed", key)
            continue
        b = new[key]
        same = sound(a, before) == sound(b, after)
        if not same:
            record("pitchChanged", key)
        elif position(a) != position(b):
            record("samePitchNewPosition", key)
        elif fingers(a) != fingers(b):
            record("fingerChanged", key)
        if (a["t"], a["d"]) != (b["t"], b["d"]):
            record("timingChanged", key)
        if gesture(a) != gesture(b):
            record("gestureChanged", key)
    for key in new:
        if key not in old:
            record("added", key)
    if before != after:
        record("tuningChanged", part["id"])
    if old_part["duration"] != part["duration"]:
        record("durationChanged", part["id"])
    return dict(before=len(old), after=len(new), counts=dict(counts), examples=samples,
                positionsOnly=set(counts) <= {"samePitchNewPosition", "fingerChanged"})
