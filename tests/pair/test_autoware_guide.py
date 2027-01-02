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
    # Its goal and its buttons are a car's, so Conduit lists them under Vehicle.
    assert data["dashboard"]["controls"] == {"vehicle": {}}


# What Conduit's "Vehicle" looks for besides: the public services of the mode, and an earlier name.
VEHICLE_ONLY = {
    "/api/operation_mode/change_to_autonomous",
    "/api/operation_mode/change_to_stop",
    "/planning/scenario_planning/trajectory",
}


def test_the_guide_lists_what_vehicle_and_the_dashboard_use():
    guide = (ROOT / "docs/autoware.md").read_text()
    section = guide.split("## With your own Autoware")[1].split("\n## ")[0]
    listed = set(re.findall(r"`(/[^`]+)`", section))
    assert listed == set(names(json.loads(FILE.read_text()))) | VEHICLE_ONLY


def test_the_script_and_the_guide_give_the_same_steps():
    assert "pair.sh | bash -s -- --demo autoware" in (ROOT / "docs/autoware.md").read_text()
    script = (ROOT / "pair/pair.sh").read_text()
    assert "https://conduit.direct/autoware/" in script
    assert "Under Controls, tap Vehicle" in script
    assert "Under **Controls · optional**, tap **Vehicle**." in (ROOT / "docs/autoware.md").read_text()
