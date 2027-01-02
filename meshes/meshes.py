#!/usr/bin/env python3
"""Conduit's helper on the robot: shows its real shape, and tells Conduit what its types are.

    curl -fsSL https://conduit.direct/meshes.py | python3 -

Site: https://conduit.direct/robot-shape/

Run it on the robot, in a shell that has the robot's ROS 2 environment. It
reads every robot_description on the ROS 2 graph, finds the mesh files they
name on this computer's disk and publishes them, latched, for Conduit to fetch:

    /conduit/meshes/index      std_msgs/msg/String: a JSON list of the files
    /conduit/meshes/f/h<hash>  visualization_msgs/msg/MeshFile: one topic a file

It also reads the definitions (.msg, .srv) of the types on the graph out of the
packages installed here, for a Conduit that was not built with them. From Jazzy
on a robot's nodes describe their types themselves; on Humble nothing else does:

    /conduit/types             std_msgs/msg/String: a JSON list of the definitions

It takes no requests and writes nothing. Besides the definitions it publishes
only files that a description names, of those only .stl, .obj, .dae and .mtl
files, and what such a mesh file names itself: an OBJ's material files, and the
pictures (.jpg, .png, …) that lie on a mesh, out of the mesh's own package. A
description is a topic that any device on the ROS 2 network can publish, so
every device there can get any file of these four kinds that the helper's user
can read, and the pictures of those meshes: run it on a network you trust.
Of a type's package it publishes the type's .msg or .srv file and nothing else.

Needs Python 3.6 or later and ROS 2 Humble or later (rclpy, ament_index_python,
std_msgs, visualization_msgs), nothing else. Everything of ROS is imported in
serve(), so the rest of this file runs, and is tested, without ROS.
"""
import sys

# This file imports nothing that lies beside it, and Python would look beside it first:
# "python3 -" puts the folder the shell stands in at the head of the search path, and
# "python3 FILE" the file's folder. A json.py or a signal.py there would run in place of the
# standard module. So that folder leaves the path before anything else is imported. With -I
# or -P Python has put no such folder there.
_OWN_FOLDER_FIRST = __name__ == "__main__" and bool(sys.path) and not (
    sys.flags.isolated or getattr(sys.flags, "safe_path", False))
if _OWN_FOLDER_FIRST and sys.path[0] == "":
    del sys.path[0]
    _OWN_FOLDER_FIRST = False

# The helper writes nothing to the robot's disk. Python would leave compiled copies beside the
# modules it imports, where the folder can be written: the packages of the robot's own workspace.
sys.dont_write_bytecode = True

import os  # noqa: E402  (the interpreter has loaded it already)

if _OWN_FOLDER_FIRST and os.path.realpath(sys.path[0]) == os.path.dirname(os.path.realpath(sys.argv[0])):
    del sys.path[0]

import array  # noqa: E402
import glob  # noqa: E402
import hashlib  # noqa: E402
import json  # noqa: E402
import re  # noqa: E402
import signal  # noqa: E402
import stat  # noqa: E402
import time  # noqa: E402
from urllib.parse import unquote  # noqa: E402
from xml.parsers import expat  # noqa: E402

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
# The pictures that lie on a mesh: sent for a mesh file that names them, never for a description.
PICTURE_SUFFIXES = (".jpg", ".jpeg", ".png", ".bmp", ".tga", ".tif", ".tiff")
# How many pictures one mesh can have, and how many the whole index names: a name and an address
# are 1,024 bytes at most each, and Conduit reads an index of up to 4 MiB.
MAX_PICTURES = 64
MAX_INDEX_PICTURES = 256
# How deep the elements of a Collada file may be nested. Its scene is a tree of nodes.
MAX_COLLADA_DEPTH = 1000
TYPES_TOPIC = "/conduit/types"
# The longest definition that is read, in bytes, and how much the list of them holds: a robot with
# some hundred types has 100 kB of them, and Conduit reads a list of up to 4 MiB.
MAX_DEFINITION_BYTES = 256000
MAX_TYPES = 2048
MAX_TYPES_BYTES = 4000000
# The white space that is no part of an address when it stands at one of its two ends: the
# characters that Conduit removes there (Foundation's whitespacesAndNewlines). The two must cut
# alike, or an address would be one text in the index and another in the app. str.strip() with no
# argument does not cut alike: it takes U+001C to U+001F too and leaves U+200B.
ADDRESS_SPACE = (
    "\t\n\x0b\x0c\r \x85\xa0\u1680"
    "\u2000\u2001\u2002\u2003\u2004\u2005\u2006\u2007\u2008\u2009\u200a\u200b"
    "\u2028\u2029\u202f\u205f\u3000"
)
# The longest address that is served, in UTF-8 bytes, and how many addresses the
# index holds, served or not. Conduit reads an index of up to 4 MiB.
MAX_ADDRESS_BYTES = 1024
MAX_INDEX_ENTRIES = 1024
# How many descriptions are followed at once.
MAX_DESCRIPTIONS = 256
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
# How many different names of elements and attributes a description may have, and how long one
# tag, comment or text of it may be, in UTF-8 bytes. The parser keeps every name it has met and
# all the attributes of a tag at once, each in far more memory than its text takes; a robot's
# URDF has some hundred names and tags of a line or two.
MAX_DESCRIPTION_NAMES = 10000
MAX_DESCRIPTION_PIECE = 1000000

# rcl's option that keeps a ROS 2 process from opening a log file (Foxy and later).
NO_LOG_FILE = ["--ros-args", "--disable-external-lib-logs", "--"]

