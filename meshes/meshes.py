#!/usr/bin/env python3
"""Conduit mesh helper: shows a robot's real shape in Conduit.

    curl -fsSL https://conduit.direct/meshes.py | python3 -

Site: https://conduit.direct/robot-shape/

Run it on the robot, in a shell that has the robot's ROS 2 environment. It
reads every robot_description on the ROS 2 graph, finds the mesh files they
name on this computer's disk and publishes them, latched, for Conduit to fetch:

    /conduit/meshes/index      std_msgs/msg/String: a JSON list of the files
    /conduit/meshes/f/h<hash>  visualization_msgs/msg/MeshFile: one topic a file

It takes no requests and writes nothing. It publishes only files that a
description names (and the material files of its OBJ files), and of those only
.stl, .obj, .dae and .mtl files.

Needs Python 3.6 or later and ROS 2 Humble or later (rclpy, ament_index_python,
std_msgs, visualization_msgs), nothing else. Everything of ROS is imported in
serve(), so the rest of this file runs, and is tested, without ROS.
"""
import array
import glob
import hashlib
import json
import os
import re
import signal
import stat
import sys
import time
from urllib.parse import unquote
from xml.parsers import expat

NODE_NAME = "conduit_meshes"
INDEX_TOPIC = "/conduit/meshes/index"
# One topic a file: the prefix and the first 16 hex digits of the file's SHA-256.
# The "h" is there because a ROS name token must not start with a digit.
FILE_TOPIC_PREFIX = "/conduit/meshes/f/h"
WIRE_VERSION = 1
# The largest file that is served. Conduit's Zenoh takes 64 MiB a message
# (67,108,864 bytes); the margin is for the message around the file.
MAX_FILE_BYTES = 64000000
MESH_SUFFIXES = (".stl", ".obj", ".dae", ".mtl")
DESCRIPTION_NAME = "robot_description"
STRING_TYPE = "std_msgs/msg/String"
# How often the ROS 2 graph is searched for descriptions, and how long the
# helper waits before it says that it has found none.
TICK_SECONDS = 0.5
WAIT_NOTICE_SECONDS = 5.0
# The longest description that is read, in characters, and how deep its elements
# may be nested. A robot's URDF is some hundred kilobytes, a large one a few
# megabytes, and its meshes are five elements deep.
MAX_DESCRIPTION_CHARS = 8000000
MAX_DESCRIPTION_DEPTH = 64

USAGE = """\
Usage: meshes.py
  (or: curl -fsSL https://conduit.direct/meshes.py | python3 -)

Shows a robot's real shape in Conduit. Run it on the robot, in a shell that has
the robot's ROS 2 environment (Humble or later). It reads every
robot_description on the ROS 2 graph, finds the mesh files they name on this
computer's disk and publishes them, latched, on /conduit/meshes for Conduit to
fetch. It runs until it is stopped, takes no requests and writes nothing.

It publishes only files that a description names, and of those only .stl,
.obj, .dae and .mtl files of at most 64 MB. Every device on the ROS 2 network
can read what it publishes.

Options:
  -h, --help            Show this help.

Guide: https://conduit.direct/robot-shape/
"""


# ----- Words -----

def size_text(count):
    """A size as the helper prints it: 512 B, 12.5 kB, 16.2 MB."""
    if count < 1000:
        return "{} B".format(count)
    value = float(count)
    for unit in ("kB", "MB", "GB"):
        value /= 1000.0
        if value < 999.95 or unit == "GB":
            return "{:.1f} {}".format(value, unit)


def safe(text):
    """Text from the network, made safe to print in a terminal."""
    return "".join(c if c.isprintable() else "?" for c in text)


def say(line):
    """Prints a line at once. A terminal that cannot show one of its characters does not stop the helper."""
    try:
        print(line, flush=True)
    except UnicodeEncodeError:
        print(line.encode("ascii", "backslashreplace").decode("ascii"), flush=True)


def files_text(count):
    return "1 file" if count == 1 else "{} files".format(count)


def problem(reason, detail, size=None):
    """Why an address is not served: the index's reason and the words printed."""
    result = {"reason": reason, "detail": detail}
    if size is not None:
        result["bytes"] = size
    return result


