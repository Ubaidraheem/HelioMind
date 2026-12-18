"""Keep the GitHub README gallery and repository links usable."""

import re
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[2]


def test_readme_local_links_resolve() -> None:
    readme = (ROOT / "README.md").read_text(encoding="utf-8-sig")
    markdown = re.findall(r"\]\(\s*<?([^)\s>]+)>?", readme)
    html = re.findall(r"""\b(?:src|href)\s*=\s*["']([^"']+)["']""", readme)
    references = set(markdown + html)
    local = {
        unquote(urlsplit(target).path)
        for target in references
        if not urlsplit(target).scheme and not urlsplit(target).netloc and urlsplit(target).path
    }
    assert local, "Expected local README images and links"
    missing = sorted(path for path in local if not (ROOT / path).exists())
    assert not missing, missing
