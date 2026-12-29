"""Check the paths and section links in the published guides offline."""
from functools import lru_cache
from pathlib import Path
import re
import sys
from urllib.parse import unquote

root = Path(__file__).resolve().parents[1]


@lru_cache
def anchors(path):
    # Documentation uses ATX headings. Count duplicate anchor suffixes in
    # document order and ignore fenced command examples.
    text = re.sub(r"^```[^\n]*\n.*?^```[ \t]*$", "", path.read_text(), flags=re.M | re.S)
    names = set()
    for title in re.findall(r"^#+ (.+)$", text, re.M):
        base = re.sub(r"[^\w -]", "", title.strip().lower()).replace(" ", "-")
        name = base
        n = 0
        while name in names:
            n += 1
            name = f"{base}-{n}"
        names.add(name)
    return names


def inspect(source, url):
    path, _, section = unquote(url).partition("#")
    target = (source.parent/path).resolve() if path else source
    if not target.is_relative_to(root) or not target.exists():
        return "missing or external path"
    if not section:
        return ""
    if target.is_dir():
        target /= "README.md"
    if not target.is_file() or target.suffix != ".md" or section not in anchors(target):
        return "unknown section"
    return ""


guides = list(root.glob("*.md"))
for directory in ("docs", "skills", "examples", "films"):
    guides.extend((root/directory).rglob("*.md"))
problems = []
count = 0
for doc in sorted(guides):
    for match in re.finditer(r"\]\(([^\s)]+)\)", doc.read_text()):
        url = match[1]
        if url.startswith(("http:", "https:", "mailto:")):
            continue
        count += 1
        issue = inspect(doc, url)
        if issue:
            problems.append(f"{doc.relative_to(root)}  {url}  {issue}")

if problems:
    sys.exit("\n".join(problems))
print(f"PASS  {len(guides)} guides, {count} local links")