NO_MESH = "not served: not an .stl, .obj, .dae or .mtl file"


# ----- Descriptions -----

def is_description_topic(name, types):
    """A topic that carries a robot's description: std_msgs/String, last token robot_description."""
    return name.rsplit("/", 1)[-1] == DESCRIPTION_NAME and STRING_TYPE in types


def read_description(text):
    """A URDF's robot name and the mesh addresses of its visuals and collisions.

    The addresses are in the order they first appear, each once. A description
    comes from the network: one that cannot be read raises ValueError with the
    reason in plain words, and nothing of it is used.

    It is read as a stream: no tree is built, a namespace is not spelled out
    into every name, and a document type, which is where entities and default
    attribute values are declared, is refused. So reading one takes little more
    memory than its text, whatever the text says.
    """
    if len(text) > MAX_DESCRIPTION_CHARS:
        raise ValueError("it is too long: {} characters (a description can have {} at most)".format(
            len(text), MAX_DESCRIPTION_CHARS))
    names = []  # the names of the open elements, from the root down to a mesh's level
    root = []  # the root element's name and its name attribute
    addresses = []
    seen = set()
    depth = 0

    def start(tag, attributes):
        nonlocal depth
        depth += 1
        if depth > 5:
            if depth > MAX_DESCRIPTION_DEPTH:
                # The parser keeps something for every open element, far more than "<a>" takes in the text.
                raise ValueError("its elements are nested more than {} deep".format(MAX_DESCRIPTION_DEPTH))
            return
        del names[depth - 1:]
        names.append(tag.rsplit(":", 1)[-1])  # without the prefix of a namespace
        if depth == 1:
            root.extend((names[0], attributes.get("name") or ""))
        elif depth == 5 and names[1] == "link" and names[2] in ("visual", "collision") and names[3:] == [
                "geometry", "mesh"]:
            address = attributes.get("filename")
            if address and address not in seen:
                seen.add(address)
                addresses.append(address)

    def end(_):
        nonlocal depth
        depth -= 1

    def doctype(*_):
        raise ValueError("it has a document type (<!DOCTYPE …>), which the helper does not read")

    parser = expat.ParserCreate()
    parser.StartElementHandler = start
    parser.EndElementHandler = end
    parser.StartDoctypeDeclHandler = doctype
    try:
        parser.Parse(text, True)
    except expat.ExpatError as error:
        raise ValueError("it is not XML ({})".format(error))
    if root[0] != "robot":
        raise ValueError("its root element is not <robot>")
    return root[1], addresses


# ----- Addresses and files -----

_PACKAGE_NAME = re.compile(r"^[A-Za-z0-9_.+-]+$")


def resolve(address, share_of):
    """Where an address points on this computer's disk: (path, None) or (None, problem).

    share_of(package) gives a package's share directory, or None. Only
    package://, file:// and absolute paths are read, and only names that end
    like a mesh file: an address is input from the network, and this rule and
    the same rule on the real file (load) are what keeps other files unread.
    """
    text = address.strip()
    package = None
    if text.startswith("package://"):
        package, _, rest = text[len("package://"):].partition("/")
        # Below the package's folder: a second slash does not make the path absolute.
        path = unquote(rest).lstrip("/")
        if not package or not path:
            return None, problem("unsupported", "not served: no file in this address")
    elif text.startswith("file://"):
        rest = text[len("file://"):]
        if rest.lower().startswith("localhost/"):
            rest = rest[len("localhost"):]
        if not rest.startswith("/"):
            return None, problem("unsupported", "not served: a file:// address must be an absolute path")
        path = unquote(rest)
    elif text.startswith("/"):
        path = text
    else:
        return None, problem(
            "unsupported", "not served: only package://, file:// and absolute paths are read")
    if not path.lower().endswith(MESH_SUFFIXES):
        return None, problem("unsupported", NO_MESH)
    if package is not None:
        valid = _PACKAGE_NAME.match(package) and package not in (".", "..")
        share = share_of(package) if valid else None
        if share is None:
            return None, problem(
                "not_found", "not found: no package {} in this ROS 2 environment".format(safe(package)),
            )
        path = os.path.join(share, path)
    return path, None


