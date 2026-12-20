"""Check edition routing and docs offline. Optionally pass the other checkout as --peer."""
import argparse
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "score-weaver"
REPO = "https://github.com/PicoQuasarLabs/score-weaver/"
EDITIONS = ("codex", "claude-code")


def require(condition, message):
    if not condition:
        raise SystemExit(message)


def check_links(doc, branch, peer):
    # The guides use inline Markdown links and HTML for navigation and the demo.
    text = re.sub(r"(?ms)^```.*?^```\s*$", "", doc.read_text("utf8"))
    links = re.findall(r"\]\(([^)\s]+)\)", text) + re.findall(r'(?:src|href)="([^"]+)"', text)
    for url in links:
        link = urlsplit(url)
        path = unquote(link.path)
        base = ROOT
        if link.scheme or link.netloc:
            if not url.startswith(REPO + "blob/"):
                continue
            ref, path = url[len(REPO + "blob/"):].split("/", 1)
            require(ref in ("main", *EDITIONS), f"{doc}: unexpected branch in {url}")
            if ref != branch:
                if ref == "main" or peer is None:
                    continue
                base = peer
            target = base / unquote(urlsplit(path).path)
        else:
            target = doc.parent / path if path else doc
        target = target.resolve()
        require(target.is_relative_to(base) and target.is_file(), f"{doc}: broken link {url}")
        if link.fragment:
            headings = re.findall(r"^#+ (.+)$", target.read_text("utf8"), re.M)
            ids = {re.sub(r"[^\w -]", "", h.lower()).replace(" ", "-") for h in headings}
            require(unquote(link.fragment) in ids, f"{doc}: missing anchor {url}")
    return len(links)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--peer", type=Path, help="Local checkout of the other edition")
    args = parser.parse_args()
    peer = args.peer.resolve() if args.peer else None
    front = (SKILL / "SKILL.md").read_text("utf8").split("---", 2)[1]
    match = re.search(r'''(?m)^[ \t]+hosts:[ \t]*["']?([a-z-]+)["']?[ \t]*$''', front)
    require(match and match[1] in EDITIONS, "Unknown metadata.hosts in SKILL.md")
    branch = match[1]
    target = os.environ.get("GITHUB_BASE_REF") or os.environ.get("GITHUB_REF_NAME")
    expected = os.environ.get("SCORE_WEAVER_EXPECTED_EDITION")
    if expected:
        require(branch == expected, f"Expected {expected}, got {branch}")
        # The manual workflow on main checks out a separate edition per matrix job.
        if target == "main" and os.environ.get("GITHUB_EVENT_NAME") == "workflow_dispatch":
            target = expected
    if target in ("main", *EDITIONS):
        require(branch == target, f"{branch} skill cannot be shipped on {target}")
    codex = branch == "codex"
    require((SKILL / "agents/openai.yaml").is_file() == codex, "Unexpected Codex metadata layout")
    token = "$score-weaver" if codex else "/score-weaver"
    for name in ("README.md", "README.zh-CN.md"):
        page = (ROOT / name).read_text("utf8")
        guide = (ROOT / "docs" / branch / name).read_text("utf8")
        for ref in EDITIONS:
            require(REPO + "tree/" + ref in page, f"{name}: missing {ref} source")
            require(REPO + f"archive/refs/heads/{ref}.zip" in page, f"{name}: missing {ref} ZIP")
        for text in (page, guide):
            require(REPO + "tree/main" not in text and "refs/heads/main.zip" not in text,
                    f"{name}: main contains no installer")
            require(f"\n{token} " in text, f"{name}: missing {branch} invocation")
        require(f"git clone --branch {branch} " in guide,
                f"{name}: check clone command in {branch} guide")
    for name in ("AGENTS.md", "CLAUDE.md"):
        require((ROOT / name).is_file(), f"Missing routing instructions in {name}")
    docs = [*ROOT.glob("*.md"), *(ROOT / "docs").rglob("*.md"), *SKILL.rglob("*.md")]
    count = sum(check_links(doc, branch, peer) for doc in docs)
    with tempfile.TemporaryDirectory() as temp:
        project = Path(temp).resolve()
        folder = ".agents" if codex else ".claude"
        env = dict(os.environ, HOME=temp, USERPROFILE=temp, CODEX_HOME=str(project / ".codex"),
                   CLAUDE_CONFIG_DIR=str(project / ".claude"))
        subprocess.run([sys.executable, "-B", SKILL / "scripts/install_skill.py",
                        "--project", project, "--target", "all"], check=True, env=env)
        wanted = project / folder / "skills/score-weaver/SKILL.md"
        require(list(project.rglob("SKILL.md")) == [wanted], "Unexpected skill registration")
        require(wanted.read_bytes() == (SKILL / "SKILL.md").read_bytes(), "Wrong edition installed")
    print(f"{branch} OK, {len(docs)} documents, {count} links scanned, one registration")


if __name__ == "__main__":
    main()
