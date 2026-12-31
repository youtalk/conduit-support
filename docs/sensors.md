---
title: Sensors and topics
description: Every Conduit sensor with its ROS 2 topic, message type, default rate, frames and QoS.
---

# Sensors and topics

This page lists what Conduit publishes. Topic names use the default namespace `conduit`; if you change **Namespace** in Settings, replace `/conduit` with yours. Frame names use the default frame prefix `conduit_` (see [Frame prefix](#frame-prefix)).

## Sensors

| Sensor | Topic | Message type | Default rate | Max rate | Platforms |
|---|---|---|---|---|---|
| IMU | `/conduit/imu` | `sensor_msgs/msg/Imu` | 100 Hz | 100 Hz | iPhone, iPad |
| Magnetic Field | `/conduit/magnetic_field` | `sensor_msgs/msg/MagneticField` | 100 Hz | 100 Hz | iPhone, iPad |
| Barometer | `/conduit/barometer` | `sensor_msgs/msg/FluidPressure` | 10 Hz | 10 Hz | iPhone, iPad |
| Illuminance | `/conduit/illuminance` | `sensor_msgs/msg/Illuminance` | 10 Hz | 10 Hz | iPhone, iPad |
| GPS | `/conduit/fix` | `sensor_msgs/msg/NavSatFix` | 1 Hz | 10 Hz | iPhone, iPad |
| Proximity | `/conduit/range` | `sensor_msgs/msg/Range` | 10 Hz | 10 Hz | iPhone |
| Device Pose (Conduit 3) | `/conduit/pose` and `/tf` | `geometry_msgs/msg/PoseStamped` | 60 Hz | 60 Hz | iPhone, iPad |
| Camera | `/conduit/camera/<camera>/image_raw/compressed` | `sensor_msgs/msg/CompressedImage` | 30 Hz | 60 Hz | iPhone, iPad, Mac |
| LiDAR | `/conduit/points` | `sensor_msgs/msg/PointCloud2` | 30 Hz | 60 Hz | iPhone Pro, iPad Pro |
| Microphone | `/conduit/audio` | `audio_common_msgs/msg/AudioData` | 16 Hz | 16 Hz | iPhone, iPad, Mac |
| Battery | `/conduit/battery_state` | `sensor_msgs/msg/BatteryState` | 1 Hz | 10 Hz | iPhone, iPad, Mac |
| Thermal | `/conduit/temperature` | `sensor_msgs/msg/Temperature` | 1 Hz | 10 Hz | iPhone, iPad, Mac |
| Game Controller | `/conduit/joy` | `sensor_msgs/msg/Joy` | 50 Hz | 60 Hz | iPhone, iPad, Mac |

Every sensor is off until you turn it on. To change a sensor's rate or QoS, tap **…** on its card, also while it is published (see [The Sensors tab](#the-sensors-tab)). See [Platform notes](platform-notes.md) for which devices have which sensors.

Notes on some sensors:

- **IMU** follows REP-145: `linear_acceleration` includes gravity (+9.81 m/s² on the up axis at rest), and `orientation` is relative to ENU with magnetic east. Conduit does not correct for magnetic declination; correct it on the host if you need true north (for example with `magnetic_declination_radians` in `navsat_transform_node`).
- **Illuminance** is estimated from the camera's exposure. It uses the camera, so it cannot run together with a camera stream, LiDAR or Device Pose; Conduit asks before it turns the other one off.
- **Thermal** is an estimate from the system thermal state (nominal, fair, serious, critical), not a temperature sensor reading.
- **Proximity** is a near/far reading from the sensor at the top of the iPhone's screen.
- **Microphone** sends 16 kHz, mono, 16-bit signed little-endian samples, 1024 samples per message. `AudioData` has no header. See the [FAQ](faq.md#microphone) for how to receive it.
- **Game Controller** uses the layout of the ROS 2 `joy` package's `game_controller_node`. See [Teleoperation](teleop.md#joy-layout).
- **Device Pose** (Conduit 3) uses ARKit world tracking. It publishes only while tracking is normal. It cannot run together with Illuminance or with a camera stream, except the wide camera while LiDAR is on.

## The Sensors tab

The **Sensors** tab has two parts (Conduit 3.4):

- **On** has a card for every sensor that is on, with its picture or graph, its rate and its switch. These are the sensors that **Publish** sends and **Record** writes.
- **Off** has the other sensors by name, each with the same switch. A sensor the platform can never have is not listed (see [Platform notes](platform-notes.md#sensors-by-platform)).

Two buttons are in the top right corner:

- **Publish** sends the sensors that are on to ROS 2, and says how many there are ("Publish / 3 sensors"). While it sends, it is blue and says **Stop**. Offline, it connects first.
- **Record**, the round red one, writes the same sensors to a file. See [Recording](recording.md).

A sensor's switch works at any time. Turned on, the sensor joins what runs: it is sent, recorded or both. Turned off, only this sensor stops; turning off the last one ends publishing and recording. If a sensor cannot start, Conduit says why and its switch goes back.

**…** on a card opens the sensor's page: its topic, type and message count, **Add to Dashboard**, and its settings (rate, QoS, and what the sensor has of its own, such as a camera's resolution). They can be changed at any time too: the sensor starts again with them, and the others go on.

### Pictures and graphs

While a sensor runs, its card shows what it measures. A camera shows a live picture, and LiDAR its point cloud or depth image. IMU, Magnetic Field, Device Pose, Barometer, Illuminance, Proximity, Thermal, Battery and Game Controller show a small graph. From Conduit 3.5 GPS shows a map and Microphone the level of the sound, so every sensor has a picture of its own. Under its name the card says the rate the sensor runs at, such as **30.0 Hz**: in green while the sensor is published or recorded, in grey in a preview. The picture or graph on a card changes only twice a second, to save power. Tap it to see it full screen at the sensor's own rate. In Low Power Mode and on a hot device the cards' pictures pause: tap one to see it full screen.

These pictures and graphs, and a preview, use none of the free plan's weekly time. Sending a sensor's topics to a subscriber or recording them counts as usual (see [Conduit Plus](plus.md#what-counts-as-use)).

- **GPS** (Conduit 3.5): the position in the middle of a street map, a circle for its accuracy, and the way it went since the picture began. Pinch to zoom, and double-tap to go back. The streets are Apple's map and need the internet; without it the position and the way are drawn all the same.
- **Microphone** (Conduit 3.5): how loud the sound was over the last 15 seconds, from −60 dB (a quiet room) to 0 dB (the loudest it can record). Conduit does not play the sound.

### Previewing a sensor

While nothing is published or recorded, a card says **Tap to preview** (**Click to preview** on a Mac). Tap it to run that sensor for the screen only: nothing is sent or recorded, and it uses no free time. Leaving Sensors stops the preview.

A Dashboard has no preview: it shows this device's sensors only while they are published or recorded. Until then their panel has a **Publish** button, which sends every sensor that is on, and a corner window says **Not publishing**.

## Camera topics

Each camera publishes on its own topics under `/conduit/camera/<camera>/`:

| Camera | `<camera>` | Optical frame |
|---|---|---|
| Front | `front` | `conduit_camera_front_optical_frame` |
| Wide (back) | `wide` | `conduit_camera_back_optical_frame` |
| Ultra Wide (back) | `ultrawide` | `conduit_camera_ultrawide_optical_frame` |
| Telephoto (back) | `telephoto` | `conduit_camera_telephoto_optical_frame` |
| USB webcam (Conduit 3.1, iPad and Mac) | `external`, then `external_2`, … | `conduit_camera_external_optical_frame`, `conduit_camera_external_2_optical_frame`, … |

You see only the cameras your device has. You can turn on several at once.

A USB webcam plugged into an iPad or a Mac gets a row with the camera's own name. The row appears and goes away as you plug the camera in and out. Its image is published as the camera delivers it: **Mounting** does not turn it, and `/tf_static` has no transform for its frame. On a Mac, the built-in camera (for example **FaceTime HD Camera**) is the `front` camera, and its image is not turned either. Continuity Camera is not listed.

Each camera's settings sheet has:

- **Output**: **Compressed** publishes JPEG images on `image_raw/compressed` (`sensor_msgs/msg/CompressedImage`). **Raw** publishes uncompressed `bgra8` images on `image_raw` (`sensor_msgs/msg/Image`). Raw images are much larger, so use them on a fast network.
- **Resolution**: QVGA (320 × 240), VGA (640 × 480, the default), 720p (1280 × 720) or 1080p (1920 × 1080). On an iPhone and an iPad the image is rotated to match the **Mounting** setting.
- **JPEG Quality**: 10 to 100 %, 80 % by default (Compressed only).
- **Rate** and **QoS**.

Each camera also publishes `camera_info` (`sensor_msgs/msg/CameraInfo`) for the published image size. Conduit uses the camera's calibration when iOS provides it, and otherwise estimates the intrinsics from the field of view. `camera_info` is latched, so a subscriber that joins late still receives it.

Higher resolutions and quality settings can lower the achieved frame rate.

## LiDAR

LiDAR needs an iPhone 12 Pro or later Pro model, or an iPad Pro (2020 or later). It uses ARKit, which provides only the wide back camera: while LiDAR is on, only the wide camera streams, and turning on another camera turns LiDAR off (Conduit asks first).

The LiDAR settings sheet has an **Output** setting:

| Output | Publishes |
|---|---|
| **Point Cloud** (default) | `/conduit/points` (`sensor_msgs/msg/PointCloud2`, fields `x`, `y`, `z`, in `conduit_lidar_link`) |
| **Depth** | `/conduit/camera/wide/depth/image_raw` (`sensor_msgs/msg/Image`, `16UC1`, millimeters, `0` = no depth) and `/conduit/camera/wide/depth/camera_info` |
| **Both** | All of the above |

The depth image is aligned with the wide camera and uses `conduit_camera_back_optical_frame`. With the wide camera also on, LiDAR mode takes the color image from ARKit and publishes it on `/conduit/camera/wide/image_raw/compressed` with `/conduit/camera/wide/camera_info`. In LiDAR mode the color image is always compressed; the camera's resolution, JPEG quality and rate settings still apply.

Messages from the same ARKit frame carry the same `header.stamp`, the time ARKit captured the frame. Match a color image with its depth image by equal stamps. See [Capture an RGB and depth pair](on-demand-capture.md#capture-an-rgb-and-depth-pair).

The depth topics use the LiDAR sensor's QoS, which is best effort by default. Nodes that subscribe reliably, such as `depth_image_proc`, need the LiDAR QoS set to **Reliable**, or a best-effort QoS override on the subscriber.

From Conduit 3.3, Conduit shows the point cloud in 3D, in Sensors and on a Dashboard: see [The 3D panel → This device's LiDAR](panel-3d.md#this-devices-lidar).

### Point cloud compression

With **Compression** on, Conduit publishes `/conduit/points/compressed` (`point_cloud_interfaces/msg/CompressedPointCloud2`) **instead of** `/conduit/points`. Formats:

- **Draco**: lossy, best compression ratio.
- **Zstd** (default): lossless, good balance of speed and ratio.
- **Zlib**: lossless.

**Level** goes from 1 to 9 (default 5). Higher levels compress more and take longer.

## Frames and TF

Conduit publishes the transforms between its frames on `/tf_static` (`tf2_msgs/msg/TFMessage`). It is a global topic, not under the namespace. It is latched (reliable, transient local), so tools that start later, such as RViz, still receive it.

All frames are children of `conduit_base_link`:

- `conduit_base_link`: x forward (where the back camera looks), y left, z up (REP-103). The origin is at the IMU.
- `conduit_imu_link`, `conduit_magnetometer_link`, `conduit_barometer_link`, `conduit_thermal_link`, `conduit_battery_link`: at the origin, same axes.
- `conduit_gps_link`, `conduit_microphone_link`, `conduit_illuminance_link`: same axes as `conduit_base_link`.
- `conduit_lidar_link`: same axes as `conduit_base_link`, at the wide camera. `/conduit/points` is in this frame.
- `conduit_proximity_link`: x points out of the screen, because `sensor_msgs/Range` measures along x.
- `conduit_camera_back_optical_frame`, `conduit_camera_ultrawide_optical_frame`, `conduit_camera_telephoto_optical_frame`, `conduit_camera_front_optical_frame`: optical frames (x right, y down, z forward) in the published image.

Game Controller messages say `joy`, whatever the prefix, as the host's `joy_node` does.

Sensor offsets are approximate, based on an iPhone 14 Pro.

### Frame prefix

From Conduit 3.1.1, every frame name starts with the **Frame Prefix** (Settings → ROS 2 Node), `conduit_` by default. It keeps the device's frames apart from your robot's own `base_link` and `imu_link`, and from another device's: `/tf` and `/tf_static` are global topics, whatever the namespace. You cannot change it while publishing or recording.

Conduit 3.1.0 and earlier have the prefix only on `conduit_base_link` and `conduit_odom`; the sensor frames are `imu_link`, `lidar_link`, `camera_back_optical_frame` and so on. If a launch file, an RViz configuration or a node of yours names one of them, add `conduit_` when you update.

### Mounting

On an iPhone and an iPad, the **Mounting** setting (Settings → ROS 2 Node) says how the device is held. In both options the back camera faces forward (+x):

- **Portrait**: top of the phone up.
- **Landscape**: top of the phone to the left.

Pick the one that matches how the device is mounted on your robot. Mounting changes the frames, the IMU axes and the image rotation together. You cannot change it while publishing or recording.

A Mac has no **Mounting** setting from Conduit 3.1.1: its frames are those of an upright screen, and its cameras' images are not turned.

### Device Pose frames (Conduit 3)

Device Pose publishes `conduit_base_link` in `conduit_odom` on `/conduit/pose` and on `/tf` (a global topic). `conduit_odom` is gravity aligned with z up; its origin and yaw are the device pose when the ARKit session started. A pose carries the stamp of the ARKit frame it came from, so it shares the stamp with color and depth images from the same frame. Not every image has a pose: poses pause while tracking is not normal.

## QoS defaults

| Topics | Reliability | Durability | History |
|---|---|---|---|
| Sensor topics | Best effort | Volatile | Keep last 10 |
| `/conduit/joy` | Reliable | Volatile | Keep last 10 |
| `camera_info` (camera without LiDAR) | Best effort | Transient local | Keep last 1 |
| `/tf_static` | Reliable | Transient local | Keep last 1 |

You can change **Reliability** (Best Effort / Reliable) and **History Depth** (1 to 100) per sensor. A subscriber that asks for reliable delivery does not receive a best-effort topic; subscribe with best effort (`qos_profile_sensor_data` in rclpy, `--qos-reliability best_effort` with `ros2 topic`), or set the sensor to Reliable.

The Game Controller is reliable by default because `joy` consumers such as `teleop_twist_joy` subscribe reliably.

To send data only while a subscriber is connected, turn on **Publish only when subscribed**. See [On-demand capture](on-demand-capture.md).

## Node name, namespace and several devices

Settings → ROS 2 Node:

- **Node Name**: `conduit_node` by default.
- **Namespace**: `conduit` by default. Every sensor topic is under it, for example `/conduit/imu`. `/tf_static` and `/tf` are always global.
- **Frame Prefix** (Conduit 3.1.1): `conduit_` by default. See [Frame prefix](#frame-prefix).

To run Conduit on several devices at once, give each its own node name, namespace and frame prefix, for example `phone2_node`, `phone2` and `phone2_`. The topics are then `/conduit/imu` and `/phone2/imu`, and the frames `conduit_imu_link` and `phone2_imu_link`. To place the devices relative to your robot or to each other, publish a static transform to each device's base frame:

```bash
ros2 run tf2_ros static_transform_publisher --x 0.1 --z 0.3 --frame-id base_link --child-frame-id conduit_base_link
ros2 run tf2_ros static_transform_publisher --x -0.1 --z 0.3 --frame-id base_link --child-frame-id phone2_base_link
```

While Device Pose is on, a device's base frame already has a parent, its `conduit_odom`. Place that one in your fixed frame (`map`, for example) instead.
