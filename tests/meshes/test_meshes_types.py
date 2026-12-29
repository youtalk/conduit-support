"""The definitions of the graph's types: which files are read, what is served, and what is said."""
import json

import pytest
from test_meshes_server import QOS, MeshFile, Node, Text, urdf


@pytest.fixture
def installed(tmp_path):
    """A few packages with definitions, and the lookup that finds their share directories."""
    definitions = {
        "std_msgs/msg/Header": "builtin_interfaces/Time stamp\nstring frame_id\n",
        "std_msgs/msg/String": "string data\n",
        "builtin_interfaces/msg/Time": "int32 sec\nuint32 nanosec\n",
        "my_msgs/msg/Mode": (
            "# What the robot does, µ and all.\nuint8 STOP = 1  # a constant\nstring<=8 NAME='a # b'\n\n"
            "uint8 mode\nstd_msgs/Header header\nPart[<=3] parts\nstring<=10[] names\n"),
        "my_msgs/msg/Part": "float32[2] place\nbool ok true\n",
        "my_msgs/msg/Broken": "gone_msgs/Thing thing\n",
        "my_msgs/srv/SetMode": "uint8 mode\nPart part\n---\nbool success\nbuiltin_interfaces/Time at\n",
    }
    for name, text in definitions.items():
        package, kind, short = name.split("/")
        folder = tmp_path / "share" / package / kind
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "{}.{}".format(short, kind)).write_text(text, encoding="utf-8")

    def share_of(package):
        path = tmp_path / "share" / package
        return str(path) if path.is_dir() else None

    share_of.path = tmp_path / "share"
    share_of.definitions = definitions
    return share_of


def served(definitions):
    text = json.loads(definitions.text())
    assert text["version"] == 1
    return text["types"]


def test_a_type_is_served_with_every_type_inside_it(meshes, installed):
    definitions = meshes.Definitions(installed)
    definitions.update(["my_msgs/msg/Mode"])
    names = ["builtin_interfaces/msg/Time", "my_msgs/msg/Mode", "my_msgs/msg/Part", "std_msgs/msg/Header"]
    assert served(definitions) == {name: installed.definitions[name] for name in names}
    assert list(served(definitions)) == names, "in the order of their names"
    assert len(definitions) == 4
    assert definitions.size == len(definitions.text().encode("utf-8")), "to the byte"
    assert (definitions.missing, definitions.left_out) == ([], 0)


def test_a_service_is_served_as_its_file_is(meshes, installed):
    definitions = meshes.Definitions(installed)
    definitions.update(["my_msgs/srv/SetMode"])
    assert sorted(served(definitions)) == ["builtin_interfaces/msg/Time", "my_msgs/msg/Part", "my_msgs/srv/SetMode"]
    assert "---" in served(definitions)["my_msgs/srv/SetMode"]


def test_what_a_definition_names(meshes, installed):
    nested = meshes.nested_types
    assert nested(installed.definitions["my_msgs/msg/Mode"], "my_msgs") == ["std_msgs/msg/Header", "my_msgs/msg/Part"]
    assert nested("Part a\nPart[] b\nPart[4] c\nPart[<=4] d\nother/Part e\n", "p") == ["p/msg/Part", "other/msg/Part"]
    assert nested("# Part a\n   \nwstring<=3 a\nint8 PART=1\n---\nbyte b\nchar c\n", "p") == []


def test_what_was_served_stays_and_nothing_is_read_twice(meshes, installed):
    definitions = meshes.Definitions(installed)
    definitions.update(["my_msgs/msg/Part"])
    before = definitions.text()
    (installed.path / "my_msgs" / "msg" / "Part.msg").write_text("int8 other\n")
    definitions.update(["my_msgs/msg/Part"])
    definitions.update([])
    assert definitions.text() == before
    definitions.update(["std_msgs/msg/String"])
    assert sorted(served(definitions)) == ["my_msgs/msg/Part", "std_msgs/msg/String"]


def test_a_type_that_is_not_whole_here_is_missing(meshes, installed):
    definitions = meshes.Definitions(installed)
    definitions.update(["my_msgs/msg/Broken", "gone_msgs/msg/Other", "my_msgs/msg/Nothing"])
    assert served(definitions) == {}, "Conduit cannot read a type without the types inside it"
    assert definitions.missing == ["gone_msgs/msg/Other", "my_msgs/msg/Broken", "my_msgs/msg/Nothing"]


