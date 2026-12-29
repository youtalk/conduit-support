"""MkDocs hook: keep the old address of a page that moved.

GitHub Pages has no server-side redirects, so each old address gets a small
HTML page that sends the reader on, with the query and the heading of the link.
Released versions of Conduit, printed QR codes and other sites open the old
addresses, so an entry stays here for good.

The build fails when an entry points at a page that does not exist, or when a
page is still at an old address.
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

_PAGE = """\
<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>This page has moved - {site_name}</title>
<link rel="canonical" href="{canonical}">
<script>location.replace({target_js} + location.search + location.hash);</script>
<meta http-equiv="refresh" content="0; url={target}">
</head>
<body>
<p>This page has moved to <a href="{target}">{canonical}</a>.</p>
</body>
</html>
"""


def page(new: str, site_url: str, site_name: str) -> str:
    """The HTML served at an old address that is one directory deep."""
    target = f"../{new}/"
    return _PAGE.format(
        site_name=html.escape(site_name),
        canonical=html.escape(f"{site_url.rstrip('/')}/{new}/"),
        target=html.escape(target),
        target_js=json.dumps(target),
    )


def on_post_build(config) -> None:  # type: ignore[no-untyped-def]
    """MkDocs hook entry point: called after each build."""
    site = Path(config.site_dir)
    for old, new in MOVED.items():
        if not (site / new / "index.html").is_file():
            raise PluginError(f"moved_pages: /{old}/ goes to /{new}/, which is not on the site")
        if (site / old / "index.html").exists():
            raise PluginError(f"moved_pages: /{old}/ has moved, but docs/ still has a page there")
        (site / old).mkdir(parents=True, exist_ok=True)
        (site / old / "index.html").write_text(
            page(new, config.site_url or "", config.site_name), encoding="utf-8", newline="\n"
        )
