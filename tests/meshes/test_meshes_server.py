"""The node's behaviour, with stand-ins for the ROS node, the message types and the QoS."""
import array
import json

import pytest

QOS = object()
# What the helper publishes besides one topic a file.
LISTS = ["/conduit/meshes/index", "/conduit/types"]


class Text:
    def __init__(self):
        self.data = ""


class MeshFile:
    def __init__(self):
        self.filename = ""
        self.data = b""


class Publisher:
    def __init__(self, topic, qos):
        self.topic = topic
        self.qos = qos
        self.messages = []

    def publish(self, message):
        self.messages.append(message)


class Node:
    def __init__(self):
        self.graph = []
        self.services = []
        self.publishers = {}
        self.created = []
        self.destroyed = []
        self.subscriptions = {}

    def get_topic_names_and_types(self):
        return list(self.graph)

    def get_service_names_and_types(self):
        return list(self.services)

    def create_publisher(self, message_type, topic, qos):
        assert topic not in self.publishers
        self.publishers[topic] = Publisher(topic, qos)
        self.created.append((message_type, topic))
        return self.publishers[topic]

    def destroy_publisher(self, publisher):
        self.destroyed.append(publisher.topic)
        del self.publishers[publisher.topic]

    def create_subscription(self, message_type, topic, callback, qos):
        assert message_type is Text and qos is QOS
        assert topic not in self.subscriptions
        self.subscriptions[topic] = callback
        return callback

    def say(self, topic, urdf):
        message = Text()
        message.data = urdf
        self.subscriptions[topic](message)

    def index(self):
        return json.loads(self.publishers["/conduit/meshes/index"].messages[-1].data)


def urdf(name, *addresses):
    links = "".join(
        '<link name="l{}"><visual><geometry><mesh filename="{}"/></geometry></visual></link>'.format(i, address)
        for i, address in enumerate(addresses)
    )
    return '<robot name="{}">{}</robot>'.format(name, links)


def no_types(meshes):
    """These tests are about files: the graph's types are test_meshes_types.py's."""
    definitions = meshes.Definitions(lambda package: None)
    definitions.update = lambda names: None
    return definitions


@pytest.fixture
def setup(meshes, package):
    node = Node()
    lines = []
    clock = [0.0]
    server = meshes.Server(
        node, Text, MeshFile, QOS, meshes.Catalog(package), no_types(meshes), lines.append,
        now=lambda: clock[0])
    return node, server, lines, clock


BASE = "package://demo_robot/meshes/base.stl"
WHEEL = "package://demo_robot/meshes/wheel.dae"


def test_an_empty_index_is_published_at_once_and_latched(setup):
    node, _, lines, _ = setup
    index = node.publishers["/conduit/meshes/index"]
    assert index.qos is QOS
    assert [json.loads(message.data) for message in index.messages] == [{"version": 1, "files": [], "missing": []}]
    assert lines == []


def test_it_subscribes_to_every_description_once(setup):
    node, server, _, _ = setup
    node.graph = [
        ("/robot_description", ["std_msgs/msg/String"]),
        ("/arm/robot_description", ["std_msgs/msg/String"]),
        ("/robot_description_semantic", ["std_msgs/msg/String"]),
        ("/rosout", ["rcl_interfaces/msg/Log"]),
    ]
    server.tick()
    server.tick()
    assert sorted(node.subscriptions) == ["/arm/robot_description", "/robot_description"]
    node.graph.append(("/later/robot_description", ["std_msgs/msg/String"]))
    server.tick()
    assert "/later/robot_description" in node.subscriptions


