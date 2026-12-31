---
title: Recording (MCAP)
description: Record a robot's topics and the device's sensors to an MCAP file, then play it in a Dashboard, open it in Foxglove or replay it with ros2 bag.
---

# Recording (MCAP)

Conduit can write the sensors of the device and, from Conduit 3.5, the topics of the robot that a
Dashboard shows to one **MCAP** file on the device. [Play it in a Dashboard](playback.md), open it in
[Foxglove](https://foxglove.dev/) or [Lichtblick](https://github.com/lichtblick-suite/lichtblick),
or replay it into a ROS 2 graph with `ros2 bag play`.

## Record

1. Turn on the sensors you want in the **Sensors** tab.
2. Tap **Record**, the round red button in the top right corner of **Sensors** and **Recordings**.
   No network or ROS 2 host is needed.
3. To stop, tap the same button. While a recording runs it is red with the time ("2:14"), and it
   is on every screen, a Dashboard included. The stop closes the file.

**Record** and **Publish** are two buttons (Conduit 3.4), and neither starts or stops the other:

| Button | What it does |
| --- | --- |
| **Publish** | Sends the sensors that are on to ROS 2. Nothing is recorded |
| **Record** | Writes the sensors that are on to an MCAP file. Nothing is sent |

Tap both to do both, in any order: publishing that starts or stops while a recording runs leaves the
recording in its one file. A sensor you turn on while recording joins the same file, and one you
turn off ends there. Turning off the last sensor ends the recording.

While a recording runs, the card at the top of the Recordings tab says **Recording Sensors**, with
the sensors it writes and its time. A recording goes on when the network is lost and when you
disconnect.

!!! note "Conduit 3.3 and earlier"
    One **Start** button did both. **Record to File** and **Publish & Record** were in its menu
    (touch and hold it, or the **▾** at its end) and on the card of the Recordings tab.

A recording holds the same messages, with the same stamps, as the live topics, plus
`/tf_static`, so viewers can place point clouds and camera images in 3D. Each file carries the
message definitions it uses, so it opens without your `.msg` files.

## Record a Dashboard

From Conduit 3.5, **Record** is in the top row of every Dashboard too. A recording that begins there
has everything that the Dashboard shows of the robot:

| What | Which |
| --- | --- |
| The panels' topics | Every topic of a panel on screen, at the rate the robot sends it. A red dot marks each panel that is written |
| What a panel reads besides | `/tf` and `/tf_static`, the robot's description, a camera's `camera_info`, a costmap's updates |
| What the controls send | The stick, goals, initial poses and buttons, as Conduit sends them |
| Service calls and goals | Each call that this device sends, with its answer, and each goal, with its result, its feedback and its status |
| The sensors that are on | As in a recording that begins in **Sensors** |
| The Dashboard itself | Its panels and their places, so that another device can show the recording the same way |

- A panel that you add, and another Dashboard that you open, join the same file from that moment.
  Nothing leaves it before you stop: a Dashboard that you close is recorded on.
- A topic that is sent once, such as a map, is in the file although it was sent long before.
- When the connection is lost, the recording goes on, and the robot's topics are written again once
  Conduit is back online.
- When the storage is too slow, the oldest waiting messages are left out. The recording's page says how
  many ("The storage was too slow for 12 messages.").

**Calls of other nodes**: ROS 2 sends the calls of a service only to its client and its server. A node
publishes them as events when its introspection is on (services from Jazzy, actions from Kilted). Then
the topic `<service>/_service_event` is in Add to Dashboard when you search for it, and a panel on it
records the calls. Conduit does not turn introspection on.

## Find your recordings

Open the **Recordings** tab. Under the card that records, each recording has the name of the Dashboard
it began in, or **Sensors**, when it began, how long it is and its size. Tap it to see
[what is in it and to play it](playback.md). Swipe it to delete it, or touch and hold it
(right-click on a Mac) for **Export** and **Delete**. The trash button beside the total size deletes
every recording, after asking.

Files are named after the same: `TurtleBot3_2026-11-05_09-30-00.mcap`, or `Sensors_…`, with the
device's local time. Conduit 3.4 and earlier names them `conduit_<date>_<time>.mcap`.

## Share a recording

- The share button on a recording's page, and **Export** in its menu, open the share sheet: AirDrop, Files, Mail and so on. On a
  Mac this is the way to get a recording out of Conduit.
- On iPhone and iPad, the recordings are also in the Files app, under **On My iPhone** (or **On
  My iPad**) → **Conduit** → **Recordings**, and in Finder on a Mac with the iPhone or iPad
  connected.

## Open a recording

**Conduit**: tap the recording, then **Play**. See [Play a recording](playback.md).

**Foxglove or Lichtblick**: open the `.mcap` file. The file is indexed, so the timeline and
seeking work right away.

**ros2 bag**: Jazzy, Kilted, Lyrical and Rolling read MCAP out of the box. Humble needs the MCAP
storage plugin first.

```bash
# Humble only
sudo apt install ros-humble-rosbag2-storage-mcap

ros2 bag info Sensors_2026-11-05_09-30-00.mcap
ros2 bag play Sensors_2026-11-05_09-30-00.mcap
```

`ros2 bag info` also counts the service calls of a recording (from Jazzy) and its goals (from Kilted).
`ros2 bag play` leaves them alone unless you ask for them. It then calls the robot's services and
sends the goals **again**, so mind what the robot does:

```bash
# Service calls, from Jazzy
ros2 bag play TurtleBot3_2026-11-05_09-30-00.mcap --publish-service-requests \
  --service-requests-source client_introspection
# Goals, from Kilted
ros2 bag play TurtleBot3_2026-11-05_09-30-00.mcap --send-actions-as-client \
  --service-requests-source client_introspection
```

`audio_common_msgs/AudioData` and `point_cloud_interfaces/CompressedPointCloud2` are not in a
default ROS 2 install. To play those topics back into ROS 2, install the packages that define
them (see the [FAQ](faq.md#how-do-i-receive-microphone-data-on-ros-2) for `audio_common_msgs`), or
choose the topics to play with `ros2 bag play --topics`.

## Tips

- Camera and LiDAR fill the device quickly. Lower the camera resolution or rate in the sensor's
  settings for long recordings.
- On iPhone and iPad, camera, LiDAR, Device Pose and Illuminance stop in the background (an iOS
  restriction), so they leave a gap in the recording.
- Settings → Help → **Open a Recording** sums up this page in the app, and opens without a
  network.
- See the [FAQ](faq.md#mcap-recording) for more.
