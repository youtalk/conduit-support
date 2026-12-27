---
title: Drive a mobile robot
description: Drive a ROS 2 mobile robot from a Conduit Dashboard with the stick, a game controller or the keyboard, watch Nav2's plans and costmaps on its map, send it goals, set its initial pose, and run conduit_teleop with a watchdog on the host.
---

# Drive a mobile robot

A Dashboard with **Mobile robot** controls drives a mobile robot. Its panels show the robot's
camera, its map with the robot and its LaserScan, its speed, battery and diagnostics, and the
stick, a game controller or a keyboard drive it.

Conduit sends `sensor_msgs/Joy` at 50 Hz while the Dashboard is open and the robot link is up,
reliable with KEEP_LAST 1, on the Dashboard's **Joy output** topic (`/joy` unless you change it).
The layout is that of the ROS 2 `joy` package's `game_controller_node`, so `teleop_twist_joy`
reads it as it reads a gamepad. On the host, [`conduit_teleop`](#host-setup) turns it into
velocity commands.

<div class="conduit-video"><iframe src="https://www.youtube.com/embed/B694Cy0oDAM" title="Conduit 3: drive a robot through its own camera and map from your iPhone" loading="lazy" allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share" referrerpolicy="strict-origin-when-cross-origin" allowfullscreen></iframe></div>

<div class="conduit-grid conduit-grid--shots">
<figure>
<img class="conduit-shot" src="../assets/img/robots-dashboard-mobile.png" alt="A mobile robot's Dashboard on an iPhone: the robot's camera over its map with the laser scan, a speed chip, a diagnostics chip and the stick" loading="lazy">
<figcaption><strong>Mobile robot</strong>The robot's camera and map as panels, and the stick to drive it.</figcaption>
</figure>
</div>

## Make a mobile robot Dashboard

Start as in [Make a robot Dashboard](robots.md#make-a-robot-dashboard). Then, in
**Add to Dashboard**:

1. Under **Controls · optional**, tap **Mobile robot** to open its list, then **Stick, controller,
   keys**. The Dashboard gets the stick, a game controller and the keys, sending Joy on `/joy`
   ("Joy on /joy"). Nothing is read from the robot for it, so you can add it offline. A Dashboard
   that still has its automatic name is named "Mobile Robot".
2. Under **Suggested**, tap the panels you want, the one that needs the most room first: **Map**,
   **Camera**, **Speed** (the forward speed of an Odometry topic), **Battery** (the charge of a
   BatteryState topic) and **Point cloud** (a [3D panel](panel-3d.md)). Each row is
   a topic of the ROS 2 host: its one topic of that type, or among several the one with the usual
   name (`/camera/image_raw`, `/map`, `/odom`, `/battery_state`). Where the host publishes a
   camera's compressed topic next to its raw image, the compressed one is suggested
   (`/camera/image_raw/compressed`). Nothing is added by itself, and **Suggested** lists the
   host's topics only while the app is online.
3. To send the robot to a place on its map, tap the robot's **Navigation goal** row (see
   [Navigation goals](#navigation-goals)).
4. Add anything else from **ROS 2 topics**, such as the robot's `DiagnosticArray` topic, which
   is not suggested.

<div class="conduit-grid conduit-grid--shots">
<figure>
<img class="conduit-shot" src="../assets/img/robots-add-mobile.png" alt="Add to Dashboard with the list of Mobile robot open: the stick and the Navigation goal with Remove, and the suggested map, camera, speed and battery panels" loading="lazy">
<figcaption><strong>Add to Dashboard</strong>Mobile robot lists the stick, the navigation goal and the panels a mobile robot usually has.</figcaption>
</figure>
</div>

The next time Add to Dashboard opens, its lists are closed, and the button says what the Dashboard
has: "Stick, goal, 2 panels". Tap it for the rows.

To send Joy to another topic, open **Edit** and change **Joy output** under **Controls**. An empty
field is saved as `/joy`. **Remove** on the **Stick, controller, keys** row takes out the stick
alone, and asks first while the Joy output is not `/joy`; **Remove** on the **Navigation goal** row
takes out the goal. **Remove** at the end of the **Controls** heading in Edit takes the controls out.
The Dashboard keeps its panels.

A mobile robot saved in Conduit 3.0 opens as the Dashboard it became: its camera, its map (with
its frames, LaserScan and Nav2 action), its speed and battery as chips, its diagnostics as a chip,
and Mobile robot controls on its Joy output.

## Drive

### Where the controls are

- **iPhone:** the stick is in the bottom corner under the thumb of the hand that holds the phone
  (the right hand unless you change **Hand** in Drive settings), held upright or on its side.
  Turning the phone lets go of every input, so press again to drive.
- **iPad and Mac:** the stick is in the bottom leading corner, larger where the window is wide
  enough.
- The **Drive settings** dial is in the Dashboard's bar, and in the row of a picture, a map or a 3D
  panel that fills the screen, next to the flag of a [navigation goal](#navigation-goals).
- Beside the stick (above it on an upright iPhone) Conduit says what stops it from driving
  ("Offline", "Paused while a panel is open", "Release and touch again to drive"), the goal's
  status, and on an iPad or a Mac with a keyboard connected "Space + arrows or WASD to drive".
  While the app is offline there is a **Go Online** button under "Offline".
- The "Controller connected" chip is next to the stick while a game controller is connected.

You drive over the grid, and over a picture, a map or a 3D panel that fills the screen. While any
other panel fills the screen (a plot, the diagnostics, a log, a message) the stick is gone and nothing drives
("Paused while a panel is open").

### Drive settings

- **Max speed:** 25%, 50%, 75% or 100% of the stick's full travel, for the forward speed and the
  turn rate alike. It applies to the stick, the keyboard and a game controller's left stick. It
  starts at 50% each time you open the Dashboard. Changing it while you drive releases every
  input until you press again, so the robot never jumps to the new speed.
- **Hand** (iPhone): **Left hand** or **Right hand**, the hand that holds the phone. Conduit keeps
  it for each Dashboard on this device.

The robot keeps driving while Drive settings is open.

### Inputs

| input | Joy field | role |
| --- | --- | --- |
| stick, keys or left stick up / down | `axes[1]` (up +) | `linear.x` |
| stick, keys or left stick left / right | `axes[0]` (left +) | `angular.z` |
| touching the stick, Space, or the left shoulder | `buttons[9]` | deadman (`enable_button`) |
| right shoulder | `buttons[10]` | not used: turbo is off, and Conduit masks it unless the deadman is held |

See [Joy layout](teleop.md#joy-layout) for every axis and button.

- **Stick:** the touch input in every case, also with VoiceOver and with a game controller
  connected. Touch it to drive and lift your finger to stop.
- **Game controllers** (Xbox, PlayStation, MFi): hold LB / L1 and use the left stick. You can use
  the controller and the stick alike; while both hold the deadman, the controller drives.
- **Hardware keyboard** (a Mac, or an iPad with a keyboard): hold Space and use the arrows or
  WASD, while the stick is on screen. The keys drive at the Max speed. Settings → Help →
  **Keyboard Shortcuts** lists them.
- **VoiceOver:** the stick takes direct touch. It is labelled "Drive joystick" with the hint
  "Drag to drive; lift your finger to stop", and VoiceOver announces "Driving" and "Stopped".

## The map

A map panel draws an `OccupancyGrid`, the robot on it and a LaserScan over it.

- **The robot** is placed by the transform from the map's frame to the robot's frame, read from
  `/tf` and `/tf_static` at the latest time. Without it the panel says so, for example "No TF map →
  base_link", and the map still shows.
- **The LaserScan** is found by itself: the host's one LaserScan topic, or among several `/scan`.
  It is placed with TF at the scan's own stamp. Pick another one, or **None**, under **LaserScan:**
  in the map's menu. A LaserScan topic tapped in Add to Dashboard goes onto the Dashboard's map,
  or without a map into a panel that shows the scan alone around the robot.
- **Frames…** in the map's menu sets the **Map frame** and the **Robot frame**. Leave a field
  empty and the panel finds the frame: the frame the map names (`map` if it names none), and the
  `child_frame_id` of the robot's Odometry topic (the host's one Odometry topic, or `/odom`;
  `base_link` until one has arrived).

Pinch to zoom between 0.5× and 20×, drag to move, and double-tap to fit the whole map. Conduit
keeps where each map panel was left on this device. In a tile, a tap shows the map full screen.

### Nav2's layers

From Conduit 3.2 a map shows what Nav2 publishes around it. **Layers** in the map's menu switches
each one, and the choice is saved with the panel:

| Layer | Drawn as | At first | Topic beside `/map` |
| --- | --- | --- | --- |
| **Plan** | A green line: the way to the goal | On | `/plan` |
| **Local Plan** | A thicker orange line: what the controller follows now | On | `/local_plan`, `/controller_server/optimal_path` or `/optimal_trajectory` |
| **Footprint** | A red outline of the robot | On | `/local_costmap/published_footprint` or `/global_costmap/published_footprint` |
| **Global Costmap** | A picture over the map | Off | `/global_costmap/costmap` |
| **Local Costmap** | A picture around the robot | Off | `/local_costmap/costmap` |
| **Particles** | Short pink arrows: where AMCL holds the robot to be | Off | `/particle_cloud` |

- There is nothing to set up: Conduit finds the topics by Nav2's names, in the namespace of the
  map's topic. For a map on `/tb3/map` it looks for `/tb3/plan`. A row that says "None found" has
  no such topic on the host.
- A costmap has the colors of RViz's costmap view: a cost goes from blue to red, cyan is where the
  robot would touch an obstacle, and purple is the obstacle. The map shows through.
- A costmap and the particles are read only while they are switched on. A costmap follows Nav2's
  `costmap_updates` too, so `always_send_full_costmap: false` works.
- A corner window shows the plan and the footprint only.

<div class="conduit-grid conduit-grid--shots">
<figure>
<img class="conduit-shot" src="../assets/img/robots-map-layers.png" alt="A map that fills an iPhone's screen while the robot drives to a goal: the plan in green, the local plan in orange, the footprint around the robot, the global costmap over the map and the local costmap around the robot" loading="lazy">
<figcaption><strong>Layers</strong>The plan, the local plan, the footprint and both costmaps, on the way to a goal.</figcaption>
</figure>
</div>

### Set the robot's initial pose

A robot that localizes on a map, with AMCL for example, has to be told once where it is. From
Conduit 3.2 you can do that on the map panel, as with RViz's **2D Pose Estimate**:

1. In the map's menu, choose **Set Initial Pose…**. While the robot's place is not known, the map
   says "Robot's pose is unknown" and has the same button beside it.
2. Touch where the robot is and drag toward its heading. A dimmed arrow stays there until the robot
   appears on the map.

Conduit publishes one `geometry_msgs/PoseWithCovarianceStamped` on `/initialpose`, in the namespace
of the map's topic. Nothing moves, so a Dashboard that only watches can do it too.

<div class="conduit-grid conduit-grid--shots">
<figure>
<img class="conduit-shot" src="../assets/img/robots-initial-pose.png" alt="A map full screen on an iPhone with a blue arrow being dragged from where the robot is toward its heading, and the line: Touch where the robot is and drag toward its heading" loading="lazy">
<figcaption><strong>Initial pose</strong>Touch where the robot is, and drag toward its heading.</figcaption>
</figure>
</div>

The menu has the item while a node of the host listens to `/initialpose` beside the map's topic, as
AMCL and slam_toolbox do, or while the host lists AMCL's `/amcl_pose`. From Conduit 3.4 a
[3D panel](panel-3d.md) has it too.

## Navigation goals

A navigation goal sends the robot to a place you touch on its map, through Nav2's
`nav2_msgs/action/NavigateToPose` action. It needs a map panel, and it works without the
stick too.

In Add to Dashboard, under **Mobile robot**, each NavigateToPose action the host has is a
**Navigation goal** row, such as "/navigate_to_pose · on the map of /map". Tap it: the goals go on
the Dashboard's first map panel. From Conduit 3.2 the tap adds the host's map too where the
Dashboard has none, and a Dashboard with the stick and a map gets the goal by itself while the
host has one such action. In
**Edit**, **Navigation goal** under **Controls** names the action; an empty field takes the flag
off the map.

To send a goal:

1. Tap the flag in the Dashboard's bar, or in the row of the map while it fills the screen. The
   banner says "Touch the goal and drag toward the heading" ("Click the goal…" on a Mac).
2. Touch the goal on the map and drag toward the way the robot should face. A tap without a drag
   points the goal away from the robot.

From Conduit 3.3 two fingers zoom and move the map while the flag is up, and never send a goal: only a
finger that is alone on the map until you lift it does.

The flag is there while the goal's map is a tile or fills the screen, not while it is a corner
window. It is dimmed until a map has arrived and Conduit sees the action on the host; without the
action the banner says "This robot has no Nav2 NavigateToPose action". Tap the flag again to stop
placing a goal. Until you close it or use the flag, a tip under the flag, "Send the robot
somewhere", says how.

<div class="conduit-grid conduit-grid--shots">
<figure>
<img class="conduit-shot" src="../assets/img/robots-map-goal.png" alt="A map that fills the screen with a goal flag, the banner Driving to the goal and Cancel goal above the stick, and the camera in a corner window" loading="lazy">
<figcaption><strong>Navigation goal</strong>The robot on its way to the goal, with the goal's status and Cancel goal above the stick.</figcaption>
</figure>
</div>

Conduit sends the goal as a pose in the map's frame, with a zero stamp (the latest transform) and
Nav2's default behavior tree, like RViz's **2D Goal Pose** tool. It waits up to 2 s for the action
server. The banner then follows the goal: "Sending goal…", "Driving to the goal", and "Goal
reached", or "Nav2 refused the goal", "Nav2 aborted the goal: …" (with Nav2's reason), "Goal
canceled". If the goal cannot be sent, the banner says why, for example "Cannot send goal: Nav2's
NavigateToPose action was not found" or "Cannot send goal: Nav2 did not answer the goal". A goal
that was reached or canceled stays on the map for 5 s; one that ended with a warning stays until
the next goal or until you leave the Dashboard.

While a goal is on its way, a red **Cancel goal** button sits right above the stick: tap it to
ask Nav2 to stop ("Canceling goal…", then "Goal canceled"). A new goal cancels the one on its way
first, and leaving the Dashboard cancels it too. If Nav2 does not confirm, the banner says "Cancel
not confirmed — check the robot"; if the link is lost, "Goal status unknown — the link was lost".
Cancelling needs the link: a goal Nav2 has accepted runs on the robot.

### Goals in 3D, and robots without Nav2

From Conduit 3.4:

- **A 3D panel takes goals** as a map does. It goes to **Top**, the view from above, while you place
  one. A Dashboard with a map and a 3D panel uses the map, or the panel that fills the screen.
- **A robot without Nav2** can take goals on a topic: Conduit publishes one
  `geometry_msgs/PoseStamped`. Each topic a node listens to with this type is a **Navigation goal** row.
  A topic named `goal_pose` or `goal` is used by itself when it is the only one. A topic does not
  report progress, so the Dashboard says "Goal sent to …" and has no **Cancel goal**: have another way
  to stop the robot, such as a [button](panels.md#buttons).
- **Send Goals To** in the panel's menu chooses between several Nav2 servers or several topics.

### Free time

Without Conduit Plus, a goal on its way when the weekly free time runs out may finish, for at most
5 more minutes ("Free time is up. The robot is finishing its goal (up to 5 min).") and is then
canceled ("Goal canceled — free time is up."); new goals are off.

## Pictures and corner windows

- Pinch a picture to zoom it, drag to move it, and double-tap to zoom in and back out. The robot
  keeps driving. A picture that fills the screen shows its topic, frame rate, latency, size and
  encoding at the top.
- **Window** in a picture's menu makes it a corner window: it floats over the grid and over a
  panel that fills the screen, so the camera stays in view while the map fills the screen. A
  corner window never rests over the stick, Cancel goal or the banners. A map in a corner window
  is a small map that takes no goal.
- Tapping a chip opens its panel, and nothing drives while it is open ("Paused while a panel is
  open").
- **Picture in Picture:** on an iPhone or an iPad, leaving the app puts a picture of the
  Dashboard into the system's window. Nothing drives while Conduit is in the background. On a
  Mac, **Enter Picture in Picture** is in a picture's menu, and leaving the Dashboard stops its
  controls also while its picture stays in the window.

## What stops the robot

!!! danger "Not an emergency stop"
    Neither Conduit nor `conduit_teleop` is a safety system. Releasing the controls stops
    Conduit's commands; that cannot stop a robot whose controller keeps the last command, and it
    does nothing when the network is gone. Keep the robot's own emergency stop within reach.

- **Letting go** of the stick, LB / L1 or Space sends Joy with the deadman released, and
  `teleop_twist_joy` sends one zero twist.
- **Something over the Dashboard** (Add to Dashboard, Edit, a question, an alert, the paywall, a
  chip's panel), or a panel that fills the screen and is not a picture, a map or a 3D panel (a
  plot, the diagnostics, a log, a message): Conduit sends released Joy, and the banner says
  "Paused while a panel is open".
- **Leaving the app:** Conduit sends released Joy before it goes, and the banner says "Paused while
  Conduit is inactive".
- **A lost robot link:** Conduit sends only released Joy, which may not reach the robot, and the
  banner says "Offline". The watchdog on the host stops the robot.
- **Leaving the Dashboard** (another tab or Dashboard, closing or deleting it, removing its
  controls, changing its Joy output): nothing drives from that moment; Conduit sends released Joy,
  closes the Joy output and cancels a goal on its way.
- **Free time running out** (without Conduit Plus): a stick that is held is not cut off; Conduit
  waits until you let go, for 5 minutes at most, then stops the robot and goes offline.

After a pause, a lost link, leaving the app, a turn of the phone, a panel going full screen or
back, or a Max speed change, nothing drives until you let go of every input and press again.
While you still hold one, the banner says "Release and touch again to drive".

On the host, `conduit_teleop`'s watchdog stops the robot when Joy stops arriving
([Host setup](#host-setup)).

## Host setup

Install `conduit_teleop` as described in [Teleoperation → Host setup](teleop.md#host-setup-with-conduit_teleop)
and run it with its default `joy_topic` (`/joy`):

```bash
ros2 launch conduit_teleop conduit_teleop.launch.py
```

See [Teleoperation → Drive from a Dashboard](teleop.md#drive-from-a-dashboard) for how the two
Joy sources share a host.

`conduit_teleop` runs `teleop_twist_joy` with Conduit's parameter file and a watchdog. With the
shipped file, full stick is 0.5 m/s and 1.0 rad/s, so the starting Max speed of 50% tops out at
0.25 m/s and 0.5 rad/s. The watchdog forwards `teleop_twist_joy`'s `Twist` to `cmd_vel` while the
newest Joy is younger than 0.5 s. When the Joy goes stale it publishes zero twists at 10 Hz for
1 s and then stays silent until Joy resumes (it is also silent before the first Joy), so it does
not fight Nav2 or another `cmd_vel` publisher.

The Game Controller sensor publishes `<namespace>/joy` (`/conduit/joy` by default), and a
Dashboard's Joy output is `/joy` by default. Run `conduit_teleop` on one of them, not both. If you
set the Joy output to the sensor's topic while the sensor is on, Conduit asks "Pause Sensors While
Driving?" before the controls start: **Pause and Drive** pauses the sensor while the Dashboard is
open, and **Cancel** closes the Dashboard (or, right after you added the stick, takes the
controls out again).

## Kachaka

The [kachaka-api](https://github.com/pf-robotics/kachaka-api) ROS 2 bridge takes velocity on
`/kachaka/manual_control/cmd_vel` once manual control is enabled. On the host, run
`conduit_teleop`'s Kachaka launch file, which sets both up and drives at Kachaka's own speeds
([Teleoperation → Kachaka](teleop.md#kachaka)). It starts `conduit_teleop` itself, so use it
instead of `conduit_teleop.launch.py`, not together with it:

```bash
ros2 launch conduit_teleop kachaka.launch.py
```

Dashboard: **Mobile robot** controls on the Joy output `/joy`, a picture of
`/kachaka/front_camera/image_raw/compressed`, a map of `/kachaka/mapping/map`, and the LaserScan,
Odometry and Battery topics the bridge lists. If the map says "No TF map → base_link", set
**Robot frame** to `base_footprint` in its **Frames…**.

## When something is wrong

| What you see | What to check |
| --- | --- |
| "Offline" with **Go Online** beside the stick | The app is offline. Tap **Go Online** |
| "Offline" while the app is online | The link to the robot is lost. Driving needs a fresh press once it is back |
| "Connecting…" beside the stick | The controls wait for the robot link |
| "Release and touch again to drive" | Let go of the stick, the keys and the controller, then press again |
| "Paused while a panel is open" | Close what lies over the Dashboard, or leave the plot, diagnostics, log, message or buttons that fill the screen |
| "Cannot send Joy: …" | Conduit could not make the Joy output. Leave the Dashboard and open it again |
| "Dashboard expects DDS · domain 123 · Jazzy" | The Dashboard was saved with another connection. **Edit** offers **Use the app settings for this Dashboard** |
| You hold the stick but the robot does not move | `ros2 topic hz /joy` on the host (or the Joy output you set), and that `conduit_teleop` listens on that topic |
| "No TF map → base_link" (with your frames) | The transform from the map's frame to the robot's is not published, or the panel found the wrong frame: set it in **Frames…** |
| "Robot's pose is unknown" | The robot's localizer does not know yet where the robot is: [set its initial pose](#set-the-robots-initial-pose) |
| **Set Initial Pose…** is not in the map's menu | No node of the host listens to `/initialpose` in the namespace of the map's topic: the localizer is not running, or it takes no initial pose |
| "Plan: None found" (or another layer) in the map's menu | The host lists no topic of [that name](#nav2s-layers) and type in the namespace of the map's topic |
| **Particles** is on and shows nothing | AMCL sends its particles when the robot has moved. Drive a little |
| The flag is dimmed, or "This robot has no Nav2 NavigateToPose action" | No map has arrived yet, or the host does not list the goal's NavigateToPose action |
| "Needs a map panel" on a Navigation goal row | The host lists no map: start the map's node, or add a map panel first |
| "Pause Sensors While Driving?" | The Joy output is the Game Controller sensor's topic; see [Host setup](#host-setup) |