USAGE = """\
Usage: meshes.py
  (or: curl -fsSL https://conduit.direct/meshes.py | python3 -)

Shows a robot's real shape in Conduit. Run it on the robot, in a shell that has
the robot's ROS 2 environment (Humble or later). It reads every
robot_description on the ROS 2 graph, finds the mesh files they name on this
computer's disk and publishes them, latched, on /conduit/meshes for Conduit to
fetch. It also publishes the definitions of the message and service types on
the graph on /conduit/types, so that Conduit can read types it was not built
with. It runs until it is stopped, takes no requests and writes nothing.

Besides the definitions it publishes only files that a description names, of
those only .stl, .obj, .dae and .mtl files of at most 64 MB, and the pictures
that such a mesh names in its own package. Every device on the ROS 2 network can
read what it publishes, and can publish a description: so every device there can
get any file of these four kinds that you can read on this computer, with its
pictures. Run it only on a network you trust with that.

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


def addresses_text(count, one, many):
    """A count of addresses and what is said of them: "1 address is …", "3 addresses are …"."""
    return "1 address {}".format(one) if count == 1 else "{:,} addresses {}".format(count, many)


def problem(reason, detail, size=None):
    """Why an address is not served: the index's reason and the words printed."""
    result = {"reason": reason, "detail": detail}
    if size is not None:
        result["bytes"] = size
    return result


NO_MESH = "not served: not an .stl, .obj, .dae or .mtl file"
NOT_PUBLISHED = "not served: it could not be published"
NO_PICTURE = "not served: not a .jpg, .png, .bmp, .tga or .tif picture"
PICTURE_OUTSIDE = "not served: the mesh names a picture outside its own package"


# ----- Descriptions -----

def is_description_topic(name, types):
    """A topic that carries a robot's description: std_msgs/String, last token robot_description."""
    return name.rsplit("/", 1)[-1] == DESCRIPTION_NAME and STRING_TYPE in types


_DESCRIPTION_STEP = 65536


def read_description(text):
    """A URDF's robot name and the mesh addresses of its visuals and collisions.

    The addresses are in the order they first appear, each once, and without
    the white space at their two ends (ADDRESS_SPACE). Nothing else of an
    address is changed, and that text is the address from here on: what is
    resolved, counted, sorted, printed and listed in the index, and what
    Conduit asks for. A description comes from the network: one that cannot be
    read raises ValueError with the reason in plain words, and nothing of it is
    used.

    It is read as a stream: no tree is built, a namespace is not spelled out
    into every name, and a document type, which is where entities and default
    attribute values are declared, is refused. What the parser keeps is
    bounded too: the depth, the number of different names and the length of
    one tag. So reading a description takes some tens of megabytes over its
    text at most, whatever the text says.
    """
    if len(text) > MAX_DESCRIPTION_CHARS:
        raise ValueError("it is too long: {} characters (a description can have {} at most)".format(
            len(text), MAX_DESCRIPTION_CHARS))
    names = []  # the names of the open elements, from the root down to a mesh's level
    root = []  # the root element's name and its name attribute
    addresses = []
    seen = set()
    known = set()  # the different names of elements and attributes
    depth = 0
    pieces = 0  # the tags, comments and instructions that the parser has gone through

    def start(tag, attributes):
        nonlocal depth, pieces
        pieces += 1
        if len(attributes) <= MAX_DESCRIPTION_NAMES:
            known.add(tag)
            known.update(attributes)
        if len(attributes) > MAX_DESCRIPTION_NAMES or len(known) > MAX_DESCRIPTION_NAMES:
            raise ValueError("it has more than {:,} different names of elements and attributes".format(
                MAX_DESCRIPTION_NAMES))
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
            address = (attributes.get("filename") or "").strip(ADDRESS_SPACE)
            if address and address not in seen:
                seen.add(address)
                addresses.append(address)

    def end(_):
        nonlocal depth, pieces
        pieces += 1
        depth -= 1

    def other(*_):
        nonlocal pieces
        pieces += 1

    def doctype(*_):
        raise ValueError("it has a document type (<!DOCTYPE …>), which the helper does not read")

    parser = expat.ParserCreate()
    parser.StartElementHandler = start
    parser.EndElementHandler = end
    parser.CommentHandler = other
    parser.ProcessingInstructionHandler = other
    parser.StartDoctypeDeclHandler = doctype
    try:
        # The text goes in step by step, so that a tag without end is refused before the parser
        # has all of it: it holds a tag until the tag is whole, and then every attribute of it
        # at once. While nothing gets through, one tag, comment or text is growing. A text and
        # the tag after it can each have the limit, and a parser may wait for twice the bytes
        # of a tag before it looks at it again: so three times the limit is where it ends, and
        # a step more, which is up to four bytes a character.
        fed = last = 0
        for begin in range(0, len(text), _DESCRIPTION_STEP):
            step = text[begin:begin + _DESCRIPTION_STEP]
            before = pieces
            parser.Parse(step, False)
            if pieces != before:
                last = fed
            fed += len(step.encode("utf-8", "surrogatepass"))
            if fed - last > 3 * MAX_DESCRIPTION_PIECE + 4 * _DESCRIPTION_STEP:
                raise ValueError("one of its tags, comments or texts is longer than {:,} bytes".format(
                    MAX_DESCRIPTION_PIECE))
        parser.Parse("", True)
    except expat.ExpatError as error:
        raise ValueError("it is not XML ({})".format(error))
    if root[0] != "robot":
        raise ValueError("its root element is not <robot>")
    return root[1], addresses


def fingerprint(text):
    """What is kept of a description to know it again: not its text, which can be megabytes."""
    if len(text) > MAX_DESCRIPTION_CHARS:
        return len(text)  # it is not read: its length is all that is looked at
    return hashlib.sha256(text.encode("utf-8", "surrogatepass")).digest()