def test_a_description_starts_a_latched_topic_a_file_and_the_index(setup):
    node, server, lines, _ = setup
    node.graph = [("/robot_description", ["std_msgs/msg/String"])]
    server.tick()
    node.say("/robot_description", urdf("demo", BASE, WHEEL))
    server.tick()
    files = node.index()["files"]
    assert [entry["uri"] for entry in files] == [BASE, WHEEL]
    for entry, name, data in zip(files, ["base.stl", "wheel.dae"], [b"solid base\nendsolid base\n", b"<COLLADA/>"]):
        publisher = node.publishers[entry["topic"]]
        assert publisher.qos is QOS
        assert len(publisher.messages) == 1
        assert publisher.messages[0].filename == name
        # An array of bytes: rclpy takes it as it is.
        assert publisher.messages[0].data == array.array("B", data)
    assert [kind for kind, topic in node.created if topic not in LISTS] == [MeshFile, MeshFile]
    assert lines == [
        "Reading /robot_description (demo)",
        "  package://demo_robot/meshes/base.stl   25 B",
        "  package://demo_robot/meshes/wheel.dae  10 B",
        "Serving 2 files (35 B) on /conduit/meshes. Ctrl-C stops.",
    ]


def test_an_address_is_listed_served_and_printed_without_the_white_space_at_its_two_ends(setup):
    # Conduit removes that white space before it asks for an address, so the index must name the
    # address the same way: a mesh on a line of its own in the description is still found.
    node, server, lines, _ = setup
    node.graph = [("/robot_description", ["std_msgs/msg/String"]), ("/arm/robot_description", ["std_msgs/msg/String"])]
    server.tick()
    node.say(
        "/robot_description",
        urdf("one", "\n      " + BASE + "\n    ", " package://demo_robot/meshes/none.stl&#x200B;", "&#x3000;"),
    )
    node.say("/arm/robot_description", urdf("two", BASE + " ", "&#9;" + WHEEL))
    server.tick()
    index = node.index()
    assert [entry["uri"] for entry in index["files"]] == [BASE, WHEEL]
    assert [entry["uri"] for entry in index["missing"]] == ["package://demo_robot/meshes/none.stl"]
    assert sorted(node.publishers) == sorted(LISTS + [entry["topic"] for entry in index["files"]])
    assert lines == [
        "Reading /arm/robot_description (two)",
        "  package://demo_robot/meshes/base.stl   25 B",
        "  package://demo_robot/meshes/wheel.dae  10 B",
        "Reading /robot_description (one)",
        "  package://demo_robot/meshes/base.stl  25 B",
        "  package://demo_robot/meshes/none.stl  not found on this computer",
        "Serving 2 files (35 B) on /conduit/meshes, 1 file not served. Ctrl-C stops.",
    ]


def test_it_prints_what_the_design_shows(meshes, tmp_path):
    # The terminal picture of the 3.3 design: the demo's mobile robot and its four meshes.
    folder = tmp_path / "share" / "models" / "turtlebot3_model" / "meshes"
    folder.mkdir(parents=True)
    names = [("waffle_base.dae", 12500), ("tire.dae", 18100), ("lds.dae", 30000), ("r200.dae", 209100)]
    for name, size in names:
        (folder / name).write_bytes(name.encode() + b"\0" * (size - len(name)))
    node = Node()
    lines = []
    catalog = meshes.Catalog(lambda package: str(tmp_path / "share") if package == "nav2_minimal_tb3_sim" else None)
    server = meshes.Server(node, Text, MeshFile, QOS, catalog, no_types(meshes), lines.append)
    node.graph = [("/turtlebot3/robot_description", ["std_msgs/msg/String"])]
    server.tick()
    prefix = "package://nav2_minimal_tb3_sim/models/turtlebot3_model/meshes/"
    node.say("/turtlebot3/robot_description", urdf("turtlebot3_waffle", *[prefix + name for name, _ in names]))
    server.tick()
    assert lines == [
        "Reading /turtlebot3/robot_description (turtlebot3_waffle)",
        "  package://nav2_minimal_tb3_sim/models/turtlebot3_model/meshes/waffle_base.dae   12.5 kB",
        "  package://nav2_minimal_tb3_sim/models/turtlebot3_model/meshes/tire.dae          18.1 kB",
        "  package://nav2_minimal_tb3_sim/models/turtlebot3_model/meshes/lds.dae           30.0 kB",
        "  package://nav2_minimal_tb3_sim/models/turtlebot3_model/meshes/r200.dae         209.1 kB",
        "Serving 4 files (269.7 kB) on /conduit/meshes. Ctrl-C stops.",
    ]


