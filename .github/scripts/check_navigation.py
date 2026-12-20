"""Validate the overview and both edition checkouts without network or installation."""
import argparse
from pathlib import Path
import re
from urllib.parse import unquote, urlsplit

HOME = Path(__file__).resolve().parents[2]
REPO = "https://github.com/PicoQuasarLabs/score-weaver/"
EDITIONS = {"codex": ("Codex", "$score-weaver", "AGENTS.md"),
            "claude-code": ("Claude Code", "/score-weaver", "CLAUDE.md")}


def require(ok, message):
    if not ok:
        raise SystemExit(message)


def check_document(doc, root, roots):
    text = doc.read_text("utf8")
    # Include copyable prompts as well as links. main has no installable package.
    for stale in ("archive/refs/heads/main.zip", "blob/main/score-weaver/", "blob/main/install."):
        require(REPO + stale not in text, f"{doc}: stale installation URL {stale}")
    for example in re.findall(r"```(?:text|sh|bash)\n(.*?)\n```", text, re.S):
        require(REPO + "tree/main" not in example and "--branch main " not in example,
                f"{doc}: an installation example still points to main")
    prose = re.sub(r"(?ms)^```.*?^```[ \t]*$", "", text)
    links = re.findall(r"\]\(([^)\s]+)\)", prose) + re.findall(r'(?:src|href)="([^"]+)"', prose)
    for href in links:
        url = urlsplit(href)
        path = unquote(url.path)
        base = root
        if href.startswith(REPO):
            entry = path.removeprefix(urlsplit(REPO).path)
            if entry.startswith("tree/"):
                require(entry[5:] in roots, f"{doc}: bad source branch {href}")
                continue
            if entry.startswith("archive/"):
                require(entry in {f"archive/refs/heads/{b}.zip" for b in EDITIONS},
                        f"{doc}: bad download {href}")
                continue
            if entry.startswith("actions/workflows/"):
                filename = entry.removeprefix("actions/workflows/")
                require((HOME / ".github/workflows" / filename).is_file(), f"{doc}: unknown workflow {href}")
                continue
            if entry.startswith("releases/tag/"):
                continue
            kind, ref, filename = (entry.split("/", 2) + ["", ""])[:3]
            require(kind == "blob" and ref in roots, f"{doc}: unexpected URL {href}")
            base = roots[ref]
            target = base / filename
        elif url.scheme or url.netloc:
            continue
        else:
            target = doc.parent / path if path else doc
        target = target.resolve()
        require(target.is_relative_to(base) and target.is_file(), f"{doc}: broken link {href}")
        if url.fragment:
            headings = re.findall(r"^#+ (.+)$", target.read_text("utf8"), re.M)
            ids = {re.sub(r"[^\w -]", "", h.lower()).replace(" ", "-") for h in headings}
            require(unquote(url.fragment) in ids, f"{doc}: missing heading {href}")
    return len(links)


def check_routes(branch, folder):
    app, token, entry = EDITIONS[branch]
    for filename in ("install.py", "install.ps1", entry, "tests/clean_install.py", "score-weaver/SKILL.md"):
        require((folder / filename).is_file(), f"{branch}: missing {filename}")
    front = (folder / "score-weaver/SKILL.md").read_text("utf8").split("---", 2)[1]
    require(re.search(rf"(?m)^[ \t]+hosts:[ \t]*['\"]?{branch}['\"]?[ \t]*$", front),
            f"{branch}: wrong host metadata")
    source = REPO + "tree/" + branch
    archive = REPO + f"archive/refs/heads/{branch}.zip"
    instructions = (HOME / entry).read_text("utf8")
    for url in (source, archive, REPO + f"blob/{branch}/{entry}"):
        require(url in instructions, f"{entry}: missing {url}")
    for name in ("README.md", "README.zh-CN.md"):
        guide = REPO + f"blob/{branch}/docs/{branch}/{name}"
        page = (HOME / name).read_text("utf8")
        row = next((line for line in page.splitlines() if line.startswith(f"| **{app}**")), "")
        require(all(value in row for value in (token, source, archive, guide)),
                f"{name}: check the {app} source, ZIP, guide and invocation")
        require(guide in (HOME / "docs" / branch / name).read_text("utf8"),
                f"{name}: broken {branch} guide shortcut")
        for doc in (HOME / name, folder / name, folder / "docs" / branch / name):
            examples = re.findall(r"```text\n(.*?)\n```", doc.read_text("utf8"), re.S)
            requests = [s for s in examples if REPO in s and app in s]
            require(requests and all(source in s for s in requests), f"{doc}: wrong {app} install request")
            require(any(s.startswith(token + " ") for s in examples), f"{doc}: missing {token} example")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("codex", type=Path, help="Codex checkout root")
    parser.add_argument("claude_code", type=Path, help="Claude Code checkout root")
    args = parser.parse_args()
    roots = {"main": HOME, "codex": args.codex.resolve(), "claude-code": args.claude_code.resolve()}
    for path in ("score-weaver", "install.py", "install.ps1", "tests/clean_install.py"):
        require(not (HOME / path).exists(), f"main must remain an overview: found {path}")
    for branch in EDITIONS:
        check_routes(branch, roots[branch])
    for branch, root in roots.items():
        docs = [*root.glob("*.md"), *(root / "docs").rglob("*.md"), *(root / "score-weaver").rglob("*.md")]
        count = sum(check_document(doc, root, roots) for doc in docs)
        print(f"{branch}: {len(docs)} documents, {count} links scanned")
    print("Both installation routes verified.")


if __name__ == "__main__":
    main()
