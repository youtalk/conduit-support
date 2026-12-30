---
title: Try the demo robots
description: One command gives you a simulated mobile robot and a simulated robot arm to drive from a Conduit Dashboard, with no robot and no ROS 2 needed.
---

# Try the demo robots

You do not need a robot to try a [Dashboard](dashboards.md) with controls. The same command that
[pairs your phone with a QR code](pair.md) can also start two simulated robots on your computer:

- **A mobile robot**: a TurtleBot3 in a small map, with Nav2, a laser scan, a 3D LiDAR, a camera
  view drawn from the map, a battery and diagnostics. Drive it with the stick, or send it to a
  place on the map.
- **A robot arm**: a Franka Panda in Gazebo. Hold HOLD and move your phone to move the arm, pick a
  pose (ready, extended, transport) from **Poses**, open and close the gripper with the arc,
  watch the wrist and head cameras and the head camera's point cloud, and pick up the cubes on
  the table.

Conduit shows the same command in **Dashboards** under "Try the demo robots" while you have no
robot, and in Settings → Help → **Try the Demo Robots**.

## Watch it first {: #demo-video }

<div class="conduit-video conduit-video--short"><iframe src="https://www.youtube.com/embed/8vF1sXY3a68" title="Try Conduit with the demo robots" loading="lazy" allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share" referrerpolicy="strict-origin-when-cross-origin" allowfullscreen></iframe></div>

## What you need

