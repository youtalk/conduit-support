"""meshes.py on the site: the page that explains it, and the build step that serves it."""
import pathlib

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[2]
COMMAND = "curl -fsSL https://conduit.direct/meshes.py | python3 -"


def test_the_page_has_the_one_line_command(meshes):
    text = (ROOT / "docs/robot-shape.md").read_text(encoding="utf-8")
    assert COMMAND in text
    # What the helper publishes, and to whom, is said on the page.
    for words in (
        "/conduit/meshes/index",
        "visualization_msgs/msg/MeshFile",
        "`{}` | `std_msgs/msg/String`".format(meshes.TYPES_TOPIC),
        "takes no requests and writes nothing to the robot's disk",
        "start no log file",
        "Every device on the ROS 2 network can read what the helper publishes",
    ):
        assert words in text


def test_the_page_and_the_help_say_which_files_anyone_on_the_network_can_get(meshes):
    # A description comes from the network: whoever can publish one chooses the files.
    page = " ".join((ROOT / "docs/robot-shape.md").read_text(encoding="utf-8").split())
    assert (
        "The helper sends any `.stl`, `.obj`, `.dae` or `.mtl` file that a description names, and that the user "
        "who runs it can read, to every device on the ROS 2 network."
    ) in page
    assert "any device on that network can publish one" in page
    assert "the pictures that those meshes name in their own packages" in page
    assert "A description cannot name a picture." in page
    assert "Files of other kinds are never sent." in page
    usage = " ".join(meshes.USAGE.split())
    assert (
        "every device there can get any file of these four kinds that you can read on this computer, with its pictures"
    ) in usage
    assert "Run it only on a network you trust with that." in usage


def test_the_page_is_in_the_navigation():
    assert "robot-shape.md" in (ROOT / "mkdocs.yml").read_text(encoding="utf-8")


def test_the_helper_names_its_page_and_its_command():
    script = (ROOT / "meshes/meshes.py").read_text(encoding="utf-8")
    assert "https://conduit.direct/robot-shape/" in script
    assert COMMAND in script


def test_the_page_shows_what_the_helper_prints(meshes):
    text = (ROOT / "docs/robot-shape.md").read_text(encoding="utf-8")
    index = {"files": [{"bytes": 12504}, {"bytes": 18121}, {"bytes": 29953}, {"bytes": 209114}], "missing": []}
    assert meshes.serving_line(index, end="") + "\nServing 32 types (21.7 kB) on /conduit/types." + meshes.STOPS in text
    assert '"{}"'.format(meshes.missing_types_line(["my_msgs/msg/Mode"])) in text
    assert meshes.NO_MESH in text
    assert '"{}"'.format(meshes.NOT_PUBLISHED) in text
    assert '"Something went wrong and was skipped (…)"' in text
    assert meshes.too_large(81200000, meshes.MAX_FILE_BYTES)["detail"] in text
    assert meshes.no_ros_message("rclpy", "", []).splitlines()[0] in text
    with pytest.raises(ValueError) as refused:
        meshes.read_description("<!DOCTYPE robot><robot/>")
    assert "Cannot read /robot_description: {}.".format(refused.value) in text
    assert "at most 8 million characters" in text and meshes.MAX_DESCRIPTION_CHARS == 8000000
    assert "White space at the two ends of an address is not part of it." in " ".join(text.split())
    # The limits on the page are the helper's.
    assert "An address of more than {:,} bytes is not served.".format(meshes.MAX_ADDRESS_BYTES) in text
    assert "The list holds {:,} addresses at most".format(meshes.MAX_INDEX_ENTRIES) in text
    assert "up to {} descriptions".format(meshes.MAX_DESCRIPTIONS) in " ".join(text.split())
    assert "The list holds {:,} types at most.".format(meshes.MAX_TYPES) in " ".join(text.split())


def test_the_site_build_serves_the_helper_beside_the_pairing_script():
    workflow = (ROOT / ".github/workflows/deploy.yml").read_text(encoding="utf-8")
    # Once to check the build, once to deploy.
    assert workflow.count("cp pair/pair.sh docs/pair.sh && cp meshes/meshes.py docs/meshes.py") == 2
    # The copy is made at build time and is not committed.
    assert "/docs/meshes.py" in (ROOT / ".gitignore").read_text(encoding="utf-8").splitlines()
