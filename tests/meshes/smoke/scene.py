"""The robot of the meshes.py smoke test: its files, its two descriptions and what Conduit must get.

make(work) writes the files below `work` and a package `smoke_robot` in an ament prefix
(`work/prefix`), so that package:// addresses resolve once AMENT_PREFIX_PATH names the prefix.
Runs on the Python 3.6 of RHEL 8 (ROS 2 Humble) too.
"""
import hashlib
import os
import struct

PACKAGE = "smoke_robot"
INDEX_TOPIC = "/conduit/meshes/index"
TYPES_TOPIC = "/conduit/types"
SECRET = b"not a mesh: this must never be published\n"


def share(work):
    return os.path.join(work, "prefix", "share", PACKAGE)


def binary_stl(triangles):
    """A binary STL: 80 bytes of header, a count and 50 bytes a triangle."""
    one = struct.pack("<12fH", 0, 0, 1, 0, 0, 0, 1, 0, 0, 0, 1, 0, 0)
    return b"smoke".ljust(80, b" ") + struct.pack("<I", triangles) + one * triangles


def make(work):
    meshes = os.path.join(share(work), "meshes")
    os.makedirs(meshes)
    os.makedirs(os.path.join(share(work), "urdf"))
    os.makedirs(os.path.join(share(work), "textures"))
    os.makedirs(os.path.join(work, "outside"))
    marker = os.path.join(work, "prefix", "share", "ament_index", "resource_index", "packages")
    os.makedirs(marker)
    open(os.path.join(marker, PACKAGE), "w").close()
    files = {
        # About 3 MB: larger than one datagram, so the message crosses the wire in fragments.
        os.path.join(meshes, "base.stl"): binary_stl(60000),
        # Its one material is a picture, in another folder of the package.
        os.path.join(meshes, "wheel.dae"): (
            b'<?xml version="1.0"?><COLLADA version="1.4.1">'
            b'<library_images><image id="rim"><init_from>../textures/rim.png</init_from></image></library_images>'
            b'<library_effects><effect id="e"><profile_COMMON><technique sid="t"><lambert><diffuse>'
            b'<texture texture="rim" texcoord="UV"/></diffuse></lambert></technique></profile_COMMON></effect>'
            b'</library_effects></COLLADA>\n'),
        os.path.join(share(work), "textures", "rim.png"): b"\x89PNG\r\n\x1a\nnot a whole picture: nobody here draws it",
        os.path.join(share(work), "package.xml"): b"<package><name>smoke_robot</name></package>\n",
        os.path.join(meshes, "arm.obj"): b"mtllib arm.mtl\nv 0 0 0\nv 1 0 0\nv 0 1 0\nusemtl grey\nf 1 2 3\n",
        os.path.join(meshes, "arm.mtl"): b"newmtl grey\nKd 0.5 0.5 0.5\n",
        os.path.join(meshes, "lidar.dae"): b'<?xml version="1.0"?><COLLADA version="1.4.1"><asset/></COLLADA>\n',
        os.path.join(work, "outside", "hand.STL"): binary_stl(2),
        os.path.join(share(work), "urdf", "robot.urdf"): b"<robot name='smoke'/>\n",
        os.path.join(work, "secret.txt"): SECRET,
    }
    for path, data in files.items():
        with open(path, "wb") as file:
            file.write(data)
    # A link that is named like a mesh and leads to another file.
    os.symlink(os.path.join(work, "secret.txt"), os.path.join(meshes, "innocent.stl"))
    # Over the limit by one byte, and sparse: it takes no room on the disk.
    with open(os.path.join(work, "outside", "huge.dae"), "wb") as file:
        file.truncate(64000001)


def mesh(address):
    return '<geometry><mesh filename="{}"/></geometry>'.format(address)


def link(name, visual, collision=None):
    text = '<link name="{}"><visual>{}</visual>'.format(name, mesh(visual))
    if collision:
        text += "<collision>{}</collision>".format(mesh(collision))
    return text + "</link>"


def descriptions(work, phase):
    """The two descriptions, topic -> URDF. In phase 2 the mobile robot swaps its base for a lidar."""
    package = "package://" + PACKAGE
    if phase == 1:
        first = link("base_link", package + "/meshes/base.stl")
    else:
        first = link("lidar", package + "/meshes/lidar.dae")
    mobile = [
        first,
        link("left_wheel", package + "/meshes/wheel.dae"),
        # White space at the two ends of an address is not part of it: the index names these two
        # as it names them without it (expected), which is how Conduit asks for them.
        link("right_wheel", "\n      " + package + "/meshes/wheel.dae\n    ", package + "/meshes/absent.stl"),
        link("hand", " " + os.path.join(work, "outside", "hand.STL") + "&#9;"),
        link("a", "package://no_such_package/meshes/a.stl", package + "/urdf/robot.urdf"),
        link("b", "http://example.org/b.stl", package + "/meshes/innocent.stl"),
        link("c", "file://" + os.path.join(work, "outside", "huge.dae")),
    ]
    arm = [link("arm", package + "/meshes/arm.obj"), link("wheel", package + "/meshes/wheel.dae")]
    return {
        "/robot_description": '<robot name="smoke_mobile">{}</robot>'.format("".join(mobile)),
        "/arm/robot_description": '<robot name="smoke_arm">{}</robot>'.format("".join(arm)),
    }


def expected(work, phase):
    """What the index must say: (address -> the file's path, address -> reason)."""
    package = "package://" + PACKAGE
    meshes = os.path.join(share(work), "meshes")
    files = {
        package + "/meshes/wheel.dae": os.path.join(meshes, "wheel.dae"),
        package + "/textures/rim.png": os.path.join(share(work), "textures", "rim.png"),
        package + "/meshes/arm.obj": os.path.join(meshes, "arm.obj"),
        package + "/meshes/arm.mtl": os.path.join(meshes, "arm.mtl"),
        os.path.join(work, "outside", "hand.STL"): os.path.join(work, "outside", "hand.STL"),
    }
    if phase == 1:
        files[package + "/meshes/base.stl"] = os.path.join(meshes, "base.stl")
    else:
        files[package + "/meshes/lidar.dae"] = os.path.join(meshes, "lidar.dae")
    missing = {
        package + "/meshes/absent.stl": "not_found",
        "package://no_such_package/meshes/a.stl": "not_found",
        package + "/urdf/robot.urdf": "unsupported",
        "http://example.org/b.stl": "unsupported",
        package + "/meshes/innocent.stl": "unsupported",
        "file://" + os.path.join(work, "outside", "huge.dae"): "too_large",
    }
    return files, missing


def expected_pictures():
    """The pictures that the index must name with a mesh: address -> {the mesh's name for it: address}."""
    package = "package://" + PACKAGE
    return {package + "/meshes/wheel.dae": {"../textures/rim.png": package + "/textures/rim.png"}}


def sha256(path):
    with open(path, "rb") as file:
        return hashlib.sha256(file.read()).hexdigest()
