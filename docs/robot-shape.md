---
title: The robot's shape
description: One command on the robot gives Conduit the robot's mesh files, so a 3D panel draws the robot as it really looks, and on Humble the definitions of the robot's message types.
---

# Show the robot's shape

!!! note "Needs Conduit 3.3 or later"
    The 3D panel and its **Robot Model** layer arrive in Conduit 3.3. Settings → **About** shows your version.

A **3D** panel draws your robot from its description, the URDF that `robot_state_publisher`
publishes on `robot_description`, and puts every link where TF says it is. The description names
the robot's real shape only by address: the shape is in mesh files on the robot's disk, and
Conduit cannot read the robot's disk. So with no setup the **Robot Model** layer draws what the
description itself holds, and its row in the panel's menu says which:

- **shapes only**: the boxes, cylinders and spheres of the description. Where a link has a mesh
  for its look and a simple shape for collisions, Conduit draws the collision shape, see-through.
- **frames only**: a link with nothing but meshes is drawn as its frame, with a line to its
  parent link.

Both show where the robot is and how it stands. Run one command on the robot, and Conduit fetches
the mesh files and draws the robot as it looks in RViz. **Show the Robot's Shape…** in the same
menu shows the command and copies it.

## Run the helper on the robot

```bash
curl -fsSL https://conduit.direct/meshes.py | python3 -
```

Run it on the computer that holds the robot's packages, in a shell that has the robot's ROS 2
environment:

- ROS 2 Humble, Jazzy, Kilted, Lyrical or Rolling, sourced (`source /opt/ros/<distro>/setup.bash`),
  and the workspace of the robot's own packages sourced after it. The helper finds a
  `package://` address through that environment.
- The same `ROS_DOMAIN_ID` and `RMW_IMPLEMENTATION` as the robot's nodes.
- Python 3 and what every ROS 2 install has (`rclpy`, `std_msgs`, `visualization_msgs`). Nothing
  is installed.

If the robot's ROS 2 runs in a container, run the helper in that container. The
[demo robots](demo.md) need no command: the demo runs the helper next to them.

It says what it found, and serves it until you stop it:

```text
Reading /turtlebot3/robot_description (turtlebot3_waffle)
  package://nav2_minimal_tb3_sim/models/turtlebot3_model/meshes/waffle_base.dae   12.5 kB
  package://nav2_minimal_tb3_sim/models/turtlebot3_model/meshes/tire.dae          18.1 kB
  package://nav2_minimal_tb3_sim/models/turtlebot3_model/meshes/lds.dae           30.0 kB
  package://nav2_minimal_tb3_sim/models/turtlebot3_model/meshes/r200.dae         209.1 kB
Serving 4 files (269.7 kB) on /conduit/meshes.
Serving 32 types (21.7 kB) on /conduit/types. Ctrl-C stops.
```

Open the robot's Dashboard in Conduit. While the files arrive, the **Robot Model** row counts
them ("3 of 12 files"), and then the robot has its shape.

Conduit keeps the files, and remembers which file each address of the description was. A robot
it has seen is drawn with its shape at once, also on a day the helper does not run. Run the helper
again when the robot's meshes or its description change.

### Read it first

The helper is a single file. To read it before running it:

```bash
curl -fsSL https://conduit.direct/meshes.py | less
```

`curl -fsSL https://conduit.direct/meshes.py | python3 - --help` prints its help.

## Tell Conduit what a robot's types are

!!! note "Needs Conduit 3.4 or later"
    Earlier versions read only the types they were built with, and do not use this list.

Conduit 3.4 also reads topics and services of types it was not built with. From ROS 2 Jazzy on it
needs no help for that: every node of the robot describes its types when Conduit asks. On **Humble** the
nodes cannot do that, and a **Message** panel says "This robot does not describe its types." The
same command is the answer. The helper reads the definitions, the `.msg` and `.srv` files, of the
types on the ROS 2 graph from the packages installed on this computer and publishes them.

While the helper runs, such topics show their fields in a **Message** panel, their numbers in a
**Plot** and their poses, boxes and outlines in a **3D** panel, and services of such types can
have a button. Conduit does not keep the definitions, so let the helper run while you use them.

Conduit asks the robot's nodes first and takes the helper's word only where they say nothing. So
the helper does no harm on Jazzy and later, and there it fills one gap: over DDS on Jazzy and
Kilted, a service whose type Conduit was not built with is in the list of buttons only while the
helper runs.

## What the helper reads and publishes

- It reads every topic named `robot_description` (`std_msgs/msg/String`) on the ROS 2 graph, in
  any namespace, and follows a description that changes or appears later.
- It looks up the mesh addresses of each description's visuals and collisions on this computer's
  disk: `package://` addresses, `file://` addresses and absolute paths. White space at the two
  ends of an address is not part of it.
- A description is read as plain XML of at most 8 million characters. One that has a document type
  (`<!DOCTYPE …>`) is not read.
- An address of more than 1,024 bytes is not served. The list holds 1,024 addresses at most, the
  first in the order of their text, and the helper says how many it left out. It follows up to 256
  descriptions, and reads a file once, however many addresses lead to it.
- It reads the types of the topics and the services on the graph, and looks up the definition of
  each, and of every type inside it, in the packages of this ROS 2 environment. The list holds
  2,048 types at most.
