"""Preload exactly the model files used by the bundled CPU workflow."""
import os
import sys
from pathlib import Path
from detect_parts import DEFAULT_MODELS, assets, base, cached
from runtime_paths import HOME


def main():
    for path, digest in assets:
        print("Checking", path, flush=True)
        cached(DEFAULT_MODELS, base+path, digest)
    cached(DEFAULT_MODELS,
           "https://raw.githubusercontent.com/spotify/basic-pitch/main/basic_pitch/saved_models/icassp_2022/nmp.onnx",
           "2c3c1d144bfa61ad236e92e169c13535c880469a12a047d4e73451f2c059a0ec")
    if "--no-split" in sys.argv:
        print("Verified 4 model files for core transcription.")
        return
    folder = Path(os.environ.get("TORCH_HOME") or HOME/"torch").expanduser()/"hub"/"checkpoints"
    cached(folder, "https://dl.fbaipublicfiles.com/demucs/hybrid_transformer/5c90dfd2-34c22ccb.th",
           "34c22ccb381c6f9fdbf324f04e1e2fe21aaaf293f5ded163a162697ff9a02ddd")
    print("Verified 5 model files.")


if __name__ == "__main__":
    main()
