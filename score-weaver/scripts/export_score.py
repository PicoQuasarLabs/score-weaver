"""Export versioned performance data from the original guitar player JSON."""
import argparse
import json
from pathlib import Path

def export(src, tuning):
    sections = []
    for i, (t, name, short, _, _, chords) in enumerate(src["sections"], 1):
        sections.append(dict(id=f"s{i:03}", t=t, name=name, short=short, chords=chords))
    events = []
    for i, event in enumerate(src["events"], 1):
        item = {key: event[key] for key in "tndpkmvqcgzu" if key in event}
        events.append(dict(id=f"e{i:05}", **item))
    measures = [{k: m[k] for k in ("i","t","a","b","kind","n","bpm","ch")} for m in src["measures"]]
    return dict(schema="guitar-performance/1", title=src["title"],
                **({"srcId":src["srcId"]} if src.get("srcId") else {}),
                duration=src["duration"], timeUnit="seconds", tuningHighToLow=tuning,
                sections=sections, measures=measures, events=events,
                **{k:src[k] for k in ("wave","feedback") if k in src})

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("source", type=Path)
    p.add_argument("destination", type=Path)
    p.add_argument("--manifest", type=Path, help="Optional media_input.py JSON")
    p.add_argument("--tuning", nargs=6, required=True, help="Open strings, high to low")
    a = p.parse_args()
    data = export(json.loads(a.source.read_text(encoding="utf-8-sig")), a.tuning)
    if a.manifest:
        media=json.loads(a.manifest.read_text(encoding="utf-8-sig"))
        if media.get("status")!="audio_stream_found":
            p.error("请先准备含音轨的分析素材。")
        data["analysisSource"]=media
    with a.destination.open("x", encoding="utf8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2, allow_nan=False)
