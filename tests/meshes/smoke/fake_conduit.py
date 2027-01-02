"""Stands in for the Conduit app in the meshes.py smoke test.

Reads the latched index, then every file of it from its own latched topic, and checks
each against the file on the disk: the size, the SHA-256, the topic's name and the
file name. Then it lets the robot change its description (it creates WORK/phase2) and
checks the index and the files again, and that the dropped file's topic is gone. Last it
reads the list of the types' definitions and checks each against the file it comes from.
Runs on the Python 3.6 of RHEL 8 (ROS 2 Humble) too.

Usage: fake_conduit.py WORK SECONDS
"""
import hashlib
import json
import os
import sys
import time

import rclpy
from ament_index_python.packages import get_package_share_directory
from rclpy.qos import DurabilityPolicy, QoSProfile, ReliabilityPolicy
from std_msgs.msg import String
from visualization_msgs.msg import MeshFile

import scene

FILE_TOPIC_PREFIX = "/conduit/meshes/f/h"


class Reader(object):
    def __init__(self, node, deadline):
        self.node = node
        self.deadline = deadline
        self.qos = QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL,
                              reliability=ReliabilityPolicy.RELIABLE)
        self.index = None
        self.types = {}
        node.create_subscription(String, scene.INDEX_TOPIC, self.on_index, self.qos)
        node.create_subscription(String, scene.TYPES_TOPIC, self.on_types, self.qos)

    def on_index(self, message):
        self.index = json.loads(message.data)

    def on_types(self, message):
        self.types = json.loads(message.data)["types"]

    def spin_until(self, done, what):
        while not done():
            if time.time() > self.deadline:
                sys.exit("fake_conduit: timed out waiting for " + what)
            rclpy.spin_once(self.node, timeout_sec=0.1)

    def fetch(self, topic):
        """The one message of a file's latched topic, as the app fetches it: subscribe, take, let go."""
        got = []
        subscription = self.node.create_subscription(MeshFile, topic, got.append, self.qos)
        self.spin_until(lambda: got, "a file on " + topic)
        self.node.destroy_subscription(subscription)
        return got[0]

    def check(self, work, phase):
        files, missing = scene.expected(work, phase)
        self.spin_until(
            lambda: self.index is not None
            and set(entry["uri"] for entry in self.index["files"]) == set(files)
            and set(entry["uri"] for entry in self.index["missing"]) == set(missing),
            "the index of phase %d (last index: %r)" % (phase, self.index),
        )
        index = self.index
        if index["version"] != 1:
            sys.exit("index version: %r" % index["version"])
        for key in ("files", "missing"):
            uris = [entry["uri"] for entry in index[key]]
            if uris != sorted(uris):
                sys.exit("%s is not sorted by uri: %r" % (key, uris))
        for entry in index["missing"]:
            if entry["reason"] != missing[entry["uri"]]:
                sys.exit("%s: reason %r, expected %r" % (entry["uri"], entry["reason"], missing[entry["uri"]]))
            if ("bytes" in entry) != (entry["reason"] == "too_large"):
                sys.exit("bytes belongs to too_large only: %r" % entry)
            if entry["reason"] == "too_large" and entry["bytes"] != 64000001:
                sys.exit("too_large bytes: %r" % entry)
        pictures = dict((entry["uri"], entry["pictures"]) for entry in index["files"] if "pictures" in entry)
        if pictures != scene.expected_pictures():
            sys.exit("pictures: %r" % pictures)
        total = 0
        for entry in index["files"]:
            path = files[entry["uri"]]
            digest = scene.sha256(path)
            if entry["sha256"] != digest or entry["bytes"] != os.path.getsize(path):
                sys.exit("index entry does not match the file on the disk: %r" % entry)
            if entry["topic"] != FILE_TOPIC_PREFIX + digest[:16]:
                sys.exit("topic name: %r" % entry)
            message = self.fetch(entry["topic"])
            data = bytes(message.data)
            if hashlib.sha256(data).hexdigest() != digest or len(data) != entry["bytes"]:
                sys.exit("the file on %s is not the file on the disk" % entry["topic"])
            if os.path.splitext(message.filename)[1].lower() != os.path.splitext(path)[1].lower():
                sys.exit("file name %r for %s" % (message.filename, path))
            if scene.SECRET in data:
                sys.exit("a file that is no mesh was published")
            total += len(data)
        print("fake_conduit: phase %d ok, %d files, %d bytes, %d not served"
              % (phase, len(index["files"]), total, len(index["missing"])), flush=True)
        return index

    def check_types(self):
        """The robot publishes String, the helper MeshFile, and each node has a service or two."""
        wanted = ["std_msgs/msg/String", "visualization_msgs/msg/MeshFile", "rcl_interfaces/srv/GetParameters",
                  "rcl_interfaces/msg/ParameterValue"]
        self.spin_until(lambda: all(name in self.types for name in wanted),
                        "the types (last list: %r)" % sorted(self.types))
        for name, text in self.types.items():
            package, kind, short = name.split("/")
            path = os.path.join(get_package_share_directory(package), kind, short + "." + kind)
            with open(path, "rb") as definition:
                if definition.read().decode("utf-8", "replace") != text:
                    sys.exit("%s is not what %s says" % (name, path))
        print("fake_conduit: %d types ok" % len(self.types), flush=True)


def main():
    work, seconds = sys.argv[1], float(sys.argv[2])
    rclpy.init()
    node = rclpy.create_node("fake_conduit")
    reader = Reader(node, time.time() + seconds)
    first = reader.check(work, 1)
    base = [entry for entry in first["files"] if entry["uri"].endswith("/base.stl")][0]
    open(os.path.join(work, "phase2"), "w").close()
    second = reader.check(work, 2)
    if base["topic"] in [entry["topic"] for entry in second["files"]]:
        sys.exit("the dropped file is still in the index")
    reader.spin_until(lambda: node.count_publishers(base["topic"]) == 0, "the dropped file's topic to stop")
    # Only the files of the index have topics (the graph may take a moment to forget one).
    served = set(entry["topic"] for entry in second["files"])

    def others():
        topics = set(name for name, _ in node.get_topic_names_and_types() if name.startswith("/conduit/meshes/f/"))
        return sorted(topics - served)

    reader.spin_until(lambda: not others(), "only the files of the index to have topics")
    # The helper takes no requests: its node offers no service.
    reader.spin_until(lambda: "conduit_meshes" in node.get_node_names(), "the helper's node in the graph")
    services = node.get_service_names_and_types_by_node("conduit_meshes", "/")
    if services:
        sys.exit("the helper's node offers services: %r" % services)
    reader.check_types()
    print("fake_conduit: ok", flush=True)
    node.destroy_node()
    rclpy.shutdown()


if __name__ == "__main__":
    main()