def test_what_is_not_served_is_said_with_the_reason(setup, tmp_path):
    node, server, lines, _ = setup
    node.graph = [("/robot_description", ["std_msgs/msg/String"])]
    server.tick()
    node.say(
        "/robot_description",
        urdf("demo", BASE, "package://other/meshes/a.stl", "package://demo_robot/urdf/robot.urdf", "model://a/b.dae"),
    )
    server.tick()
    assert lines == [
        "Reading /robot_description (demo)",
        "  package://demo_robot/meshes/base.stl  25 B",
        "  package://other/meshes/a.stl          not found: no package other in this ROS 2 environment",
        "  package://demo_robot/urdf/robot.urdf  not served: not an .stl, .obj, .dae or .mtl file",
        "  model://a/b.dae                       not served: only package://, file:// and absolute paths are read",
        "Serving 1 file (25 B) on /conduit/meshes, 3 files not served. Ctrl-C stops.",
        "A package that is not found: source the workspace that holds it, then start this again.",
    ]
    assert [entry["reason"] for entry in node.index()["missing"]] == ["unsupported", "unsupported", "not_found"]


def test_an_obj_is_listed_with_its_material_file(setup, package):
    node, server, lines, _ = setup
    (package.path / "meshes" / "bare.obj").write_bytes(b"mtllib gone.mtl\n")
    node.graph = [("/robot_description", ["std_msgs/msg/String"])]
    server.tick()
    node.say(
        "/robot_description",
        urdf("demo", "package://demo_robot/meshes/arm.obj", "package://demo_robot/meshes/bare.obj"),
    )
    server.tick()
    assert lines == [
        "Reading /robot_description (demo)",
        "  package://demo_robot/meshes/arm.obj   23 B",
        "  package://demo_robot/meshes/arm.mtl   27 B",
        "  package://demo_robot/meshes/bare.obj  16 B",
        "  package://demo_robot/meshes/gone.mtl  not served: no such .mtl file beside the OBJ",
        "Serving 3 files (66 B) on /conduit/meshes. Ctrl-C stops.",
    ]


def test_a_description_that_changes_is_followed(setup):
    node, server, lines, _ = setup
    node.graph = [("/robot_description", ["std_msgs/msg/String"])]
    server.tick()
    node.say("/robot_description", urdf("demo", BASE))
    server.tick()
    base_topic = node.index()["files"][0]["topic"]
    del lines[:]
    node.say("/robot_description", urdf("demo", WHEEL))
    server.tick()
    assert node.destroyed == [base_topic]
    assert [entry["uri"] for entry in node.index()["files"]] == [WHEEL]
    assert sorted(node.publishers) == sorted(LISTS + [node.index()["files"][0]["topic"]])
    assert lines == [
        "Reading /robot_description (demo)",
        "  package://demo_robot/meshes/wheel.dae  10 B",
        "Serving 1 file (10 B) on /conduit/meshes. Ctrl-C stops.",
    ]


def test_the_same_description_again_changes_nothing(setup):
    node, server, lines, _ = setup
    node.graph = [("/robot_description", ["std_msgs/msg/String"])]
    server.tick()
    node.say("/robot_description", urdf("demo", BASE))
    server.tick()
    count = len(lines)
    node.say("/robot_description", urdf("demo", BASE))
    server.tick()
    assert len(lines) == count
    assert len(node.publishers["/conduit/meshes/index"].messages) == 2


def test_the_index_is_published_only_when_it_changes(setup):
    node, server, _, _ = setup
    node.graph = [("/robot_description", ["std_msgs/msg/String"])]
    server.tick()
    node.say("/robot_description", urdf("demo", BASE))
    server.tick()
    node.say("/robot_description", urdf("renamed", BASE))
    server.tick()
    assert len(node.publishers["/conduit/meshes/index"].messages) == 2


