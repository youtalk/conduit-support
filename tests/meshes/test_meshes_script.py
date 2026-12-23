"""meshes.py as a command: through a pipe and as a file, its help, its words."""
import ast
import io
import pathlib
import subprocess
import sys

import pytest

SCRIPT = pathlib.Path(__file__).resolve().parents[2] / "meshes" / "meshes.py"


def run(*arguments, stdin=None, isolated=False):
    command = [sys.executable] + (["-I"] if isolated else []) + list(arguments)
    return subprocess.run(command, stdin=stdin, capture_output=True, text=True, timeout=30)


def test_help_through_the_pipe():
    # curl -fsSL https://conduit.direct/meshes.py | python3 - --help
    with open(str(SCRIPT)) as source:
        result = run("-", "--help", stdin=source)
    assert result.returncode == 0
    assert result.stdout.startswith("Usage: meshes.py\n")
    assert "curl -fsSL https://conduit.direct/meshes.py | python3 -" in result.stdout
    assert result.stderr == ""


@pytest.mark.parametrize("flag", ["-h", "--help"])
def test_help_as_a_file(flag):
    result = run(str(SCRIPT), flag)
    assert result.returncode == 0
    assert result.stdout.startswith("Usage: meshes.py\n")


def test_an_unknown_option():
    result = run(str(SCRIPT), "--serve-everything")
    assert result.returncode == 2
    assert result.stderr.startswith("Unknown option: --serve-everything\n")
    assert result.stdout == ""


def test_without_ros_it_says_what_to_source_and_shows_no_traceback():
    # -I: no PYTHONPATH, which is where a sourced ROS 2 puts rclpy.
    with open(str(SCRIPT)) as source:
        result = run("-", stdin=source, isolated=True)
    assert result.returncode == 1
    assert "ROS 2 is not set up in this shell: Python cannot import rclpy." in result.stderr
    assert "source /opt/ros/" in result.stderr
    assert "Traceback" not in result.stderr
    assert result.stdout == ""


def test_the_script_is_executable_and_starts_with_python3():
    assert SCRIPT.read_text(encoding="utf-8").startswith("#!/usr/bin/env python3\n")
    assert SCRIPT.stat().st_mode & 0o111


def test_the_syntax_is_that_of_python_3_6():
    # ROS 2 Humble on RHEL 8 runs Python 3.6. CI also runs the file there (smoke/py36.py).
    ast.parse(SCRIPT.read_text(encoding="utf-8"), feature_version=(3, 6))


def test_it_imports_nothing_but_the_standard_library_before_it_serves(meshes):
    tree = ast.parse(SCRIPT.read_text(encoding="utf-8"))
    top = set()
    for node in tree.body:
        if isinstance(node, ast.Import):
            top.update(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            top.add(node.module.split(".")[0])
    assert top <= {"array", "glob", "hashlib", "json", "os", "re", "signal", "stat", "sys", "time", "urllib", "xml"}


def test_the_arguments_of_ros_are_left_to_rclpy(meshes):
    assert meshes.options([]) == []
    assert meshes.options(["--ros-args", "-r", "__node:=shape", "-p", "use_sim_time:=true"]) == []
    assert meshes.options(["--ros-args", "-r", "__ns:=/a", "--", "--help"]) == ["--help"]
    assert meshes.options(["-h", "--ros-args", "--log-level", "debug"]) == ["-h"]


@pytest.mark.parametrize(
    "count, text",
    [
        (0, "0 B"),
        (999, "999 B"),
        (1000, "1.0 kB"),
        (12543, "12.5 kB"),
        (269700, "269.7 kB"),
        (999949, "999.9 kB"),
        (999950, "1.0 MB"),
        (16200000, "16.2 MB"),
        (64000000, "64.0 MB"),
        (2500000000, "2.5 GB"),
    ],
)
def test_sizes(meshes, count, text):
    assert meshes.size_text(count) == text


def test_the_serving_line(meshes):
    one = {"uri": "a", "bytes": 1500}
    line = meshes.serving_line
    assert line({"files": [one], "missing": []}) == "Serving 1 file (1.5 kB) on /conduit/meshes. Ctrl-C stops."
    assert line({"files": [one, one], "missing": [{}]}) == (
        "Serving 2 files (3.0 kB) on /conduit/meshes, 1 file not served. Ctrl-C stops."
    )
    assert line({"files": [], "missing": [{}, {}]}) == (
        "Serving no files on /conduit/meshes, 2 files not served. Ctrl-C stops."
    )
    assert line({"files": [], "missing": []}) == (
        "Serving no files on /conduit/meshes: the descriptions name none. Ctrl-C stops."
    )


def test_what_it_says_without_ros(meshes):
    assert meshes.no_ros_message("rclpy", "", ["/opt/ros/jazzy/setup.bash"]) == (
        "ROS 2 is not set up in this shell: Python cannot import rclpy.\n"
        "Run:  source /opt/ros/jazzy/setup.bash   and the robot's own workspace, then run this again."
    )
    assert "source /opt/ros/<distro>/setup.bash" in meshes.no_ros_message("rclpy", "", [])
    assert meshes.no_ros_message("visualization_msgs", "humble", []) == (
        "This ROS 2 environment has no visualization_msgs for Python. Install it (on Ubuntu: "
        "sudo apt install ros-humble-visualization-msgs) and run this again."
    )


def test_a_terminal_that_cannot_show_a_name_does_not_stop_it(meshes, monkeypatch):
    # A robot's name and its addresses come from the network, and a shell's locale may be C.
    raw = io.BytesIO()
    monkeypatch.setattr(sys, "stdout", io.TextIOWrapper(raw, encoding="ascii"))
    meshes.say("Reading /robot_description (\u30ed\u30dc)")
    meshes.say("Serving 1 file (1.5 kB) on /conduit/meshes. Ctrl-C stops.")
    assert raw.getvalue() == (
        b"Reading /robot_description (\\u30ed\\u30dc)\n"
        b"Serving 1 file (1.5 kB) on /conduit/meshes. Ctrl-C stops.\n"
    )


def test_the_names_on_the_wire(meshes):
    # Conduit reads these: a change here is a change of the wire, and needs the app's side.
    assert meshes.INDEX_TOPIC == "/conduit/meshes/index"
    assert meshes.FILE_TOPIC_PREFIX == "/conduit/meshes/f/h"
    assert meshes.WIRE_VERSION == 1
    assert meshes.NODE_NAME == "conduit_meshes"
    assert meshes.MESH_SUFFIXES == (".stl", ".obj", ".dae", ".mtl")