# ----- Addresses and files -----

def too_long(address):
    """An address of more than MAX_ADDRESS_BYTES UTF-8 bytes: it is served nowhere and listed nowhere."""
    return len(address) > MAX_ADDRESS_BYTES or len(address.encode("utf-8", "surrogatepass")) > MAX_ADDRESS_BYTES


def kept_addresses(addresses):
    """What is kept of the addresses a description names: (kept, too long, more).

    Kept are the addresses that are not too long, and of more than the index
    holds the first MAX_INDEX_ENTRIES in the order of their text, which is the
    order the index is filled in; they stay in the order the description names
    them. The two numbers count the addresses that are too long and those that
    are more than the index holds.
    """
    fit = [address for address in addresses if not too_long(address)]
    kept = fit
    if len(fit) > MAX_INDEX_ENTRIES:
        first = set(sorted(fit)[:MAX_INDEX_ENTRIES])
        kept = [address for address in fit if address in first]
    return kept, len(addresses) - len(fit), len(fit) - len(kept)


_PACKAGE_NAME = re.compile(r"^[A-Za-z0-9_.+-]+$")


def resolve(address, share_of):
    """Where an address points on this computer's disk: (path, None) or (None, problem).

    share_of(package) gives a package's share directory, or None. Only
    package://, file:// and absolute paths are read, and only names that end
    like a mesh file: an address is input from the network, and this rule and
    the same rule on the real file (load) are what keeps other files unread.

    The address is taken as it is: read_description has removed the white
    space at its two ends, and one place does that.
    """
    package = None
    if address.startswith("package://"):
        package, _, rest = address[len("package://"):].partition("/")
        # Below the package's folder: a second slash does not make the path absolute.
        path = unquote(rest).lstrip("/")
        if not package or not path:
            return None, problem("unsupported", "not served: no file in this address")
    elif address.startswith("file://"):
        rest = address[len("file://"):]
        if rest.lower().startswith("localhost/"):
            rest = rest[len("localhost"):]
        if not rest.startswith("/"):
            return None, problem("unsupported", "not served: a file:// address must be an absolute path")
        path = unquote(rest)
    elif address.startswith("/"):
        path = address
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


def _cannot_be_read(error):
    reason = error.strerror if isinstance(error, OSError) and error.strerror else "bad name"
    return problem("not_found", "cannot be read ({})".format(reason))


def real_file(path, suffixes=MESH_SUFFIXES):
    """The file a path leads to, through every link: (real path, None) or (None, problem).

    The real file must be a file and must end like one of its kind too.
    """
    try:
        real = os.path.realpath(path)
        if not os.path.isfile(real):
            return None, problem("not_found", "not found on this computer")
    except (OSError, ValueError) as error:
        return None, _cannot_be_read(error)
    if not real.lower().endswith(suffixes):
        kind = "picture" if suffixes is PICTURE_SUFFIXES else "mesh"
        return None, problem("unsupported", "not served: it links to a file that is no " + kind)
    return real, None


def read_file(real, limit=MAX_FILE_BYTES):
    """The bytes of a real file (real_file): (data, None) or (None, problem).

    It must be a plain file and must not be larger than the limit.
    """
    try:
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
        return None, _cannot_be_read(error)
    if count > limit:  # it grew while it was read
        return None, too_large(count, limit)
    return b"".join(chunks), None


def load(path, limit=MAX_FILE_BYTES, suffixes=MESH_SUFFIXES):
    """A file's bytes, or the problem that keeps it from being served: (data, None) or (None, problem).

    The file a link leads to must end like a mesh file too, must be a plain
    file and must not be larger than the limit.
    """
    real, trouble = real_file(path, suffixes)
    if trouble is not None:
        return None, trouble
    return read_file(real, limit)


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
        if too_long(line):
            continue  # no file has such a name, and its address could not be listed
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


# ----- Pictures -----

def _tidy(name):
    """A picture's name as Conduit looks it up: with / between the folders and no ./ before them."""
    name = name.strip(" \t\r\n").replace("\\", "/")
    while name.startswith("./"):
        name = name[2:]
    return name


_PERCENT = re.compile(br"%([0-9A-Fa-f]{2})(?=.)", re.DOTALL)


def _collada_name(text):
    """The file an <init_from> names, as the library that Conduit reads meshes with decodes it."""
    name = text.strip(" \t\r\n")
    if name.startswith("file://"):
        name = name[len("file://"):]
    name = _PERCENT.sub(lambda match: bytes((int(match.group(1), 16),)), name.encode("utf-8", "surrogatepass"))
    try:
        return _tidy(name.decode("utf-8"))
    except UnicodeDecodeError:
        return ""


