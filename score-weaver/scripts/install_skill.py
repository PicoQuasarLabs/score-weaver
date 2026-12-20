"""Install the Codex edition of ScoreWeaver. For Claude Code use the claude-code branch."""
import argparse
import hashlib
import os
from pathlib import Path
import re
import shutil
import stat
import sys
import tempfile
import time
import uuid

SK = Path(__file__).resolve().parents[1]
NAME = "score-weaver"
ROOTS = {"codex": ".agents/skills", "agents": ".agents/skills"}
REQUIRED = ("scripts/bootstrap.py", "scripts/runtime_paths.py", "scripts/prefetch.py", "SKILL.md", "agents/openai.yaml", "assets/viewer.html", "references/hosts.md",
            "references/parts.md", "references/commands.md", "references/review.md", "scripts/arrange.py",
            "scripts/fretted.py", "scripts/harmony.py", "scripts/hand_frames.py", "scripts/revisions.py",
            "scripts/media_input.py", "scripts/align_audio.py", "scripts/render_midi.py", "scripts/review.py", "assets/review.html", "scripts/player.py", "scripts/verify.py",
            "scripts/doctor.py", "scripts/detect_parts.py", "scripts/requirements-parts.txt",
            "scripts/install_skill.py", "scripts/split_parts.py", "scripts/export_score.py")
SKIP = shutil.ignore_patterns("__pycache__", "*.pyc", ".DS_Store")

def present(p):
    return os.path.lexists(str(p))

def pointer(p):
    return p.is_symlink() or bool(getattr(p.lstat(), "st_file_attributes", 0) &
                                  getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 1024))

def belongs(p):
    doc = p / "SKILL.md"
    if not doc.is_file() or pointer(doc):
        return False
    # Older editions predate the installer. Check the common layout as well as the ID.
    for name in ("scripts", "assets", "references"):
        if not (p / name).is_dir() or pointer(p / name):
            return False
    for key in ("scripts/arrange.py", "scripts/verify.py", "assets/viewer.html", "references/parts.md"):
        if not (p / key).is_file() or pointer(p / key):
            return False
    parts = doc.read_text("utf-8-sig").split("---", 2)
    return len(parts) == 3 and not parts[0].strip() and bool(
        re.search(r"""(?m)^name:\s*['"]?score-weaver['"]?\s*$""", parts[1]))

def inventory(folder):
    if not belongs(folder):
        raise ValueError("Expected a ScoreWeaver skill: " + str(folder))
    hashes = {}
    for top, dirs, files in os.walk(folder):
        dirs[:] = [d for d in dirs if d != "__pycache__"]
        for n in dirs + files:
            path = Path(top) / n
            if pointer(path):
                raise ValueError("Nested links are not packaged: " + str(path))
        for n in files:
            if n == ".DS_Store" or n.endswith(".pyc"):
                continue
            path = Path(top) / n
            key = path.relative_to(folder).as_posix()
            blob = path.read_bytes()
            hashes[key] = hashlib.sha256(blob).hexdigest()
            if n.endswith(".py"):
                compile(blob, str(path), "exec")
    missing = set(REQUIRED).difference(hashes)
    if missing:
        raise ValueError("Incomplete skill: " + ", ".join(sorted(missing)))
    return hashes

def make_link(src, dest):
    if os.name == "nt":
        import _winapi
        _winapi.CreateJunction(str(src), str(dest))
    else:
        dest.symlink_to(src, target_is_directory=True)

def overlap(a, b):
    return a == b or a in b.parents or b in a.parents

def check_path(dst, source, force):
    # Resolve the parent only. A link at the leaf may be replaced without touching its target.
    if dst.name != NAME or not dst.is_absolute() or dst.parent.resolve() != dst.parent:
        raise ValueError("Unexpected destination: " + str(dst))
    # --dest and legacy migrations must respect the same boundary as --target.
    config = os.environ.get("CLAUDE_CONFIG_DIR")
    location = (dst.parent.parent.name.casefold(), dst.parent.name.casefold())
    if (location == (".claude", "skills") or
            (config and dst.parent == (Path(config).expanduser() / "skills").resolve())):
        raise ValueError("Claude Code skills directory. Use the claude-code branch: " + str(dst))
    if overlap(source, dst):
        raise ValueError("Source and destination overlap: " + str(dst))
    if not present(dst):
        return
    if not force:
        raise ValueError("Already installed. Inspect and use --force to replace: " + str(dst))
    if not dst.is_dir() or not belongs(dst):
        raise ValueError("Only a verified ScoreWeaver installation can be replaced: " + str(dst))