def test_two_descriptions_that_name_one_file_share_it(setup):
    node, server, _, _ = setup
    node.graph = [("/robot_description", ["std_msgs/msg/String"]), ("/arm/robot_description", ["std_msgs/msg/String"])]
    server.tick()
    node.say("/robot_description", urdf("mobile", BASE, WHEEL))
    node.say("/arm/robot_description", urdf("arm", WHEEL))
    server.tick()
    assert [entry["uri"] for entry in node.index()["files"]] == [BASE, WHEEL]
    assert len(node.publishers) == 4
    # The file stays while one description still names it.
    node.say("/robot_description", urdf("mobile", BASE))
    server.tick()
    assert node.destroyed == []
    node.say("/arm/robot_description", urdf("arm"))
    server.tick()
    assert len(node.destroyed) == 1
    assert [entry["uri"] for entry in node.index()["files"]] == [BASE]


def test_a_description_that_cannot_be_read_serves_nothing_of_it(setup):
    node, server, lines, _ = setup
    node.graph = [("/robot_description", ["std_msgs/msg/String"])]
    server.tick()
    node.say("/robot_description", urdf("demo", BASE))
    server.tick()
    del lines[:]
    node.say("/robot_description", "<robot><link></robot>")
    server.tick()
    assert lines[0].startswith("Cannot read /robot_description: it is not XML (")
    assert lines[1:] == ["Serving no files on /conduit/meshes: the descriptions name none. Ctrl-C stops."]
    assert node.index() == {"version": 1, "files": [], "missing": []}


def test_text_from_the_network_cannot_move_the_cursor(setup):
    node, server, lines, _ = setup
    node.graph = [("/robot_description", ["std_msgs/msg/String"])]
    server.tick()
    # XML has no escape character, but it has the one-character CSI and the carriage return.
    node.say("/robot_description", urdf("evil&#155;2J", "/tmp/&#155;1A&#13;x&#x202E;.stl"))
    server.tick()
    assert all(c.isprintable() for line in lines for c in line)
    assert lines[:2] == [
        "Reading /robot_description (evil?2J)",
        "  /tmp/?1A?x?.stl  not found on this computer",
    ]
    # The index keeps the address as the description wrote it.
    assert node.index()["missing"][0]["uri"] == "/tmp/\x9b1A\rx\u202e.stl"


def test_it_says_once_that_it_waits_when_there_is_no_description(setup, meshes):
    node, server, lines, clock = setup
    server.tick()
    assert lines == []
    clock[0] = meshes.WAIT_NOTICE_SECONDS
    server.tick()
    server.tick()
    assert lines == ["No robot_description on this ROS 2 graph yet. Waiting for one. Ctrl-C stops."]


def test_it_does_not_say_that_it_waits_once_a_description_was_read(setup, meshes):
    node, server, lines, clock = setup
    node.graph = [("/robot_description", ["std_msgs/msg/String"])]
    server.tick()
    node.say("/robot_description", urdf("demo"))
    server.tick()
    clock[0] = meshes.WAIT_NOTICE_SECONDS * 2
    server.tick()
    assert lines == [
        "Reading /robot_description (demo)",
        "  names no mesh files",
        "Serving no files on /conduit/meshes: the descriptions name none. Ctrl-C stops.",
    ]


SLY_OBJ = "package://demo_robot/meshes%2Farm.obj"
SLY_MTL = "package://demo_robot/arm.mtl"