def collada_pictures(data):
    """The names of the pictures that a Collada file's materials have as their colour, each once.

    A material's effect says <diffuse><texture texture="…"/>: that is a
    parameter of the effect, which leads over others to an image of the file.
    Other pictures, such as normal maps, are not named here: Conduit does not
    draw them. A file that cannot be read has none.
    """
    names = []  # of the open elements
    images = {}  # an image's id: its file's name
    effects = []  # (the parameters of an effect and what they lead to, what its colours name)
    sid = [""]  # of the parameter that is read
    image = [""]
    words = []

    def start(tag, attributes):
        name = tag.rsplit(":", 1)[-1]
        parent = names[-1] if names else ""
        names.append(name)
        if len(names) > MAX_COLLADA_DEPTH:
            raise ValueError("nested too deep")
        if name == "image":
            image[0] = attributes.get("id", "")
        elif name == "effect":
            effects.append(({}, []))
        elif name == "newparam":
            sid[0] = attributes.get("sid", "")
        elif name == "texture" and parent == "diffuse" and effects:
            effects[-1][1].append(attributes.get("texture", ""))
        elif name == "instance_image" and parent == "sampler2D" and effects:  # Collada 1.5
            effects[-1][0][sid[0]] = attributes.get("url", "").lstrip("#")
        elif (name, parent) in _COLLADA_TEXTS:
            del words[:]
            parser.CharacterDataHandler = words.append

    def end(_):
        name = names.pop()
        where = _COLLADA_TEXTS.get((name, names[-1] if names else ""))
        if where is None:
            return
        parser.CharacterDataHandler = None
        text = "".join(words)
        if where == "image":
            if text.strip():
                images[image[0]] = _collada_name(text)
        elif effects:
            effects[-1][0][sid[0]] = text.strip()

    def doctype(*_):
        raise ValueError("a document type")

    parser = expat.ParserCreate()
    parser.StartElementHandler = start
    parser.EndElementHandler = end
    parser.StartDoctypeDeclHandler = doctype
    try:
        parser.Parse(data, True)
    except (expat.ExpatError, ValueError):
        return []
    found = []
    for parameters, colours in effects:
        for name in colours:
            for _ in range(len(parameters)):
                name = parameters.get(name, name)
            picture = images.get(name, "")
            if picture and picture not in found:
                found.append(picture)
    return found


# The elements whose text is read, each with the element around it, and what the text names.
_COLLADA_TEXTS = {
    ("init_from", "image"): "image",
    ("ref", "init_from"): "image",  # Collada 1.5
    ("init_from", "surface"): "parameter",
    ("source", "sampler2D"): "parameter",
}
_MAP_KD = re.compile(br"^[ \t]*map_Kd[ \t]+([^\r\n]+)", re.MULTILINE | re.IGNORECASE)
# What may stand before the file's name in such a line, and how many words each takes with it.
_MAP_OPTIONS = {
    "-blendu": 1, "-blendv": 1, "-boost": 1, "-texres": 1, "-clamp": 1, "-bm": 1, "-imfchan": 1, "-type": 1,
    "-mm": 2, "-o": 3, "-s": 3, "-t": 3,
}


def material_pictures(mtl):
    """The names of the pictures that a material file's map_Kd lines give, as written, each once."""
    found = []
    for match in _MAP_KD.finditer(mtl):
        try:
            rest = match.group(1).decode("utf-8").strip()
        except UnicodeDecodeError:
            continue
        while rest.startswith("-"):
            count = 1 + _MAP_OPTIONS.get(rest.split(None, 1)[0].lower(), 0)
            rest = "".join(rest.split(None, count)[count:])
        if rest and rest not in found:
            found.append(rest)
    return found


def package_folder(mesh_path):
    """The folder that the pictures of a mesh may lie in: its package's (package.xml), or the mesh's own."""
    own = folder = os.path.dirname(mesh_path)
    while not os.path.isfile(os.path.join(folder, "package.xml")):
        above = os.path.dirname(folder)
        if above == folder:
            return own
        folder = above
    return folder


def picture_path(mesh_path, name):
    """The file a mesh's picture name means: (path, None) or (None, problem).

    It is named from the mesh's folder, with or without "..", never leaves the
    mesh's package, and ends like a picture.
    """
    if not name.lower().endswith(PICTURE_SUFFIXES) or any(c < " " or c == "\x7f" for c in name):
        return None, problem("unsupported", NO_PICTURE)
    path = os.path.normpath(os.path.join(os.path.dirname(mesh_path), name))
    root = os.path.normpath(package_folder(mesh_path))
    if name.startswith("/") or not path.startswith(root.rstrip("/") + "/"):
        return None, problem("unsupported", PICTURE_OUTSIDE)
    return path, None


def picture_address(address, name):
    """A picture's address: its mesh's, with the way from the mesh to the picture."""
    folder = address[:address.rfind("/")]
    steps = os.path.normpath(name).split("/")
    while steps[0] == "..":
        folder = folder[:folder.rfind("/")]
        del steps[0]
    return folder + "/" + "/".join(steps)


def file_topic(sha256):
    return FILE_TOPIC_PREFIX + sha256[:16]


# ----- What is served -----

