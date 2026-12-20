"""Verify local links, screenshots and README navigation without network access."""

import re
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]


def test_documentation_targets_exist():
    for doc in [*ROOT.glob("*.md"), *ROOT.glob("docs/*.md")]:
        text = doc.read_text(encoding="utf-8")
        targets = re.findall(r'\]\(([^)]+)\)|(?:src|href)="([^"]+)"', text)
        for markdown, html in targets:
            target = urlsplit(markdown or html)
            if target.scheme or target.netloc:
                continue
            path = (doc.parent / unquote(target.path)).resolve() if target.path else doc
            assert path.is_relative_to(ROOT) and path.is_file(), (doc, target)
            if target.fragment:
                headings = re.findall(
                    r"^#+ (.+)$", path.read_text(encoding="utf-8"), re.MULTILINE
                )
                assert target.fragment in {
                    heading.lower().replace(" ", "-") for heading in headings
                }, (doc, target)