def test_an_address_that_is_missing_by_itself_and_is_an_objs_material_address(setup):
    # This ended the helper with KeyError: 'bytes', and left a topic running that no entry named.
    node, server, lines, _ = setup
    node.graph = [("/robot_description", ["std_msgs/msg/String"])]
    server.tick()
    node.say("/robot_description", urdf("sly", SLY_MTL, SLY_OBJ))
    server.tick()
    assert lines == [
        "Reading /robot_description (sly)",
        "  package://demo_robot/arm.mtl           27 B",
        "  package://demo_robot/meshes%2Farm.obj  23 B",
        "Serving 2 files (50 B) on /conduit/meshes. Ctrl-C stops.",
    ]
    files = node.index()["files"]
    assert [entry["uri"] for entry in files] == [SLY_MTL, SLY_OBJ]
    assert node.index()["missing"] == []
    assert sorted(node.publishers) == sorted(LISTS + [entry["topic"] for entry in files])


def broken():
    raise RuntimeError("the graph is\x1b[2J gone")


WENT_WRONG = "Something went wrong and was skipped (RuntimeError: the graph is?[2J gone, line "
GOES_ON = "). The helper keeps running; what it serves may be out of date until a description changes."


def test_whatever_goes_wrong_in_a_tick_is_said_once_and_the_helper_goes_on(setup):
    node, server, lines, _ = setup
    graph = node.get_topic_names_and_types
    node.get_topic_names_and_types = broken
    server.tick()
    server.tick()
    assert len(lines) == 1
    assert lines[0].startswith(WENT_WRONG) and lines[0].endswith(GOES_ON)
    del lines[:]
    node.get_topic_names_and_types = graph
    node.graph = [("/robot_description", ["std_msgs/msg/String"])]
    server.tick()
    node.say("/robot_description", urdf("demo", BASE))
    server.tick()
    assert lines[-1] == "Serving 1 file (25 B) on /conduit/meshes. Ctrl-C stops."
    assert [entry["uri"] for entry in node.index()["files"]] == [BASE]


def test_a_description_that_breaks_the_reader_does_not_stop_the_helper(setup, meshes, monkeypatch):
    node, server, lines, _ = setup
    node.graph = [("/robot_description", ["std_msgs/msg/String"]), ("/arm/robot_description", ["std_msgs/msg/String"])]
    server.tick()
    reader = meshes.read_description

    def read(text):
        if "breaks" in text:
            raise MemoryError()
        return reader(text)

    monkeypatch.setattr(meshes, "read_description", read)
    node.say("/robot_description", urdf("breaks"))
    node.say("/arm/robot_description", urdf("arm", WHEEL))
    server.tick()
    assert lines[0].startswith("Something went wrong and was skipped (MemoryError: , line ")
    assert lines[-1] == "Serving 1 file (10 B) on /conduit/meshes. Ctrl-C stops."


def test_an_error_while_ros_stops_is_the_end_and_is_not_said(meshes, package):
    node = Node()
    lines = []
    server = meshes.Server(
        node, Text, MeshFile, QOS, meshes.Catalog(package), no_types(meshes), lines.append, running=lambda: False)
    node.get_topic_names_and_types = broken
    server.tick()
    assert lines == []


def test_a_terminal_that_is_gone_stops_no_serving(meshes, package):
    # The helper outlives the terminal it was started in (nohup, a launch that closed its pipe).
    # Its words are for a reader; the index and the files are what Conduit waits for.
    def gone(line):
        raise BrokenPipeError()

    node = Node()
    server = meshes.Server(node, Text, MeshFile, QOS, meshes.Catalog(package), no_types(meshes), gone)
    node.graph = [("/robot_description", ["std_msgs/msg/String"])]
    server.tick()
    node.say("/robot_description", urdf("demo", BASE, "model://a/b.dae"))
    server.tick()
    index = node.index()
    assert [entry["uri"] for entry in index["files"]] == [BASE]
    assert [entry["uri"] for entry in index["missing"]] == ["model://a/b.dae"]
    assert sorted(node.publishers) == sorted(LISTS + [index["files"][0]["topic"]])
    # A description that cannot be read still takes its files with it, though that cannot be said.
    node.say("/robot_description", "<robot")
    server.tick()
    assert node.index() == {"version": 1, "files": [], "missing": []}
    assert sorted(node.publishers) == LISTS


# ----- a file that cannot be published -----