class Catalog:
    """An entry for every address the descriptions name, for the material files of their OBJs and
    for the pictures of their meshes.

    A served entry has uri, sha256, bytes, topic, filename and real (the file's
    real path); one that is not served has uri, reason, detail and, when it is
    too large, bytes. The bytes of a file are handed out once, with the topic to
    start (update), and are not kept here: the publisher of a latched topic
    holds them.
    """

    def __init__(self, share_of, limit=MAX_FILE_BYTES, room=MAX_INDEX_ENTRIES):
        self._share_of = share_of
        self._limit = limit
        self._room = room
        self._entries = {}
        self._topics = set()
        self._real = {}

    def update(self, addresses):
        """Makes the catalog hold these addresses, reading the files that are new.

        The addresses are taken in the order of their text, each once, while
        the index has room: an address with the material files of its OBJ that
        finds none is left out, and so is an address that is too long. The
        pictures come after all of them, so that no mesh is left out for a
        picture. A file is read once, however many addresses lead to it.

        Returns the file topics to start, as (topic, filename, data), and the
        topics to stop, both sorted by topic.
        """
        entries = {}
        read = {}
        pictures = {}  # the entries of the pictures that are looked up now
        real = dict(self._real)
        for address in sorted(set(addresses)):
            if address in entries or too_long(address):
                continue  # an OBJ brought it as its material file, or it is listed nowhere
            if len(entries) >= self._room:
                break
            found = self._entries.get(address)
            if found is not None and (found.get("is_picture") or any(
                    uri not in self._entries
                    for uri in found.get("materials", []) + list(found.get("pictures", {}).values()))):
                # A material file or a picture of this mesh was forgotten (keep) or had no room: it is
                # looked up again. A picture is never sent because a description names it.
                found = None
            fresh = [] if found else self._read(address, real)
            if found is None:
                found = fresh[0][0]
            group = {address: found}
            for uri in found.get("materials", ()):
                # An address has one entry. Where a description also names an OBJ's material
                # address by itself and that file is not there, the file beside the OBJ is it.
                material = entries.get(uri) or self._entries.get(uri)
                if material is None or "topic" not in material:
                    material = next((entry for entry, _ in fresh if entry["uri"] == uri), material)
                if material is not None:
                    group[uri] = material
            if len(entries) + sum(1 for uri in group if uri not in entries) > self._room:
                continue  # no room for the OBJ with its material files: a smaller one may still fit
            entries.update(group)
            for entry, data in fresh:
                if entry.get("is_picture"):
                    pictures.setdefault(entry["uri"], entry)
                if data is not None:
                    read.setdefault(entry["topic"], (entry["filename"], data))
        for address in sorted(entries):
            for uri in sorted(entries[address].get("pictures", {}).values()):
                picture = pictures.get(uri) or self._entries.get(uri)
                if picture is None or "topic" in entries.get(uri, {}):
                    continue
                if uri in entries or len(entries) < self._room:
                    entries[uri] = picture
        # The topics follow the entries: a file that was read and is no entry starts no topic.
        used = {entry["topic"] for entry in entries.values() if "topic" in entry}
        # Built before anything is kept: whatever goes wrong up to here leaves the catalog as it was.
        start = [(topic,) + read[topic] for topic in sorted(used - self._topics)]
        stop = sorted(self._topics - used)
        self._entries = entries
        self._topics = used
        held = {entry["real"] for entry in entries.values() if "real" in entry}
        self._real = {where: facts for where, facts in real.items() if where in held}
        return start, stop

    def keep(self, running):
        """Makes the catalog hold only files that are published: `running` are the file topics that are.

        The server calls it when a topic that update() named did not start or
        stop. A file without its topic is forgotten: the index does not name
        it, and the next update() reads it again. Returns the addresses that
        are forgotten, sorted.
        """
        lost = sorted(
            uri for uri, entry in self._entries.items() if "topic" in entry and entry["topic"] not in running)
        for uri in lost:
            del self._entries[uri]
        self._topics = set(running)
        self._real = {
            where: facts for where, facts in self._real.items() if file_topic(facts["sha256"]) in running}
        return lost

    def _read(self, address, real):
        """The entries of an address, of an OBJ's material files and of a mesh's pictures, each with
        its bytes: [(entry, data)].

        `real` holds what is known of the files read so far, by real path. A
        file that is in it is not read again, and its entry comes without bytes:
        its topic runs already or starts with the bytes of the first reading.
        """
        path, trouble = resolve(address, self._share_of)
        entry, data = None, None
        if trouble is None:
            entry, data, trouble = self._file(address, path, MESH_SUFFIXES, real)
        if trouble is not None:
            return [(dict(trouble, uri=address), None)]
        result = [(entry, data)]
        pictures = []
        if path.lower().endswith(".dae"):
            pictures = self._named(entry["real"], data, real, collada_pictures)
        if path.lower().endswith(".obj"):
            entry["materials"] = []
            entry["material_notes"] = []
            for candidates in self._named(entry["real"], data, real, material_names):
                served = False
                for name in candidates:
                    uri = sibling_address(address, name)
                    material = None if too_long(uri) else material_path(path, name)
                    found, content, trouble = (
                        self._file(uri, material, (".mtl",), real) if material else (None, None, True))
                    if trouble is None and uri not in entry["materials"] and uri != address:
                        entry["materials"].append(uri)
                        result.append((found, content))
                        # Conduit's names begin with the material file's folder, as the OBJ writes it.
                        folder = name[:name.rfind("/") + 1]
                        pictures += [_tidy(folder + picture) for picture in self._named(
                            found["real"], content, real, material_pictures)]
                    served = served or trouble is None
                    if served and name == candidates[0]:
                        break  # the whole line is one file's name: its words are not files
                if not served:
                    entry["material_notes"].append(candidates[0])
        return result + self._pictures(entry, path, sorted(set(pictures)), real)

    def _pictures(self, entry, path, names, real):
        """The entries of the pictures that the mesh at a path names, each with its bytes.

        Notes in the mesh's entry which name has which address ("pictures"), and why the others
        are not served ("picture_notes").
        """
        result = []
        if not names:
            return result
        entry["pictures"] = {}
        entry["picture_notes"] = []
        for name in names[:MAX_PICTURES]:
            where, trouble = picture_path(path, name)
            uri = None if trouble else picture_address(entry["uri"], name)
            if uri is not None and (too_long(uri) or too_long(name)):
                trouble = problem("unsupported", "not served: its address is too long")
            if trouble is None:
                found, data, trouble = self._file(uri, where, PICTURE_SUFFIXES, real)
            if trouble is None:
                found["is_picture"] = True
                entry["pictures"][name] = uri
                result.append((found, data))
            else:
                entry["picture_notes"].append((name, trouble["detail"]))
        for name in names[MAX_PICTURES:MAX_PICTURES + 1]:  # one line for all of them
            entry["picture_notes"].append((name, "left out, with all after it: a mesh can have {} pictures".format(
                MAX_PICTURES)))
        return result

    def _file(self, address, path, suffixes, real):
        """A served entry for the file at a path: (entry, data, None) or (None, None, problem).

        The bytes come with it only when this call read the file.
        """
        where, trouble = real_file(path, suffixes)
        if trouble is not None:
            return None, None, trouble
        data = None
        if where not in real:
            data, trouble = read_file(where, self._limit)
            if trouble is not None:
                return None, None, trouble
            real[where] = {"sha256": hashlib.sha256(data).hexdigest(), "bytes": len(data)}
        facts = real[where]
        entry = {
            "uri": address, "sha256": facts["sha256"], "bytes": facts["bytes"],
            "topic": file_topic(facts["sha256"]), "filename": os.path.basename(path), "real": where,
        }
        return entry, data, None

    def _named(self, where, data, real, names_in):
        """What the file at a real path names, read out of its bytes once: `names_in` them."""
        facts = real[where]
        if names_in not in facts:
            if data is None:
                # The file was read under a name of another kind: once more, for what it names.
                data = read_file(where, self._limit)[0] or b""
            facts[names_in] = names_in(data)
        return facts[names_in]

    def entry(self, address):
        return self._entries[address]

    def find(self, address):
        """The entry of an address, or None."""
        return self._entries.get(address)

    def index(self):
        """The index as Conduit reads it: version, files and missing, both sorted by address.

        A mesh with pictures has their addresses by the names it uses ("pictures").
        """
        files = []
        missing = []
        named = 0
        for uri in sorted(self._entries):
            entry = self._entries[uri]
            if "topic" in entry:
                files.append({key: entry[key] for key in ("uri", "sha256", "bytes", "topic")})
                pictures = {
                    name: picture for name, picture in entry.get("pictures", {}).items()
                    if "topic" in self._entries.get(picture, {})}
                if pictures and named + len(pictures) <= MAX_INDEX_PICTURES:
                    files[-1]["pictures"] = pictures
                    named += len(pictures)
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


