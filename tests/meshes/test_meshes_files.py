"""Addresses and files: what the helper reads from the disk, and what it never reads.

A description is input from the network, so an address must not make the helper read
anything but a mesh file: the rule is the file name's ending, on the address and on the
real file a link leads to.
"""
import os
import signal

import pytest


def reason(problem):
    return problem["reason"]


# ----- resolve -----

def test_a_package_address(meshes, package):
    path, problem = meshes.resolve("package://demo_robot/meshes/base.stl", package)
    assert problem is None
    assert path == str(package.path / "meshes" / "base.stl")


def test_a_package_address_stays_below_the_package_folder_when_it_has_two_slashes(meshes, package):
    path, problem = meshes.resolve("package://demo_robot//meshes/base.stl", package)
    assert (path, problem) == (str(package.path / "meshes" / "base.stl"), None)


def test_a_package_that_is_not_installed(meshes, package):
    path, problem = meshes.resolve("package://other_robot/meshes/base.stl", package)
    assert path is None
    assert problem == {
        "reason": "not_found",
        "detail": "not found: no package other_robot in this ROS 2 environment",
    }


@pytest.mark.parametrize("name", ["..", ".", "a b", "a;b", "a$(b)", ""])
def test_a_bad_package_name_is_never_looked_up(meshes, name):
    def share_of(_):
        raise AssertionError("looked up")

    path, problem = meshes.resolve("package://" + name + "/meshes/base.stl", share_of)
    assert path is None
    assert reason(problem) in ("not_found", "unsupported")


@pytest.mark.parametrize(
    "address, path",
    [
        ("file:///opt/robot/base.stl", "/opt/robot/base.stl"),
        ("file://localhost/opt/robot/base.stl", "/opt/robot/base.stl"),
        ("file:///opt/my%20robot/base.stl", "/opt/my robot/base.stl"),
        ("/opt/robot/base.STL", "/opt/robot/base.STL"),
        ("/opt/robot/base.Obj", "/opt/robot/base.Obj"),
        ("/opt/robot/base.mtl", "/opt/robot/base.mtl"),
    ],
)
def test_file_addresses_and_absolute_paths(meshes, address, path):
    assert meshes.resolve(address, lambda _: None) == (path, None)


@pytest.mark.parametrize(
    "address",
    [
        " /opt/robot/base.dae",
        "/opt/robot/base.dae ",
        "\n/opt/robot/base.dae",
        " package://demo_robot/meshes/base.stl",
        "package://demo_robot/meshes/base.stl\u200b",
    ],
)
def test_an_address_is_resolved_as_it_is(meshes, package, address):
    # The white space at the two ends of an address is removed in one place, where a description is
    # read. What is resolved is the address that the index names, to the character.
    path, problem = meshes.resolve(address, package)
    assert path is None
    assert reason(problem) == "unsupported"


@pytest.mark.parametrize(
    "address",
    [
        "meshes/base.stl",
        "./base.stl",
        "http://example.org/base.stl",
        "https://example.org/base.stl",
        "model://robot/meshes/base.dae",
        "file://otherhost/opt/robot/base.stl",
        "file://base.stl",
        "package://demo_robot",
        "package://demo_robot/",
        "",
    ],
)
def test_other_addresses_are_not_supported(meshes, package, address):
    path, problem = meshes.resolve(address, package)
    assert path is None
    assert reason(problem) == "unsupported"


@pytest.mark.parametrize(
    "address",
    [
        "/etc/passwd",
        "file:///etc/shadow",
        "file:///home/robot/.ssh/id_ed25519",
        "package://demo_robot/urdf/robot.urdf",
        "package://demo_robot/meshes/base.stl/../../urdf/robot.urdf",
        "package://demo_robot/meshes/base.stl%2F..%2F..%2Furdf%2Frobot.urdf",
        "/opt/robot/base.stl.bak",
        "/opt/robot/stl",
        "/opt/robot/base.png",
    ],
)
def test_a_name_that_does_not_end_like_a_mesh_is_never_looked_at(meshes, address):
    def share_of(_):
        raise AssertionError("looked up")

    path, problem = meshes.resolve(address, share_of)
    assert path is None
    assert problem == {"reason": "unsupported", "detail": "not served: not an .stl, .obj, .dae or .mtl file"}


# ----- load -----

def test_loads_a_file(meshes, package):
    data, problem = meshes.load(str(package.path / "meshes" / "base.stl"))
    assert (data, problem) == (b"solid base\nendsolid base\n", None)