ARM = "package://demo_robot/meshes/arm.obj"
ARM_MTL = "package://demo_robot/meshes/arm.mtl"
NOT_PUBLISHED = "Something went wrong and was skipped (RuntimeError: Failed to publish, line "


def refuse(node, filename):
    """Makes the node's publishers refuse the file of this name while node.refusing is true,
    as rclpy raises when the middleware does not take a message."""
    create = node.create_publisher

    def create_publisher(message_type, topic, qos):
        publisher = create(message_type, topic, qos)
        publish = publisher.publish

        def publish_or_refuse(message):
            if node.refusing and getattr(message, "filename", None) == filename:
                raise RuntimeError("Failed to publish")
            publish(message)

        publisher.publish = publish_or_refuse
        return publisher

    node.create_publisher = create_publisher
    node.refusing = True


def published(node):
    """The index, after a look that every file of it has its topic with one message and no topic is left over."""
    index = node.index()
    assert sorted(node.publishers) == sorted(set(LISTS) | {entry["topic"] for entry in index["files"]})
    for entry in index["files"]:
        assert len(node.publishers[entry["topic"]].messages) == 1
    return index


def test_a_file_that_cannot_be_published_costs_only_itself(setup):
    node, server, lines, _ = setup
    refuse(node, "wheel.dae")
    node.graph = [("/robot_description", ["std_msgs/msg/String"])]
    server.tick()
    node.say("/robot_description", urdf("demo", BASE, WHEEL, ARM))
    server.tick()
    index = published(node)
    assert [entry["uri"] for entry in index["files"]] == [ARM_MTL, ARM, BASE]
    assert index["missing"] == []
    assert lines[0].startswith(NOT_PUBLISHED) and lines[0].endswith(GOES_ON)
    assert lines[1:] == [
        "Reading /robot_description (demo)",
        "  package://demo_robot/meshes/base.stl   25 B",
        "  package://demo_robot/meshes/wheel.dae  not served: it could not be published",
        "  package://demo_robot/meshes/arm.obj    23 B",
        "  package://demo_robot/meshes/arm.mtl    27 B",
        "Serving 3 files (75 B) on /conduit/meshes. Ctrl-C stops.",
    ]
    # When a description changes, the file is read and tried again, and no other topic starts twice.
    del lines[:]
    node.refusing = False
    node.say("/robot_description", urdf("demo", BASE, WHEEL, ARM, "/a/absent.dae"))
    server.tick()
    index = published(node)
    assert [entry["uri"] for entry in index["files"]] == [ARM_MTL, ARM, BASE, WHEEL]
    assert lines[-1] == "Serving 4 files (85 B) on /conduit/meshes, 1 file not served. Ctrl-C stops."
    assert not [line for line in lines if "went wrong" in line or "could not" in line]
    assert len(node.created) == 2 + 3 + 2  # the two lists, three files, and the wheel's topic twice


def test_a_material_file_that_cannot_be_published_leaves_its_obj_served(setup):
    node, server, lines, _ = setup
    refuse(node, "arm.mtl")
    node.graph = [("/robot_description", ["std_msgs/msg/String"])]
    server.tick()
    node.say("/robot_description", urdf("demo", ARM))
    server.tick()
    assert [entry["uri"] for entry in published(node)["files"]] == [ARM]
    assert lines[1:] == [
        "Reading /robot_description (demo)",
        "  package://demo_robot/meshes/arm.obj  23 B",
        "  package://demo_robot/meshes/arm.mtl  not served: it could not be published",
        "Serving 1 file (23 B) on /conduit/meshes. Ctrl-C stops.",
    ]
    node.refusing = False
    node.say("/robot_description", urdf("demo", ARM, BASE))
    server.tick()
    assert [entry["uri"] for entry in published(node)["files"]] == [ARM_MTL, ARM, BASE]


