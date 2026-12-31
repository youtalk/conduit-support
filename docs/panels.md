---
title: Dashboard panels
description: What each panel of a Conduit Dashboard shows and how to use it - pictures, maps, 3D, plots, diagnostics, the ROS 2 log, any topic's newest message, field by field, and buttons that call services.
---

# Dashboard panels

A Dashboard is made of panels. Each one shows a topic of your robot, or of this device. To add
one, tap a topic in **Add to Dashboard**: the word at the end of its row says what the tap adds.

From Conduit 3.2 the chips under the search field list one kind at a time: **Pictures**, **Maps**,
**GPS** (Conduit 3.5), **3D** (Conduit 3.3), **Plots**, **Buttons**, **Diagnostics**, **Log** or **Messages**, each with how many
rows it has. A tap on the picked chip goes back to **All**, which lists everything by name.

| Row | Panel | Topics |
| --- | --- | --- |
| **Picture** | A [picture](#pictures) | `sensor_msgs/Image`, `sensor_msgs/CompressedImage` |
| **Map**, **Scan** | A [map](#maps) with the robot on it | `nav_msgs/OccupancyGrid`, `sensor_msgs/LaserScan` |
| **GPS** | A [street map](#gps) with the position on it (Conduit 3.5) | `sensor_msgs/NavSatFix` |
| **3D** | A [3D view](#3d) of clouds and markers (Conduit 3.3) | `sensor_msgs/PointCloud2`, `point_cloud_interfaces/CompressedPointCloud2`, `visualization_msgs/Marker`, `visualization_msgs/MarkerArray` |
| **Diagnostics** | The [statuses](#diagnostics), worst first | `diagnostic_msgs/DiagnosticArray` |
| **Log** | The [log](#logs) of the robot's nodes (Conduit 3.2) | `rcl_interfaces/Log`, such as `/rosout` |
| **Plot** | A [graph](#plots) of numbers over time | Any other type Conduit can read that has a number in it |
| **Message** | The [newest message](#messages), field by field (Conduit 3.2) | Every other type |
| **Button** | A [button](#buttons) that calls a service or sends to a topic (Conduit 3.2) | Services of `std_srvs/Trigger`, `std_srvs/Empty` and `std_srvs/SetBool`, and topics of `std_msgs/Empty` and `std_msgs/Bool` that a node listens to |

How many panels fit depends on the display: up to 16 on an iPad or a Mac. A panel's menu sets its
form:

- **Tile**: its place in the grid.
- **Window**: a corner window, which floats over the grid and over a panel that fills the screen.
  Pictures, maps and 3D panels have it.
- **Chips** or **Chip**: a small value in the row under the Dashboard's bar. A plot has one chip
  per series, and a Buttons panel one per button; the diagnostics and a log have one.
- **Full Screen**: the panel over the whole Dashboard. A tap on a tile does the same.

While a picture, a map or a 3D panel fills the screen you can keep driving. Any other panel that
fills the screen pauses the robot's controls ("Paused while a panel is open").

In Conduit, **Settings → Help → Gestures** lists every gesture below.

<div class="conduit-grid conduit-grid--shots">
<figure>
<img class="conduit-shot" src="../assets/img/panels-plot.png" alt="A plot of a robot's position on an iPhone, moved into the past: a line across the graph reads both series at 51.5 s ago, and a Now button is in the corner" loading="lazy">
<figcaption><strong>Plot</strong>In the past, with both series read at one time.</figcaption>
</figure>
<figure>
<img class="conduit-shot" src="../assets/img/panels-log.png" alt="The /rosout log of a Nav2 robot full screen on an iPhone, with the search field, and one line open to show the file and the line number it was logged from" loading="lazy">
<figcaption><strong>Log</strong>A Nav2 robot's log, with one line open.</figcaption>
</figure>
<figure>
<img class="conduit-shot" src="../assets/img/panels-message.png" alt="The newest Odometry message full screen on an iPhone: 50.0 Hz, 724 B and 36.2 KB/s, its type, one reliable publisher, the node that publishes it, and its fields as a tree" loading="lazy">
<figcaption><strong>Message</strong>The newest odometry, field by field, and what the topic takes on the network.</figcaption>
</figure>
</div>

## Pictures

- **Pinch** to zoom in or out (on a Mac also with the mouse's wheel) and **drag** to move the
  picture.
- **Double-tap** to zoom in on a point, and again to see the whole image.
- **Touch and hold** (click and hold on a Mac) to read a pixel: where it is in the image, and its
  value. A depth image gives its distance.
- A picture that fills the screen shows its topic, frame rate, latency, size and encoding at the top.

## Maps

A map draws an `OccupancyGrid`, the robot and its LaserScan. From Conduit 3.2 it also shows what
Nav2 publishes around the map: the plans, the footprint, the costmaps and the localizer's
particles. You can also tell the robot where it is. See
[The map panel](panel-map.md).

## GPS

From Conduit 3.5 a `NavSatFix` topic has a panel of its own: the position in the middle of a street
map, a circle for its accuracy, and the way it went as a line. While a [recording plays](playback.md)
the line is the way of the whole file.

- **Pinch** to zoom, and **double-tap** to go back to what the map showed at first. The panel keeps its
  zoom.
- At the lower right it says how accurate the position is and what corrects it ("±0.6 m · GBAS"). Over
  the map it says "No position yet" before the first message, and "No fix" over the last position while
  the receiver has none.
- The streets are Apple's map and need the internet. Without it the position and the way are drawn all
  the same. What Apple gets to know is in the [Privacy policy](privacy.md#maps).
- For a graph of a value of the receiver, such as the altitude, touch and hold the topic's row
  (right-click on a Mac) and choose **Add as Plot…**.

A Dashboard file with a GPS panel opens in Conduit 3.5 and later.

## 3D

From Conduit 3.3 a 3D panel draws the robot's point clouds and markers, and around them the robot
model, the map as the floor, the laser scan and Nav2's plans. Drag to turn the view, drag with two
fingers to move it, pinch to come closer, and double-tap to go back. See
[The 3D panel](panel-3d.md).

## Plots

A plot draws any numeric fields as lines, several series in one graph. **Add Series…** in its menu
picks the topic and the field.

From Conduit 3.2 a plot keeps the last ten minutes, and your fingers move through them. This works
on a tile as well as full screen:

| To | On iPhone and iPad | On a Mac |
| --- | --- | --- |
| Show more or less time, from 5 seconds to 10 minutes | Pinch | Pinch on the trackpad, or turn the mouse's wheel |
| Go back in time | Drag sideways | Drag sideways, or move two fingers on the trackpad |
| Read every series at one time | Touch and hold, then move your finger | Click and hold, then move the pointer |
| Return to the newest values | Tap **Now**, or double-tap | Click **Now**, or double-click |

- In the past the plot stands still, and new values keep arriving behind it.
- Conduit reads a plot's topic only while the plot is on screen. The time in between is a break in
  the line.
- **Roll, pitch and yaw**: under a quaternion field, such as an odometry's `orientation`, the list
  of fields has three more entries. They plot the rotation as angles, in degrees.
- The time a plot shows is kept on this device once you have pinched it.

## Logs

A Log panel (Conduit 3.2) shows what the robot's nodes log, as RViz's or rqt's log view does. Tap
`/rosout` under **Topics** to add it.

- A line has the time, the level (**D**ebug, **I**nfo, **W**arn, **E**rror, **F**atal), the node
  and the text. The newest line is at the bottom.
- **Level** in the panel's menu sets the lowest level it shows ("Info and above" at first), and
  **Node** shows one node only.
- Full screen, **Search log** finds words in the text and in the node's name. Tap a line to see the
  file, the function and the line number it was logged from. Touch and hold it (right-click on a
  Mac) for **Copy**.
- At its bottom the log follows the newest line. Scrolled up it stays where it is, and the capsule
  ("↓ 4 new lines") leads back.
- As a chip, the log counts the warnings and errors that came since you last had it full screen.
- A gray row marks what the log does not hold: "not on screen 12:01:20 to 12:01:25", "offline since
  12:01:20", "1,234 lines skipped".

The panel keeps the newest 2,000 lines that pass its level and node.

## Messages

A Message panel (Conduit 3.2) answers what you would ask `ros2 topic echo`, `ros2 topic hz`,
`ros2 topic info` and `ros2 topic bw`, for any topic.

- **A topic without a panel of its own**, such as `/tf`, has the word "Message" at the end of its
  row. Tap it.
- **A topic that has one**, such as an odometry: touch and hold its row (right-click on a Mac) and
  choose **Add as Message**.

The top of the panel shows how often the topic arrives ("30.0 Hz"), the size of its newest message
("921.6 KB") and what the topic takes a second ("27.6 MB/s"), then its type, how many publishers it
has with their QoS, and the nodes that publish it. A topic that was sent once shows how long ago
that was. A narrow tile leaves out the last values of the first line.

Below it are the message's fields, in the order of the message definition:

- Full screen, tap a field to fold or unfold it. An array says how many values it has, and lists
  them 20 at a time.
- A time also says how long ago it was, and a quaternion has a line with roll, pitch and yaw in
  degrees.
- Touch and hold a field (right-click on a Mac) for **Copy**, which takes its path and its value.

The panel refreshes four times a second, whatever the topic's rate.

For a type that Conduit does not have, the top is the same and the fields are not there: "Conduit
can't read this type yet."

## Buttons

A Buttons panel (Conduit 3.2) has up to eight buttons that call your robot's services or send to its
topics. Pick **Buttons** in **Add to Dashboard** and tap a service: its button goes onto the
Dashboard's Buttons panel, or onto a new one.

| Calls or sends to | Looks like | Says |
| --- | --- | --- |
| A `std_srvs/Trigger` service | A push button | "✓" or "✕" with the answer's message |
| A `std_srvs/Empty` service | A push button | "✓ Done" |
| A `std_srvs/SetBool` service | A switch | The value the robot last acknowledged |
| A `std_msgs/Empty` topic | A push button | "Sent" |
| A `std_msgs/Bool` topic | A switch | The value you last sent |

<div class="conduit-grid conduit-grid--shots">
<figure>
<img class="conduit-shot" src="../assets/img/panels-buttons.png" alt="A robot's camera over a Buttons panel on an iPhone: dock has just answered Docking started, enable_motors is a switch that is on, and horn sends to a topic" loading="lazy">
<figcaption><strong>Buttons</strong>Two services and a topic, one of them just answered.</figcaption>
</figure>
</div>

- A tap sends at once. **Buttons…** in the panel's menu renames, moves and removes buttons, and turns
  on **Hold to Send** for a button that must not be pressed by accident: it sends after you have held
  it for 0.6 seconds.
- A switch that does not know its value yet asks for **On** or **Off**.
- Conduit never presses a button by itself, neither when a Dashboard opens nor when the link comes
  back.
- "No response" means that no answer came within 5 seconds, "Not found" that the host does not list
  the service or topic now. While Conduit is offline the buttons are dimmed. "No response" on every
  button that calls a service, while buttons that send to a topic work, points to a host that runs
  Fast DDS: see [Troubleshooting](troubleshooting.md#buttons-goals-and-arm-controls-get-no-answer-fast-dds).
- As chips, the buttons are in reach while you drive. Full screen, the panel pauses the controls.

A service with fields to fill, or of your robot's own type, cannot be a button yet.

## Diagnostics

The statuses of a `DiagnosticArray`, the worst first. As a chip it reads "2 WARN" or "Diagnostics
OK".

## Corner windows and Picture in Picture

- **Window** in the menu of a picture, a map or a 3D panel makes it a corner window: it floats over
  the grid and over a panel that fills the screen, so a camera stays in view while the map fills the
  screen. A corner window never rests over a mobile robot's stick, its **Cancel goal** button or its
  banners. A map in a corner window is a small map that takes no goal.
- **Picture in Picture:** on an iPhone or an iPad, leaving the app puts a picture of the Dashboard
  into the system's window. On a Mac, **Enter Picture in Picture** is in a picture's menu. Nothing
  drives while Conduit is in the background, or once you have left the Dashboard.

## Which message types Conduit can read

Conduit reads the types that come with the app. A Message panel shows the fields of all of them,
and a plot takes every one that has a number in it:

- all of `std_msgs`, `geometry_msgs`, `sensor_msgs`, `nav_msgs`, `diagnostic_msgs`, `tf2_msgs` and
  `rcl_interfaces`
- all of `map_msgs` (Conduit 3.2)
- the types that a robot's controls and map use from `control_msgs` (`GripperCommand`), `moveit_msgs`
  (such as `ServoStatus` and `PlanningScene`) and `nav2_msgs` (`ParticleCloud`)
- `audio_common_msgs/AudioData` and `point_cloud_interfaces/CompressedPointCloud2`, which Conduit
  publishes itself

For a topic of another type, such as your robot's own messages, a Message panel shows the rate, the
size, the publishers and their QoS, without the fields.

## When something is wrong

| What you see | What to check |
| --- | --- |
| "No data — check Distribution / QoS" | The host lists a publisher, but nothing arrived for 3 s: check Distribution first, then the topic's QoS |
| "Offline" | There is no connection to the robot: see [Dashboards](dashboards.md#when-something-is-wrong) |
| "Conduit can't read this type yet." in a Message panel | Conduit does not have the topic's message type, such as your robot's own: see [which types it can read](#which-message-types-conduit-can-read) |
| "No log lines yet" in a log | Nothing at the panel's **Level** and **Node** has been logged since it opened: choose a lower **Level** or **Node: All** in its menu |
| "Stale" over a picture | No frame for 0.5 s. The last picture stays until frames come back |
| "Unsupported encoding: X" | The camera publishes an encoding Conduit does not draw. It draws JPEG and PNG `CompressedImage`, `compressedDepth` in PNG, and `Image` in rgb8, bgr8, rgba8, bgra8, mono8, mono16, 16UC1 and 32FC1 |
| A picture at 15 fps, or "Paused — device is hot" | The device is hot: pictures are drawn at 15 fps when it is seriously hot and not at all when it is critically hot. The controls are never slowed down |

[The map panel](panel-map.md#when-something-is-wrong) and
[The 3D panel](panel-3d.md#when-something-is-wrong) have tables of their own.
