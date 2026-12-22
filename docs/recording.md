---
title: Recording (MCAP)
description: Record Conduit's topics to an MCAP file on the device, then open it in Foxglove or replay it with ros2 bag.
---

# Recording (MCAP)

Conduit can write every topic it publishes to an **MCAP** file on the device. Open the file in
[Foxglove](https://foxglove.dev/) or [Lichtblick](https://github.com/lichtblick-suite/lichtblick),
or replay it into a ROS 2 graph with `ros2 bag play`.

## Record

Turn on the sensors you want, then start in one of two ways:

- **Recordings tab** (Conduit 3.1): tap **Record to File** on the card at the top.
- **Start button**: open its menu and pick what to do. On an iPhone, touch and hold the Start
  button. On an iPad or a Mac, tap or click the **▾** at its end; touch and hold (a right-click on
  a Mac) works there too.

| Choice | What happens |
| --- | --- |
| **Publish to ROS 2** | Sends the topics to ROS 2. Nothing is recorded |
| **Record to File** | Writes the topics to an MCAP file. No network or ROS 2 host is needed |
| **Publish & Record** | Sends the topics to ROS 2 and records them |

The Start button remembers the choice: its icon shows it, and a tap starts it again. **Record to
File** on the Recordings tab sets it too.

While a recording runs, the card at the top of the Recordings tab shows **Recording** with its
time and a **Stop** button. **Stop** there, or a tap on the Start button, closes the file and ends
the session, publishing included.

While a session runs, the Start button's menu offers:

| While | The menu offers |
| --- | --- |
| Publishing | **Also Start Recording**, **Stop Publishing** |
| Recording only | **Also Start Publishing**, **Stop Recording** |
| Publishing and recording | **Stop Recording Only**, **Stop Publishing Only**, **Stop All** |

While publishing, the card on the Recordings tab offers **Also Start Recording** too.
**Also Start Publishing** starts publishing and goes on recording into a new file. **Stop
Recording Only** closes the file and keeps publishing.

A recording holds the same messages, with the same stamps, as the live topics, plus
`/tf_static`, so viewers can place point clouds and camera images in 3D. Each file carries the
message definitions it uses, so it opens without your `.msg` files.

## Find your recordings

Open the **Recordings** tab. Under the card that records, the list shows each recording's file
name, size and date, with the number of recordings and their total size at the top. Swipe a
recording to delete it, or touch and hold it (right-click on a Mac) for **Export** and
**Delete**. The trash button beside the total size deletes every recording, after asking.

Files are named `conduit_<yyyy-MM-dd>_<HH-mm-ss>.mcap`, in the device's local time.

## Share a recording

- The share button on a recording opens the share sheet: AirDrop, Files, Mail and so on. On a
  Mac this is the way to get a recording out of Conduit.
- On iPhone and iPad, the recordings are also in the Files app, under **On My iPhone** (or **On
  My iPad**) → **Conduit** → **Recordings**, and in Finder on a Mac with the iPhone or iPad
  connected.

## Open a recording

**Foxglove or Lichtblick**: open the `.mcap` file. The file is indexed, so the timeline and
seeking work right away.

**ros2 bag**: Jazzy, Kilted, Lyrical and Rolling read MCAP out of the box. Humble needs the MCAP
storage plugin first.

```bash
# Humble only
sudo apt install ros-humble-rosbag2-storage-mcap

ros2 bag info conduit_2026-11-05_09-30-00.mcap
ros2 bag play conduit_2026-11-05_09-30-00.mcap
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
