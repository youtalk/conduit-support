---
title: Robots
description: Watch a ROS 2 robot's camera, map, plots, log and diagnostics in a Dashboard on your iPhone, iPad or Mac, and drive the robot from the same screen.
---

# Robots

Conduit subscribes as well as publishes. A robot is a **Dashboard** with controls: its
[panels](panels.md) show the robot's topics as pictures, maps, 3D views, plots, logs, messages and
diagnostics, and its controls drive the robot from the same screen. A Dashboard that drives has one
of two control sets:

- **Mobile robot**: drive with the on-screen stick, a game controller or a hardware keyboard,
  and send the robot to a place on a map panel with a **Navigation goal**. Conduit sends
  `sensor_msgs/Joy`, to `/joy` unless you change it; [`conduit_teleop`](teleop.md) on the robot
  turns it into velocity commands. See [Drive a mobile robot](robots-mobile.md).
- **Robot arm**: hold **HOLD** and move your iPhone or iPad, and a [MoveIt Servo](robots-arm.md)
  arm follows. **Align**, the **gripper** arc and **Poses** (the named poses of the robot's SRDF)
  are on the same screen. On a Mac, Robot arm controls only show the arm's status: moving the arm
  needs an iPhone or iPad. See [Teleoperate a robot arm](robots-arm.md).

From Conduit 3.4 there is a third, **Vehicle**, for a car that runs the open-source stack Autoware.
It has no stick: you set a goal in 3D and hold **Autonomous**. See [Send a vehicle](#send-a-vehicle).

A Dashboard without controls shows its panels and drives nothing. Robots saved
in Conduit 3.0 are kept: each is a card in **Dashboards** and opens as the Dashboard it became,
with the topics and controls you saved.

<div class="conduit-grid conduit-grid--shots">
<figure>
<img class="conduit-shot" src="../assets/img/robots-dashboard-mobile.png" alt="A mobile robot's Dashboard on an iPhone: the robot's camera over its map with the laser scan, a speed chip, a diagnostics chip and the stick" loading="lazy">
<figcaption><strong>Mobile robot</strong>The robot's camera and map as panels, and the stick to drive it.</figcaption>
</figure>
<figure>
<img class="conduit-shot" src="../assets/img/robots-arm-portrait.png" alt="A robot arm's Dashboard on an upright iPhone: the wrist and head cameras, HOLD with the gripper arc in the bottom right corner, and Poses above Align in the bottom left" loading="lazy">
<figcaption><strong>Robot arm</strong>Held in one hand: HOLD and the gripper arc under the thumb, Poses and Align in the other corner.</figcaption>
</figure>
</div>

No robot? [Try the demo robots](robots-demo.md): one command starts a simulated mobile robot and a
simulated robot arm.

## Demo videos

Conduit 3.1 on the big screen: a Dashboard built on an iPad, a plot that takes more fields, a
panel full screen with corner windows, and the same robot on a Mac with Picture in Picture. Below
it, Conduit 3 in real time: a Kachaka driven from the iPhone through its own camera and map, and a
Maker Arm that follows the iPhone through MoveIt Servo.

<div class="conduit-grid">
<figure class="conduit-wide">
<div class="conduit-video"><iframe src="https://www.youtube.com/embed/n_DDslc6YGA" title="Conduit 3.1: Dashboards on iPad and Mac" loading="lazy" allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share" referrerpolicy="strict-origin-when-cross-origin" allowfullscreen></iframe></div>
<figcaption><strong>Conduit 3.1</strong>Build a Dashboard on an iPad, add fields to a plot, and watch the robot on a Mac.</figcaption>
</figure>
<figure>
<div class="conduit-video"><iframe src="https://www.youtube.com/embed/B694Cy0oDAM" title="Conduit 3: drive a robot through its own camera and map from your iPhone" loading="lazy" allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share" referrerpolicy="strict-origin-when-cross-origin" allowfullscreen></iframe></div>
<figcaption><strong>Drive a mobile robot</strong>Drive through the robot's own camera and map. See <a href="../robots-mobile/">Mobile robots</a>.</figcaption>
</figure>
<figure>
<div class="conduit-video"><iframe src="https://www.youtube.com/embed/uh4nqTR3q_o" title="Conduit 3: move a real robot arm by moving your iPhone" loading="lazy" allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share" referrerpolicy="strict-origin-when-cross-origin" allowfullscreen></iframe></div>
<figcaption><strong>Move a robot arm</strong>Hold HOLD and move the iPhone; MoveIt Servo follows. See <a href="../robots-arm/">Robot arms</a>.</figcaption>
</figure>
</div>

## What you need

- A ROS 2 host (Humble, Jazzy, Kilted, Lyrical or Rolling) reachable over Zenoh or DDS with the
  same settings Conduit already uses for publishing: **Transport**, **Domain ID** and
  **Distribution** in Settings. One connection serves the whole app.
- For a mobile robot: `conduit_teleop` on the host ([setup](teleop.md)), and Nav2 for navigation
  goals. Conduit sends a goal to a `nav2_msgs/action/NavigateToPose` action server, such as Nav2's
  `/navigate_to_pose`.
- For a robot arm: MoveIt Servo from Jazzy or later with the Servo overlay
  ([host setup](robots-arm.md#host-setup)). A `control_msgs/action/GripperCommand` server gives
  the gripper arc, and a `move_group` that publishes the SRDF on `/robot_description_semantic`
  gives **Poses** ([Named poses](robots-arm.md#named-poses)).
- For the robot's real shape in a 3D panel: the mesh helper, one command on the robot
  ([Show the robot's shape](robot-shape.md)).

## Make a robot Dashboard

1. Open **Dashboards** and tap **New Dashboard**. Conduit saves an empty Dashboard and opens it
   with **Add to Dashboard**.

2. Under **Controls · optional**, tap **Mobile robot** or **Robot arm**. The button opens the
   robot's list and adds nothing by itself: tap a row to add it, and **Remove** on the row to take it
   out.

    - **Mobile robot**: **Stick, controller, keys** is there online and offline. It sends Joy on
      `/joy` (the row says "Joy on /joy"); change the topic later in **Edit** (**Joy output**).
    - **Robot arm**: **HOLD, Align, gripper** ("Servo on /servo_node") is there once the host runs a
      MoveIt Servo node; until then the list says "Waiting for a MoveIt Servo node on the ROS 2
      host…". Offline it offers **Go Online**. After the tap the list says "Reading the arm from the
      robot…": Conduit takes the joint states, the Servo node's twist
      topic, command type service and status topic, and the gripper action from the host's topics
      (the one topic of each type, or among several the one with the usual name, such as
      `/joint_states` and `/servo_node/delta_twist_cmds`), and the base frame, the gripper joint and
      the gripper's open and closed positions from the robot's SRDF and URDF. A name Conduit does
      not find gets its usual name, and without a gripper action there is no gripper arc; **Edit**
      changes them later. The row then names the frame the arm moves in too, for example "Servo on
      /servo_node · panda_link0". Where the host runs several Servo nodes, each has a row.
    - **Vehicle** (Conduit 3.4) is a third button here while the host runs Autoware. See
      [Send a vehicle](#send-a-vehicle).

    A Dashboard whose name is still the automatic one ("Dashboard", "Dashboard 2", …) takes the
    name of its controls, "Mobile Robot" or "Robot Arm". A name you gave it is kept.

3. Add panels. **Suggested** in the same list has the panels the robot usually has, each on the topic
   the host offers for it: a mobile robot's **Map**, **Camera**, **Speed** (from the odometry),
   **Battery** and **Point cloud**, an arm's **Robot model**, **Wrist camera**, **Head camera** and
   **Point cloud**. The first panel of a Dashboard gets the most room, so begin with the one you look
   at most: the list has it at the top. A camera is suggested on its compressed topic
   (`/camera/image_raw/compressed`) where the host publishes one.
   Nothing is added by itself: tap a row to add its panel. Every other topic that has a panel of
   its own, such as the diagnostics and the log (`/rosout`), is under **ROS 2 topics**, and this
   device's own topics are under **This Device**. From Conduit 3.2 the chips under the search field
   list one kind of panel at a time, a topic without a panel of its own shows its newest message,
   and a service such as "dock" can be a [button](panels.md#buttons). A map panel finds the robot's
   LaserScan, frames and Nav2 plans by itself; its menu (**LaserScan: …**, **Frames…**,
   **Layers**) sets them by hand. [Dashboard panels](panels.md) tells what each panel shows and
   how to use it.

4. For navigation goals, tap the **Navigation goal** row of the Nav2 action under **Mobile robot**.
   Goals are placed on the Dashboard's first map panel; from Conduit 3.2 the tap adds the host's map
   too where the Dashboard has none, and a Dashboard with the stick and a map gets the goal by
   itself while the host has one Nav2 action. From Conduit 3.3 only Mobile robot lists these rows,
   and a goal needs no stick: leave **Stick, controller, keys** out, or tap **Remove** on it.

5. On an iPhone, tap **Done**. The **+** in the Dashboard's bar opens Add to Dashboard again.

<div class="conduit-grid conduit-grid--shots">
<figure>
<img class="conduit-shot" src="../assets/img/robots-add-mobile.png" alt="Add to Dashboard with the list of Mobile robot open: the stick and the Navigation goal with Remove, and the suggested map, camera, speed and battery panels" loading="lazy">
<figcaption><strong>Add to Dashboard</strong>Mobile robot lists the stick, the navigation goal and the panels a mobile robot usually has.</figcaption>
</figure>
</div>

Each button says what the Dashboard has from its list, such as "Stick, goal, 2 panels", also while
the list is closed. A Dashboard moves one robot: a control of the other one says "Replaces the robot
arm controls" (or "mobile robot") and takes their place, and the panels stay. Without controls a
Dashboard only watches. When the controls have names set for this robot (read from it earlier, or
typed in Edit), Conduit asks before it takes them out, for example "Replace the robot arm
controls?".

Before Conduit 3.3 the button itself adds the controls, and a tap on the picked one takes them out.

### Send a vehicle

From Conduit 3.4 **Controls · optional** has the button **Vehicle** while the host publishes the mode
of a car that runs Autoware (`autoware_adapi_v1_msgs/msg/OperationModeState`). It opens a list of what
sends the car. Tap a row to add it:

- **Navigation goal** adds the goal and the 3D panel it is placed on, with the lanes and the car. Tap
  the flag, touch a lane and drag toward the heading. The car plans its route.
- **Autonomous, Stop** adds two buttons. Autonomous starts the car, so it is
  [Hold to Send](panels.md#buttons). Stop answers to a tap. Conduit adds the two together or, where
  the host does not offer both, neither.
- **Clear Route** adds a button that clears the route of a car that stands.

**Suggested** then lists the lanes, route and objects in 3D, and **Mode**, **Route** and **Speed** as
chips.

**Remove** on a row takes that control out, and the panels stay. The car keeps the mode it is in
([Safety](#safety)).

### Edit, rename and delete

The pencil on a card, or **Edit** in the Dashboard's options menu (**…**), opens **Edit**:

- **Dashboard**: the name. **Rename** in the menus does the same.
- **Connection**: only when the Dashboard was saved with another connection than the app's; its
  card then says so, for example "Dashboard expects DDS · domain 123 · Jazzy", and offers **Stop &
  edit settings**. **Use the app settings for this Dashboard** makes it use the app's connection.
  Jazzy and the later distributions share one wire format, so switching between them raises no
  warning; Humble and a later one do.
- **Panels**: reorder and remove them.
- **Controls**: the names the controls use. **Joy output** for a mobile robot; **Joint states**,
  **Servo twist**, **Servo command type**, **Servo status**, **Base frame**, **Gripper action**,
  **Gripper joint** and the gripper's **Open (m)** and **Closed (m)** for an arm; and
  **Navigation goal**, the Nav2 action the goals go to. An empty field uses the name shown in grey,
  and an empty Navigation goal takes the flag button off the map. **Remove** at the end of the
  Controls heading takes the control set out: the Dashboard keeps its panels and only watches.

Edit adds nothing: panels and controls are added in Add to Dashboard. Tap **Save** to keep the
changes.

### Give a Dashboard to somebody

From Conduit 3.4 **Share…** in the Dashboard's options menu (**…**) and in a card's context menu makes
a file of it (`.conduitdashboard`) and opens the share sheet. The file holds the panels, the buttons
with their values and the controls. It holds no address of your robot and no connection settings.

To open such a file, tap **Open File…** beside **New Dashboard** on the Dashboards tab and pick it. A
tap on the file in the Files app opens it too, and on a Mac there is **File → Open File…** (⌘O).

Whoever opens the file in Conduit sees the page **Add Dashboard**: what the Dashboard shows, what its
controls send and what each of its buttons sends. **Add** saves it as a new Dashboard. Opening a file
connects to nothing and presses nothing. Read **Its controls send** before you add a Dashboard you did
not make: controls send while the Dashboard is open, as zeros while nothing is touched.

<div class="conduit-grid conduit-grid--shots">
<figure>
<img class="conduit-shot" src="../assets/img/robots-share-dashboard.png" alt="The page Add Dashboard on an iPhone: a Dashboard named TurtleBot3 with four panels and four buttons, the topics it shows, Joy on /joy under Its controls send, and its buttons" loading="lazy">
<figcaption><strong>Add Dashboard</strong>What a file shows and sends, before it is added.</figcaption>
</figure>
</div>

### Delete a Dashboard

To delete a Dashboard, swipe its card to the left: a short swipe shows **Delete**, a long one
deletes it without asking. **Delete** in a card's context menu or the Dashboard's options menu
asks first.

## Open and go online

The Start button, at the top corner of the window, is the app's one online switch, and a
Dashboard uses the same connection.

- Tap a card to open its Dashboard. A Dashboard that has controls or a panel on a host topic goes
  online first, as Start would: Publish to ROS 2 with the sensors you switched on in Sensors (none
  is fine). The Dashboard then says so for a few seconds, for example "Online · publishing 3
  sensors". A Dashboard of this device's topics only opens at once, online or not.
- If a recording is running offline, Conduit asks "Publish & Record?" first: going online switches
  the recording to Publish & Record and starts a new recording file.
- If this week's free time is used up, the Conduit Plus paywall opens and the Dashboard does not.
- Inside a Dashboard, **Go Online** does the same: in Add to Dashboard, and under "Offline" in the
  controls.

A Dashboard stays open when Conduit goes offline or loses the robot: its panels and controls say
"Offline", and while Conduit is online it reconnects by itself. Before the controls run, Conduit
may ask "Pause Sensors While Driving?": Mobile robot controls pause the Game Controller sensor
when both would send Joy on one topic, and Robot arm controls pause this device's cameras and
Illuminance, because ARKit needs them. The answer holds for the Dashboard until Conduit goes
offline. Cancel takes back controls you have just picked, and otherwise closes the Dashboard.

Leaving or closing the Dashboard stops its controls and cancels a navigation goal that is still
running. Conduit stays online until you tap Stop on the Start button.

## Free time and Conduit Plus

Conduit is free for 5 hours of use every week, with every feature; Conduit Plus removes the
limit. Time counts while at least one of these runs, and only once when several do:

- **Driving**: a Dashboard's controls run on a connected robot, whether or not the robot moves.
  On iPhone and iPad this counts only while Conduit is in the foreground; a Mac counts in the
  background too.
- **Watching**: a live picture or live data from the ROS 2 host is on screen, on a Dashboard or
  in Picture in Picture. A Dashboard that only watches counts too.
- **Sending**: a ROS 2 subscriber is connected to a topic Conduit publishes.
- **Recording**: a recording runs, with or without a connection.

Being online uses no time by itself, and neither do the pictures and graphs of the device's own
sensors, on a Dashboard or anywhere else. The count is kept on each device, and a new week starts on
Monday at 00:00 in the device's time zone. The ticks around the Start button show how much is
left, and Settings → Conduit Plus says it in numbers. Conduit warns when 30 minutes are left, and
again at 5 minutes.

When the time runs out:

- A held stick or HOLD, a pose move that is still running, or a navigation goal the robot is
  still driving to gets up to 5 more minutes to end ("Free time is up. The robot is finishing its
  goal (up to 5 min).").
- Conduit then cancels the navigation goal, sends the controls' stop (Joy with the enable button
  released, zero twists), closes a running recording, goes offline and shows the Conduit Plus
  paywall. The Dashboard stays open, and its panels and controls say "Offline".
- Start and Go Online work again in the new week, or with Conduit Plus.

See [Conduit Plus](plus.md) for the plans.

## Safety

!!! warning "Conduit is not an emergency stop"
    Releasing the drive controls stops Conduit's commands. That cannot stop a robot whose
    controller keeps the last command, and it does nothing when the network is gone. Keep the
    robot's own emergency stop within reach.

- **Mobile robot**: letting go of the stick, the game controller or the keys sends Joy with the
  enable button released; Conduit sends Joy at 50 Hz while the controls run. Driving also stops,
  and needs a fresh touch afterwards ("Release and touch again to drive"), when something lies over
  the Dashboard (Add to Dashboard, Edit, an alert) or a panel other than a picture, a map or a
  3D panel fills the screen ("Paused while a panel is open"), when Conduit leaves the foreground
  ("Paused while Conduit is inactive"), when the link is lost ("Offline"), when the device turns,
  and when you leave the Dashboard. A picture, a map or a 3D panel that fills the screen does not pause the
  controls: you drive over it.
- Run `conduit_teleop` on the robot: its watchdog forwards velocity commands while the newest
  `/joy` is younger than 0.5 s. When Joy goes stale, for example because the phone dropped off
  Wi-Fi, it publishes zero velocity at 10 Hz for 1 s and then stays silent until Joy resumes (it
  is also silent before the first Joy), so the robot stops without the watchdog fighting Nav2.
- **Navigation goal**: Conduit sends the goal to Nav2's `NavigateToPose` action. **Cancel goal**
  asks Nav2 to stop, and leaving the Dashboard and the end of the free time cancel the goal too.
  If Nav2 does not confirm a cancel, the status says "Cancel not confirmed — check the robot". A
  cancel needs the link: a goal that is running when the link drops goes on on the host, and the
  status says "Goal status unknown — the link was lost".
- **Robot arm**: releasing HOLD sends zero twists at once. Something over the Dashboard, a panel
  other than a picture, a map or a 3D panel that fills the screen, Conduit leaving the foreground, a lost link
  and leaving the Dashboard let go of HOLD too, and HOLD then needs a fresh press. If the link is lost, Servo
  stops on its command timeout (0.5 s with the overlay). Conduit stamps every twist, the zero ones
  included, on the robot's clock, which it reads from the controls' **Joint states** topic, so the
  stop does not depend on the device's clock being right. HOLD stays off until that clock is known
  ([time sync](robots-arm.md#host-setup)).
- A [named-pose](robots-arm.md#named-poses) move is planned and run by `move_group` on the host.
  Pressing HOLD, something over the Dashboard, leaving the Dashboard and Conduit going to the
  background cancel it, and so does a move that has not ended after 30 s. A cancel needs the
  link: a move running when Wi-Fi drops completes on the host, and after the reconnect Conduit
  keeps HOLD off until the arm has stopped, or for at most 30 s from the pick.
- On a Mac, Robot arm controls send nothing to the arm.
- **Vehicle** (Conduit 3.4): the car drives by itself and keeps the mode it is in. Letting go,
  closing the Dashboard, leaving the app or losing the network does not stop it. Tap **Stop**.

## When something is wrong

| What you see | What to check |
| --- | --- |
| "No topics found on the ROS 2 host. Check:" in Add to Dashboard | The causes listed under it: Distribution (Humble vs Jazzy and later), Domain ID, the Zenoh router or the DDS peers, and the Dashboard's saved connection. Settings → Help → **Can't Connect?** goes through them |
| "Dashboard expects DDS · domain 123 · Jazzy" (or another connection) on a card, in the controls or in Edit | The Dashboard was saved with another connection. **Stop & edit settings** on the card, or **Use the app settings for this Dashboard** in Edit |
| "Offline" on a panel or in the controls, or "Connecting…" in the arm's status, while Conduit is online | The link to the robot is down; Conduit reconnects by itself. Afterwards, driving needs a fresh touch and HOLD a fresh press |
| "No data — check Distribution / QoS" | The host lists a publisher, but nothing arrived for 3 s: check Distribution first, then the topic's QoS |
| "Conduit can't read this type yet." in a Message panel | Conduit does not have the topic's message type, such as your robot's own: see [which types it can read](panels.md#which-message-types-conduit-can-read) |
| "No log lines yet" in a log | Nothing at the panel's **Level** and **Node** has been logged since it opened: choose a lower **Level** or **Node: All** in its menu |
| "Stale" over a picture | No frame for 0.5 s. The last picture stays until frames come back |
| "No TF map → base_footprint" (or the map's own frames) on a map | The map → base transform is not published; the map still shows. **Frames…** in the panel's menu sets the frames |
| "Unsupported encoding: X" | The camera publishes an encoding Conduit does not draw. It draws JPEG and PNG `CompressedImage`, `compressedDepth` in PNG, and `Image` in rgb8, bgr8, rgba8, bgra8, mono8, mono16, 16UC1 and 32FC1 |
| A picture at 15 fps, or "Paused — device is hot" | The device is hot: pictures are drawn at 15 fps when it is seriously hot and not at all when it is critically hot. The controls are never slowed down |
| "Paused while a panel is open" in the controls | Something lies over the Dashboard (Add to Dashboard, Edit, an alert), or a panel other than a picture, a map or a 3D panel fills the screen. Close it, then touch or press again |
| "Needs a map panel" next to Navigation goal | Goals are placed on a map, and the host lists none: start the map's node, or add a map panel first |
| "This robot has no Nav2 NavigateToPose action" | The host lists no `NavigateToPose` server under the Dashboard's action: Nav2 is not running, or **Navigation goal** in Edit names another action |
| "Servo not found" in the arm's status | MoveIt Servo is not running, or the Servo names in Edit's **Controls** point at another node |
| "Waiting for a MoveIt Servo node on the ROS 2 host…" under Robot arm | The host lists no Servo node yet. Start the arm's nodes: the list offers the controls once Servo runs |
| "Reading the robot clock from Joint states", or "Robot and device clocks are more than a day apart (simulation time?). HOLD is off." | HOLD waits for the robot clock: see [time sync](robots-arm.md#host-setup) |
| "Robot arm controls need an iPhone or iPad" | This is a Mac: the arm's Dashboard shows its status and does not move it |
| "Camera paused: use Conduit full screen" on an iPad | iPadOS pauses motion tracking while Conduit shares the screen with other apps. Use Conduit full screen |
| "Could not load" under the cards | These Dashboard files are damaged or were saved by a newer Conduit. They are kept until you delete them |
