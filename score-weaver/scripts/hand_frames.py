"""Extract a bounded set of private reference frames for human or agent inspection."""
import argparse
import json
import math
from pathlib import Path
import shutil
import subprocess

from runtime_paths import enable_media


enable_media()


def select(queue, limit=8):
    """Mix risky passages with coverage of apparently playable positions across the take."""
    rows = queue["events"]
    priority = []
    samples = []
    for r in rows:
        if r.get("checks"):
            priority.append(r)
        elif r.get("samplePosition"):
            samples.append(r)
    if not samples:
        samples = [r for r in rows if r.get("p")]
    def spread(items, count):
        if count <= 0 or not items:
            return []
        if len(items) <= count:
            return items
        if count == 1:
            return [items[len(items)//2]]
        return [items[round(i*(len(items)-1)/(count-1))] for i in range(count)]
    candidates = (spread(priority, (limit+1)//2) + spread(samples, limit//2) +
                  spread(priority, limit*3) + spread(samples, limit*3))
    times = []
    for row in candidates:
        t = row["t"]
        if all(abs(t-z) > .38 for z in times):
            times.append(t)
            if len(times) == limit:
                break
    return sorted(times)


def extract(video, dest, times=(), queue=None, offset=0., limit=8, width=960):
    """All input times use the score clock, including explicit --at values."""
    video = Path(video).resolve()
    dest = Path(dest).resolve()
    if not video.is_file() or not math.isfinite(offset):
        raise ValueError("Provide a local video and finite video offset")
    if not 1 <= limit <= 24 or not 240 <= width <= 1920:
        raise ValueError("Use 1–24 cues and a width between 240 and 1920 pixels")
    data = json.loads(Path(queue).read_text("utf-8-sig")) if queue else None
    if data and data.get("schema") != "listening-review/1":
        raise ValueError("Expected a listening-review/1 queue")
    if not times and data:
        times = select(data, limit)
    if not times or len(times) > limit or any(not math.isfinite(t) or t < 0 or
                                             (data and t >= data["duration"]) for t in times):
        raise ValueError("Choose a queue or valid --at times within the cue limit")
    if not shutil.which("ffmpeg"):
        raise ValueError("Missing ffmpeg")
    dest.mkdir(parents=True, exist_ok=False)
    frames = []
    skipped = []
    for t in sorted(set(times)):
        for dt in (-.12, 0., .16):
            stamp = round(t + dt, 6)
            seek = round(stamp + offset, 6)
            if stamp < 0 or seek < 0 or (data and stamp >= data["duration"]):
                skipped.append(stamp)
                continue
            output = dest / f"frame-{len(frames)+1:03}-{stamp:.3f}.jpg"
            args = ["ffmpeg", "-nostdin", "-v", "error", "-n", "-protocol_whitelist", "file,pipe",
                    "-ss", str(seek), "-i", str(video), "-map", "0:v:0", "-an", "-frames:v", "1",
                    "-vf", f"scale=min({width}\\,iw):-2", "-q:v", "2", "-map_metadata", "-1", str(output)]
            status = subprocess.run(args, capture_output=True)
            if status.returncode:
                raise ValueError("Cannot decode local video frames with ffmpeg")
            if not output.is_file() or not output.stat().st_size:
                skipped.append(stamp)
                continue
            frames.append(dict(cue=t, source=stamp, video=seek, file=output.name))
    if not frames:
        raise ValueError("No frames at these timestamps. Check range and offset")
    index = dict(schema="hand-samples/1", videoOffset=offset, frames=frames, skipped=skipped)
    if data:
        index["scoreSha256"] = data["scoreSha256"]
    (dest/"index.json").write_text(json.dumps(index, indent=2, allow_nan=False), "utf8")
    return dict(cues=len(set(times)), frames=len(frames), skipped=len(skipped), index="index.json")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("video", type=Path)
    p.add_argument("destination", type=Path)
    p.add_argument("--queue", type=Path, help="Review JSON for distributed sampling in source seconds")
    p.add_argument("--at", action="append", default=[], type=float, help="Specific source seconds instead of automatic selection")
    p.add_argument("--offset", type=float, default=0., help="Video seconds minus score seconds")
    p.add_argument("--limit", type=int, default=8, help="Maximum number of cues, up to 24, three frames each")
    p.add_argument("--width", type=int, default=960)
    a = p.parse_args()
    print(json.dumps(extract(a.video, a.destination, a.at, a.queue, a.offset, a.limit, a.width)))
