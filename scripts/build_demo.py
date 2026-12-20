"""Render a read-only GitHub Pages demo without starting Flask or loading .env."""

from pathlib import Path
from shutil import copytree

from jinja2 import Environment, FileSystemLoader

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / "build" / "demo"


def build():
    env = Environment(loader=FileSystemLoader(ROOT / "templates"), autoescape=True)
    page = env.get_template("index.html").render(published=True)
    # Publish only the viewer assets. Start from a fresh directory on every build.
    DEST.mkdir(parents=True)
    copytree(ROOT / "static", DEST / "static")
    (DEST / "index.html").write_text(page, encoding="utf-8")


if __name__ == "__main__":
    build()
