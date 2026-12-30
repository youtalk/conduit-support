---
title: Recording (MCAP)
description: Record Conduit's topics to an MCAP file on the device, then open it in Foxglove or replay it with ros2 bag.
---

# Recording (MCAP)

Conduit can write every topic it publishes to an **MCAP** file on the device. Open the file in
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