def description_lines(catalog, topic, name, addresses, long=0, more=0, lost=()):
    """What the helper prints for one description: its heading and a line a file.

    `addresses` are those kept of it (kept_addresses), `long` and `more` count
    the ones that are too long and the ones that are more than the index holds,
    and `lost` are the addresses whose files could not be published.
    """
    shown = name if len(name) <= 80 else name[:80] + "..."
    heading = "Reading {}".format(topic) + (" ({})".format(safe(shown)) if name else "")
    rows = []
    listed = set()

    def row(address, size, note):
        if address not in listed:
            listed.add(address)
            rows.append((address, size, note))

    for address in addresses:
        entry = catalog.find(address)
        if entry is None:
            if address in lost:
                row(address, None, NOT_PUBLISHED)
            else:
                more += 1  # the index had no room for it
            continue
        if "topic" not in entry:
            row(address, None, entry["detail"])
            continue
        row(address, size_text(entry["bytes"]), None)
        for uri in entry.get("materials", ()):
            material = catalog.find(uri)
            if material is not None and "topic" in material:
                row(uri, size_text(material["bytes"]), None)
            elif uri in lost:
                row(uri, None, NOT_PUBLISHED)
        for note in entry.get("material_notes", ()):
            row(sibling_address(address, note), None, "not served: no such .mtl file beside the OBJ")
        for uri in sorted(set(entry.get("pictures", {}).values())):
            picture = catalog.find(uri)
            if picture is not None and "topic" in picture:
                row(uri, size_text(picture["bytes"]), None)
            else:
                row(uri, None, NOT_PUBLISHED if uri in lost else "left out: the index has no room for it")
        for note, detail in entry.get("picture_notes", ()):
            row(sibling_address(address, note), None, detail)
    lines = [heading]
    if rows:
        width = max(len(row[0]) for row in rows)
        sizes = max([len(row[1]) for row in rows if row[1]] or [0])
        for address, size, note in rows:
            tail = size.rjust(sizes) if size else note
            lines.append("  {}  {}".format(safe(address).ljust(width), tail))
    if long:
        lines.append("  {}".format(addresses_text(
            long, "is longer than {:,} bytes and is not served".format(MAX_ADDRESS_BYTES),
            "are longer than {:,} bytes and are not served".format(MAX_ADDRESS_BYTES))))
    if more:
        room = "the index holds {:,} at most".format(MAX_INDEX_ENTRIES)
        lines.append("  {}".format(addresses_text(more, "is left out: " + room, "are left out: " + room)))
    if len(lines) == 1:
        lines.append("  names no mesh files")
    return lines


STOPS = " Ctrl-C stops."


def serving_line(index, end=STOPS):
    """The line that sums up the files that are served, after every change."""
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
    return text + "." + end


# ----- Types -----

_TYPE_NAME = re.compile(r"^([A-Za-z][A-Za-z0-9_]*)/(msg|srv)/([A-Za-z][A-Za-z0-9_]*)\Z")
_PRIMITIVES = frozenset((
    "bool", "byte", "char", "float32", "float64", "int8", "uint8", "int16", "uint16", "int32", "uint32",
    "int64", "uint64", "string", "wstring",
))


def definition_path(name, share_of):
    """The file that defines a type, `package/msg/Name`: (path, package) or None.

    A type's name is input from the network. Its three parts are names and
    nothing else, so the path stays inside the folder of the package's msg or
    srv files.
    """
    match = _TYPE_NAME.match(name)
    share = share_of(match.group(1)) if match else None
    if share is None:
        return None
    package, kind, short = match.groups()
    return os.path.join(share, kind, short + "." + kind), package


