"""serve() with stand-ins for rclpy and the message packages: how the node is made and how it stops."""
import signal
import sys
import types

import pytest


class Publisher:
    def __init__(self, kind, topic, qos):
        self.kind, self.topic, self.qos, self.sent = kind, topic, qos, []

    def publish(self, message):
        self.sent.append(message)


class Node:
    def __init__(self):
        self.publishers, self.timers, self.destroyed = [], [], 0
        self.on_destroy = None

    def create_publisher(self, kind, topic, qos):
        self.publishers.append(Publisher(kind, topic, qos))
        return self.publishers[-1]

    def create_timer(self, period, callback, clock=None):
        self.timers.append((period, callback, clock))

    def get_topic_names_and_types(self):
        return []

    def get_service_names_and_types(self):
        return []

    def destroy_node(self):
        self.destroyed += 1
        if self.on_destroy:
            self.on_destroy()


class String:
    def __init__(self):
        self.data = ""


class MeshFile:
    def __init__(self):
        self.filename, self.data = "", b""


class ExternalShutdownException(Exception):
    pass


def module(name, **content):
    made = types.ModuleType(name)
    made.__dict__.update(content)
    return made


@pytest.fixture
def ros(monkeypatch):
    """The ROS modules that serve() imports, as stand-ins. ros.spin is what rclpy.spin does in a test."""
    state = types.SimpleNamespace(ok=True, spin=lambda: None, node=Node(), made=None, arguments=None, shutdowns=0)

    def init(args=None):
        state.arguments = args

    def create_node(name, **options):
        state.made = (name, options)
        return state.node

    def try_shutdown():
        state.ok = False
        state.shutdowns += 1

    def bundle(**content):
        return types.SimpleNamespace(**content)

    modules = [
        module("rclpy", init=init, create_node=create_node, spin=lambda node: state.spin(),
               ok=lambda: state.ok, try_shutdown=try_shutdown),
        module("rclpy.clock", Clock=lambda clock_type: ("clock", clock_type), ClockType=bundle(STEADY_TIME="steady")),
        module("rclpy.executors", ExternalShutdownException=ExternalShutdownException),
        module("rclpy.parameter", Parameter=type("Parameter", (), {
            "Type": bundle(BOOL="bool"),
            "__init__": lambda self, name, kind, value: self.__dict__.update(name=name, kind=kind, value=value),
        })),
        module("rclpy.qos", QoSProfile=lambda **options: options,
               DurabilityPolicy=bundle(TRANSIENT_LOCAL="transient local"),
               ReliabilityPolicy=bundle(RELIABLE="reliable")),
        module("std_msgs"), module("std_msgs.msg", String=String),
        module("visualization_msgs"), module("visualization_msgs.msg", MeshFile=MeshFile),
        module("ament_index_python"), module("ament_index_python.packages"),
    ]
    for made in modules:
        monkeypatch.setitem(sys.modules, made.__name__, made)
    # serve() ignores Ctrl-C on its way out: give the test run its own handler back.
    handler = signal.getsignal(signal.SIGINT)
    yield state
    signal.signal(signal.SIGINT, handler)


def interrupt():
    raise KeyboardInterrupt()


def test_the_node_offers_no_service_and_its_topics_are_latched(meshes, ros):
    assert meshes.serve(["--ros-args", "-r", "__ns:=/a"]) == 0
    # ROS opens no log file for the helper, and the helper's own arguments follow.
    assert ros.arguments == ["--ros-args", "--disable-external-lib-logs", "--", "--ros-args", "-r", "__ns:=/a"]
    name, options = ros.made
    assert name == "conduit_meshes"
    assert options["start_parameter_services"] is False
    assert options["enable_rosout"] is False
    (override,) = options["parameter_overrides"]
    assert (override.name, override.value) == ("start_type_description_service", False)
    # The index is there from the start, latched, and says that nothing is served yet.
    (index,) = ros.node.publishers
    assert index.topic == "/conduit/meshes/index"
    assert index.qos == {"depth": 1, "durability": "transient local", "reliability": "reliable"}
    assert [message.data for message in index.sent] == ['{"files":[],"missing":[],"version":1}']
    # The graph is searched on a steady clock: simulation time does not stop it.
    ((period, _, clock),) = ros.node.timers
    assert (period, clock) == (0.5, ("clock", "steady"))


def test_ctrl_c_stops_it_with_status_0(meshes, ros):
    ros.spin = interrupt
    assert meshes.serve([]) == 0
    assert (ros.node.destroyed, ros.shutdowns) == (1, 1)


def test_a_shutdown_of_ros_stops_it_with_status_0(meshes, ros):
    def shutdown():
        ros.ok = False
        raise ExternalShutdownException()

    ros.spin = shutdown
    assert meshes.serve([]) == 0
    assert ros.node.destroyed == 1


def test_a_stop_in_the_middle_of_a_wait_is_a_stop(meshes, ros):
    # rclpy on Rolling: "failed to initialize wait set: the given context is not valid".
    def broken_wait():
        ros.ok = False
        raise RuntimeError("failed to initialize wait set")

    ros.spin = broken_wait
    assert meshes.serve([]) == 0
    assert ros.node.destroyed == 1


def test_an_error_while_ros_runs_is_not_hidden(meshes, ros):
    def error():
        raise RuntimeError("a bug")

    ros.spin = error
    with pytest.raises(RuntimeError, match="a bug"):
        meshes.serve([])
    assert ros.node.destroyed == 1


def test_a_second_ctrl_c_on_the_way_out_does_not_break_it(meshes, ros):
    # Under ros2 launch the terminal and launch each send one.
    ros.spin = interrupt
    ros.node.on_destroy = interrupt
    assert meshes.serve([]) == 0
    assert signal.getsignal(signal.SIGINT) == signal.SIG_IGN


def test_what_goes_wrong_in_a_callback_is_said_unless_ros_is_stopping(meshes, ros, capsys):
    def gone():
        raise RuntimeError("the context is not valid")

    assert meshes.serve([]) == 0
    ((_, tick, _),) = ros.node.timers
    ros.node.get_topic_names_and_types = gone
    # serve() has shut ROS down by now: an error of a callback that still runs is the stop itself.
    tick()
    assert capsys.readouterr().out == ""
    ros.ok = True
    tick()
    assert capsys.readouterr().out.startswith(
        "Something went wrong and was skipped (RuntimeError: the context is not valid, line ")
