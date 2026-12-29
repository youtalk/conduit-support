"""mesh_addresses: a robot description's mesh addresses that name no file, put right.

nav2_minimal_tb3_sim 1.0.1, the release Jazzy has, installs the TurtleBot3's meshes in
models/turtlebot3_model/meshes, but its URDF names them in models: the mesh helper finds no
file, and Conduit would draw the robot without its shape. Later releases (Kilted, Lyrical)
name them where they are.

Pure Python (no ROS imports), so pytest runs it anywhere.
"""

import os
import re


def with_found_meshes(description, package, share_directory):
    """`description` with each address package://<package>/<path> that names no file in
    `share_directory` replaced by the address of the one file there with the same name.
    An address stays as it is when its file is there, and when no file or more than one
    has that name."""
    by_name = {}
    for directory, _, names in os.walk(share_directory):
        for name in names:
            by_name.setdefault(name, []).append(os.path.join(directory, name))

    def found(match):
        path = match.group(1)
        if os.path.isfile(os.path.join(share_directory, path)):
            return match.group(0)
        files = by_name.get(os.path.basename(path), [])
        if len(files) != 1:
            return match.group(0)
        relative = os.path.relpath(files[0], share_directory).replace(os.sep, '/')
        return f'package://{package}/{relative}'

    return re.sub(rf'package://{re.escape(package)}/([^"\'<>\s]+)', found, description)
