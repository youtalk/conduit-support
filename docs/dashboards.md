---
title: Dashboards
description: Watch a ROS 2 robot's camera, map, plots, log and diagnostics in a Dashboard on your iPhone, iPad or Mac, and drive the robot from the same screen.
---

# Dashboards

Conduit subscribes as well as publishes. A **Dashboard** shows a robot's topics in
[panels](panels.md): pictures, [maps](panel-map.md), [3D views](panel-3d.md), plots, logs, messages
and diagnostics. Without controls it only watches. Give it controls, and it drives the robot from the
same screen:

- **[Mobile robot](mobile-robot.md)**: drive with the on-screen stick, a game controller or a
  hardware keyboard, and send the robot to a place on its map with a **Navigation goal**.
- **[Robot arm](robot-arm.md)**: hold **HOLD** and move your iPhone or iPad, and a MoveIt Servo arm
  follows. On a Mac, these controls only show the arm's status.
- **[Vehicle](vehicle.md)** (Conduit 3.4): send a car that runs the open-source stack Autoware. It has
  no stick: you set a goal in 3D and hold **Autonomous**.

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

No robot? [Try the demo robots](demo.md): one command starts a simulated mobile robot and a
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
<figcaption><strong>Drive a mobile robot</strong>Drive through the robot's own camera and map. See <a href="../mobile-robot/">Mobile robot</a>.</figcaption>
</figure>
<figure>
<div class="conduit-video"><iframe src="https://www.youtube.com/embed/uh4nqTR3q_o" title="Conduit 3: move a real robot arm by moving your iPhone" loading="lazy" allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share" referrerpolicy="strict-origin-when-cross-origin" allowfullscreen></iframe></div>
<figcaption><strong>Move a robot arm</strong>Hold HOLD and move the iPhone; MoveIt Servo follows. See <a href="../robot-arm/">Robot arm</a>.</figcaption>
</figure>
</div>

## What you need

- A ROS 2 host (Humble, Jazzy, Kilted, Lyrical or Rolling) reachable over Zenoh or DDS with the
  same settings Conduit already uses for publishing: **Transport**, **Domain ID** and
  **Distribution** in Settings. One connection serves the whole app.
