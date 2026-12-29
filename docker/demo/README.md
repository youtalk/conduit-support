# Conduit Robots demo image

For maintainers. The image carries both demo robots: a TurtleBot3 on Nav2's loopback
simulator with a camera and a 3D LiDAR drawn from the map, and a Panda in Gazebo with a
wrist camera, a head camera with a point cloud, MoveIt Servo, move_group and a gripper. The
ROS 2 package is `ros/conduit_demo`.

One `Dockerfile` builds the image for each ROS 2 distribution the demo is offered on:
Jazzy, Kilted and Lyrical. There is no Humble image (its Zenoh wire format and its Servo
interface differ from what Conduit's Robot arm controls need); a Rolling PC uses the Lyrical image.

## Modes

`docker run <image> <mode> [launch arguments...]` (`docker/demo/entrypoint.sh`):

| Mode | What runs | Network |
|---|---|---|
| `standalone` (default) | a Zenoh router on port 7447 in the container, then both robots (`demo.launch.py`) | publish 7447: `-p <host-port>:7447` |
| `join` | both robots on the PC's ROS 2 graph, after `check_conflicts`; no router, no ROS 2 daemon | `--network host` |
| `all` | the same as `standalone` | as `standalone` |
| `mobile` | the router, then the TurtleBot3 only (`mobile.launch.py`) | as `standalone` |
| `arm` | the router, then the Panda only (`arm.launch.py`) | as `standalone` |
| anything else | runs as a command with ROS 2 and the demo sourced, for example `bash` | |

`join` takes the PC's graph from the environment: `RMW_IMPLEMENTATION` (`rmw_zenoh_cpp`,
`rmw_cyclonedds_cpp` or `rmw_fastrtps_cpp`), `ROS_DOMAIN_ID`, and for Zenoh
`ZENOH_CONFIG_OVERRIDE='mode="client";connect/endpoints=["tcp/127.0.0.1:7447"]'` (the PC's
router), or `CYCLONEDDS_URI`. Its exit status: 3 when the graph already uses a name of the
demo (one `CONFLICT <name>` line each), 1 when it cannot join the graph (for example, no
router), otherwise the demo starts and `check_conflicts: no conflicts (…)` is in the log.

