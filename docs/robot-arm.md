---
title: Teleoperate a robot arm
description: Give a Dashboard the Robot arm controls, move a MoveIt Servo arm with the motion of your iPhone or iPad, and send it to named poses through move_group.
---

# Teleoperate a robot arm

A [Dashboard](dashboards.md) with the **Robot arm** controls moves a MoveIt Servo arm. While you hold **HOLD**,
the arm's end effector follows the motion of your iPhone or iPad: Conduit turns ARKit's pose of
the device into `geometry_msgs/TwistStamped` for Servo (`/servo_node/delta_twist_cmds` by
default). The gripper arc works the gripper, and **Poses** sends the arm to a named pose through
MoveIt. The wrist and head cameras are panels of the same Dashboard. On a Mac the Dashboard shows
the arm's status only ([iPad and Mac](#ipad-and-mac)).

<div class="conduit-video"><iframe src="https://www.youtube.com/embed/uh4nqTR3q_o" title="Conduit 3: move a real robot arm by moving your iPhone" loading="lazy" allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share" referrerpolicy="strict-origin-when-cross-origin" allowfullscreen></iframe></div>

<figure>
<img class="conduit-shot" src="../assets/img/robots-arm-landscape.png" alt="A robot arm's Dashboard on an iPhone held in two hands: the wrist and head cameras side by side, the gripper arc on the left, Poses and Align at the bottom and HOLD on the right" loading="lazy">
<figcaption><strong>Held in two hands.</strong> The gripper arc under one thumb and HOLD under the other, with Poses and Align between them.</figcaption>
</figure>

## Host setup

Arms need MoveIt Servo from Jazzy or later: Conduit finds Servo by its `moveit_msgs/msg/ServoStatus`
topic, and the overlay uses the `moveit_servo.` parameter namespace, which Humble's Servo
publishes and configures differently.

