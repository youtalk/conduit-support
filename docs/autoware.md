---
title: Drive a car with Autoware
description: One command gives you a simulated car with Autoware Core. Open the ready Dashboard on your iPhone, set a goal, and the car drives there.
---

# Drive a car with Autoware

[Autoware](https://autoware.org/) is an open-source software stack for self-driving vehicles on
ROS 2. Conduit has nothing made for it alone: the 3D panel, buttons, chips and goals of any
[robot Dashboard](robots.md) show and drive a car as well. This page starts a simulated car on
your computer and gives you a Dashboard for it that is ready to use.

## What you need

- A Mac, or a Linux PC, with Docker, as for the [demo robots](robots-demo.md#what-you-need).
  Neither ROS 2 nor Autoware is needed. The first start downloads 1.2 GB and takes about 4 GB of
  disk space. The car takes about 1 GB of memory and no GPU.
- An iPhone or iPad with Conduit 3.4 on the same Wi-Fi as the computer. Conduit for Mac works too.

## Start the car

```bash
curl -fsSL https://conduit.direct/pair.sh | bash -s -- --demo autoware
```

The script starts a Zenoh router (container `conduit-router`) and the car (container
`conduit-demo`) in Docker, and shows the pairing QR code. Scan it with the iPhone's Camera app, as
in [Connect with a QR code](pair.md). The first start also downloads the
[sample map](https://autowarefoundation.github.io/autoware-documentation/main/) of the Autoware documentation (16 MB).

What runs is Autoware Core 1.9 on ROS 2 Jazzy: its map, planning, control and API, with its
planning simulator in the place of the car. A pedestrian, a bicycle, a car and a truck share the
roads with it. There is no LiDAR in the simulator, so they come from a small program of the demo,
not from Autoware's perception.

## Open the Dashboard

1. On the iPhone, tap [Autoware Core](dashboards/autoware-core.conduitdashboard){: download="Autoware Core.conduitdashboard" }
   and download the file.
2. Open the file from Safari's downloads, or in the Files app. Conduit shows the page
   **Add Dashboard**, with what the Dashboard shows and what each of its buttons sends.
3. Tap **Add**. The Dashboard is a card in **Dashboards** from now on.

| Panel | What it shows |
|---|---|
| 3D | The lanes of the map, the route, the planned trajectory, the road users and the car |
| Buttons | **Autonomous**, **Stop**, **Local** and **Clear Route** |
| Chips | The mode, the state of the route and the speed |

## Drive

1. Tap the flag. The 3D panel goes to **Top**, the view from above.
2. Touch a lane ahead of the car and drag in the direction the lane runs. Two fingers move the
   picture. The route appears, and its chip says SET.
3. Hold **Autonomous** for a moment. The car drives to the goal. It stops for road users on its
   way, and the chip says ARRIVED at the end.

Good to know:

- Autoware takes a goal only on a lane, and roughly in its direction (within 45 degrees). The demo
  moves it to the middle of the lane. When no route appears, set the goal again.
- A few seconds after the car arrives, its mode is STOP again. Set the next goal and hold
  **Autonomous** again.
- Autoware takes a new goal when the car stands. While it drives, tap **Stop** first.
- **Stop** stops the simulated car at once.
- To put the car somewhere else, pick **Set Initial Pose…** in the 3D panel's menu, touch a lane
  and drag toward the heading.
- To see it from behind again, pick **3D** in the panel's menu.

## With your own Autoware

The Dashboard uses the names and the types of Autoware Core 1.9:

| Part | Name |
|---|---|
| Map | `/map/vector_map_marker` |
| Route | `/planning/mission_planning/route_marker` |
| Trajectory | `/planning/trajectory` |
| Road users | `/perception/object_recognition/objects` |
| Goal | `/planning/mission_planning/goal` |
| **Autonomous**, **Stop**, **Local** | `/system/operation_mode/change_operation_mode` |
| **Clear Route** | `/api/routing/clear_route` |
| Mode, route, speed | `/api/operation_mode/state`, `/api/routing/state`, `/localization/kinematic_state` |

Another version or setup of Autoware may use other names. A panel then says that its topic is not
there, and a button says "Not found". Add what you need in **Add to Dashboard**: a service that
takes values, such as a mode, asks for them once, and the button sends them from then on.

- **On Humble, and over DDS on Jazzy and Kilted**, run the [mesh helper](robot-shape.md) on the computer
  with Autoware. It also tells Conduit the types that those setups do not describe.
- **A large point cloud map over Wi-Fi** may need a longer wait in your Zenoh router, see
  [Troubleshooting](troubleshooting.md).

!!! warning "A real car"
    A phone is no safety device. Before you send a goal or a mode to a real vehicle, have a safety
    driver at the wheel and an emergency stop that does not depend on Wi-Fi.

## Stop the car

The car keeps running after the script ends. Stop it, and the router after it, with:

```bash
docker stop -t 30 conduit-demo && docker stop conduit-router
```

The demo robots and the car use the same two containers, so stop one before you start the other.

## Troubleshooting

- **"The sample map could not be downloaded."** The computer needs the internet at the first
  start. Run the script again.
- **The script says another router is running.** The demo robots are on ROS 2 Lyrical, the car is
  on Jazzy. Stop both containers with the command the script shows, then run it again.
- **The car does not leave.** Look at the chips: the route must be SET and the mode AUTONOMOUS. If
  a road user stands in front of it, the car waits.
- For everything else see [Try the demo robots](robots-demo.md#troubleshooting).

Autoware is a project of the [Autoware Foundation](https://autoware.org/). Conduit is not part of
it.
