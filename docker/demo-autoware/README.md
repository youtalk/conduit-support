# Conduit Autoware demo image

For maintainers. A car that drives itself, for one command and no car: Autoware Core with
its planning simulator on the sample map of the Autoware documentation, and four road
users that share the roads with it. The ROS 2 package is `ros/conduit_demo_autoware`.

| Part | From |
|---|---|
| Map, planning, control, vehicle and API of Autoware Core | the ROS packages (`ros-jazzy-autoware-core-*`) |
| Planning simulator: the car's motion | built into the image from its source at a fixed commit (`SIMULATOR` in the `Dockerfile`), because it has no package |
| Sample map: 183 lanes and a point cloud of 1.76 million points | downloaded by the container at its first start (16 MB), with the address and the checksum of Autoware's own setup. The image does not carry it |
| Road users: a pedestrian, a bicycle, a car and a truck | `road_users`, a small node of ours in the place of perception |
| The car's shape and the types | the mesh helper (`meshes/meshes.py`), as in the Robots demo |

There is no LiDAR, no localization and no perception: the simulator says where the car is.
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

The image is 1.2 GB to download and about 4 GB unpacked. On a GitHub runner with four
processors the demo takes about a quarter of one and 1 GB of memory while the car stands.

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
(`autoware_perception_msgs/msg/PredictedObjects`) at 10 Hz. The planner also waits for the
points of other obstacles, `/perception/obstacle_segmentation/pointcloud`, which are none.

## Local build and checks

From the repository root:

```bash
docker build -f docker/demo-autoware/Dockerfile -t conduit-demo-autoware:dev .
bash ros/conduit_demo_autoware/scripts/smoke_autoware.sh conduit-demo-autoware:dev 7480
```

`smoke_autoware.sh` starts the demo five times (`SMOKE_STARTS`) and looks each time that the
car stands on the road. Then it drives the car from a second container, as a phone would:
goal, Autonomous, Stop, clear the route, initial pose. The unit tests run without ROS:
`PYTHONPATH=.:../conduit_demo python3 -m pytest test` in `ros/conduit_demo_autoware`.

## Release

`.github/workflows/demo-autoware-image.yml` builds and drives the image on amd64 and arm64
for every pull request that touches it. A tag `demo-autoware-v<version>` (or a manual run
with that version) publishes the two tested images as
`ghcr.io/youtalk/conduit-demo:autoware-<version>`, which pair.sh pins, and
`conduit-demo:autoware`.

```bash
git tag demo-autoware-v0.1.0 && git push origin demo-autoware-v0.1.0
```