- A Mac, or a Linux PC. On a Mac install [Docker Desktop](https://www.docker.com/products/docker-desktop/);
  on Linux install Docker Engine and add your user to the `docker` group.
- An iPhone or iPad with Conduit 3.1 on the same Wi-Fi as the computer. Conduit for Mac works
  too, on the Mac that runs the demo, but there the robot arm's Dashboard only shows the arm's
  status: moving the arm needs an iPhone or iPad.
- Disk space and patience: the demo images are several GB (5.4 GB for Jazzy and Kilted, 7.3 GB for Lyrical), so the first start downloads for a
  while. Later starts reuse them.

ROS 2 is not needed. If your Linux PC has ROS 2 (Jazzy, Kilted, Lyrical or Rolling), the demo
works there too; see [With ROS 2 on the PC](#with-ros-2-on-the-pc). Humble is not supported for the
demo.

## Start the demo

```bash
curl -fsSL https://conduit.direct/pair.sh | bash -s -- --demo
```

On a Mac, or on a Linux PC without ROS 2, the script starts a Zenoh router in Docker (container
`conduit-router`, as in [Without ROS 2 on the PC](pair.md#without-ros-2-on-the-pc)), starts the
demo in a second container called `conduit-demo` on the router's ROS 2 graph, and shows the
pairing QR code. Scan it with the iPhone's Camera app, as in [Connect with a QR code](pair.md). On
a Mac with Conduit for Mac, open the link the script prints and click **Open in Conduit**. On a
Mac with Docker Desktop installed but not running, the script offers to start it.

If Docker is missing, not running, or not usable by your user (on Linux, not in the `docker`
group), the script says so in one line, with what to do, and stops.

Run the script again while the demo is running and it reuses the running router and demo and
shows the QR code again.

## Add the robots

Each demo robot is a Dashboard with controls. Give the robots about half a minute after the QR
code appears: they start after the router does.

### Add the mobile robot

1. In Conduit, open **Dashboards** and tap **New Dashboard**. **Add to Dashboard** opens.
2. Under **Controls · optional**, tap **Mobile robot** to open its list, then **Stick, controller,
   keys**. The Dashboard is named "Mobile Robot".
3. The QR code has connected Conduit to the demo. If the tag under the Dashboard's name says
   **Offline**, tap it for the reason.
4. Under **Suggested**, tap the rows of the map (`/map`), the camera (`/camera/image_raw/compressed`,
   its JPEG topic), the speed (`/odom`) and the battery (`/battery_state`). The first one gets the
   largest part of the Dashboard. The speed
   and the battery are plots: the second one you tap asks where it goes, **New Plot** or, under
   **Add to Plot**, the first one's plot. **Suggested** offers the 3D LiDAR's point cloud
   (`/points`) too.
5. The **Navigation goal** row (`/navigate_to_pose`) is checked by itself, now that the Dashboard has
   the stick and a map. If it still has a plus, tap it.
6. For the diagnostics, tap `/diagnostics` under **Topics**, and for the log of the robots'
   nodes `/rosout` (Conduit 3.2).
7. On an iPhone, tap **Done**.

### Add the robot arm

1. Back in **Dashboards**, tap **New Dashboard** again.
2. Under **Controls · optional**, tap **Robot arm** to open its list, then **HOLD, Align,
   gripper**. Conduit reads the arm from the demo: its Servo node, its joint states, its gripper and,
   from its SRDF and URDF, its base frame and the gripper's positions. The row then says "Servo on /servo_node · panda_link0", and the
   Dashboard is named "Robot Arm".
3. If Conduit asks "Pause Sensors While Driving?", tap **Pause and Drive**: the arm's controls
   use ARKit, which needs the camera to itself, so this device's camera sensors (and Illuminance)
   pause while the Dashboard is open and start again when you leave it.
4. Under **Suggested**, tap the row of the robot model (`/robot_description`) for the arm in 3D, then
   the rows of the wrist camera (`/wrist_camera/image_raw/compressed`) and the head camera
   (`/head_camera/image_raw/compressed`). **Suggested** offers the head camera's point cloud
   (`/head_camera/points`) too.
5. On an iPhone, tap **Done**.

Nothing is typed by hand: the demo uses the usual names of a real robot, so Conduit finds them.
See [Make a Dashboard](dashboards.md#make-a-dashboard). Both Dashboards are cards in
**Dashboards** from now on: tap a card to open it.

## What each robot shows

### The mobile robot

- The camera view is drawn from the map, as if seen from the robot, so you see the walls ahead.
- While nobody drives it, the robot drives laps around the pillars by itself, so the camera,
  the scan and the pose keep moving. It goes on while its Dashboard is only open. It stops
  from your first touch of the stick, because the Dashboard then sends Joy until it closes, and while
  a navigation goal runs; it starts again 5 s after. On a PC
  with ROS 2 it stands still until you drive it, because there the demo shares the PC's own ROS 2
  graph.
- The map shows the robot's pose and the laser scan.
- The point cloud (`/points`) is a 3D LiDAR's: sixteen rings of 720 points between 15° down and
  15° up, ten times a second, 11,520 points a cloud. Like the camera view it is drawn from the
  map, so you see the floor around the robot as circles and the walls, which are 1 m high, as
  bands that move as the robot drives. Each point has an intensity: walls return more than the
  floor.
- The stick drives the robot. For a navigation goal, tap the flag, then touch the goal on the map
  and drag toward the way the robot should face: Nav2 plans the route there, and **Cancel goal**
  stops it. See [Drive a mobile robot](mobile-robot.md).
- From Conduit 3.2, the map also shows the robot's footprint, and Nav2's plan while the robot drives
  to a goal. Under **Layers** in the map's menu, switch on **Global Costmap** and **Local Costmap** to see
  what Nav2 keeps away from ([Nav2's layers](panel-map.md#nav2s-layers)). The demo robot always
  knows where it is, so it has no **Particles**; **Set Initial Pose…** moves the simulated robot to the
  place you drag.
- The speed and battery plots and the diagnostics show live values. Pinch a plot for more time, and
  drag it sideways to go back ([Plots](panels.md#plots)).

### The robot arm

- Point the phone at the arm's front and tap **Align**. Then hold **HOLD** and move the phone:
  the arm's hand follows, through MoveIt Servo. See [Teleoperate a robot arm](robot-arm.md).
- **Poses** lists the arm's named poses (ready, extended and transport) and sends the arm there.
- The gripper arc opens and closes the fingers, and shows how far they are open.
- The wrist camera shows what the hand sees, and the head camera, above and behind the arm,
  shows the arm, the table and the cubes. Both run at about 10 Hz and 320 x 240 by design. The
  arm moves at normal speed, and no GPU is needed.
- The head camera sees depth too. Its point cloud (`/head_camera/points`) shows the arm, the
  table, the cubes and the tray in their colours: 320 x 240 points, about five times a second.
  The demo makes it only while a Dashboard shows it.
- Three small cubes (red, green and blue) and a tray are on a table within reach: try to pick one
  up and put it in the tray.
- The cubes and the tray are markers as well (`/object_markers`), where the simulator has them.
  With Conduit 3.3, open the menu of the arm's 3D panel, tap **Add Topic…** and pick the topic:
  you see the arm and what it can pick up in one view, from any side, without a camera.

Both robots report to `/diagnostics`, so a diagnostics panel on it lists both.

Both robots show their real shape in a 3D panel with nothing to run: the demo starts the
[mesh helper](robot-shape.md) for you, next to the robots.

Every camera also publishes a JPEG copy next to its raw image: `/camera/image_raw/compressed`
on the mobile robot, `/wrist_camera/image_raw/compressed` and `/head_camera/image_raw/compressed`
on the arm. **Suggested** offers the JPEG copies; the raw images are under **Topics** if you want to
try them.

## With ROS 2 on the PC

On a Linux PC with ROS 2, the script with `--demo` pairs your phone with that PC as usual and adds
the demo robots too. The demo joins the PC's own ROS 2 graph, with the PC's RMW and
domain, and the QR code carries the PC's settings. The demo image matches the PC's distribution
(Rolling uses the Lyrical image).

The demo uses the usual names of a real robot, such as `/map`, `/odom`, `/scan`, `/points`,
`/camera/image_raw` and `/joint_states`, and the usual frames, such as `map`, `odom` and
`base_link`. `/tf`, `/tf_static` and `/diagnostics` are shared and never collide; on `/tf` and
`/tf_static`, frames with the same name do. If your PC's graph already uses one of the demo's
names, for example a robot that already publishes `/map`, the script prints the names that
collide, skips the demo and carries on with pairing. A [mesh helper](robot-shape.md) that
already runs on the PC collides too, on `/conduit/meshes/index`: the demo brings its own, so
stop yours first.

The demo checks the names once, when it starts. Stop it before you start your own robot on the
same PC (`docker stop -t 30 conduit-demo`, see [Stop the demo](#stop-the-demo)); otherwise both
use the same names.

## Stop the demo

The demo keeps running after the script ends. Stop it with:

```bash
docker stop -t 30 conduit-demo
```

The container takes up to about 20 seconds to shut down. Start it again by running the one-liner.
On a computer without ROS 2 the router container keeps running too; stop it after the demo with
`docker stop conduit-router`.

## Troubleshooting

- **The script says Docker is not running.** Start Docker Desktop (Mac) or the Docker service
  (Linux) and run the script again.
- **The script says the router's port cannot be reached.** Some Docker runtimes (Colima, some
  OrbStack setups) publish ports on this computer only, and a firewall may block the rest. Use
  Docker Desktop on a Mac, or allow the connections.
- **Conduit never checks in.** See [Connect with a QR code](pair.md#troubleshooting). On a Mac,
  if the macOS firewall is on, let Docker accept incoming connections in System Settings > Network >
  Firewall > Options.
- **"No topics found on the ROS 2 host" right after pairing.** The QR code appears as soon as the
  router is ready, but the robots take about 20 to 30 seconds more to come up. Wait about half a
  minute: Add to Dashboard lists the topics once they are there.
- **Robot arm says "Waiting for a MoveIt Servo node on the ROS 2 host…".** The arm is still
  starting. Wait: the list offers the controls once its Servo node runs.
- **The arm's row says "HOLD, Align" and `base_link`.** The arm's descriptions were not up yet when
  Conduit read them. Tap **Remove** on the row, then add the controls again.