def load(path, limit=MAX_FILE_BYTES, suffixes=MESH_SUFFIXES):
    """A file's bytes, or the problem that keeps it from being served: (data, None) or (None, problem).

    The file a link leads to must end like a mesh file too, must be a plain
    file and must not be larger than the limit.
    """
    try:
        real = os.path.realpath(path)
        if not os.path.isfile(real):
            return None, problem("not_found", "not found on this computer")
        if not real.lower().endswith(suffixes):
            return None, problem("unsupported", "not served: it links to a file that is no mesh")
        # No link is followed from here on, and a pipe put in the file's place does not block.
        flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
        descriptor = os.open(real, flags)
        try:
            info = os.fstat(descriptor)
            if not stat.S_ISREG(info.st_mode):
                return None, problem("not_found", "not found on this computer")
            if info.st_size > limit:
                return None, too_large(info.st_size, limit)
            chunks = []
            count = 0
            while count <= limit:
                chunk = os.read(descriptor, min(1 << 20, limit + 1 - count))
                if not chunk:
                    break
                chunks.append(chunk)
                count += len(chunk)
        finally:
            os.close(descriptor)
    except (OSError, ValueError) as error:
        reason = error.strerror if isinstance(error, OSError) and error.strerror else "bad name"
        return None, problem("not_found", "cannot be read ({})".format(reason))
    if count > limit:  # it grew while it was read
        return None, too_large(count, limit)
    return b"".join(chunks), None