def test_the_types_of_an_action_are_passed_over(meshes, installed):
    definitions = meshes.Definitions(installed)
    definitions.update(["nav_msgs/action/Go_FeedbackMessage", "nav_msgs/action/Go_SendGoal", "nonsense"])
    assert (served(definitions), definitions.missing) == ({}, [])


@pytest.mark.parametrize("name", [
    "my_msgs/msg/../msg/Part", "my_msgs/msg/../../secret", "../my_msgs/msg/Part", "my_msgs/msg/Part\n",
    "/my_msgs/msg/Part", "my_msgs/msg/", "my_msgs/msg/Part.msg", "my_msgs/msg/Pa rt", "..//msg/Part",
    "my_msgs/msg/Pärt",
])
def test_a_name_from_the_network_is_three_names_and_no_path(meshes, installed, name):
    (installed.path / "secret.msg").write_text("string password\n")
    assert meshes.definition_path(name, installed) is None
    definitions = meshes.Definitions(installed)
    definitions.update([name])
    assert served(definitions) == {}


def test_a_link_leads_to_a_definition_or_nowhere(meshes, installed, tmp_path):
    # colcon build --symlink-install puts links to the source files there.
    folder = installed.path / "my_msgs" / "msg"
    (tmp_path / "Linked.msg").write_text("int8 a\n")
    (folder / "Linked.msg").symlink_to(tmp_path / "Linked.msg")
    (tmp_path / "secret.txt").write_text("password\n")
    (folder / "Secret.msg").symlink_to(tmp_path / "secret.txt")
    (folder / "Long.msg").write_text("#" * (meshes.MAX_DEFINITION_BYTES + 1))
    definitions = meshes.Definitions(installed)
    definitions.update(["my_msgs/msg/Linked", "my_msgs/msg/Secret", "my_msgs/msg/Long"])
    assert served(definitions) == {"my_msgs/msg/Linked": "int8 a\n"}
    assert definitions.missing == ["my_msgs/msg/Long", "my_msgs/msg/Secret"]


def test_the_list_has_a_limit(meshes, installed):
    few = meshes.Definitions(installed, room=2)
    few.update(["my_msgs/msg/Mode", "my_msgs/msg/Part", "std_msgs/msg/String"])
    assert sorted(served(few)) == ["my_msgs/msg/Part", "std_msgs/msg/String"], "a smaller type still fits"
    # Mode with the three types inside it is more than the list holds.
    assert (few.missing, few.left_out) == (["my_msgs/msg/Mode"], 0)
    small = meshes.Definitions(installed, limit=90)
    small.update(["my_msgs/msg/Part", "std_msgs/msg/String"])
    assert sorted(served(small)) == ["my_msgs/msg/Part"]
    assert (small.missing, small.left_out) == ([], 1)
    assert meshes.types_line(small) == (
        "Serving 1 type (77 B) on /conduit/types, 1 left out: the list is full. Ctrl-C stops.")
    # The names are input from the network: only so many are kept.
    many = meshes.Definitions(installed, room=10)
    many.update("my_msgs/msg/N{:03}".format(number) for number in range(100))
    many.update("my_msgs/msg/M{:03}".format(number) for number in range(100))
    assert len(many.missing) == 40


def test_the_words(meshes, installed):
    definitions = meshes.Definitions(installed)
    definitions.update(["my_msgs/msg/Mode"])
    assert meshes.types_line(definitions) == (
        "Serving 4 types ({} B) on /conduit/types. Ctrl-C stops.".format(definitions.size))
    line = meshes.missing_types_line
    assert line(["a/msg/B"]) == (
        "No definition here of a/msg/B: source the workspace that holds it, then start this again.")
    assert line(["a/msg/B", "a/msg/C\x1b[2J"]) == (
        "No definition here of a/msg/B, a/msg/C?[2J: source the workspace that holds them, then start this again.")
    assert " a/msg/T4 and 2 more: " in line(["a/msg/T{}".format(number) for number in range(7)])


# ----- The node -----

@pytest.fixture
def setup(meshes, installed, package):
    node = Node()
    lines = []
    server = meshes.Server(
        node, Text, MeshFile, QOS, meshes.Catalog(package), meshes.Definitions(installed), lines.append,
        now=lambda: 0.0)
    return node, server, lines


