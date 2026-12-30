---
title: The 3D panel
description: Point clouds, markers, the robot model, the map and Nav2's plans in one 3D view on an iPhone, iPad or Mac, with nothing to set up on the robot.
---

# The 3D panel

!!! note "Needs Conduit 3.3 or later"
    Settings → **About** shows your version.

A **3D** panel draws your robot's point clouds and markers in one view, and finds the rest by itself:
the robot model, the map as the floor, the laser scan, and Nav2's plans. You turn the view with your
fingers, and it follows the robot.

<div class="conduit-grid conduit-grid--shots">
<figure>
<img class="conduit-shot" src="../assets/img/panel-3d-layers.png" alt="A 3D panel on an iPhone in full screen: a TurtleBot3 on the map, its LiDAR's points on the walls and pillars, the plan in green, the local plan in orange, the footprint as a red ring, a camera's picture and the drive stick" loading="lazy">
<figcaption><strong>Point cloud</strong>A LiDAR over the map, with the robot, Nav2's plans and the footprint.</figcaption>
</figure>
<figure>
<img class="conduit-shot" src="../assets/img/panel-3d-robot.png" alt="A 3D panel on an iPhone in full screen with a robot arm drawn from its mesh files" loading="lazy">
<figcaption><strong>Robot model</strong>An arm in its real shape, moving with TF.</figcaption>
</figure>
<figure>
<img class="conduit-shot" src="../assets/img/panel-3d-markers.png" alt="A 3D panel on an iPhone in full screen with markers: boxes, spheres, cylinders, arrows, lines, points, meshes and a text" loading="lazy">
<figcaption><strong>Markers</strong>The marker types RViz draws.</figcaption>
</figure>
</div>

## Add a 3D panel

In **Add to Dashboard**, tap a topic whose row says **3D**:

