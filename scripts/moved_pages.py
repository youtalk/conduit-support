"""MkDocs hook: keep the old address of a page that moved.

GitHub Pages has no server-side redirects, so each old address gets a small
HTML page that sends the reader on, with the query and the heading of the link.
Released versions of Conduit, printed QR codes and other sites open the old
addresses, so an entry stays here for good.

The build fails when an entry points at a page or a heading that does not exist,
or when a page is still at an old address.
"""
from __future__ import annotations

import html
import json
from pathlib import Path

from mkdocs.exceptions import PluginError

# Old address -> new address, both relative to the root of the site.
MOVED = {
    "robots": "dashboards",
    "robots-mobile": "mobile-robot",
    "robots-arm": "robot-arm",
    "robots-demo": "demo",
}

# Headings of the old pages that are not on the new one: the address and the
# heading they went to. Every other heading keeps its name on the new page.
MOVED_HEADINGS = {
    "robots": {
        "make-a-robot-dashboard": "dashboards/#make-a-dashboard",
        "free-time-and-conduit-plus": "plus/",
    },
    "robots-mobile": {
        "the-map": "panel-map/",
        "nav2s-layers": "panel-map/#nav2s-layers",
        "set-the-robots-initial-pose": "panel-map/#set-the-robots-initial-pose",
        "pictures-and-corner-windows": "panels/#corner-windows-and-picture-in-picture",
    },
}

_PAGE = """\
<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>This page has moved - {site_name}</title>
<link rel="canonical" href="{canonical}">
<script>
var headings = {headings_js};
var next = new URL(headings[location.hash] || {target_js} + location.hash, location.href);
next.search = location.search;
location.replace(next);
</script>
<meta http-equiv="refresh" content="0; url={target}">
</head>
<body>
<p>This page has moved to <a href="{target}">{canonical}</a>.</p>
</body>
</html>
"""


def page(old: str, site_url: str, site_name: str) -> str:
    """The HTML served at an old address, which is one directory deep."""
    new = MOVED[old]
    target = f"../{new}/"
    headings = {f"#{name}": f"../{to}" for name, to in MOVED_HEADINGS.get(old, {}).items()}
    return _PAGE.format(
        site_name=html.escape(site_name),
        canonical=html.escape(f"{site_url.rstrip('/')}/{new}/"),
        target=html.escape(target),
        target_js=json.dumps(target),
        headings_js=json.dumps(headings),
    )


def _check(site: Path, old: str, to: str) -> None:
    """Stop the build unless `to`, "page/" or "page/#heading", is on the site."""
    path, _, heading = to.partition("#")
    target = site / path / "index.html"
    if not target.is_file():
        raise PluginError(f"moved_pages: /{old}/ goes to /{to}, which is not on the site")
    if heading and f'id="{heading}"' not in target.read_text(encoding="utf-8"):
        raise PluginError(f"moved_pages: /{old}/ goes to /{to}, a heading that page does not have")


def on_post_build(config) -> None:  # type: ignore[no-untyped-def]
    """MkDocs hook entry point: called after each build."""
    site = Path(config.site_dir)
    for old, new in MOVED.items():
        for to in (f"{new}/", *MOVED_HEADINGS.get(old, {}).values()):
            _check(site, old, to)
        if (site / old / "index.html").exists():
            raise PluginError(f"moved_pages: /{old}/ has moved, but docs/ still has a page there")
        (site / old).mkdir(parents=True, exist_ok=True)
        (site / old / "index.html").write_text(
            page(old, config.site_url or "", config.site_name), encoding="utf-8", newline="\n"
        )