- The robot's nodes on `rmw_zenoh_cpp` or `rmw_cyclonedds_cpp`. With Fast DDS, the default RMW,
  topics arrive, but buttons, goals and the arm's controls
  [get no answer](troubleshooting.md#buttons-goals-and-arm-controls-get-no-answer-fast-dds).
- To drive, a few nodes on the host: `conduit_teleop` for a
  [mobile robot](mobile-robot.md#host-setup), MoveIt Servo for a [robot arm](robot-arm.md#host-setup).
  To watch, nothing.

## Make a Dashboard

1. Open **Dashboards** and tap **New Dashboard**. Conduit saves an empty Dashboard and opens it
   with **Add to Dashboard**.

2. To drive a robot, tap **Mobile robot** or **Robot arm** under **Controls · optional**. The button
   opens the robot's list and adds nothing by itself: tap a row to add it, and the red minus on
   the row to take it out. The list has the controls, and under **Suggested** the panels such a robot
   usually has, each on the topic the host offers for it. What each control needs is in
   [Drive a mobile robot](mobile-robot.md#make-a-mobile-robot-dashboard) and
   [Teleoperate a robot arm](robot-arm.md#make-an-arm-dashboard). **Vehicle** (Conduit 3.4) is a third
   button here while the host runs Autoware: see [Send a vehicle](vehicle.md).

3. Add panels: tap a topic, and the word at the end of its row says what the tap adds. The robot's
   topics are under **ROS 2 topics**, and this device's own under **This Device**. The first panel of
   a Dashboard gets the most room, so begin with the one you look at most. From Conduit 3.2 the chips
   under the search field list one kind of panel at a time. [Dashboard panels](panels.md) tells what
   each panel shows and how to use it.

4. On an iPhone, tap **Done**. The **+** in the Dashboard's bar opens Add to Dashboard again.

To take a topic out again from Conduit 3.4, tap the red minus on its row, where the plus was: a panel
with more topics keeps the others, and goes with its last one. A topic in several panels asks which
one. The chip **Added** lists only what the Dashboard has, panel by panel. Before 3.4, use the
panel's own menu, and on a robot's row the word **Remove**.

<div class="conduit-grid conduit-grid--shots">
<figure>
<img class="conduit-shot" src="../assets/img/robots-add-mobile.png" alt="Add to Dashboard with the list of Mobile robot open: the stick and the Navigation goal, both added, and the suggested map, camera, speed and battery panels" loading="lazy">
<figcaption><strong>Add to Dashboard</strong>Mobile robot lists the stick, the navigation goal and the panels a mobile robot usually has.</figcaption>
</figure>
</div>

Each button says what the Dashboard has from its list, such as "Stick, goal, 2 panels", also while
the list is closed. A Dashboard whose name is still the automatic one ("Dashboard", "Dashboard 2", …)
takes the name of its controls, "Mobile Robot" or "Robot Arm". A name you gave it is kept.

A Dashboard moves one robot: a control of the other one says "Replaces the robot arm controls" (or
"mobile robot") and takes their place, and the panels stay. When the controls have names set for this
robot (read from it earlier, or typed in Edit), Conduit asks before it takes them out, for example
"Replace the robot arm controls?".

Before Conduit 3.3 the button itself adds the controls, and a tap on the picked one takes them out.

### Edit and rename {: #edit-rename-and-delete }

The pencil on a card, or **Edit** in the Dashboard's options menu (**…**), opens **Edit**:

- **Dashboard**: the name. **Rename** in the menus does the same.
- **Connection**: only when the Dashboard was saved with another connection than the app's; its
  card then says so, for example "Dashboard expects DDS · domain 123 · Jazzy", and offers **Stop &
  edit settings**. **Use the app settings for this Dashboard** makes it use the app's connection.
  Jazzy and the later distributions share one wire format, so switching between them raises no
  warning; Humble and a later one do.
- **Panels**: reorder and remove them.
- **Controls**: the names the controls use, such as a mobile robot's **Joy output** and
  **Navigation goal**, or an arm's [Servo topics, joint states and
  gripper](robot-arm.md#make-an-arm-dashboard). An empty field uses the name shown in grey, and an
  empty Navigation goal takes the flag button off the map. **Remove** at the end of the Controls
  heading takes the control set out: the Dashboard keeps its panels and only watches.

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
sends nothing and presses nothing. Read **Its controls send** before you add a Dashboard you did not
make: controls send from your first touch until the Dashboard closes, as zeros while nothing is
touched.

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

Live data from the ROS 2 host on screen and running controls use the week's free time; being online
does not. See [Conduit Plus](plus.md).

## Safety

!!! warning "Conduit is not an emergency stop"
    Releasing the drive controls stops Conduit's commands. That cannot stop a robot whose
    controller keeps the last command, and it does nothing when the network is gone. Keep the
    robot's own emergency stop within reach.

Read what stops the robot, and what does not, before you drive:
[Mobile robot](mobile-robot.md#what-stops-the-robot), [Robot arm](robot-arm.md#safety),
[Vehicle](vehicle.md#safety).

## When something is wrong

| What you see | What to check |
| --- | --- |
| "No topics found on the ROS 2 host. Check:" in Add to Dashboard | The causes listed under it: Distribution (Humble vs Jazzy and later), Domain ID, the Zenoh router or the DDS peers, and the Dashboard's saved connection. Settings → Help → **Can't Connect?** goes through them |
| "Dashboard expects DDS · domain 123 · Jazzy" (or another connection) on a card, in the controls or in Edit | The Dashboard was saved with another connection. **Stop & edit settings** on the card, or **Use the app settings for this Dashboard** in Edit |
| "Offline" on a panel or in the controls, while Conduit is online | The link to the robot is down; Conduit reconnects by itself. Afterwards, driving needs a fresh touch and HOLD a fresh press |
| Panels show data, but a button that calls a service says "No response", a goal ends with "Nav2 did not answer the goal" or the arm says "Servo not found" although Servo runs | The robot's nodes run Fast DDS, the default RMW, and Conduit is on DDS: services and actions do not cross between the two. Run the nodes with `rmw_cyclonedds_cpp` or `rmw_zenoh_cpp`: see [Troubleshooting](troubleshooting.md#buttons-goals-and-arm-controls-get-no-answer-fast-dds) |
| "Could not load" under the cards | These Dashboard files are damaged or were saved by a newer Conduit. They are kept until you delete them |

What a panel says: [Dashboard panels](panels.md#when-something-is-wrong),
[The map panel](panel-map.md#when-something-is-wrong),
[The 3D panel](panel-3d.md#when-something-is-wrong). What the controls say:
[Mobile robot](mobile-robot.md#when-something-is-wrong),
[Robot arm](robot-arm.md#when-something-is-wrong).