Launch arguments: `gpu:=true` raises both cameras to 640 x 480 at 15 Hz with full visuals
(needs a GPU in the container); the default light setting is 320 x 240 at 10 Hz, rendered in
software. `patrol:=true` makes the TurtleBot3 drive laps by itself; see [The patrol](#the-patrol).

Every camera has a JPEG copy beside its raw image: `image_transport republish`
(`compressed_image_transport`) publishes `/camera/image_raw/compressed`,
`/wrist_camera/image_raw/compressed` and `/head_camera/image_raw/compressed`
(`sensor_msgs/msg/CompressedImage`), so Conduit lists both. Add to Dashboard's Suggested
rows offer the JPEG copy.

Each robot has a point cloud (`sensor_msgs/msg/PointCloud2`), and both are made only while
something subscribes to them:

| | `/points` | `/head_camera/points` |
|---|---|---|
| What | a 3D LiDAR: sixteen rings between -15° and +15°, 720 points a ring | the head camera's depth, a point a pixel |
| Frame | `base_scan` | `head_camera_link` |
| Layout | 16 x 720 points of 16 bytes (184 kB): `x`, `y`, `z`, `intensity` | 240 x 320 points: `x`, `y`, `z`, `rgb`, in 24 bytes a point on Jazzy (1.84 MB a cloud) and 16 from Kilted on (1.23 MB) |
| No return | NaN in `x`, `y` and `z` (over a wall, out of the map, beyond 8 m) | -inf nearer than 0.05 m and +inf beyond 5 m, which nothing in the demo's world is |
| Rate and clock | 10 Hz, wall time: the stamp of the pose it was cast from | 5 Hz of Gazebo's clock |
| QoS | sensor data (best effort), as LiDAR drivers publish | reliable, as `ros_gz_bridge` publishes |
| Made by | `map_lidar`: one ray an azimuth into the map, as `map_camera` does; walls are 1 m high | Gazebo's `rgbd_camera` sensor `head_depth`, through `ros_gz_bridge` (`lazy`) |

Read each cloud as its publisher offers it. On DDS a reliable subscription gets nothing from
`/points`, and a best-effort one loses most of the head camera's clouds, which DDS sends in
fragments: 1 Hz of the 5 arrived in a test with Fast DDS. On Zenoh both arrive either way.

The head camera's cloud comes from a second Gazebo sensor, not from the camera itself: a
sensor has one rate and one frame, the cloud has x along the view (the camera's link) where a
picture's frame is the optical one, and it comes at 5 Hz where the pictures come at 10. Gazebo
renders a sensor only while something reads it, and the bridge reads it only while a ROS node
subscribes, so the depth sensor costs nothing until a cloud is shown. In a check of the three
sensors in the demo's world, on Gazebo Harmonic with software rendering and an x86 server,
Gazebo took 82 % of one processor with the cloud not read and 99 % with it read, the pictures
kept their rate, and the cloud came at 5 Hz of Gazebo's clock; without the depth sensor in
the world Gazebo took the same as with it unread. `measure_arm.sh` prints these for an image.

`map_lidar` takes 16 to 21 % of one processor while its cloud is read and 1 % or less
otherwise: it listens to TF only while something reads the cloud, because the loopback
simulator's two hundred transform messages a second cost it about as much as the rays. Measured
by `tests/demo/smoke/run.sh`, which sends as many, in `ros:<distro>-ros-base` containers on an
x86 server.

The arm has its objects as markers too: `object_markers` publishes the three cubes and the
tray on `/object_markers` (`visualization_msgs/msg/MarkerArray`, boxes in `world`), so a 3D view
shows what to pick up and where to put it, without a camera. The shapes and the colours are those
of `worlds/demo_table.sdf`, and the poses are Gazebo's own, read with gz-transport: `ros_gz_bridge`
would drop the models' names. The topic is latched. The markers go out at 20 Hz while a cube
moves and once a second at rest, for about 6 % of one processor of an x86 server.

The entrypoint starts the mesh helper (`meshes/meshes.py`, `/opt/conduit/meshes.py` in the
image) beside the robots in every mode, so Conduit shows their real shape: it serves the mesh
files that `/turtlebot3/robot_description` and `/robot_description` name, under
`/conduit/meshes`. In the light setting the Panda's description names its low-poly collision
meshes as visuals, so that is the shape Conduit shows.

`docker stop -t 30 conduit-demo` stops it (the image's stop signal is SIGINT; the full demo
takes up to about 20 s to shut down). Gazebo's own transport stays in the container:
`GZ_PARTITION=conduit_demo` and `GZ_IP=127.0.0.1` are set in the image.

```bash
docker run -d --name conduit-demo -p 7447:7447 conduit-demo:lyrical-dev
docker run -d --name conduit-demo --network host -e RMW_IMPLEMENTATION=rmw_zenoh_cpp \
  -e ROS_DOMAIN_ID=0 \
  -e ZENOH_CONFIG_OVERRIDE='mode="client";connect/endpoints=["tcp/127.0.0.1:7447"]' \
  conduit-demo:jazzy-dev join
```

## The patrol

A robot that stands still shows a still camera picture, which does not show that it is live.
With `patrol:=true` (modes `standalone`, `join`, `all` and `mobile`) the `patrol` node drives
the TurtleBot3 around the pillars of tb3_sandbox: a circle of radius 2.05 m around the map's
origin at 0.3 m/s, 43 s a lap, at least 0.3 m from the walls and the pillars. It steers from
the robot's pose, so it finds the lap again from wherever the robot was left. The loopback
simulator has no collisions, so on the way back the robot goes through a pillar that stands
in between, as it does under a stick.

The patrol gives way to everyone else:

- While `/joy` carries messages it stops, and it starts again 5 s (`idle_s`) after the last
  one. A Conduit Dashboard with Mobile robot controls sends Joy at 50 Hz while it is open,
  held or not, so the robot stands for as long as that Dashboard is open.
- While Nav2 sends velocities (`/cmd_vel_nav`: a goal from the map) it stops, and it starts
  again 5 s after the last one.
- It commands a velocity only while `/cmd_vel` has exactly one subscriber, the loopback
  simulator. A second one may be a real robot that came up on the same graph, so the patrol
  stops while there is one. `ros2 topic echo /cmd_vel` and a recording of every topic pause
  it too; its log says so.

It is off by default, and it should stay off on a graph the demo shares with a PC's own
ROS 2 (`join` on the host network): the patrol notices a second subscriber only after the
graph reports it, and nothing on a shared graph should send velocities that a person did
not ask for. On a graph that belongs to the demo (`standalone`, or `join` on a router that
serves the demo only) turn it on.

## Local build

From the repository root, for one distribution (`jazzy`, `kilted` or `lyrical`):

```bash
docker build -f docker/demo/Dockerfile --build-arg ROS_DISTRO=jazzy -t conduit-demo:jazzy-dev .
```

The images are about 5.4 GB (Jazzy, Kilted) and 7.3 GB (Lyrical); a first build takes
about 3 minutes on a fast connection. `docker buildx build --platform linux/arm64 …`
builds the arm64 image (natively on an Apple Silicon Mac).

## Checks

All in `ros/conduit_demo/scripts`, against a local image:

- `smoke_mobile.sh <image> <host-port> <domain>` and `smoke_arm.sh <image> <host-port>
  <domain>`: start the image in mode `mobile` (with `patrol:=true`) or `arm` and check the
  robot's names, types, rates and actions, and the patrol's rules. With
  `SMOKE_ROBOT_CONTAINER=<name>` they check a running demo container (any mode) through the
  router on `<host-port>` instead; the patrol is checked when that container runs it.
- `measure_arm.sh <image> <domain>`: Gazebo's real-time factor, both cameras' rates, what
  reading the head camera's cloud does to them and to the container's processor share,
  `hold_clock_check.py` (Conduit's HOLD on the arm's clock) and `grasp_test.py` (10 grasps).
- Unit tests: `python3 -m pytest test` in `ros/conduit_demo`.
- `tests/demo/smoke/run.sh`, in a container of `ros:<distro>-ros-base` with the package's
  sources: `map_lidar` against a stand-in map and robot, its cloud read back by a second
  process, and its rest while nothing reads it. `.github/workflows/demo-smoke.yml` runs it on every distribution.

## Names and the conflict check

`conduit_demo/names.py` lists every name the demo uses: the union of what
`ros2 run conduit_demo check_conflicts --list` prints against a `standalone` run of each
distribution's image. When a distribution's packages change the names (Nav2's lifecycle
managers differ between Jazzy, Kilted and Lyrical, for example), list that image again
and merge the new names; `check_conflicts` against a `standalone` run must report every
listed name as a conflict.

The mesh helper's topics are listed by their prefix, `/conduit/meshes/` (one topic a mesh
file, named after the file's hash). A PC that already runs the helper for its own robot has
the same index topic, so `join` reports it as a conflict.

What only Conduit uses does not count, so the demo restarts under a phone that shows it: the
topics a Dashboard subscribes to or sends its controls on (the nodes `conduit_robot` and
`conduit_robot_…`), the services it calls, and the children of `conduit_base_link`, which
Conduit 3.1.0 and earlier name without a prefix (`imu_link`). A topic with any other
subscriber counts, with or without a publisher: a base driver waits on `/cmd_vel`.

## Distribution differences

The package names are the same on every distribution. What differs is handled where it
matters, with as little branching as possible:

| Difference | Jazzy | Kilted | Lyrical | Where |
|---|---|---|---|---|
| Gazebo | Harmonic | Ionic | Jetty | the vendor packages of `ros_gz`; each camera and depth sensor sets both `frame_id` and `gz_frame_id` |
| Map server | started by the demo | started by the demo | `nav2_bringup` (`serve_static_map`) | `mobile.launch.py` |
| Loopback simulator | plain node | plain node | lifecycle node | `mobile.launch.py` |
| Nav2 `cmd_vel` | `Twist` | `TwistStamped` | `TwistStamped` | `mobile.launch.py` (`teleop_twist_joy`'s `publish_stamped_twist`) |
| Nav2 lifecycle managers | `lifecycle_manager_navigation`, `lifecycle_manager_map_server` | as Jazzy | `lifecycle_manager_nav2` | `names.py` (all of them) |
| GripperCommand controller | shipped (`gripper_controllers`), not used | none | none | `parallel_gripper_action_controller` behind the `gripper_command` relay on every distribution |

## Release

`.github/workflows/demo-image.yml` publishes the images to
`ghcr.io/youtalk/conduit-demo`:

- a pull request that touches the demo builds each distribution's image for `linux/amd64`,
  without pushing, and runs both robots' smoke scripts on it;
- a tag `demo-v<version>` (or a manual run with that version) builds every distribution
  for `linux/amd64` and `linux/arm64` on native runners and publishes
  `<distro>-<version>`, which pair.sh pins, and `<distro>`.

```bash
git tag demo-v0.1.0 && git push origin demo-v0.1.0
```

A new GHCR package starts private: after the first publish, make `conduit-demo` public in
its package settings, so `docker pull` works without a login.
