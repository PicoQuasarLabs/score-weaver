"""Find the managed FFmpeg binaries without changing shell or system settings."""
import os
import sys
from pathlib import Path

HOME = Path(os.environ.get("SCORE_WEAVER_CACHE") or Path.home()/".cache"/"score-weaver").expanduser().absolute()
RUNTIME = HOME/"runtime-120"
EXE = ".exe" if os.name == "nt" else ""

def enable_media():
    packages = RUNTIME / ("Lib/site-packages" if os.name == "nt" else "lib/python3.11/site-packages")
    folder = packages/"ffmpeg_binaries"/"binaries"/"bin"
    if sys.platform == "darwin":
        folder = Path("/opt/homebrew/opt/ffmpeg/bin")
        if not folder.is_dir():
            folder = Path("/opt/homebrew/bin")
    if all((folder/(tool+EXE)).is_file() for tool in ("ffmpeg","ffprobe")):
        paths = os.environ.get("PATH","").split(os.pathsep)
        if str(folder) not in paths:
            os.environ["PATH"] = os.pathsep.join([str(folder), *paths])