1. **Servo overlay.** Load `conduit_teleop`'s Servo overlay after your robot's own Servo
    parameters, so Servo takes speeds and keeps twists for 0.5 s. The
    [Servo overlay](#servo-overlay) section below shows the file and how to load it.

2. **Time sync.** Servo drops a twist whose stamp is older than `incoming_command_timeout` on its
    own clock, and it keeps moving on the last twist until then. Conduit therefore stamps every
    twist, moving or zero, on the robot's clock instead of the device's. It measures that clock
    from the Dashboard's **Joint states** topic: the difference between each message's
    `header.stamp` and the time it arrives, taking the lowest-latency sample over the last 10 s,
    and it never stamps a twist ahead of the robot's time. The 0.5 s stop on a lost link then
    holds even when the device's clock differs from the host's, so neither chrony nor
    **Set Automatically** is needed for it. The Joint states topic:

    - must be stamped by the computer that runs Servo (the clock Servo uses), and never in the
      future. Joint states published by another computer, such as a robot controller while
      Servo runs on a laptop, are measured as if they were Servo's clock, and Conduit cannot
      tell.
    - is filled in by Robot arm when it is the host's one `sensor_msgs/JointState` topic, or
      `/joint_states` among several. Type any other, for example `/arm/joint_states` beside
      others, in **Edit** → **Controls** → **Joint states**.
    - must be on wall-clock time. With simulation time (`use_sim_time`), HOLD cannot be used.

    HOLD is refused until the robot clock is known. The status line says why:

    | Message | Meaning |
    | --- | --- |
    | "Reading the robot clock from Joint states" | Conduit is still collecting stamps (it needs ten Joint states messages). |
    | "Robot and device clocks are more than a day apart (simulation time?). HOLD is off." | The stamps are not wall-clock time: simulation time, unstamped messages, or a clock that was never set. |

    If the robot clock becomes unusable while HOLD is held (a simulator starts, say), the arm
    lets go and shows "Robot clock changed. Release and press again."

3. **Robot descriptions (recommended).** The URDF on `/robot_description` (from
    `robot_state_publisher`) and the SRDF on `/robot_description_semantic` (from `move_group`;
    see [Host side](#host-side)). When you add the arm's controls, Conduit reads the frame the arm moves
    in, the gripper's joint and positions, and the robot's name from them.

4. **Gripper (optional).** A `control_msgs/action/GripperCommand` server. The Dashboard holds its
    action name (**Gripper action**) and the open and closed positions in metres (**Open (m)**,
    **Closed (m)**; the Franka Panda's fingers travel from 0.0 to 0.04). With **Gripper joint**
    set to the finger joint in Joint states, the gripper arc shows the opening the robot reports.

5. **Named poses (optional).** A `move_group` that publishes the SRDF on
    `/robot_description_semantic` and serves `/move_action`, and Servo's pause service. Conduit
    sends the moves itself, so there is nothing to install for them. See
    [Named poses](#named-poses).

When the arm controls start, and again after every reconnect, Conduit calls the Dashboard's
**Servo command type** service (`/servo_node/switch_command_type` by default) to switch Servo to
`TWIST`, and retries every 3 s while Servo is missing or refuses. The Servo chip shows the result:
"Connecting to Servo", "Servo not found", "Servo refused TWIST", then `TWIST`, or what Servo
reports ("Slowing: near singularity", "Halted: joint bound", …), and "Servo not responding" when
Servo's status stops arriving for a second. HOLD stays off until Servo is ready.

## Make an arm Dashboard

Make the Dashboard as [Make a Dashboard](dashboards.md#make-a-dashboard) describes, and
tap **Robot arm** under **Controls · optional** in Add to Dashboard to open its list. Start the arm's
nodes first: Conduit reads the arm from the host.

- Offline, the list says "The arm's topics and frames are read from the robot: its controls are
  added online."
- Online, while the host runs no MoveIt Servo node (a node that publishes
  `moveit_msgs/msg/ServoStatus`), it says "Waiting for a MoveIt Servo node on the ROS 2 host…"
  and offers no controls: controls of the usual names would not move your arm.
- Once a Servo node runs, the list has the arm's controls: "HOLD, Align, gripper" ("HOLD, Align"
  without a gripper action) over the node they use, "Servo on /servo_node". The node can have any
  name. Where the host has several Servo nodes, each has a row: tap the one of this arm.
- After the tap the list says "Reading the arm from the robot…" while Conduit reads the host's
  topics and the robot's descriptions (at most 3 s for a description the host lists but does not
  send). Then the row names the frame the arm moves in too: "Servo on /servo_node · panda_link0".
  Where the host has several Servo nodes, the row has a menu of them (**Servo node**) to change to
  another one.
- A Dashboard that still has its automatic name is named "Robot Arm".
- **Suggested** lists the arm's panels where the host has their topics. "Robot model" (Conduit 3.3)
  adds a [3D panel](panel-3d.md#the-robot-model) of the arm from its `robot_description`. "Wrist
  camera" is the host's one image topic, or `/wrist_camera/image_raw` among several, and "Head
  camera" only `/head_camera/image_raw`, on the compressed topic where there is one. A tap adds the
  picture, and its **Window** form puts it in a corner window.

<div class="conduit-grid conduit-grid--shots">
<figure>
<img class="conduit-shot" src="../assets/img/robots-add-arm.png" alt="Add to Dashboard with the list of Robot arm open: HOLD, Align, gripper over Servo on /servo_node and panda_link0, and the robot model, the wrist and head cameras and a point cloud under Suggested" loading="lazy">
<figcaption><strong>Add to Dashboard</strong>Robot arm finds the Servo node and the base frame; Suggested lists the arm's model and its cameras.</figcaption>
</figure>
</div>

What Conduit fills in for the arm, and what it uses where the host does not name it (also the name an empty
field in Edit uses):

| Field in Edit | Where it comes from | Without it |
| --- | --- | --- |
| **Servo twist** | `<node>/delta_twist_cmds` of the host's Servo node (a node that publishes `moveit_msgs/msg/ServoStatus`): the one node, or `/servo_node` among several, or the one picked in the menu | `/servo_node/delta_twist_cmds` |
| **Servo command type** | `<node>/switch_command_type` | `/servo_node/switch_command_type` |
| **Servo status** | The node's `ServoStatus` topic, else `<node>/status` | `/servo_node/status` |
| **Joint states** | The host's one `JointState` topic, or `/joint_states` among several | `/joint_states` |
| **Base frame** | The base link of the SRDF arm group's chain, else the URDF's root link | `base_link` |
| **Gripper action** | The host's one `GripperCommand` server, or `/gripper_controller/gripper_cmd` among several | none: no gripper arc |
| **Gripper joint** | The one driven joint of the SRDF's gripper group | none |
| **Open (m)**, **Closed (m)** | The gripper group's `open` and `close` (or `closed`) states, else the joint's URDF limits (the upper one open) | 0.1 and 0.0 |

**Edit** → **Controls** has a field for each of these; **Gripper joint**, **Open (m)** and
**Closed (m)** appear while a Gripper action is named. An empty field uses the name shown in grey,
and an empty Gripper action or Gripper joint is none. **Remove** at the end of the heading takes
the arm controls out: the Dashboard keeps its panels and only watches. Edit adds nothing; another
Servo node from the host's list is picked in Add to Dashboard.

**Remove** on the arm's row, another Servo node, or the stick or a goal of **Mobile robot** (a
Dashboard moves one robot) asks first when the arm's names were read on another day or typed in Edit:
"Replace the robot arm controls?" or "Remove the robot arm controls?" ("The names set for this arm
(its topics, its frame and its gripper) are not kept.").

## On the Dashboard

The arm controls start when the Dashboard is open and Conduit is online; the status says
"Starting…" until they run. The arm does not move before you press HOLD or pick a pose. They use the Device Pose sensor, whose ARKit needs the camera to
itself, so they pause the enabled cameras (except the wide back camera while LiDAR is on) and
Illuminance. When any of them is on, Conduit asks first: "Pause Sensors While Driving?"
(**Pause and Drive** or **Cancel**). The answer holds for the Dashboard until the app goes offline. Cancel takes out controls you have just
added, and otherwise closes the Dashboard. Leaving the Dashboard restarts what it paused, and
stops Device Pose if the controls started it.

Offline, HOLD, Align and the gripper arc are dimmed, and the status says "Offline"; after a
Disconnect, "You are offline" has **Connect** beside it. The controls stay over the grid and over a picture, a map or a 3D panel that fills
the screen.

### Where the controls are

- **Two hands** (an iPhone on its side, an iPad in any orientation or window): HOLD in one bottom
  corner, the gripper arc in the other, and **Poses** and **Align** at the bottom between them,
  with the status above. Without a gripper action there is no arc, and HOLD is in the bottom
  right corner.
- **One hand** (an upright iPhone): HOLD in the bottom corner of the hand that holds the phone,
  with the gripper arc around it; **Align** in the other corner with **Poses** above it, and the
  status above them.

On an iPhone the layout follows how you hold the phone. Turning it releases HOLD and stops a
gripper drag, and keeps the alignment. Where the room runs out, Poses and then Align show only
their symbols.

<div class="conduit-grid conduit-grid--shots">
<figure>
<img class="conduit-shot" src="../assets/img/robots-arm-portrait.png" alt="A robot arm's Dashboard on an upright iPhone: the wrist and head cameras, HOLD with the gripper arc in the bottom right corner, and Poses above Align in the bottom left" loading="lazy">
<figcaption><strong>Robot arm</strong>Held in one hand: HOLD and the gripper arc under the thumb, Poses and Align in the other corner.</figcaption>
</figure>
</div>

The status chips: Servo, and motion tracking while it is not normal ("tracking limited
(excessive motion)", "no tracking"). The status line under them appears only when something needs
saying: a fault, a refusal, why HOLD is off, or a pose move.

### Arm settings

The dial in the Dashboard's bar (or in the row of a picture that fills the screen) opens
**Arm settings**:

| setting | values | what it does |
| --- | --- | --- |
| **Max speed** | **0.5×**, **1×** (default), **2×** | Scales translation. At 1× the end effector moves at up to 0.25 m/s. |
| **Translation** | on (default) / off | Off sends no translation, so the end effector turns without moving. |
| **Rotation** | on (default) / off | Off sends no rotation. Rotation goes up to 1 rad/s. |
| **Gripper** | **Left thumb** (default) / **Right thumb** | Two hands, with a gripper action: which bottom corner has the gripper arc; HOLD takes the other. |
| **Hand** | **Left hand** / **Right hand** (default) | One hand: the hand that holds the phone, which gets HOLD and the arc. |

Gripper and Hand are one choice: the hand that holds the phone upright is the one whose thumb has
HOLD in two hands. Conduit keeps it for each Dashboard on the device. Max speed, Translation and
Rotation start at their defaults each time the arm controls start. The panel is off while HOLD is
held.

### What pauses the controls

Add to Dashboard (as a sheet or as the column beside the Dashboard), Edit, an alert, the paywall,
a chip's panel, and a panel other than a picture, a map or a 3D panel that fills the screen pause
the arm controls. HOLD lets go, a gripper drag stops, a pose move is cancelled, and the status line says
"Paused while a panel is open". When they close, press HOLD again.

## Move the arm

1. **Align.** Stand behind the robot's base and face the way its base frame's +x axis points,
   which is the robot's forward direction. Point the back camera that way, or tilt the device down
   to watch the screen, down to lying flat with the top of the screen pointing that way, and tap
   **Align**: that heading becomes the base frame's +x. If you face the robot instead, the motion
   is mirrored. Align says why when it refuses: "Tilt the device down: the camera points too far
   up" (the camera points more than 60° above the horizon), "Point the top of the screen toward
   the robot's front" or "Wait for motion tracking, then Align". The alignment is not saved: Align
   each time the arm controls start, and again after "Motion tracking restarted. Align again." or
   "Motion tracking failed. Align again.".

2. **Hold HOLD and move.** HOLD is dimmed until the robot link is up, Servo is ready, the robot
   clock is known and you have tapped Align. The status line says what it waits for
   ("Connecting…", a Servo problem, the robot clock, "Starting…"). A press when only Align is
   missing opens "Tap Align first" ("HOLD moves the arm only after Align. Point the device at the
   robot's front, then tap Align."). A press also needs normal motion tracking, and is refused
   with "Waiting for motion tracking" or "Motion tracking is limited. Move the device slowly."
   without it. HOLD turns green and reads **HOLDING** while the arm follows.

3. **Release to stop.** Releasing HOLD sends three zero twists at once. Tracking loss, a covered
   camera, a pose jump or a lost link also stop the arm, with one zero twist ("The pose jumped.
   Release and press again.", "Motion tracking paused. Release and press again."); release and
   press again to resume.

4. **Gripper.** With HOLD released, tap the arc to open or close the gripper, or drag along it to
   set an opening. The readout along the arc says "40 % open" ("Moving · 40 % open" while a goal
   runs). The white handle is the opening asked for, and with a Gripper joint the track fills
   teal up to the opening the robot reports. Until the opening is known the readout says
   "Unknown: tap the arc": a drag sends nothing, and a tap opens. The gripper is off while HOLD
   is held ("Off while HOLD is held"), and a HOLD press while your thumb is on the gripper is
   refused with "Lift your thumb off the gripper first".

**VoiceOver:** HOLD is the "Clutch" button: double-tap and hold to move the arm, and release to
stop. The gripper is the adjustable "Gripper opening": double-tap to open or close it, swipe up
or down to open or close it by 10 %, with Open and Close as actions.

While the arm controls run, Conduit also publishes the raw pose (`<namespace>/pose` and `/tf`,
from the Device Pose sensor) and, from the first HOLD on, `<namespace>/teleop/clutch`
(`std_msgs/Bool`, true while the clutch is held, false on any pose discontinuity), so a custom consumer can move relative to the
pose at engage time. The namespace is `conduit` unless you changed it in Settings.

## Named poses

**Poses** moves the arm to a **group state** of the robot's SRDF, such as `stand` or `home`,
through MoveIt. Conduit talks to `move_group` itself: a pick sends a `moveit_msgs/action/MoveGroup`
goal to `/move_action`, and Conduit pauses MoveIt Servo for the move. The host needs no extra node
and nothing to install for poses, and the Dashboard has no pose settings.

### The pose menu

The menu sits beside **Align** and lists every group state of the robot's arm group, in the order
the SRDF has them and with the names exactly as the SRDF writes them (`work`, `stand`, `ready`,
`home`, not "Work"). The pose the arm is at is checked.

- **The button** reads the name of the pose the arm is at, or "Poses" when it is at none of them.
  At a pose it is teal with a checkmark. While the arm moves to a pose, it shows a spinner and the
  name of the pose you picked. A name longer than the button is cut at its end.
- **Picking a pose** moves the arm there at once; there is no confirmation. Picking the pose the
  arm is at sends it again; picking the pose the arm is already moving to does nothing. Picking
  another pose while the arm moves cancels that move and starts the new one once the cancel has
  ended.
- **The menu is off** (dimmed, and it does not open) while HOLD is pressed or held, while the link
  is down, while the controls are paused, after Conduit went offline or the controls failed to set
  up, and for 1 s after the set of poses changes (the SRDF arrived late, or a changed SRDF dropped
  or reordered a pose). That pause keeps a tap meant for Align from moving the arm. VoiceOver says
  why: "Off while HOLD is held.", "Off while the robot link is down.", "Off while a panel is
  open.", "Off: Conduit went offline.", "The pose list just changed.".
- **No menu** appears without an SRDF that has states for the arm group. The menu appears as soon
  as the SRDF arrives. A Mac has no menu.

The arm group is the `parent_group` of the SRDF's end effector. When several end effectors name
a parent group, the first whose group has states counts. Without an end effector, it is the first
group that is not an end effector's own group. The gripper's own states (such as `open` and
`closed`) are therefore not offered. The goals plan for that group. A state name that an SRDF
repeats is listed once and moves to the last state of that name, as in MoveIt; two names that
differ only in case are two poses.

Conduit reads the SRDF from `/robot_description_semantic` and sends goals to `/move_action`, both
absolute names. A `move_group` in a namespace publishes and serves them under that namespace, so
Conduit finds no poses and shows no menu.

### What a pick does

- **The goal** plans and executes a move of the arm group to the state's joint positions, read
  from the newest SRDF when the move starts: one joint constraint per joint of the state, at
  ±0.001 rad, from the arm's current state, with one planning attempt, 5 s planning time, and
  velocity and acceleration scaled to 0.2.
- **Servo** is paused before the goal and resumed when the move ends, whether it succeeds, fails or
  is cancelled. Conduit uses Servo's `std_srvs/srv/SetBool` pause service next to the Dashboard's
  **Servo command type** service: `/servo_node/pause_servo` by default. While the move runs, the
  Servo chip reads "Servo paused for the pose move". Without the pause service, the move still
  runs. When the arm controls connect, Conduit also resumes Servo, in case an earlier one left
  it paused.
- **The status line** reads "Moving to stand…" while the move runs. The checkmark comes from
  the Dashboard's Joint states topic: the arm is at a pose when every joint of the state is within
  0.01 rad (metres for a prismatic joint) of it. Joints compare modulo a full turn, so a joint
  exactly one turn away from the SRDF value also counts as at the pose.
- **HOLD stops a pose move.** Pressing HOLD cancels the move ("Stopping the move to stand…"), and
  the press does not engage, even if you keep your finger down. Once the move has ended and
  Servo is resumed, the status line reads "Pose move stopped. Press HOLD again.": press HOLD
  again to move the arm. The arm stops where it is, so the button reads "Poses" until the arm
  reaches a pose.
- **A pause, leaving the Dashboard, the app going to the background and the free-time stop**
  cancel the move too, and resume Servo.
- **30 s after the pick** a move that has not ended is cancelled. When `move_group` does not end a
  cancel within 5 s, Conduit stops waiting for it.

!!! warning "Cancels need the link"
    Conduit cancels a move by sending the cancel to `move_group`, which only works while the link
    is up. A move running when Wi-Fi drops completes on the host. After the reconnect, the status
    line reads "Waiting for the move to stand to end…": HOLD stays off and Servo stays paused until
    the joint states show the arm still for a second (counted from 6 s after the pick, while
    `move_group` may still be planning), or 30 s after the pick. Then Conduit resumes Servo.

    New arm controls (the app opened again, the Dashboard opened again, or Conduit connected again)
    know nothing about a move that earlier ones lost: they resume Servo when they connect and
    allow HOLD while the arm may still be moving. Keep the arm's own emergency stop within reach.

### Host side

1. Make `move_group` publish the SRDF. The `move_group.launch.py` and `demo.launch.py` that the
   MoveIt Setup Assistant generates do. A launch file that builds `move_group` from
   `MoveItConfigsBuilder` needs `.planning_scene_monitor(publish_robot_description_semantic=True)`,
   or the parameter `publish_robot_description_semantic: True` on the `move_group` node; it is
   off by default in Jazzy. Check it with:

    ```bash
    ros2 param get /move_group publish_robot_description_semantic   # Boolean value is: True
    ```

2. Check that `move_group` serves the `MoveGroup` action and that Servo has its pause service:

    ```bash
    ros2 action list | grep move_action           # /move_action
    ros2 service type /servo_node/pause_servo     # std_srvs/srv/SetBool
    ```

### When a pose move fails

The status line says what happened, until the next pick or HOLD press:

| Message | What to check |
| --- | --- |
| "move_group not found on /move_action" | `move_group` is not running, or runs in a namespace. |
| "move_group refused the move to stand" | `move_group` rejected the goal; check the `move_group` log on the host. |
| "move_group did not answer the move to stand" | `move_group` did not accept the goal, or end a cancel, within 5 s: it hangs or restarted. |
| "The move to stand failed: …" | Planning or execution failed; the rest is MoveIt's error code (see below) and, when `move_group` sends one, its own message after "MoveIt:". Without either, the line reads "The move to stand failed": check the `move_group` log on the host. |
| "move_group stopped the move to stand" | `move_group` cancelled the goal itself, for example because another client sent it a goal ("…: preempted (-7)"). |
| "The move to stand took over 30 s and was stopped" | The 30 s limit. A slow arm needs states closer together. |
| "stand is no longer in the SRDF" | A pick waited for a cancel while a new SRDF dropped that state. |
| "stand has no joint values in the SRDF" | The state names no joint with one number as its value. |
| "The move to stand was not sent: …" | Conduit could not send the goal, for example "Not connected to the robot". |
| "Waiting for the move to stand to end…" | The link dropped during the move (see above). |

The most useful MoveIt error codes, as the status line shows them after "The move to stand
failed:":

| Text | Code | What to do |
| --- | --- | --- |
| "planning failed (-1)" | `PLANNING_FAILED` | No path to the state within 5 s. Move the arm closer with HOLD, or check obstacles in the planning scene. |
| "the pose is in collision or outside the joint limits (-27)" | `GOAL_STATE_INVALID` | The group state itself is invalid. Fix it in the SRDF. |
| "the arm starts in collision (-10)" | `START_STATE_IN_COLLISION` | The arm is in collision where it is. Jog it clear with HOLD, then pick again. |
| "the controller failed (-4)" | `CONTROL_FAILED` | The trajectory controllers on the host refused or aborted the trajectory. Check that they are active (`ros2 control list_controllers`). |
| "timed out (-6)" | `TIMED_OUT` | Execution took longer than the controllers allow. Check the host's controllers. |
| "unknown planning group (-15)" | `INVALID_GROUP_NAME` | `move_group` has no group of the name the SRDF's arm group has: its MoveIt configuration is not the SRDF it publishes. |

Other codes read as their short text with the number, or as "MoveIt error" and the number.

If the checkmark does not appear after a move, the arm stopped further than 0.01 rad from the
state, or the Joint states topic does not carry every joint of the state
(`ros2 topic echo --once /joint_states --field name`).

### Poses that Servo can move from

Servo stops at a singularity ("Halted: singularity" on the Servo chip) and near the joint limits
("Halted: joint bound"). An arm's `ready` or `home` state can be singular, and then HOLD does not
move the arm after a pick of it. Give the arm group states to start from, away from singularities
and joint limits, and list them first in the SRDF, so they are the first entries of the menu. To
check a state, pick it, wait for the checkmark, hold HOLD and move the device along each axis: the
Servo chip should say `TWIST` or "Slowing: …", not "Halted: …".

## Safety

!!! warning "Conduit is not an emergency stop"
    Releasing HOLD stops Conduit's twists, but nothing Conduit sends reaches the arm when the
    network is gone, and a pose move is planned and run by `move_group` on the host. Keep the
    arm's own emergency stop within reach.

- **Releasing HOLD** sends three zero twists at once, and so does everything that lets go of it:
  the app becoming inactive or going to the background, a pause, turning the phone, leaving the
  Dashboard. HOLD then needs a fresh press.
- **A lost link** leaves the stop to Servo's command timeout (0.5 s with the overlay), which
  holds because every twist, the zero ones included, is stamped on the robot's clock
  ([time sync](#host-setup)). HOLD stays off until that clock is known. After a reconnect, HOLD
  needs a fresh press, and Conduit reads the robot clock and switches Servo to `TWIST` again.
- **A pose move** is cancelled by a HOLD press, a pause, leaving the Dashboard, the app going to
  the background, the free-time stop, and 30 s after the pick, but only while the link is up
  ([Cancels need the link](#what-a-pick-does)).
- **Free time.** Without Conduit Plus, the arm controls count toward the week's free time while
  they run on a connected robot ([Conduit Plus](plus.md)). When it is used up while you hold
  HOLD or a pose move runs, the stop waits until you let go and the move ends, for 5 minutes at
  most. Then Conduit stops the arm, goes offline and shows the paywall.

## iPad and Mac

An iPad moves the arm like an iPhone, always in the two-handed layout. iPadOS pauses ARKit while
Conduit shares the screen with other apps (Split View or a window); the tracking chip then reads
"Camera paused: use Conduit full screen", and HOLD stops working until Conduit is full screen
again.

A Mac has no ARKit world tracking, so it does not move the arm. The list of Robot arm in Add to
Dashboard says "Robot arm controls need an iPhone or iPad. On a Mac this Dashboard shows the arm's
status." On the Dashboard, the status in the bottom leading corner shows Servo's state from the
**Servo status** topic ("Servo status" until the first one arrives) and "Robot arm controls need
an iPhone or iPad"; the cameras and the diagnostics are panels as on any Dashboard. There is no
HOLD, gripper, Align, Poses or Arm settings, and a Mac pauses no sensors and does not start
Device Pose.

## When something is wrong

| What you see | What to check |
| --- | --- |
| "Waiting for a MoveIt Servo node on the ROS 2 host…" under Robot arm | The host lists no Servo node: Servo is not running yet, or Conduit is connected to another host, domain or Distribution. Start the Servo node ([Host setup](#host-setup)); the list offers the controls once it runs. |
| "Servo not found" on the Servo chip | Nothing answers the **Servo command type** service: Servo is not running, or the Dashboard names another node. Pick the node in Add to Dashboard, or fix the name in Edit → Controls. If Servo runs and is named right, the robot's nodes may run Fast DDS, whose services Conduit cannot call: see [Troubleshooting](troubleshooting.md#buttons-goals-and-arm-controls-get-no-answer-fast-dds). |
| "Servo refused TWIST" | Servo refused the switch. Check the Servo log on the host. |
| "Servo not responding" | Servo's status stopped arriving: Servo stopped or hangs. |
| "Starting…" | The arm controls have not started yet: "Pause Sensors While Driving?" waits for an answer, or Conduit is still starting them. |
| "Reading the robot clock from Joint states" does not go away | No Joint states arrive: check **Joint states** in Edit → Controls and that the topic is published. |
| "Robot and device clocks are more than a day apart (simulation time?). HOLD is off." | The host runs on simulation time, or Joint states are unstamped ([Host setup](#host-setup)). |
| "Paused while a panel is open" | Something lies over the Dashboard ([What pauses the controls](#what-pauses-the-controls)). Close it and press HOLD again. |
| "Device Pose: …" in red | Device Pose could not start, so HOLD, the gripper and Poses are unavailable. |
| "Connecting…" while Conduit is online | The link to the robot is down; Conduit reconnects by itself. HOLD then needs a fresh press. |
| "Camera paused: use Conduit full screen" on an iPad | iPadOS pauses motion tracking while Conduit shares the screen with other apps. Use Conduit full screen ([iPad and Mac](#ipad-and-mac)). |
| "Robot arm controls need an iPhone or iPad" | This is a Mac: the arm's Dashboard shows its status and does not move it. |
| The arm moves the wrong way | You faced the robot when you tapped Align, or **Base frame** is not the frame Servo moves in. |
| The Robot arm row shows `base_link` | The host published no SRDF or URDF when you added the arm's controls. Type **Base frame** in Edit, or start the nodes, tap **Remove** on the row and add the controls again. |
| No **Poses** menu | No SRDF on `/robot_description_semantic`, a `move_group` in a namespace, or no states for the arm group ([Named poses](#named-poses)). |

## Servo overlay

`conduit_teleop` installs a MoveIt Servo parameter overlay at
`share/conduit_teleop/config/servo_overlay.yaml` (source:
[`ros/conduit_teleop/config/servo_overlay.yaml`](https://github.com/youtalk/conduit-support/blob/main/ros/conduit_teleop/config/servo_overlay.yaml)).
Build `conduit_teleop` as described in [Teleoperation](teleop.md) to get it.

```yaml
/**:
  ros__parameters:
    moveit_servo:
      incoming_command_timeout: 0.5
      command_in_type: "speed_units"
```

| parameter | value | what it does |
| --- | --- | --- |
| `moveit_servo.command_in_type` | `speed_units` | Servo reads the twist as m/s and rad/s, which is what Conduit sends (not unitless −1 … 1 commands). |
| `moveit_servo.incoming_command_timeout` | `0.5` | Servo drops a twist whose `header.stamp` is older than this on the host clock (default 0.1 s). Conduit stamps its twists on the robot's clock and they cross Wi-Fi, so 0.1 s drops many of them; 0.5 s keeps them, and a lost link stops the arm within about half a second (see Time sync above). Releasing HOLD stops the arm at once with explicit zero twists. |

The `/**` key applies the file to any node, so it works whatever your launch file names the
Servo node.

**Load it after your robot's own Servo parameters.** A node applies its parameter sources in
order, so the last one wins:

```python
from launch.substitutions import PathJoinSubstitution
from launch_ros.actions import Node
from launch_ros.substitutions import FindPackageShare

servo_node = Node(
    package="moveit_servo", executable="servo_node", name="servo_node",
    parameters=[servo_params, robot_description, robot_description_semantic,
                robot_description_kinematics,
                PathJoinSubstitution([FindPackageShare("conduit_teleop"), "config", "servo_overlay.yaml"])],
)
```

Check that it took effect (with your Servo node's name):

```bash
ros2 param get /servo_node moveit_servo.incoming_command_timeout   # Double value is: 0.5
ros2 param get /servo_node moveit_servo.command_in_type            # String value is: speed_units
```