- `sensor_msgs/PointCloud2`
- `point_cloud_interfaces/CompressedPointCloud2` ([compressed clouds](#compressed-clouds))
- `visualization_msgs/Marker` and `visualization_msgs/MarkerArray`

When the Dashboard already has a 3D panel, the row asks: **New 3D Panel**, or **Add to 3D** to draw
the topic together with what is there. **Add Topic…** in the panel's menu does the same from the
panel. Under **Controls · optional**, the lists of **Mobile robot** and **Robot arm** suggest the
robot's point cloud and the arm's robot model too. A robot's description (`robot_description`) opens
a 3D panel of that robot alone, so the arm of a host with two robots has a panel of its own.

The panel is a tile, a corner window or full screen. You can drive the robot while it fills the
screen, as you can with a picture or a map.

## Look around

| To | On iPhone and iPad | On a Mac |
| --- | --- | --- |
| Turn the view (in **Top**, move the picture) | Drag with one finger | Drag |
| Move the view | Drag with two fingers | Scroll with two fingers on the trackpad |
| Come closer or go away | Pinch | Pinch on the trackpad, or turn the mouse's wheel |
| Go back to the starting view | Double-tap | Double-click |

- What is under your fingers stays under them: a pinch comes closer to it, two fingers take it along,
  and one finger turns the view around it. That is a part of the robot, a marker, the points of a
  cloud or the floor.
- The view follows the robot. After you move it away, **Follow** brings it back to the robot, at the
  distance you set.
- **3D** and **Top** in the panel's menu are the two ways to look. **Top** is from straight above,
  without perspective, as a map is drawn.
- The view is kept on this device.

## What the panel finds by itself

**Layers** in the panel's menu lists the panel's own topics, then what Conduit found beside them, with
the topic under each name. Tap a row to switch it off or on. A row that says "None found" has no such
topic on the host.

| Layer | What it draws |
| --- | --- |
| **Robot Model** | The robot of `robot_description`, each link where TF has its frame ([more](#the-robot-model)) |
| **Map** | The host's map as the floor |
| **LaserScan** | White points at the scanner's height |
| **Plan**, **Local Plan**, **Footprint** | Nav2's lines, in the colors of the [map panel](panel-map.md#nav2s-layers) |
| **Grid** | Squares of one meter at the robot's height, and of ten centimeters when you are close |

**Frames…** in the menu sets the frame everything is drawn in (**Fixed frame**) and the robot's
(**Robot frame**). Leave them empty and the panel finds them: it uses the map's frame when TF connects
it to the cloud.

## Colors of a cloud

**Color** in the panel's menu sets what colors the points:

- **Automatic**: the cloud's own `rgb`, else its `intensity`, else the height.
- **RGB**, **Height**, or any other field of the cloud by its name, such as `ring`.

The line at the bottom says how many points a cloud has ("/points · 10 fps · 11,520 points"). A cloud
with more points than the device can draw smoothly is thinned: "460,800 of 921,600 points".

## Compressed clouds

A raw cloud can be too much for Wi-Fi: 100,000 points of 16 bytes at 10 Hz are 16 MB a second. Conduit
reads the three compressed forms of
[`point_cloud_transport`](https://github.com/ros-perception/point_cloud_transport): **zstd**,
**zlib** and **Draco**.

A LiDAR driver that publishes through `point_cloud_transport` sends them once the plugin is installed
on the robot. For any other driver, let `republish` compress the topic:

```bash
sudo apt install ros-$ROS_DISTRO-point-cloud-transport \
  ros-$ROS_DISTRO-zstd-point-cloud-transport
ros2 run point_cloud_transport republish --ros-args \
  -p in_transport:=raw -p out_transport:=zstd \
  -r in:=/points -r out/zstd:=/points/zstd
```

Then add `/points/zstd` in Conduit. zstd and zlib keep every point as it is. Draco makes smaller
messages, rounds the positions, and leaves out points that are equal.

## The robot model

With nothing to set up, the panel draws the robot from its description: its boxes, cylinders and
spheres, and for a link with a mesh its collision shape, see-through. A link with neither is drawn as
its frame.

The robot's real look is in mesh files on the robot's own disk. One command on the robot sends them
to Conduit:

```bash
curl -fsSL https://conduit.direct/meshes.py | python3 -
```

**Show the Robot's Shape…** in the panel's menu has the command to copy. Conduit keeps the files, so
you run it again only when the robot changes. See
[Show the robot's shape](https://conduit.direct/robot-shape/).

## Markers

A 3D panel draws the shapes your nodes publish as `Marker` and `MarkerArray`: boxes, spheres,
cylinders, arrows, lines, points, triangles, texts and meshes. They behave as in RViz: a namespace and
an id name a marker, `DELETE` and `DELETEALL` remove them, a lifetime ends, and a `frame_locked`
marker moves with its frame.

- A text can be in any language, Japanese too.
- A mesh marker is drawn when its file comes in the message (`mesh_file`), or when it is one of the
  files of the robot's own model. Conduit does not fetch other files.
- A topic is drawn up to 20,000 markers, and a panel up to 1,000 texts, the nearest first. The topic's
  row under **Layers** says when some are left out ("20,000 of 31,400 markers").
- Not drawn: image textures and interactive markers.

## This device's LiDAR

An iPhone Pro or an iPad Pro publishes its own point cloud, and Conduit shows it in 3D:

- In **Sensors**, turn on **LiDAR** with **Output** set to **Point Cloud**. Its card
  shows the cloud, also before you publish or record (**Tap to preview**).
- `/conduit/points` is under **Topics** in Add to Dashboard, with the mark "This iPhone" or "This
  iPad", as soon as the sensor is on. Its panel shows the cloud once you
  publish or record. Add it alone, or to the same panel as a robot's cloud: the two are drawn together where
  TF connects them.
- With **Compression** on, the topic is `/conduit/points/compressed`: add that one instead.
- With **Device Pose** on, the cloud stays upright and still while you move. Without it, the cloud
  tilts with the device.

Watching your device's own cloud uses none of the free plan's weekly time. Publishing and recording
it count as usual (see [Conduit Plus](plus.md)).

## When something is wrong

| What you see | What to check |
| --- | --- |
| "No TF map → velodyne" (with your frames) | TF has no way from the frame the panel draws in to the cloud's. Publish the missing transform, or set **Fixed frame** in **Frames…** |
| "Waiting for points", then "No data — check Distribution / QoS" | The host lists the topic, but nothing arrives. A raw cloud may be too large for the network: try a [compressed one](#compressed-clouds) |
| "Conduit can't read this compression" | The cloud is in a format Conduit does not have, or the message is damaged. Use zstd, zlib or Draco |
| "/detections · Waiting for markers" in the caption | No marker has come yet. The panel shows the robot, the map and the scan meanwhile |
| "This cloud has no x, y and z" | The message has no fields of these names |
| "waffle · shapes only" or "panda · frames only" under **Robot Model** | The robot's mesh files are not on this device: [send them](#the-robot-model) |
| "2 files missing" under **Robot Model** | The helper did not find these files on the robot. It prints the reason |
| "None found" under **Map** or **Plan** | The host lists no such topic. Nav2's topics are looked for in the namespaces of the cloud and of the map |
