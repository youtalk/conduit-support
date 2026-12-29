"""The old addresses of pages that moved: scripts/moved_pages.py."""
from __future__ import annotations

import re
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest
from mkdocs.exceptions import PluginError

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import moved_pages  # noqa: E402


def build(tmp_path: Path, *pages: str) -> SimpleNamespace:
    for name in pages:
        (tmp_path / name).mkdir()
        (tmp_path / name / "index.html").write_text("<h1>page</h1>", encoding="utf-8")
    return SimpleNamespace(
        site_dir=str(tmp_path), site_url="https://conduit.direct/", site_name="Conduit"
    )


def test_every_old_address_sends_the_reader_on(tmp_path):
    moved_pages.on_post_build(build(tmp_path, *moved_pages.MOVED.values()))
    for old, new in moved_pages.MOVED.items():
        text = (tmp_path / old / "index.html").read_text(encoding="utf-8")
        assert f'<link rel="canonical" href="https://conduit.direct/{new}/">' in text
        # Without JavaScript too; with it, the query and the heading of the link are kept.
        assert f'content="0; url=../{new}/"' in text
        assert f'location.replace("../{new}/" + location.search + location.hash)' in text


def test_addresses_that_released_apps_and_scripts_open():
    # Conduit up to 3.3 opens /robots/ and /robots-demo/, and older copies of pair.sh print the second.
    assert moved_pages.MOVED["robots"] == "dashboards"
    assert moved_pages.MOVED["robots-demo"] == "demo"
    assert moved_pages.MOVED["robots-mobile"] == "mobile-robot"
    assert moved_pages.MOVED["robots-arm"] == "robot-arm"


def test_a_missing_target_stops_the_build(tmp_path):
    config = build(tmp_path, *list(moved_pages.MOVED.values())[1:])
    with pytest.raises(PluginError, match="which is not on the site"):
        moved_pages.on_post_build(config)


def test_a_page_at_an_old_address_stops_the_build(tmp_path):
    config = build(tmp_path, *moved_pages.MOVED.values(), "robots")
    with pytest.raises(PluginError, match="still has a page there"):
        moved_pages.on_post_build(config)


def test_the_hook_runs_in_the_build():
    assert "  - scripts/moved_pages.py" in (ROOT / "mkdocs.yml").read_text(encoding="utf-8")


def test_nothing_published_links_to_an_old_address():
    old = "|".join(re.escape(name) for name in moved_pages.MOVED)
    link = re.compile(rf"(?:conduit\.direct/|\.\./|docs/|\]\()(?:{old})(?:/|\.md)")
    sources = [ROOT / "README.md", ROOT / "mkdocs.yml", ROOT / "pair/pair.sh", ROOT / "meshes/meshes.py"]
    sources += sorted((ROOT / "docs").glob("*.md")) + sorted((ROOT / "docker").rglob("*.md"))
    found = [
        (path.relative_to(ROOT).as_posix(), match.group(0))
        for path in sources
        for match in link.finditer(path.read_text(encoding="utf-8"))
    ]
    assert found == []