def too_large(size, limit):
    most = "{} MB".format(limit // 1000000) if limit % 1000000 == 0 else size_text(limit)
    return problem("too_large", "too large: {} (a file can have {} at most)".format(size_text(size), most), size)


_MTLLIB = re.compile(br"^[ \t]*mtllib[ \t]+([^\r\n]+)", re.MULTILINE)


def material_names(obj):
    """What the mtllib lines of an OBJ file name, a list of candidate file names a line.

    A line names one file whose name may hold spaces, or several files: the
    whole line comes first and then, where it has spaces, its words.
    """
    lines = []
    for match in _MTLLIB.finditer(obj):
        try:
            line = match.group(1).decode("utf-8").strip()
        except UnicodeDecodeError:
            continue
        words = line.split()
        candidates = [line] + (words if len(words) > 1 else [])
        if line and candidates not in lines:
            lines.append(candidates)
    return lines


def material_path(obj_path, name):
    """The file an OBJ's mtllib name means: beside the OBJ or below it, and an .mtl file. Else None."""
    if not name.lower().endswith(".mtl") or name.startswith("/") or ".." in name.split("/"):
        return None
    return os.path.join(os.path.dirname(obj_path), name)


def sibling_address(address, name):
    """An OBJ's address with its last path component replaced by a material file's name."""
    return address[:address.rfind("/") + 1] + name


def file_topic(sha256):
    return FILE_TOPIC_PREFIX + sha256[:16]


# ----- What is served -----

class Catalog:
    """An entry for every address the descriptions name, and for the material files of their OBJs.

    A served entry has uri, sha256, bytes, topic and filename; one that is not
    served has uri, reason, detail and, when it is too large, bytes. The bytes
    of a file are handed out once, with the topic to start (update), and are
    not kept here: the publisher of a latched topic holds them.
    """

    def __init__(self, share_of, limit=MAX_FILE_BYTES):
        self._share_of = share_of
        self._limit = limit
        self._entries = {}
        self._topics = set()

    def update(self, addresses):
        """Makes the catalog hold exactly these addresses, reading the files that are new.

        Returns the file topics to start, as (topic, filename, data), and the
        topics to stop, both sorted by topic.
        """
        entries = {}
        read = {}
        for address in addresses:
            if address in entries:
                continue
            found = self._entries.get(address)
            fresh = [] if found else self._read(address)
            for entry, data in fresh:
                if data is not None:
                    read.setdefault(entry["topic"], (entry["filename"], data))
            if found is None:
                found = fresh[0][0]
            entries[address] = found
            for uri in found.get("materials", ()):
                # An address has one entry. Where a description also names an OBJ's material
                # address by itself and that file is not there, the file beside the OBJ is it.
                material = entries.get(uri) or self._entries.get(uri)
                if material is None or "topic" not in material:
                    material = next((entry for entry, _ in fresh if entry["uri"] == uri), material)
                if material is not None:
                    entries[uri] = material
        # The topics follow the entries: a file that was read and is no entry starts no topic.
        used = {entry["topic"] for entry in entries.values() if "topic" in entry}
        start = sorted(used - self._topics)
        stop = sorted(self._topics - used)
        self._entries = entries
        self._topics = used
        return [(topic,) + read[topic] for topic in start], stop

    def _read(self, address):
        """The entry of an address and of an OBJ's material files, each with its bytes: [(entry, data)]."""
        path, trouble = resolve(address, self._share_of)
        data = None
        if trouble is None:
            data, trouble = load(path, self._limit)
        if trouble is not None:
            return [(dict(trouble, uri=address), None)]
        entry = self._served(address, path, data)
        result = [(entry, data)]
        if path.lower().endswith(".obj"):
            entry["materials"] = []
            entry["material_notes"] = []
            for candidates in material_names(data):
                served = False
                for name in candidates:
                    material = material_path(path, name)
                    content, trouble = load(material, self._limit, (".mtl",)) if material else (None, True)
                    uri = sibling_address(address, name)
                    if trouble is None and uri not in entry["materials"] and uri != address:
                        entry["materials"].append(uri)
                        result.append((self._served(uri, material, content), content))
                    served = served or trouble is None
                    if served and name == candidates[0]:
                        break  # the whole line is one file's name: its words are not files
                if not served:
                    entry["material_notes"].append(candidates[0])
        return result

    @staticmethod
    def _served(address, path, data):
        digest = hashlib.sha256(data).hexdigest()
        return {
            "uri": address, "sha256": digest, "bytes": len(data),
            "topic": file_topic(digest), "filename": os.path.basename(path),
        }

    def entry(self, address):
        return self._entries[address]

    def find(self, address):
        """The entry of an address, or None."""
        return self._entries.get(address)

    def index(self):
        """The index as Conduit reads it: version, files and missing, both sorted by address."""
        files = []
        missing = []
        for uri in sorted(self._entries):
            entry = self._entries[uri]
            if "topic" in entry:
                files.append({key: entry[key] for key in ("uri", "sha256", "bytes", "topic")})
            else:
                missing.append({key: entry[key] for key in ("uri", "reason", "bytes") if key in entry})
        return {"version": WIRE_VERSION, "files": files, "missing": missing}

    def index_text(self):
        return json.dumps(self.index(), ensure_ascii=False, separators=(",", ":"), sort_keys=True)

    def packages_not_found(self):
        return any(
            entry.get("reason") == "not_found" and entry["detail"].startswith("not found: no package")
            for entry in self._entries.values()
        )


def description_lines(catalog, topic, name, addresses):
    """What the helper prints for one description: its heading and a line a file."""
    heading = "Reading {}".format(topic) + (" ({})".format(safe(name)) if name else "")
    rows = []
    listed = set()

    def row(address, size, note):
        if address not in listed:
            listed.add(address)
            rows.append((address, size, note))

    for address in addresses:
        entry = catalog.find(address)
        if entry is None:
            continue
        if "topic" not in entry:
            row(address, None, entry["detail"])
            continue
        row(address, size_text(entry["bytes"]), None)
        for uri in entry.get("materials", ()):
            material = catalog.find(uri)
            if material is not None and "topic" in material:
                row(uri, size_text(material["bytes"]), None)
        for note in entry.get("material_notes", ()):
            row(sibling_address(address, note), None, "not served: no such .mtl file beside the OBJ")
    if not rows:
        return [heading, "  names no mesh files"]
    width = max(len(row[0]) for row in rows)
    sizes = max([len(row[1]) for row in rows if row[1]] or [0])
    lines = [heading]
    for address, size, note in rows:
        tail = size.rjust(sizes) if size else note
        lines.append("  {}  {}".format(safe(address).ljust(width), tail))
    return lines


def serving_line(index):
    """The line that sums up what is served, after every change."""
    files = index["files"]
    missing = len(index["missing"])
    if files:
        text = "Serving {} ({})".format(files_text(len(files)), size_text(sum(f["bytes"] for f in files)))
    else:
        text = "Serving no files"
    text += " on /conduit/meshes"
    if missing:
        text += ", {} not served".format(files_text(missing))
    elif not files:
        text += ": the descriptions name none"
    return text + ". Ctrl-C stops."


# ----- The node -----

class Server:
    """Follows the descriptions of the ROS 2 graph and publishes the index and the files.

    The node, the message types and the QoS are handed in, so this class is
    tested with stand-ins and imports nothing of ROS.
    """

    def __init__(self, node, string_type, mesh_file_type, qos, catalog, out, now=time.monotonic, running=None):
        self._node = node
        self._running = running or (lambda: True)
        self._trouble = None
        self._string_type = string_type
        self._mesh_file_type = mesh_file_type
        self._qos = qos
        self._catalog = catalog
        self._out = out
        self._now = now
        self._started = now()
        self._waiting_said = False
        self._subscriptions = {}
        self._texts = {}
        self._descriptions = {}
        self._changed = []
        self._files = {}
        self._index_text = None
        self._index = node.create_publisher(string_type, INDEX_TOPIC, qos)
        # An index with no file tells Conduit that the helper runs.
        self._publish_index()

    def tick(self):
        """Called every TICK_SECONDS: finds new descriptions and serves what changed."""
        self._safely(self._tick)

    def read(self, topic, text):
        """A description arrived. One that says what the last one said changes nothing."""
        self._safely(self._read, topic, text)

    def _safely(self, work, *arguments):
        """Runs a callback of the node. The helper runs on a robot and reads what the network sends:
        whatever goes wrong in one callback, it says so, once for the same words, and goes on."""
        try:
            work(*arguments)
        except Exception as error:
            if not self._running():
                return  # ROS is stopping under the callback: that is the end, not an error
            last = error.__traceback__
            while last.tb_next is not None:
                last = last.tb_next
            trouble = "{}: {}, line {}".format(type(error).__name__, error, last.tb_lineno)
            if trouble != self._trouble:
                self._trouble = trouble
                try:
                    self._out(
                        "Something went wrong and was skipped ({}). The helper keeps running; "
                        "what it serves may be out of date until a description changes.".format(safe(trouble)))
                except Exception:
                    pass  # not even the words can be printed: serving goes on

    def _tick(self):
        for name, types in self._node.get_topic_names_and_types():
            if name not in self._subscriptions and is_description_topic(name, types):
                self._subscriptions[name] = self._node.create_subscription(
                    self._string_type, name, lambda message, topic=name: self.read(topic, message.data), self._qos,
                )
        if self._changed:
            self._sync()
        elif not self._texts and not self._waiting_said and self._now() - self._started >= WAIT_NOTICE_SECONDS:
            self._waiting_said = True
            self._out("No robot_description on this ROS 2 graph yet. Waiting for one. Ctrl-C stops.")

    def _read(self, topic, text):
        if self._texts.get(topic) == text:
            return
        self._texts[topic] = text
        try:
            self._descriptions[topic] = read_description(text)
        except ValueError as error:
            self._descriptions[topic] = None
            self._out("Cannot read {}: {}.".format(topic, safe(str(error))))
        if topic not in self._changed:
            self._changed.append(topic)

    def _sync(self):
        changed, self._changed = sorted(self._changed), []
        addresses = []
        for topic in sorted(self._descriptions):
            addresses.extend((self._descriptions[topic] or ("", []))[1])
        start, stop = self._catalog.update(addresses)
        for topic in stop:
            self._node.destroy_publisher(self._files.pop(topic))
        while start:
            # One file at a time leaves the list, so that it is not held twice for long.
            topic, filename, data = start.pop()
            publisher = self._node.create_publisher(self._mesh_file_type, topic, self._qos)
            message = self._mesh_file_type()
            message.filename = filename
            # An array is taken as it is; a bytes value would be checked byte by byte.
            message.data = array.array("B", data)
            publisher.publish(message)
            self._files[topic] = publisher
        for topic in changed:
            if self._descriptions[topic] is not None:
                name, named = self._descriptions[topic]
                for line in description_lines(self._catalog, topic, name, named):
                    self._out(line)
        self._publish_index()
        self._out(serving_line(self._catalog.index()))
        if self._catalog.packages_not_found():
            self._out("A package that is not found: source the workspace that holds it, then start this again.")

    def _publish_index(self):
        text = self._catalog.index_text()
        if text != self._index_text:
            self._index_text = text
            message = self._string_type()
            message.data = text
            self._index.publish(message)


def ament_share(package):
    """A package's share directory in this ROS 2 environment, or None."""
    from ament_index_python.packages import get_package_share_directory
    try:
        return get_package_share_directory(package)
    except (LookupError, ValueError):
        return None


def no_ros_message(module, distro, setups):
    """What to say, in plain words, when Python cannot import a ROS 2 module."""
    if module != "rclpy" and distro:
        return (
            "This ROS 2 environment has no {0} for Python. Install it (on Ubuntu: "
            "sudo apt install ros-{1}-{2}) and run this again.".format(module, distro, module.replace("_", "-"))
        )
    setup = setups[0] if setups else "/opt/ros/<distro>/setup.bash"
    return (
        "ROS 2 is not set up in this shell: Python cannot import {}.\n"
        "Run:  source {}   and the robot's own workspace, then run this again.".format(module, setup)
    )


def serve(argv):
    """Runs the node until it is stopped. Returns the exit status."""
    try:
        import rclpy
        from rclpy.clock import Clock, ClockType
        from rclpy.executors import ExternalShutdownException
        from rclpy.parameter import Parameter
        from rclpy.qos import DurabilityPolicy, QoSProfile, ReliabilityPolicy
        from std_msgs.msg import String
        from visualization_msgs.msg import MeshFile
        import ament_index_python.packages  # noqa: F401  (ament_share needs it later)
    except ImportError as error:
        module = (getattr(error, "name", None) or "rclpy").split(".")[0]
        setups = sorted(glob.glob("/opt/ros/*/setup.bash"))
        print(no_ros_message(module, os.environ.get("ROS_DISTRO", ""), setups), file=sys.stderr)
        return 1

    rclpy.init(args=argv)
    # The helper takes no requests: a node without the services a node has by default
    # (the override is for Jazzy and later, and means nothing to Humble).
    node = rclpy.create_node(
        NODE_NAME, start_parameter_services=False, enable_rosout=False,
        parameter_overrides=[Parameter("start_type_description_service", Parameter.Type.BOOL, False)],
    )
    # Latched: a Conduit that connects later still gets the index and the files.
    qos = QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL, reliability=ReliabilityPolicy.RELIABLE)
    server = Server(node, String, MeshFile, qos, Catalog(ament_share), say, running=rclpy.ok)
    # A steady clock, so that simulation time does not stop the search.
    node.create_timer(TICK_SECONDS, server.tick, clock=Clock(clock_type=ClockType.STEADY_TIME))
    try:
        rclpy.spin(node)
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    except Exception:
        # A stop that arrives while rclpy prepares its next wait shows as an error of rcl.
        if rclpy.ok():
            raise
    finally:
        # Under ros2 launch a Ctrl-C arrives twice, from the terminal and from launch.
        # The second one must not break the way out.
        try:
            signal.signal(signal.SIGINT, signal.SIG_IGN)
            node.destroy_node()
            rclpy.try_shutdown()
        except KeyboardInterrupt:
            pass
    return 0


def options(argv):
    """The arguments that are this script's own: those of ROS (--ros-args … --) are left to rclpy."""
    own = []
    ros = False
    for argument in argv:
        if argument == "--ros-args":
            ros = True
        elif ros and argument == "--":
            ros = False
        elif not ros:
            own.append(argument)
    return own


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    for argument in options(argv):
        if argument in ("-h", "--help"):
            print(USAGE, end="")
            return 0
        print("Unknown option: {}\n".format(safe(argument)), file=sys.stderr)
        print(USAGE, end="", file=sys.stderr)
        return 2
    return serve(argv)


if __name__ == "__main__":
    sys.exit(main())