def backup_path(dst, source):
    root = dst.parent
    # Keep old SKILL.md outside the host's discovery tree and on the same volume.
    base = root.parent if root.name == "skills" else root
    store = base / ".score-weaver-backups"
    if present(store) and pointer(store):
        raise ValueError("Backup directory must not be a link: " + str(store))
    if store.resolve() != store or overlap(store, source) or overlap(store, dst):
        raise ValueError("Unsafe backup location: " + str(store))
    stamp = time.strftime("%Y%m%d-%H%M%S") + "-" + uuid.uuid4().hex[:12]
    return store / stamp / NAME

def rename(src, dest):
    if not src.is_absolute() or not dest.is_absolute() or src.parent.resolve() != src.parent or dest.parent.resolve() != dest.parent:
        raise ValueError("Install path changed during upgrade")
    if present(dest):
        raise FileExistsError(str(dest))
    src.rename(dest)

def plan(a):
    targets = list(ROOTS) if "all" in a.target else a.target
    base = (a.project or Path.home()).expanduser().resolve()
    roots = []
    for name in targets:
        root = base / ROOTS[name]
        if root.resolve() != root:
            raise ValueError("Host directory is redirected. Inspect it and specify --dest explicitly: " + str(root))
        roots.append(root)
    roots.extend(d.expanduser().resolve() for d in a.dest)
    destinations = [r / NAME for r in dict.fromkeys(roots)]
    if not destinations:
        raise ValueError("Specify --target codex or --dest DIR")
    legacy = []
    if a.migrate_legacy and ("codex" not in targets or not a.force):
        raise ValueError("--migrate-legacy needs --target codex (or all) and --force")
    if "codex" in targets or "agents" in targets:
        old_base = base / ".codex" if a.project else Path(os.environ.get("CODEX_HOME") or (base / ".codex")).expanduser().resolve()
        old = old_base / "skills" / NAME
        if present(old) and old not in destinations:
            if not a.migrate_legacy:
                raise ValueError("Legacy installation found. Avoid duplicates by using --target codex --force --migrate-legacy: " + str(old))
            legacy.append(old)
    todo = []
    for path in destinations + legacy:
        if path == SK and path not in legacy:
            print("skip (source):", path)
            continue
        check_path(path, SK, a.force)
        if any(overlap(path, d) for d in destinations + legacy if d != path):
            raise ValueError("Nested destinations: " + str(path))
        backup = backup_path(path, SK) if present(path) else None
        todo.append((path, path in legacy, backup))
    return todo

def install(a):
    from contextlib import ExitStack
    expected = inventory(SK)
    actions = plan(a)
    for path, retire, backup in actions:
        print("archive" if retire else "link" if a.link else "copy", path,
              "(dry run)" if a.dry_run else "")
        if backup:
            print("  backup:", backup)
    if a.dry_run or not actions:
        return
    with ExitStack() as stack:
        prepared = {}
        for target, retire, _ in actions:
            if retire:
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            stage = Path(stack.enter_context(tempfile.TemporaryDirectory(
                prefix=".sw-stage-", dir=str(target.parent)))) / NAME
            if a.link:
                make_link(SK, stage)
            else:
                shutil.copytree(SK, stage, ignore=SKIP)
            if inventory(stage) != expected:
                raise ValueError("Staging verification failed")
            prepared[target] = stage
        undo = []
        try:
            for dst, retire, backup in actions:
                check_path(dst, SK, a.force)
                if backup:
                    backup.parent.mkdir(parents=True, exist_ok=False)
                    rename(dst, backup)
                    undo.append((backup, dst))
                if not retire:
                    stage = prepared[dst]
                    rename(stage, dst)
                    undo.append((dst, stage))
                    if inventory(dst) != expected:
                        raise ValueError("Installation verification failed: " + str(dst))
        except BaseException:
            errors = []
            for src, dst in reversed(undo):
                try:
                    rename(src, dst)
                except (OSError, ValueError) as exc:
                    errors.append(f"{src} -> {dst}: {exc}")
            if errors:
                raise RuntimeError("Incomplete rollback. Preserve backups and inspect: " + " | ".join(errors))
            raise
    print("Verified", len(prepared), "installation(s).")

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--target", action="append", choices=sorted(ROOTS) + ["all"], default=[],
                   help="codex, agents and all install only this edition in .agents/skills")
    p.add_argument("--project", type=Path, help="Project root instead of home")
    p.add_argument("--dest", action="append", type=Path, default=[], help="Parent for score-weaver/")
    p.add_argument("--link", action="store_true", help="Link the live source for development")
    p.add_argument("--force", action="store_true", help="Back up and replace recognized installations")
    p.add_argument("--migrate-legacy", action="store_true", help="Archive a previous .codex/skills copy after installing .agents/skills")
    p.add_argument("--dry-run", action="store_true")
    try:
        install(p.parse_args())
    except (OSError, ValueError, RuntimeError, SyntaxError) as e:
        p.exit(1, "Installation stopped: " + str(e) + "\n")

if __name__ == "__main__":
    main()

