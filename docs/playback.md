---
title: Play a recording
description: Play an MCAP recording or a rosbag in a Conduit Dashboard - choose the topics, move through the time, see service calls and goals, and open a rosbag2 file from your robot.
---

# Play a recording

From Conduit 3.5 a **Dashboard** plays recordings: those you [recorded](recording.md) on the device,
and MCAP files of `ros2 bag record`. While a recording plays, it stands in for the robot. Every panel
shows what it had at that time, and a bar over the Dashboard moves through it.

## Play

1. Open **Recordings** and tap a recording. Its page says when it began, how long and how large it is,
   where it was made, and lists its **Topics** and its **Services and Actions**, each with its type
   and how much of it there is.
2. The check marks choose what is played. All are checked at first. A tap on the number of a heading
   ("35 of 38") checks all of its rows or none. An unchecked topic is not read from the file at all,
   which helps with a large one. The device remembers the check marks for each recording.
3. Tap **Play in** and the Dashboard's name. The recording starts, and that Dashboard opens. The button
   says **Play** when the Dashboard is not on this device: then open any Dashboard while the recording
   plays.

**From another device**: a recording carries a copy of its Dashboard. When that Dashboard is not on
your device, the page has **Add Its Dashboard**, and afterwards **Play in** opens it. So to show
someone what you saw, the recording alone is enough.

A panel whose topic is not in the recording says "Not in the recording". While a recording plays, Add
to Dashboard lists the recording's topics, and a panel that you add stays in the Dashboard afterwards.

## The playback bar

The glass bar at the lower edge of the Dashboard has the controls:

| Control | What it does |
| --- | --- |
| The line with the knob | Drag the knob to go to another time |
| **Back 10 seconds**, **Ahead 10 seconds** | Jump by 10 seconds |
| **Play**, **Pause** | At the end of the recording it pauses. Play then starts from the beginning |
| **Loop** | Plays the recording again from its beginning each time it ends. On a blue circle it is on |
| The speed | 0.5×, 1×, 2× or 5× |

- Drag the bar's glass to move the bar away from what it covers: up and down on an iPhone, anywhere in
  the Dashboard on an iPad and a Mac. It stays there for the next recording too.
- With a hardware keyboard **Space** plays or pauses, and **←** and **→** jump by 10 seconds.
- After a jump every panel shows the last message from before the new time, so the map and the
  robot's shape are there wherever you go.
- A device that cannot keep up at 2× or 5× leaves out messages, pictures first. The time stays right.

### Plots

A [plot](panels.md#plots) shows the whole recording, with a white line at the current time and the
value there. Tap the plot, or drag along it, to go to another time. Pinch to see a part of it, and tap
**Show All** to go back.

### Service calls and goals

The marks over the bar's line are the recording's service calls and goals: green for a goal that
succeeded, orange for one that was canceled, red for what was refused or failed, and grey for the
rest. When the recording comes to one, the bar grows for a few seconds and says what was
sent and how it went ("Goal · pose x 2.10, y 0.40 in map", "Result after 1:24").

Tap that line, or choose **Calls** in the Dashboard's options menu (**…**), for the list of all calls.
A tap on a call goes to its time.

## What is off while a recording plays

The tag in the corner says **Playback** in the place of **Online**. Conduit is not connected to the
robot meanwhile, so nothing that you do reaches it:

- The controls and buttons of a Dashboard are dim and send nothing.
- **Sensors**, **Publish** and **Record** are off. Stop them before you play, and stop the playback
  before you use them.
- Picture in Picture is off.

To end it, tap the tag and then **Stop Playback**, or tap **Stop** on the recording's page. Conduit
then connects again by itself. When you leave Conduit, the playback pauses.

On the free plan the week's [free time](plus.md) runs while a recording plays. A paused one uses none,
also when you move through it.

## Open a rosbag

Conduit plays MCAP files of rosbag2, from Humble to Rolling. A bag of `ros2 bag record` is a folder with
one or more `.mcap` files in it; open the `.mcap` file.

- **On iPhone and iPad**: copy the file to the Files app (AirDrop, iCloud Drive or a USB drive), then
  tap **Add a rosbag File…** under the list of Recordings. A file that arrives by AirDrop, or that you
  open from Files, comes to Recordings as well.
- **On a Mac**: **Add a rosbag File…**, **File → Open File…**, or drop the file on Conduit's window.

The file stays where it is and is not copied, so a large bag on a USB drive takes no room on the
device. While the drive is not connected, its row says "File not found". **Remove from Recordings**
takes the row away and leaves the file.

Conduit reads the messages with the ROS 2 distribution that the file names, and with the one in
Settings when it names none. A type that Conduit does not know is shown by a Message panel and a plot
from the definition in the file. "Type is not in the file" stands under a topic whose definition is
missing.

### When a file does not open

| Conduit says | What to do |
| --- | --- |
| "This is a rosbag in the .db3 format." | Convert it to MCAP: see below. Bags of Humble are `.db3` unless you record with `-s mcap` |
| "This file ends before its index was written." | The recording was cut off. `mcap recover bag.mcap -o fixed.mcap` writes it again ([mcap CLI](https://mcap.dev/guides/cli)) |
| "This file has no index of its messages." | Convert it as below |
| "This file is compressed with LZ4." | Convert it as below |
| "This file has no ROS 2 messages." | The file is of another program, or of ROS 1 |

To convert a bag, write this to `convert.yaml`:

```yaml
output_bags:
  - uri: my_bag_mcap
    storage_id: mcap
    all: true
```

```bash
ros2 bag convert -i my_bag -o convert.yaml
```

On Humble, install `ros-humble-rosbag2-storage-mcap` first.

A bag that rosbag2 split into several files is several recordings in Conduit. The same command, with
the bag's folder after `-i`, writes them as one file.