def test_a_topic_that_cannot_be_created_costs_only_itself(setup, meshes):
    node, server, lines, _ = setup
    create = node.create_publisher
    wheel = meshes.file_topic(meshes.hashlib.sha256(b"<COLLADA/>").hexdigest())

    def create_publisher(message_type, topic, qos):
        if topic == wheel:
            raise RuntimeError("Failed to create publisher")
        return create(message_type, topic, qos)

    node.create_publisher = create_publisher
    node.graph = [("/robot_description", ["std_msgs/msg/String"]), ("/arm/robot_description", ["std_msgs/msg/String"])]
    server.tick()
    node.say("/robot_description", urdf("demo", BASE, WHEEL))
    node.say("/arm/robot_description", urdf("arm", WHEEL))
    server.tick()
    assert [entry["uri"] for entry in published(node)["files"]] == [BASE]
    assert lines[1:] == [
        "Reading /arm/robot_description (arm)",
        "  package://demo_robot/meshes/wheel.dae  not served: it could not be published",
        "Reading /robot_description (demo)",
        "  package://demo_robot/meshes/base.stl   25 B",
        "  package://demo_robot/meshes/wheel.dae  not served: it could not be published",
        "Serving 1 file (25 B) on /conduit/meshes. Ctrl-C stops.",
    ]


def test_a_topic_that_cannot_be_stopped_is_stopped_the_next_time(setup):
    node, server, lines, _ = setup
    destroy = node.destroy_publisher
    failures = [RuntimeError("Failed to destroy publisher")]

    def destroy_publisher(publisher):
        if failures:
            raise failures.pop()
        destroy(publisher)

    node.destroy_publisher = destroy_publisher
    node.graph = [("/robot_description", ["std_msgs/msg/String"])]
    server.tick()
    node.say("/robot_description", urdf("demo", BASE, WHEEL))
    server.tick()
    wheel = [entry["topic"] for entry in node.index()["files"] if entry["uri"] == WHEEL][0]
    del lines[:]
    node.say("/robot_description", urdf("demo", BASE))
    server.tick()
    # The index is right at once; the topic that no entry names is still there.
    assert [entry["uri"] for entry in node.index()["files"]] == [BASE]
    assert wheel in node.publishers
    assert lines[0].startswith("Something went wrong and was skipped (RuntimeError: Failed to destroy publisher, line ")
    assert lines[1:] == [
        "Reading /robot_description (demo)",
        "  package://demo_robot/meshes/base.stl  25 B",
        "Serving 1 file (25 B) on /conduit/meshes. Ctrl-C stops.",
    ]
    node.say("/robot_description", urdf("demo", BASE, "/a/absent.dae"))
    server.tick()
    assert [entry["uri"] for entry in published(node)["files"]] == [BASE]


def test_every_file_is_tried_when_one_cannot_be_published(setup, package):
    # The topics start in the order of their names, which are hashes: whichever file comes first,
    # the ones after it are still published.
    node, server, lines, _ = setup
    names = []
    for count in range(12):
        (package.path / "meshes" / "part{}.stl".format(count)).write_bytes(b"solid %d" % count)
        names.append("package://demo_robot/meshes/part{}.stl".format(count))
    node.graph = [("/robot_description", ["std_msgs/msg/String"])]
    for refused in ("part0.stl", "part7.stl", "part11.stl"):
        refuse(node, refused)
    server.tick()
    node.say("/robot_description", urdf("parts", *names))
    server.tick()
    served = [entry["uri"].rsplit("/", 1)[-1] for entry in published(node)["files"]]
    assert sorted(served) == sorted("part{}.stl".format(count) for count in range(12) if count not in (0, 7, 11))
    assert len([line for line in lines if line.endswith("not served: it could not be published")]) == 3
    # The same words are said once.
    assert len([line for line in lines if "went wrong" in line]) == 1


# ----- the limits -----