def test_a_missing_file(meshes, tmp_path):
    data, problem = meshes.load(str(tmp_path / "none.stl"))
    assert data is None
    assert problem == {"reason": "not_found", "detail": "not found on this computer"}


def test_a_directory_is_no_file(meshes, tmp_path):
    (tmp_path / "folder.stl").mkdir()
    assert reason(meshes.load(str(tmp_path / "folder.stl"))[1]) == "not_found"


def test_a_pipe_is_no_file(meshes, tmp_path):
    os.mkfifo(str(tmp_path / "pipe.stl"))
    assert reason(meshes.load(str(tmp_path / "pipe.stl"))[1]) == "not_found"


def opened_within(seconds, work):
    """What work() returns, or an AssertionError if it is still going after so many seconds."""
    def stuck(*_):
        raise AssertionError("the pipe was opened and the reader waits for a writer")

    previous = signal.signal(signal.SIGALRM, stuck)
    signal.setitimer(signal.ITIMER_REAL, seconds)
    try:
        return work()
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, previous)


def test_a_pipe_put_in_a_files_place_does_not_block_the_reader(meshes, tmp_path, monkeypatch):
    # load() looks at a name before it opens it, and a pipe is turned away at the look: the test
    # above never reaches the opening. What must not block is the opening itself, of a pipe that
    # took the file's place after the look. Opening a pipe for reading waits for a writer, for ever.
    path = str(tmp_path / "late.stl")
    os.mkfifo(path)
    assert opened_within(5, lambda: meshes.read_file(path)) == (
        None, {"reason": "not_found", "detail": "not found on this computer"})
    # The same without the flag that read_file() opens with: this is what the flag is for.
    monkeypatch.delattr(meshes.os, "O_NONBLOCK")
    with pytest.raises(AssertionError, match="waits for a writer"):
        opened_within(0.5, lambda: meshes.read_file(path))


def test_a_link_to_a_mesh_is_followed(meshes, tmp_path):
    # colcon's --symlink-install leaves links in the share directory.
    (tmp_path / "source.stl").write_bytes(b"solid")
    os.symlink(str(tmp_path / "source.stl"), str(tmp_path / "installed.stl"))
    assert meshes.load(str(tmp_path / "installed.stl")) == (b"solid", None)


def test_a_link_to_a_file_that_is_no_mesh_is_not_read(meshes, tmp_path):
    (tmp_path / "secret.txt").write_bytes(b"secret")
    os.symlink(str(tmp_path / "secret.txt"), str(tmp_path / "innocent.stl"))
    data, problem = meshes.load(str(tmp_path / "innocent.stl"))
    assert data is None
    assert problem == {"reason": "unsupported", "detail": "not served: it links to a file that is no mesh"}


def test_a_path_through_a_linked_folder_is_judged_by_the_real_file(meshes, tmp_path):
    (tmp_path / "real").mkdir()
    (tmp_path / "real" / "a.stl").write_bytes(b"solid")
    os.symlink(str(tmp_path / "real"), str(tmp_path / "link"))
    assert meshes.load(str(tmp_path / "link" / "a.stl")) == (b"solid", None)


def test_a_name_with_a_null_byte(meshes):
    data, problem = meshes.load("/tmp/a\0b.stl")
    assert data is None
    assert reason(problem) == "not_found"


def test_a_file_that_cannot_be_read(meshes, tmp_path):
    if os.geteuid() == 0:
        pytest.skip("root reads every file")
    path = tmp_path / "locked.stl"
    path.write_bytes(b"solid")
    path.chmod(0)
    data, problem = meshes.load(str(path))
    assert data is None
    assert problem == {"reason": "not_found", "detail": "cannot be read (Permission denied)"}


def test_the_size_limit(meshes, tmp_path):
    path = tmp_path / "big.stl"
    path.write_bytes(b"x" * 100)
    assert meshes.load(str(path), limit=100) == (b"x" * 100, None)
    data, problem = meshes.load(str(path), limit=99)
    assert data is None
    assert problem == {
        "reason": "too_large",
        "detail": "too large: 100 B (a file can have 99 B at most)",
        "bytes": 100,
    }


def test_the_limit_is_64_megabytes_and_a_larger_file_is_not_read(meshes, tmp_path):
    assert meshes.MAX_FILE_BYTES == 64000000
    path = tmp_path / "huge.dae"
    with open(str(path), "wb") as file:
        file.truncate(meshes.MAX_FILE_BYTES + 1)  # sparse: takes no room on the disk
    data, problem = meshes.load(str(path))
    assert data is None
    assert problem == {
        "reason": "too_large",
        "detail": "too large: 64.0 MB (a file can have 64 MB at most)",
        "bytes": 64000001,
    }


