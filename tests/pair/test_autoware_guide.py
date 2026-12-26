"""The guide of the Autoware demo and the Dashboard it gives away (docs/autoware.md)."""

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FILE = ROOT / "docs/dashboards/autoware-core.conduitdashboard"


def names(value):
    """Every topic and service a Dashboard's file names."""
    if isinstance(value, dict):
        for key, inner in value.items():
            if key in ("name", "goalTopic") and isinstance(inner, str) and inner.startswith("/"):
                yield inner
            else:
                yield from names(inner)
    elif isinstance(value, list):
        for inner in value:
            yield from names(inner)


def test_the_file_is_a_dashboard_an_app_of_3_4_reads():
    data = json.loads(FILE.read_text())
    assert (data["format"], data["version"], data["name"]) == ("conduit-dashboard", 1, "Autoware Core")
    assert [panel["kind"] for panel in data["dashboard"]["panels"]] == ["scene", "buttons", "plot"]


def test_the_guide_lists_what_the_dashboard_uses():
    guide = (ROOT / "docs/autoware.md").read_text()
    section = guide.split("## With your own Autoware")[1].split("\n## ")[0]
    listed = set(re.findall(r"`(/[^`]+)`", section))
    assert listed == set(names(json.loads(FILE.read_text())))


def test_the_script_and_the_guide_give_the_same_command():
    assert "pair.sh | bash -s -- --demo autoware" in (ROOT / "docs/autoware.md").read_text()
    assert "https://conduit.direct/autoware/" in (ROOT / "pair/pair.sh").read_text()
