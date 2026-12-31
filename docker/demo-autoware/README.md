# Conduit Autoware demo image

For maintainers. A car that drives itself, for one command and no car: Autoware Core with
its planning simulator on the sample map of the Autoware documentation, four road users that
share the roads with it, and a LiDAR that sees them and the map. The ROS 2 packages are
`ros/conduit_demo_autoware` and `ros/conduit_demo_autoware_lidar`.

| Part | From |
|---|---|
| Map, planning, control, vehicle and API of Autoware Core | the ROS packages (`ros-jazzy-autoware-core-*`) |
| Planning simulator: the car's motion | built into the image from its source at a fixed commit (`SIMULATOR` in the `Dockerfile`), because it has no package |
| Sample map: 183 lanes and a point cloud of 1.76 million points | downloaded by the container at its first start (16 MB), with the address and the checksum of Autoware's own setup. The image does not carry it |
| Road users: a pedestrian, a bicycle, a car and a truck | `road_users`, a small node of ours in the place of perception |
| LiDAR | `simulated_lidar`, a node of ours that looks at the point cloud map from the car's place |
| The LiDAR's cloud without the ground | `autoware_ground_filter` of Autoware Core, as in a car |
| The car's shape and the types | the mesh helper (`meshes/meshes.py`), as in the Robots demo |

There is no localization and no detection: the simulator says where the car is, and the road
users say where they are.
ROS 2 Jazzy only, the newest distribution Autoware Core is released for, on amd64 and arm64.

## Modes

`docker run <image> <mode> [launch arguments...]` (`docker/demo-autoware/entrypoint.sh`):

| Mode | What runs | Network |
|---|---|---|
| `standalone` (default) | a Zenoh router on port 7447 in the container, then the demo | publish 7447: `-p <host-port>:7447` |
| `join` | the demo on the graph of a router that runs already, after `check_conflicts` | the router's container |
| anything else | runs as a command with ROS 2 and the demo sourced, for example `bash` | |

The exit status of `join` is 3 when the graph already uses a name of the demo (one
`CONFLICT <name>` line each) and 1 when it cannot join the graph. Both modes exit with 4
when the map cannot be downloaded. The launch arguments `x`, `y`, `z` and `yaw` move the
start.

`docker stop` ends it (the image's stop signal is SIGINT).

The image is 1.2 GB to download and about 4 GB unpacked. On a machine with four processors
the demo takes about two thirds of one and 1 GB of memory while the car stands. More than
half of that is the LiDAR.

## What the car takes

The car stands at its start in the mode Stop, and drives when it has a route and the mode
Autonomous:

| What | Name | Type |
|---|---|---|
| Goal | `/planning/mission_planning/goal` | `geometry_msgs/msg/PoseStamped` |
| Initial pose | `/initialpose` | `geometry_msgs/msg/PoseWithCovarianceStamped` |
| Mode: `mode` is 1 for Stop, 2 for Autonomous, 3 for Local | `/system/operation_mode/change_operation_mode` | `autoware_system_msgs/srv/ChangeOperationMode` |
| Clear the route | `/api/routing/clear_route` | `autoware_adapi_v1_msgs/srv/ClearRoute` |

- A goal moves to the middle of its lane and turns along it, whatever its own direction
  (`enable_correct_goal_pose`, off in Autoware's own parameters): a finger does not aim to
  half a metre. The planner refuses a goal off the lanes and one from which a corner of the car
  leaves the lane. After a refused goal the route's state is UNSET.
- Autoware takes a new goal when the car stands: it refuses to clear a route in use. After the
  mode Stop a new goal replaces the route, without clearing it first.
- After the car arrives its mode is Stop again.
- The mode Stop stops the simulated car at once, because the gate shifts to Park. So does the
  mode Local, in which nobody drives the car here.
- Clearing the route changes its state only. The planner keeps its last trajectory, and in
  the mode Autonomous the car drives along it until there is a new goal.

## The road users

`config/road_users.yaml` names each one's lanes by their lanelet ids. Every vehicle goes
round a block of its own with left turns only (the map drives on the left), and the
pedestrian goes round the four crosswalks of the crossing in the middle. They stop for whatever
is on their way and give way to the car, and the car's planner stops for them.

They are published as `/perception/object_recognition/objects`
(`autoware_perception_msgs/msg/PredictedObjects`) at 10 Hz.

## The LiDAR

The planning simulator has no sensors, so `simulated_lidar` casts the beams of a LiDAR on
the car's roof into the sample map's point cloud and at the road users, ten times a second.
What stands in the way hides what is behind it, as on a road.

| What | Name | Points a turn |
|---|---|---|
| The LiDAR's cloud: 64 rings of 1,200 beams, as far as 100 m, in `base_link` | `/sensing/lidar/concatenated/pointcloud` | about 60,000, 1 MB |
| The same without the ground | `/perception/obstacle_segmentation/pointcloud` | about 20,000, 0.3 MB |
| The map, sent once | `/map/pointcloud_map` | 1.76 million, 28 MB |

Names, frame and point layout are those of a car with Autoware. The planner reads the
second one, and with Autoware Core's own parameters its points do not stop the car
(`check_inside` of `obstacle_stop`): it stops for the road users as objects. The cloud
between the map's points is a surface of planes, one for each 0.4 m (`src/surface.hpp`). The
parameters `rings`, `columns`, `farthest` and `rate_hz` of the node change the LiDAR.

## Local build and checks

From the repository root:

```bash
docker build -f docker/demo-autoware/Dockerfile -t conduit-demo-autoware:dev .
bash ros/conduit_demo_autoware/scripts/smoke_autoware.sh conduit-demo-autoware:dev 7480
```

`smoke_autoware.sh` starts the demo five times (`SMOKE_STARTS`) and looks each time that the
car stands on the road. Then it drives the car from a second container, as a phone would:
goal, Autonomous, Stop, clear the route, initial pose. The unit tests run without ROS:
`PYTHONPATH=.:../conduit_demo python3 -m pytest test` in `ros/conduit_demo_autoware`, and the
command at the top of `ros/conduit_demo_autoware_lidar/test/test_scan.cpp`.

## Release

`.github/workflows/demo-autoware-image.yml` builds and drives the image on amd64 and arm64
for every pull request that touches it. A tag `demo-autoware-v<version>` (or a manual run
with that version) publishes the two tested images as
`ghcr.io/youtalk/conduit-demo:autoware-<version>`, which pair.sh pins, and
`conduit-demo:autoware`.

```bash
git tag demo-autoware-v0.1.0 && git push origin demo-autoware-v0.1.0
```