# ----- an OBJ's material files -----

def test_material_names(meshes):
    obj = (
        b"# a comment\nmtllib arm.mtl\r\n  mtllib\tmy materials.mtl  \n"
        b"v 0 0 0\nusemtl grey\n#mtllib no.mtl\nmtllib arm.mtl\n"
    )
    assert meshes.material_names(obj) == [
        ["arm.mtl"],
        ["my materials.mtl", "my", "materials.mtl"],
    ]


def test_material_names_of_a_file_without_any(meshes):
    assert meshes.material_names(b"v 0 0 0\nf 1 1 1\n") == []
    assert meshes.material_names(b"mtllib \xff\xfe.mtl\n") == []


@pytest.mark.parametrize(
    "name, expected",
    [
        ("arm.mtl", "/robot/meshes/arm.mtl"),
        ("ARM.MTL", "/robot/meshes/ARM.MTL"),
        ("materials/arm.mtl", "/robot/meshes/materials/arm.mtl"),
        ("../arm.mtl", None),
        ("materials/../../arm.mtl", None),
        ("/etc/arm.mtl", None),
        ("arm.txt", None),
        ("arm", None),
    ],
)
def test_a_material_file_is_beside_the_obj_or_below_it(meshes, name, expected):
    assert meshes.material_path("/robot/meshes/arm.obj", name) == expected


def test_a_material_files_address(meshes):
    assert meshes.sibling_address("package://demo_robot/meshes/arm.obj", "arm.mtl") == (
        "package://demo_robot/meshes/arm.mtl"
    )
    assert meshes.sibling_address("/robot/arm.obj", "m/arm.mtl") == "/robot/m/arm.mtl"


def test_a_file_topic_is_a_ros_name(meshes):
    digest = "0123456789abcdef" * 4
    assert meshes.file_topic(digest) == "/conduit/meshes/f/h0123456789abcdef"
    # A token of a ROS name must not start with a digit, and a hash does ten times in sixteen.
    assert all(not token[0].isdigit() for token in meshes.file_topic(digest).split("/")[1:])


# ----- the limits of an address -----

def test_an_address_has_a_longest_length_in_utf8_bytes(meshes):
    assert meshes.MAX_ADDRESS_BYTES == 1024
    assert not meshes.too_long("/" + "a" * 1019 + ".stl")
    assert meshes.too_long("/" + "a" * 1020 + ".stl")
    # Three bytes a character: 341 of them fit, 342 do not.
    assert not meshes.too_long("ロ" * 341)
    assert meshes.too_long("ロ" * 342)


def test_what_is_kept_of_a_descriptions_addresses(meshes):
    few = ["/m/b.stl", "/m/a.stl"]
    assert meshes.kept_addresses(few) == (few, 0, 0)
    long = "/" + "x" * 2000 + ".stl"
    assert meshes.kept_addresses(["/m/b.stl", long, "/m/a.stl", long + "2"]) == (few, 2, 0)
    # More than the index holds: the first in the order of their text are kept, in the description's order.
    many = ["/m/{:04}.stl".format(number) for number in reversed(range(1500))]
    kept, too_long, more = meshes.kept_addresses(many + [long])
    assert (len(kept), too_long, more) == (1024, 1, 476)
    assert kept[0] == "/m/1023.stl" and kept[-1] == "/m/0000.stl"


def test_a_material_name_that_could_not_be_an_address_is_no_name(meshes):
    obj = b"mtllib " + b"a" * 2000 + b".mtl\nmtllib arm.mtl\n"
    assert meshes.material_names(obj) == [["arm.mtl"]]


def test_a_file_is_found_and_then_read(meshes, package, tmp_path):
    path = str(package.path / "meshes" / "base.stl")
    assert meshes.real_file(path) == (path, None)
    assert meshes.read_file(path) == (b"solid base\nendsolid base\n", None)
    os.symlink(path, str(tmp_path / "link.stl"))
    assert meshes.real_file(str(tmp_path / "link.stl")) == (path, None)
    assert meshes.real_file(path, (".mtl",))[1]["reason"] == "unsupported"
    assert meshes.real_file(str(tmp_path / "none.stl"))[1]["reason"] == "not_found"