def nested_types(text, package):
    """The message types that a definition's fields are of, as `package/msg/Name`, each once.

    A line of a definition starts with the type, also a constant's. The rules
    of the language are Conduit's to apply: a line that is no field names a type
    that no package has.
    """
    names = []
    for line in text.splitlines():
        words = line.split("#", 1)[0].split()
        if not words or words[0] == "---":
            continue
        short = re.split(r"[\[<]", words[0], maxsplit=1)[0]
        if short in _PRIMITIVES:
            continue
        name = "/msg/".join(short.split("/")) if "/" in short else "{}/msg/{}".format(package, short)
        if name not in names:
            names.append(name)
    return names


class Definitions:
    """The definitions of the types on the graph, each with those of every type inside it.

    A type is served when its own definition and all of those inside it are
    installed here; Conduit can read it only then. What was served stays, also
    when the last node that used it is gone.
    """

    def __init__(self, share_of, room=MAX_TYPES, limit=MAX_TYPES_BYTES):
        self._share_of = share_of
        self._room = room
        self._limit = limit
        self._texts = {}
        self._known = set()  # every name that was looked up, found or not
        self._size = len(self.text().encode("utf-8"))
        self.missing = []  # the names on the graph that are not served, in the order they came
        self.left_out = 0  # how many more there was no room for

    def update(self, names):
        """Looks up the names that are new."""
        for name in sorted(set(names) - self._known):
            if len(self._known) >= 4 * self._room:
                break  # the names are input from the network: no more than so many are kept
            self._known.add(name)
            if name.split("/")[1:2] not in (["msg"], ["srv"]):
                continue  # the type of an action's topic or service, whose definition is the action's
            found = self._closure(name)
            if found is None:
                self.missing.append(name)
                continue
            size = sum(self._entry_size(*item) for item in found.items())
            if len(self._texts) + len(found) > self._room or self._size + size > self._limit:
                self.left_out += 1
                continue
            self._texts.update(found)
            self._size += size

    def _closure(self, name):
        """The definitions of a type and of every type inside it that are not served yet, or None."""
        found = {}
        names = [name]
        while names:
            name = names.pop()
            if name in found or name in self._texts:
                continue
            where = definition_path(name, self._share_of)
            data = None
            if where is not None and len(found) < self._room:
                data = load(where[0], MAX_DEFINITION_BYTES, (".msg", ".srv"))[0]
            if data is None:
                return None
            found[name] = data.decode("utf-8", "replace")
            names.extend(nested_types(found[name], where[1]))
        return found

    @staticmethod
    def _entry_size(name, text):
        """What an entry adds to the list, with the comma after it."""
        return len(json.dumps({name: text}, ensure_ascii=False, separators=(",", ":")).encode("utf-8")) - 1

    def __len__(self):
        return len(self._texts)

    @property
    def size(self):
        """The list's size in bytes: the last entry has no comma after it."""
        return self._size - (1 if self._texts else 0)

    def text(self):
        """The list as Conduit reads it."""
        return json.dumps(
            {"version": WIRE_VERSION, "types": self._texts}, ensure_ascii=False, separators=(",", ":"),
            sort_keys=True)


def types_line(definitions):
    """The line that sums up the types that are served."""
    count = len(definitions)
    left_out = ", {:,} left out: the list is full".format(definitions.left_out) if definitions.left_out else ""
    return "Serving {} ({}) on {}{}.{}".format(
        "1 type" if count == 1 else "{:,} types".format(count), size_text(definitions.size), TYPES_TOPIC, left_out,
        STOPS)


def missing_types_line(names):
    """Which types on the graph are not installed here."""
    shown = ", ".join(safe(name[:80]) for name in names[:5])
    if len(names) > 5:
        shown += " and {:,} more".format(len(names) - 5)
    return "No definition here of {}: source the workspace that holds {}, then start this again.".format(
        shown, "it" if len(names) == 1 else "them")


# ----- The node -----

