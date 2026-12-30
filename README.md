<div align="center">

<a href="https://apps.apple.com/app/apple-store/id6757171237?pt=1392401&amp;ct=conduit-direct&amp;mt=8">
<img src="images/app_icon.png" width="128" height="128" alt="Download Conduit on the App Store">
</a>

# Conduit

</div>

**Your robot, on every screen: ROS 2 Dashboards and sensors on iPhone, iPad and Mac**

Conduit shows your robot's ROS 2 topics in a **Dashboard** of cameras, maps, plots, logs and diagnostics, and drives the robot from the same screen: on an iPhone, and since Conduit 3.1 on the big screen of an iPad or a Mac. It also publishes the sensors of your Apple device to a ROS 2 graph over **Zenoh** or **DDS**. No bridge, no `rcl` / `rclcpp`, nothing to build on the device. Scan a QR code from your ROS 2 PC and the topics show up in `ros2 topic list`.
Conduit has been downloaded over 10,000 times and has ranked as high as **#4 in Developer Tools** on the Japanese App Store.

[![ROS 2](https://img.shields.io/badge/ROS%202-Humble%20|%20Jazzy%20|%20Kilted%20|%20Lyrical%20|%20Rolling-22314E?style=for-the-badge)](https://docs.ros.org)
[![Built on swift-ros2](https://img.shields.io/badge/Built%20on-swift--ros2%203.1-orange?style=for-the-badge&logo=swift)](https://github.com/swift-ros2/swift-ros2)

---

## Get started

1. **Install** Conduit from the [App Store](https://apps.apple.com/app/apple-store/id6757171237?pt=1392401&ct=conduit-direct&mt=8).
2. **On your ROS 2 PC** (Ubuntu, RHEL or Fedora, with ROS 2 sourced), run:
    ```bash
    curl -fsSL https://conduit.direct/pair.sh | bash
    ```
    The script checks the setup and shows a QR code. On a Mac, or a Linux PC whose ROS 2 runs only
    in Docker, the same command starts a Zenoh router in Docker for the iPhone and your containers.
3. **Scan the QR code** with the iPhone's Camera app. Conduit opens and fills in the connection settings.
4. **Turn on sensors and tap Start**, then check on the PC:
    ```bash
    ros2 topic echo /conduit/imu
    ```

QR pairing needs Conduit 2.6.0 or later. See [Connect with a QR code](docs/pair.md) for the requirements, Tailscale and troubleshooting.

<details>
<summary><b>Set up by hand: Zenoh</b></summary>

1. Start the Zenoh router on your ROS 2 PC:
    ```bash
    source /opt/ros/lyrical/setup.bash   # or jazzy / humble / …
    export RMW_IMPLEMENTATION=rmw_zenoh_cpp
    export ROS_DOMAIN_ID=0  # 0-232
    ros2 run rmw_zenoh_cpp rmw_zenohd
    ```
2. In Conduit, open Settings: **Transport** Zenoh, **Router Address** the PC's IP, **Router Port** `7447`, **Domain ID** the same as the PC, and **Distribution** your ROS 2 release (Lyrical for new installs). Settings are saved as you change them.
3. Turn on sensors and tap Start.
4. Check: `ros2 topic echo /conduit/imu`

</details>

<details>
<summary><b>Set up by hand: DDS (CycloneDDS)</b></summary>

1. On your ROS 2 PC, add the iPhone as a discovery peer and restart the ROS 2 daemon:
    ```bash
    source /opt/ros/lyrical/setup.bash   # or jazzy / humble / …
    export RMW_IMPLEMENTATION=rmw_cyclonedds_cpp
    export ROS_DOMAIN_ID=0  # 0-232
    export CYCLONEDDS_URI='<CycloneDDS><Domain><Discovery><Peers><Peer address="IPHONE_IP"/></Peers></Discovery></Domain></CycloneDDS>'
    ros2 daemon stop
    ```
    Settings → Discovery → **This Device** in Conduit shows the iPhone's address.
2. In Conduit, open Settings: **Transport** DDS, **Domain ID** the same as the PC, **Distribution** your ROS 2 release. In **Discovery**, add the PC's IP under **Peers** and pick **en0 (WiFi)** as the **Network Interface**.
3. Turn on sensors and tap Start.
4. Check: `ros2 topic echo /conduit/imu --qos-reliability best_effort`

Run `ros2 daemon stop` again whenever you change `RMW_IMPLEMENTATION`, `ROS_DOMAIN_ID` or `CYCLONEDDS_URI`: the daemon keeps its first settings. See [Troubleshooting](docs/troubleshooting.md#ros2-cli-shows-stale-topics-after-changing-rmw_implementation-or-cyclonedds_uri).

</details>

---

## Dashboards on iPhone, iPad and Mac

Conduit subscribes as well as publishes. A **Dashboard** shows a robot's ROS 2 topics as camera and depth pictures, maps with the robot and its laser scan, point clouds and the robot model in 3D, plots of any numeric field, logs, messages, diagnostics and buttons. Give it controls, and it drives a mobile robot or moves a robot arm from the same screen. See [Dashboards](docs/dashboards.md) and [Dashboard panels](docs/panels.md).

New in Conduit 3.4:

- [Any message type](docs/panels.md#which-message-types-conduit-can-read) of your robot, also its own: Conduit asks the robot how the type is defined, then plots it, draws its paths and objects in 3D, and calls its services.
- [Goals](docs/mobile-robot.md#navigation-goals) and the initial pose set in 3D, and goals for robots without Nav2.
- [Vehicle](docs/vehicle.md), the controls of a car that runs Autoware: a goal in 3D, and buttons to start and stop it.
- [A file of a Dashboard](docs/dashboards.md#give-a-dashboard-to-somebody) to give to somebody else.

New in Conduit 3.3:

- [A 3D panel](docs/panel-3d.md): point clouds (raw, zstd, zlib or Draco) and markers, with the map as the floor, the laser scan and Nav2's plans found for you.
- The robot model in the same view, in its real shape after one command on the robot.
- The LiDAR of an iPhone Pro or iPad Pro, live in 3D on the device.

New in Conduit 3.2:

- Nav2 on the map: the plans, the footprint, the costmaps and AMCL's particles, with nothing to set up. [Set the robot's initial pose](docs/panel-map.md#set-the-robots-initial-pose) with one drag.
- Your robot's log (`/rosout`) as a panel, with a level, a node and a search.
- Any topic's newest message, field by field, with its rate, its size and traffic, its QoS and the nodes that publish it.
- [Buttons](docs/panels.md#buttons) that call your robot's services, such as "dock", or send to its topics, with **Hold to Send** for the ones that must not be pressed by accident.
- Plots that keep ten minutes: pinch for more or less time, drag into the past, and touch and hold to read every series.

On the big screen of an iPad or a Mac, up to 16 panels fit side by side, one panel can fill the screen with others in corner windows over it, and your Dashboards are in the sidebar. A Mac also has the menu bar and ⌘ keyboard shortcuts. Moving a robot arm needs an iPhone or iPad.

No robot? [Try the demo robots](docs/demo.md): one command starts a simulated mobile robot and a simulated robot arm.

<table>
<tr>
<td align="center" colspan="2">
<a href="https://www.youtube.com/watch?v=n_DDslc6YGA">
<img src="https://img.youtube.com/vi/n_DDslc6YGA/0.jpg" width="640" alt="Conduit 3.1"><br>
<b>Conduit 3.1</b>
</a><br>
<sub>Build a Dashboard on an iPad, add fields to a plot, and watch the robot on a Mac</sub>
</td>
</tr>
<tr>
<td align="center" width="50%">
<a href="https://www.youtube.com/watch?v=B694Cy0oDAM">
<img src="https://img.youtube.com/vi/B694Cy0oDAM/0.jpg" width="400" alt="Drive a mobile robot"><br>
<b>Drive a mobile robot</b>
</a><br>
<sub>Drive a robot through its own camera from your iPhone</sub>
</td>
<td align="center" width="50%">
<a href="https://www.youtube.com/watch?v=uh4nqTR3q_o">
<img src="https://img.youtube.com/vi/uh4nqTR3q_o/0.jpg" width="400" alt="Move a robot arm"><br>
<b>Move a robot arm</b>
</a><br>
<sub>Move a MoveIt Servo arm by moving your iPhone</sub>
</td>
</tr>
</table>

---

## Demo videos

<table>
<tr>
<td align="center" width="33%">
<a href="https://www.youtube.com/watch?v=2myDfnNBuuk">
<img src="https://img.youtube.com/vi/2myDfnNBuuk/0.jpg" width="280" alt="Getting Started"><br>
<b>Getting Started</b>
</a><br>
<sub>Connect Conduit to your ROS 2 system step by step</sub>
</td>
<td align="center" width="33%">
<a href="https://www.youtube.com/watch?v=ObnJOpGvpzI">
<img src="https://img.youtube.com/vi/ObnJOpGvpzI/0.jpg" width="280" alt="Camera & LiDAR"><br>
<b>Camera & LiDAR</b>
</a><br>
<sub>Stream camera images and LiDAR point clouds to ROS 2</sub>
</td>
<td align="center" width="33%">
<a href="https://www.youtube.com/watch?v=d28sQYQlpYY">
<img src="https://img.youtube.com/vi/d28sQYQlpYY/0.jpg" width="280" alt="Teleoperation"><br>
<b>Teleoperation</b>
</a><br>
<sub>Drive a robot with a game controller through ROS 2 Joy messages</sub>
</td>
</tr>
<tr>
<td align="center" width="33%">
<a href="https://www.youtube.com/watch?v=TgNgDvFeAMs">
<img src="https://img.youtube.com/vi/TgNgDvFeAMs/0.jpg" width="280" alt="Cyclone DDS"><br>
<b>Cyclone DDS</b>
</a><br>
<sub>Talk to ROS 2 over Cyclone DDS, with no Zenoh router</sub>
</td>
<td align="center" width="33%">
<a href="https://www.youtube.com/watch?v=yhI3eWcWSNQ">
<img src="https://img.youtube.com/vi/yhI3eWcWSNQ/0.jpg" width="280" alt="MCAP Recording"><br>
<b>MCAP Recording</b>
</a><br>
<sub>Record every topic to an MCAP file for Foxglove or ros2 bag</sub>
</td>
<td align="center" width="33%"></td>
</tr>
</table>

---

## What Conduit publishes

### 13 sensors

- **Motion**: IMU (100 Hz) · Magnetometer (100 Hz) · GPS (1 Hz) · Proximity (10 Hz) · Device Pose (60 Hz, Conduit 3)
- **Perception**: Camera (30 Hz) · LiDAR (30 Hz, point cloud or depth image) · Microphone (`audio_common_msgs/AudioData`)
- **Environment**: Barometer (10 Hz) · Illuminance (10 Hz) · Thermal (1 Hz)
- **Input**: Game Controller (`sensor_msgs/Joy`, 50 Hz, Reliable)
- **Status**: Battery (1 Hz)

Every topic, message type and frame: [Sensors and topics](docs/sensors.md).

| Device | Sensors |
|--------|---------|
| iPhone (iOS 18+) | All 13. LiDAR on Pro models (iPhone 12 Pro and later) |
| iPad (iPadOS 18+) | All except Proximity. LiDAR on iPad Pro (2020 and later). USB webcams too |
| Mac (macOS 15+, Mac Catalyst) | Camera (built-in and USB webcams), Microphone, Battery, Thermal, Game Controller |

### Transports

| Transport | ROS 2 RMW | Router required | Best for |
|-----------|-----------|-----------------|----------|
| **Zenoh** | `rmw_zenoh_cpp` | Yes (`rmw_zenohd`, or [Conduit for Mac](docs/mac-router.md)) | Across subnets, over Tailscale, networks without multicast |
| **DDS**   | `rmw_cyclonedds_cpp` | No | One LAN, an existing CycloneDDS setup |

See [Zenoh or DDS](docs/transports.md).

### MCAP recording

Record every topic to an **MCAP** file and open it in [Foxglove](https://foxglove.dev/) or replay it with `ros2 bag play`. Recording works without a network: tap **Record to File** at the top of the **Recordings** tab, or choose it in the Start button's menu. The message schemas are written into the file, so it opens without your `.msg` files. See [Recording (MCAP)](docs/recording.md).

### Conduit Plus

Every feature is free for 5 hours of use every week. **Conduit Plus** (monthly, yearly or Lifetime) removes the limit, and anyone who bought a one-time feature of Conduit 2 has it at no charge (Founder). See [Conduit Plus](docs/plus.md).

---

## Screenshots

<table>
<tr>
<td align="center" width="25%">
<img src="images/onboarding-connect.png" width="180" alt="Connect to ROS 2"><br>
<b>Connect</b><br>
<sub>Run one line on your ROS 2 PC and scan the QR code it shows</sub>
</td>
<td align="center" width="25%">
<img src="images/start.png" width="180" alt="Touch and hold Start to choose a mode"><br>
<b>Start</b><br>
<sub>Tap Start to publish, or touch and hold it to record or do both</sub>
</td>
<td align="center" width="25%">
<img src="images/motion.png" width="180" alt="The Sensors tab's Motion section while recording: IMU, GPS and Magnetic Field with live graphs and rates"><br>
<b>Motion</b><br>
<sub>IMU, GPS, Magnetic Field, Proximity and Device Pose with live rates</sub>
</td>
<td align="center" width="25%">
<img src="images/perception.png" width="180" alt="The Sensors tab's Perception section: Microphone and the Wide Camera on, with a live picture"><br>
<b>Perception</b><br>
<sub>Microphone, cameras and LiDAR</sub>
</td>
</tr>
<tr>
<td align="center" width="25%">
<img src="images/status.png" width="180" alt="The Sensors tab's Status section: Battery, Thermal and Barometer with live graphs"><br>
<b>Status</b><br>
<sub>Battery, Thermal, Barometer, Illuminance and Game Controller</sub>
</td>
<td align="center" width="25%">
<img src="images/recordings.png" width="180" alt="The Recordings tab: Record to File and the MCAP files on the device"><br>
<b>Recordings</b><br>
<sub>Record to File, and the MCAP files on the device</sub>
</td>
<td align="center" width="25%">
<img src="images/settings.png" width="180" alt="The Settings tab: Connect with a QR code, Transport, router, Domain ID and Distribution"><br>
<b>Settings</b><br>
<sub>Transport, router, Domain ID and Distribution</sub>
</td>
<td align="center" width="25%">
<img src="images/dds-discovery.png" width="180" alt="DDS Discovery"><br>
<b>DDS Discovery</b><br>
<sub>Peers and network interface for DDS</sub>
</td>
</tr>
</table>

---

## Docker test environments

### Zenoh router (Docker)

Pre-built images on ghcr.io:
```bash
# ROS 2 Lyrical
docker run -d -p 7447:7447 --name ros_lyrical_zenoh ghcr.io/youtalk/conduit-support:lyrical
# ROS 2 Jazzy
docker run -d -p 7447:7447 --name ros_jazzy_zenoh ghcr.io/youtalk/conduit-support:jazzy
# ROS 2 Humble
docker run -d -p 7447:7447 --name ros_humble_zenoh ghcr.io/youtalk/conduit-support:humble
```

Or with Docker Compose:
```bash
git clone https://github.com/youtalk/conduit-support.git
cd conduit-support/docker

# Default domain ID (0)
docker compose up ros-lyrical -d

# Custom domain ID via .env (recommended for persistence)
echo "ROS_DOMAIN_ID=5" > .env
docker compose up ros-lyrical -d

# Or override per-invocation
ROS_DOMAIN_ID=5 docker compose up ros-lyrical -d

# Stop
docker compose down
```

### DDS subscriber (Docker, Linux only)

> **macOS note:** Docker Desktop on macOS does not provide true host networking, so the container cannot receive DDS traffic from an iPhone on the same LAN. On macOS, run your DDS subscriber natively or in a Parallels/UTM VM.

```bash
cd conduit-support/docker
echo "ROS_DOMAIN_ID=0" > .env
docker compose -f compose-dds.yml up ros-lyrical-dds -d

# Verify
docker exec -it ros_lyrical_dds bash
source /opt/ros/lyrical/setup.bash
ros2 topic list
ros2 topic echo /conduit/imu --qos-reliability best_effort
```

See [docker/README.md](docker/README.md) for the complete Docker guide.

---

## Built on swift-ros2

All of Conduit's ROS 2 work (Zenoh and DDS transports, the CDR codec, the Humble to Rolling wire formats, publishers and subscriptions) is done by [**swift-ros2**](https://github.com/swift-ros2/swift-ros2), a native Swift client library for ROS 2 that started inside Conduit. To put ROS 2 in your own Swift app, use swift-ros2 directly: it runs on iOS, iPadOS, macOS, Mac Catalyst and visionOS, and builds from source on Linux, Windows and Android.

---

## Documentation

- [Connect with a QR code](docs/pair.md): the fastest way to connect
- [Zenoh or DDS](docs/transports.md): which transport to use
- [Zenoh router on a Mac](docs/mac-router.md): let Conduit for Mac be the Zenoh router
- [Platform notes](docs/platform-notes.md): what each device supports
- [Sensors and topics](docs/sensors.md): every topic, message type, rate and frame
- [Recording (MCAP)](docs/recording.md): record, open and share MCAP files
- [On-demand capture](docs/on-demand-capture.md): publish only when subscribed
- [Game controller teleop](docs/teleop.md): drive a robot with a game controller through `teleop_twist_joy`
- [Dashboards](docs/dashboards.md): watch a ROS 2 robot and drive it from the same screen
- [Dashboard panels](docs/panels.md): pictures, maps, plots, logs, messages, diagnostics and buttons, and which message types Conduit can read
- [The map panel](docs/panel-map.md): the robot on its map, Nav2's plans, costmaps and particles, and the initial pose
- [The 3D panel](docs/panel-3d.md): point clouds, markers, the robot model, the map and Nav2's plans in one view
- [Drive a mobile robot](docs/mobile-robot.md), [Teleoperate a robot arm](docs/robot-arm.md) and [Send a vehicle](docs/vehicle.md): a Dashboard's controls
- [Try the demo robots](docs/demo.md): a simulated mobile robot and robot arm from one command
- [Conduit Plus](docs/plus.md): weekly free time, plans and Founder
- [FAQ](docs/faq.md), [Troubleshooting](docs/troubleshooting.md), [Known issues](docs/known-issues.md)
- [Privacy policy](docs/privacy.md)

---

## Support

- [Report a bug or request a feature](https://github.com/youtalk/conduit-support/issues/new/choose)
- [Community discussions](https://github.com/youtalk/conduit-support/discussions)

## Links

- [Website](https://conduit.direct)
- [Conduit on the App Store](https://apps.apple.com/app/apple-store/id6757171237?pt=1392401&ct=conduit-direct&mt=8)
- [swift-ros2](https://github.com/swift-ros2/swift-ros2)