def test_addresses_that_are_too_long_or_too_many_are_counted_and_not_kept(setup, meshes):
    node, server, lines, _ = setup
    node.graph = [("/robot_description", ["std_msgs/msg/String"])]
    server.tick()
    long = "/" + "x" * 2000 + ".stl"
    named = ["/m/{:04}.stl".format(number) for number in range(1030)]
    node.say("/robot_description", urdf("big", long, *(named + [long + "2"])))
    server.tick()
    assert lines[0] == "Reading /robot_description (big)"
    assert lines[1:1025] == ["  /m/{:04}.stl  not found on this computer".format(number) for number in range(1024)]
    assert lines[1025:] == [
        "  2 addresses are longer than 1,024 bytes and are not served",
        "  6 addresses are left out: the index holds 1,024 at most",
        "Serving no files on /conduit/meshes, 1024 files not served. Ctrl-C stops.",
    ]
    index = node.index()
    assert len(index["missing"]) == 1024 and index["files"] == []
    assert index["missing"][-1]["uri"] == "/m/1023.stl"
    # What the helper keeps of a description is bounded, whatever the description names.
    name, kept, too_long, more = server._descriptions["/robot_description"]
    assert (name, len(kept), too_long, more) == ("big", 1024, 2, 6)
    assert len(server._seen["/robot_description"]) == 32


def test_one_address_that_is_too_long_and_one_that_finds_no_room(meshes, package):
    node = Node()
    lines = []
    server = meshes.Server(node, Text, MeshFile, QOS, meshes.Catalog(package, room=1), no_types(meshes), lines.append)
    node.graph = [("/robot_description", ["std_msgs/msg/String"])]
    server.tick()
    node.say("/robot_description", urdf("two", "/" + "x" * 2000 + ".stl", WHEEL, BASE))
    server.tick()
    assert lines == [
        "Reading /robot_description (two)",
        "  package://demo_robot/meshes/base.stl  25 B",
        "  1 address is longer than 1,024 bytes and is not served",
        "  1 address is left out: the index holds 1,024 at most",
        "Serving 1 file (25 B) on /conduit/meshes. Ctrl-C stops.",
    ]


def test_a_description_that_names_only_addresses_that_are_too_long(setup):
    node, server, lines, _ = setup
    node.graph = [("/robot_description", ["std_msgs/msg/String"])]
    server.tick()
    node.say("/robot_description", urdf("long", "/" + "x" * 2000 + ".stl"))
    server.tick()
    assert lines == [
        "Reading /robot_description (long)",
        "  1 address is longer than 1,024 bytes and is not served",
        "Serving no files on /conduit/meshes: the descriptions name none. Ctrl-C stops.",
    ]


def test_a_long_name_of_a_robot_is_cut_where_it_is_printed(setup):
    node, server, lines, _ = setup
    node.graph = [("/robot_description", ["std_msgs/msg/String"])]
    server.tick()
    node.say("/robot_description", urdf("n" * 5000))
    server.tick()
    assert lines[0] == "Reading /robot_description ({}...)".format("n" * 80)


def test_a_description_that_is_too_long_is_refused_by_its_length_alone(setup, meshes, monkeypatch):
    node, server, lines, _ = setup
    node.graph = [("/robot_description", ["std_msgs/msg/String"])]
    server.tick()
    monkeypatch.setattr(meshes, "MAX_DESCRIPTION_CHARS", 1000)
    node.say("/robot_description", urdf("a" * 1000))
    node.say("/robot_description", urdf("b" * 1000))
    server.tick()
    assert [line for line in lines if line.startswith("Cannot read")] == [
        "Cannot read /robot_description: it is too long: 1023 characters (a description can have 1000 at most)."
    ]
    assert server._seen["/robot_description"] == 1023


def test_so_many_descriptions_are_followed_and_no_more(setup, meshes):
    node, server, lines, _ = setup
    assert meshes.MAX_DESCRIPTIONS == 256
    node.graph = [("/r{}/robot_description".format(number), ["std_msgs/msg/String"]) for number in range(300)]
    server.tick()
    server.tick()
    assert len(node.subscriptions) == 256
    assert lines == ["More than 256 robot_description topics on this ROS 2 graph: the others are not read."]