- It publishes three things, all latched, so a Conduit that connects later still gets them:

    | Topic | Type | What |
    | --- | --- | --- |
    | `/conduit/meshes/index` | `std_msgs/msg/String` | A list in JSON: for each address its file's SHA-256, its size and its topic, and the addresses it could not serve with the reason |
    | `/conduit/meshes/f/…` | `visualization_msgs/msg/MeshFile` | One topic a file, with the file's bytes |
    | `/conduit/types` | `std_msgs/msg/String` | The definitions in JSON: for each type the text of its `.msg` or `.srv` file |

- Besides the definitions it publishes only files that a description names, and what such a mesh
  file names itself: the material file (`.mtl`) beside an OBJ, and the pictures that lie on a mesh.
  Of the first two it publishes only files that end in `.stl`, `.obj`, `.dae` or `.mtl`, and it
  holds a link that leads to any other file to the same rule.
- A picture is a `.jpg`, `.png`, `.bmp`, `.tga` or `.tif` file that gives a material of a DAE file
  or of an OBJ its colour. It must lie in the package of the mesh, which is the folder with the
  `package.xml`; a mesh in no package has the pictures beside it and in the folders below. A mesh
  can have 64 pictures. A description cannot name a picture.
- It takes no requests and writes nothing to the robot's disk: it tells ROS 2 to start no log file
  for it, and Python to leave no compiled files.
- It holds the files in memory while it runs: about their size, and for a moment at the start a
  few times the largest file.

!!! warning "Every device on the ROS 2 network can read what the helper publishes"
    The helper sends any `.stl`, `.obj`, `.dae` or `.mtl` file that a description names, and that
    the user who runs it can read, to every device on the ROS 2 network. A description is a topic
    too, and any device on that network can publish one. So every device there can get any file of
    these four kinds from this computer's disk, not only the robot's meshes, the pictures that
    those meshes name in their own packages, and the definition of any message or service type
    installed on it. Files of other kinds are never sent. Run the helper only on a network you
    trust with that.

Conduit fetches the files it does not have, two at a time, and checks each against the SHA-256
of the index before it keeps it. It reads STL, OBJ and DAE files. It draws the colours of a file's
materials and vertices, and for a file without colours, such as every STL, the colour of the
description's material. From Conduit 3.4 on it also draws the pictures (textures) that lie on a
mesh. A robot that you showed with an earlier version of the helper gets them once you run the
helper again; until then such a robot is often plain white.

## Start it with the robot

To have the helper run whenever the robot does, save it once:

```bash
curl -fsSL https://conduit.direct/meshes.py -o ~/meshes.py
```

and add it to the robot's launch file:

```python
import os

from launch import LaunchDescription
from launch.actions import ExecuteProcess


def generate_launch_description():
    return LaunchDescription([
        # … the robot's own nodes …
        ExecuteProcess(cmd=["python3", os.path.expanduser("~/meshes.py")], output="screen"),
    ])
```

It runs as the node `conduit_meshes` and stops with the launch.

## When a file is not served

The helper says why next to the file's address, and Conduit's **Robot Model** row says how many
are missing ("2 files missing"). A link whose file is missing stays a shape or a frame.

| What the helper prints | What to check |
| --- | --- |
| "not found: no package my_robot in this ROS 2 environment" | The shell the helper runs in has not sourced the workspace that holds the package. Source it and start the helper again |
| "not found on this computer" | The description names a file that is not on this computer's disk. Run the helper on the computer that holds the robot's packages |
| "too large: 81.2 MB (a file can have 64 MB at most)" | A larger file cannot cross Zenoh in one message. Use a mesh with fewer triangles for this link |
| "not served: only package://, file:// and absolute paths are read" | The address is of another kind, such as `http://` or `model://` |
| "not served: not an .stl, .obj, .dae or .mtl file" | Conduit reads STL, OBJ and DAE meshes |
| "not served: it links to a file that is no mesh" | The name is a link to a file of another kind, which the helper never reads |
| "not served: the mesh names a picture outside its own package" | The mesh file has the picture's place on the computer it was made on, such as `/home/…/paint.png`. Export the mesh again with a relative path, and put the picture into the package |
| "not served: not a .jpg, .png, .bmp, .tga or .tif picture" | The mesh uses a picture of another kind, such as `.dds`. Save it as `.png` and name that in the mesh file |
| "not served: it could not be published" | ROS 2 did not take the file's message. The line "Something went wrong and was skipped (…)" that the helper prints first names the error of ROS 2. The other files are served. Start the helper again to try this file once more |
| "Cannot read /robot_description: it has a document type (<!DOCTYPE …>), which the helper does not read." | The description has a `<!DOCTYPE …>` declaration. The helper refuses every one, because that is where XML can be made to grow without end. Publish the description without it |
| "No robot_description on this ROS 2 graph yet. Waiting for one." | `robot_state_publisher` is not running, or the helper's `ROS_DOMAIN_ID` or `RMW_IMPLEMENTATION` is not the robot's |
| "No definition here of my_msgs/msg/Mode: source the workspace that holds it, then start this again." | A node uses a type whose package this shell has not sourced, or the package of a type inside it. Conduit cannot read topics of this type |
| "ROS 2 is not set up in this shell: Python cannot import rclpy." | Source ROS 2 and the robot's workspace in this shell, then run the command again |

If the helper serves the files and the robot still shows as **shapes only** or **frames only**,
check that the helper runs on the robot's ROS 2 graph: `ros2 topic list` in a shell of the robot's
nodes lists `/conduit/meshes/index` when it does.
