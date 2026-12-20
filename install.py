"""Install the bundled Claude Code skill and prepare its isolated runtime."""
import sys
from pathlib import Path

if __name__ == "__main__":
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(Path(__file__).resolve().parent / "score-weaver" / "scripts"))
    from bootstrap import main
    main(install=True)