def lists(node):
    return [sorted(json.loads(message.data)["types"]) for message in node.publishers["/conduit/types"].messages]


def test_the_types_of_topics_and_services_are_published_latched(setup):
    node, server, lines = setup
    node.graph = [("/part", ["my_msgs/msg/Part"]), ("/_hidden", ["std_msgs/msg/Header"])]
    node.services = [("/set_mode", ["my_msgs/srv/SetMode"]), ("/a/_action/send_goal", ["std_msgs/msg/String"])]
    server.tick()
    assert node.publishers["/conduit/types"].qos is QOS
    both = ["builtin_interfaces/msg/Time", "my_msgs/msg/Part", "my_msgs/srv/SetMode"]
    assert lists(node) == [both]
    assert lines == [], "more may come with the next look"
    server.tick()
    server.tick()
    assert lists(node) == [both], "the same list is not sent again"
    assert len(lines) == 1 and lines[0].startswith("Serving 3 types (")


def test_a_type_that_appears_later_is_added(setup):
    node, server, lines = setup
    server.tick()
    assert lists(node) == [[]], "an empty list tells Conduit that the helper runs"
    server.tick()
    assert lines == []
    node.graph = [("/part", ["my_msgs/msg/Part"])]
    server.tick()
    node.graph = [("/text", ["std_msgs/msg/String"])]
    server.tick()
    assert lists(node) == [[], ["my_msgs/msg/Part"], ["my_msgs/msg/Part", "std_msgs/msg/String"]]
    server.tick()
    assert [line.split(" (")[0] for line in lines] == ["Serving 2 types"], "once the graph has settled"


def test_a_missing_type_is_said_once(setup):
    node, server, lines = setup
    node.graph = [("/broken", ["my_msgs/msg/Broken"])]
    for _ in range(3):
        server.tick()
    said = "No definition here of my_msgs/msg/Broken: source the workspace that holds it, then start this again."
    assert lines == [said]
    node.graph.append(("/gone", ["gone_msgs/msg/Other"]))
    for _ in range(3):
        server.tick()
    assert lines[1:] == [said.replace("my_msgs/msg/Broken", "gone_msgs/msg/Other")]


def test_the_files_and_the_types_are_summed_up_together(setup):
    node, server, lines = setup
    node.graph = [("/robot_description", ["std_msgs/msg/String"])]
    server.tick()
    server.tick()
    size = len(node.publishers["/conduit/types"].messages[-1].data)
    node.say("/robot_description", urdf("demo", "package://demo_robot/meshes/base.stl"))
    server.tick()
    assert lines == [
        "Serving 1 type ({} B) on /conduit/types. Ctrl-C stops.".format(size),
        "Reading /robot_description (demo)",
        "  package://demo_robot/meshes/base.stl  25 B",
        "Serving 1 file (25 B) on /conduit/meshes.",
        "Serving 1 type ({} B) on /conduit/types. Ctrl-C stops.".format(size),
    ]
    # Types that come in the same moment as a description are in its summary, and not said again.
    node.graph.append(("/header", ["std_msgs/msg/Header"]))
    server.tick()
    node.say("/robot_description", urdf("demo"))
    del lines[:]
    for _ in range(3):
        server.tick()
    assert [line.split(" (")[0] for line in lines] == [
        "Reading /robot_description", "  names no mesh files",
        "Serving no files on /conduit/meshes: the descriptions name none.", "Serving 3 types"]


def test_a_list_that_cannot_be_published_is_tried_again_and_stops_no_files(setup):
    node, server, lines = setup
    node.graph = [("/robot_description", ["std_msgs/msg/String"])]
    create = node.create_publisher

    def refuse(message_type, topic, qos):
        if topic == "/conduit/types":
            raise RuntimeError("no")
        return create(message_type, topic, qos)

    node.create_publisher = refuse
    server.tick()
    node.say("/robot_description", urdf("demo", "package://demo_robot/meshes/base.stl"))
    server.tick()
    assert len(node.index()["files"]) == 1
    assert sum(line.startswith("Something went wrong") for line in lines) == 1
    node.create_publisher = create
    server.tick()
    assert lists(node) == [["std_msgs/msg/String"]]