class Server:
    """Follows the descriptions of the ROS 2 graph and publishes the index and the files.

    The node, the message types and the QoS are handed in, so this class is
    tested with stand-ins and imports nothing of ROS.
    """

    def __init__(self, node, string_type, mesh_file_type, qos, catalog, definitions, out, now=time.monotonic,
                 running=None):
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
        self._full_said = False
        self._seen = {}
        self._descriptions = {}
        self._changed = []
        self._files = {}
        self._index_text = None
        self._definitions = definitions
        self._types = None  # the publisher of the definitions
        # How many definitions the last list had, how many the last words were of, and of how many
        # that are missing it was said.
        self._types_sent = None
        self._types_said = 0
        self._missing_said = 0
        self._index = node.create_publisher(string_type, INDEX_TOPIC, qos)
        # An index with no file tells Conduit that the helper runs.
        self._publish_index()

    def tick(self):
        """Called every TICK_SECONDS: finds new descriptions and types, and serves what changed."""
        self._safely(self._tick)
        self._safely(self._serve_types)

    def read(self, topic, text):
        """A description arrived. One that says what the last one said changes nothing."""
        self._safely(self._read, topic, text)

    def _say(self, line):
        """Prints a line. A terminal that is gone stops no serving: the words are for a reader."""
        try:
            self._out(line)
        except Exception:
            pass

    def _safely(self, work, *arguments):
        """Runs a piece of work and tells whether it was done. The helper runs on a robot and reads
        what the network sends: whatever goes wrong in a callback or with one file, it says so, once
        for the same words, and goes on."""
        try:
            work(*arguments)
            return True
        except Exception as error:
            if not self._running():
                return False  # ROS is stopping under the callback: that is the end, not an error
            last = error.__traceback__
            while last.tb_next is not None:
                last = last.tb_next
            trouble = "{}: {}, line {}".format(type(error).__name__, error, last.tb_lineno)
            if trouble != self._trouble:
                self._trouble = trouble
                self._say(
                    "Something went wrong and was skipped ({}). The helper keeps running; "
                    "what it serves may be out of date until a description changes.".format(safe(trouble)))
            return False

    def _tick(self):
        for name, types in self._node.get_topic_names_and_types():
            if name in self._subscriptions or not is_description_topic(name, types):
                continue
            if len(self._subscriptions) >= MAX_DESCRIPTIONS:
                if not self._full_said:
                    self._full_said = True
                    self._say("More than {} robot_description topics on this ROS 2 graph: the others are not read."
                              .format(MAX_DESCRIPTIONS))
                break
            self._subscriptions[name] = self._node.create_subscription(
                self._string_type, name, lambda message, topic=name: self.read(topic, message.data), self._qos,
            )
        if self._changed:
            self._sync()
        elif not self._seen and not self._waiting_said and self._now() - self._started >= WAIT_NOTICE_SECONDS:
            self._waiting_said = True
            self._say("No robot_description on this ROS 2 graph yet. Waiting for one. Ctrl-C stops.")

    def _read(self, topic, text):
        # Neither the text nor every address of it is kept: both can be megabytes, for each description.
        seen = fingerprint(text)
        if self._seen.get(topic) == seen:
            return
        self._seen[topic] = seen
        try:
            name, addresses = read_description(text)
            self._descriptions[topic] = (name,) + kept_addresses(addresses)
        except ValueError as error:
            self._descriptions[topic] = None
            self._say("Cannot read {}: {}.".format(topic, safe(str(error))))
        if topic not in self._changed:
            self._changed.append(topic)

    def _sync(self):
        changed, self._changed = sorted(self._changed), []
        addresses = []
        for topic in sorted(self._descriptions):
            addresses.extend((self._descriptions[topic] or ("", []))[1])
        # The catalog takes them in the order of their text, as far as the index has room.
        start, stop = self._catalog.update(addresses)
        whole = True
        for topic in stop:
            whole = self._safely(self._stop, topic) and whole
        while start:
            # One file at a time leaves the list, so that it is not held twice for long. A file that
            # cannot be published costs only itself: the others are still served.
            whole = self._safely(self._start, *start.pop()) and whole
        # The index names only what is published. The catalog forgets a file whose topic did not
        # start, and reads it again when a description changes.
        lost = set() if whole else set(self._catalog.keep(set(self._files)))
        # The index goes out before the words: it is what Conduit waits for.
        self._publish_index()
        for topic in changed:
            if self._descriptions[topic] is not None:
                for line in description_lines(self._catalog, topic, *self._descriptions[topic], lost=lost):
                    self._say(line)
        if len(self._definitions):
            self._types_said = len(self._definitions)
            self._say(serving_line(self._catalog.index(), end=""))
            self._say(types_line(self._definitions))
        else:
            self._say(serving_line(self._catalog.index()))
        if self._catalog.packages_not_found():
            self._say("A package that is not found: source the workspace that holds it, then start this again.")

    def _serve_types(self):
        """Publishes the definitions when there are more. The words wait for a look at the graph that
        finds no more: the nodes of a robot appear one after another."""
        graph = self._node.get_topic_names_and_types() + self._node.get_service_names_and_types()
        # A name with an underscore first is hidden in ROS 2: Conduit does not list it either.
        self._definitions.update(
            kind for name, types in graph if not any(part.startswith("_") for part in name.split("/"))
            for kind in types)
        count = len(self._definitions)
        if self._types is None:
            self._types = self._node.create_publisher(self._string_type, TYPES_TOPIC, self._qos)
        if count != self._types_sent:
            # A list without a type tells Conduit that the helper runs.
            message = self._string_type()
            message.data = self._definitions.text()
            self._types.publish(message)
            self._types_sent = count
            return
        if count != self._types_said:
            self._types_said = count
            self._say(types_line(self._definitions))
        missing = self._definitions.missing[self._missing_said:]
        if missing:
            self._missing_said += len(missing)
            self._say(missing_types_line(missing))

    def _start(self, topic, filename, data):
        publisher = self._node.create_publisher(self._mesh_file_type, topic, self._qos)
        try:
            message = self._mesh_file_type()
            message.filename = filename
            # An array is taken as it is; a bytes value would be checked byte by byte.
            message.data = array.array("B", data)
            publisher.publish(message)
        except Exception:
            # A topic without its file is no use: Conduit would wait on it for a message that never comes.
            self._node.destroy_publisher(publisher)
            raise
        self._files[topic] = publisher

    def _stop(self, topic):
        publisher = self._files.get(topic)
        if publisher is not None:
            self._node.destroy_publisher(publisher)
            del self._files[topic]  # after it is gone: one that did not stop is named again the next time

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

    # ROS would start a log file for the helper (~/.ros/log/python3_….log): the helper writes
    # nothing to the robot's disk. What it has to say, it prints. The option comes first, so an
    # --enable-external-lib-logs among the helper's own arguments still turns the file on.
    rclpy.init(args=NO_LOG_FILE + list(argv))
    # The helper takes no requests: a node without the services a node has by default
    # (the override is for Jazzy and later, and means nothing to Humble).
    node = rclpy.create_node(
        NODE_NAME, start_parameter_services=False, enable_rosout=False,
        parameter_overrides=[Parameter("start_type_description_service", Parameter.Type.BOOL, False)],
    )
    # Latched: a Conduit that connects later still gets the index and the files.
    qos = QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL, reliability=ReliabilityPolicy.RELIABLE)
    server = Server(
        node, String, MeshFile, qos, Catalog(ament_share), Definitions(ament_share), say, running=rclpy.ok)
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
