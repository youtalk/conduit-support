---
title: Drive a car with Autoware
description: One command gives you a simulated car with Autoware Core. Connect your iPhone, add the car's controls, set a goal, and the car drives there.
---

# Drive a car with Autoware

[Autoware](https://autoware.org/) is an open-source software stack for self-driving vehicles on
ROS 2. Conduit shows and drives such a car with what every [Dashboard](dashboards.md) is made
of: a 3D panel, buttons, chips and a goal. The list of **Vehicle** has them in one place. This page
starts a simulated car on your computer and drives it.

## What you need

- A Mac, or a Linux PC, with Docker, as for the [demo robots](demo.md#what-you-need).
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

## Make the Dashboard

1. In Conduit, open **Dashboards** and tap **New Dashboard**. **Add to Dashboard** opens.
2. Under **Controls · optional**, tap **Vehicle**. Its list opens. The button is there while the
   host publishes the mode its car drives in, so give a car that has just started a moment.
3. Tap **Navigation goal**. It adds the goal, and the 3D panel you place it in with the lanes, the
   route, the planned trajectory and the road users.
4. Tap **Autonomous, Stop**. The two buttons are added together.
5. Under **Suggested**, tap **Mode**, **Route** and **Speed**. Each becomes a chip at the top.
6. On an iPhone, tap **Done**.

**Clear Route** is a row of the same list, for when you want it. The red minus on a row takes that
control out again, and the 3D panel stays. The button **Vehicle** itself only opens and closes the
list, and says what your Dashboard has of it.

<div class="conduit-grid conduit-grid--shots">
<figure>
<img class="conduit-shot" src="../assets/img/robots-autoware-vehicle.png" alt="Add to Dashboard on an iPhone with the list of Vehicle open under Controls: Navigation goal and Autonomous, Stop are added and have a red minus, Clear Route has a plus, and under Suggested the lanes in 3D have a red minus and Mode and Route a plus" loading="lazy">
<figcaption><strong>Vehicle</strong>What the Dashboard has shows a red minus, the rest a plus.</figcaption>
</figure>
</div>

### Or add it from a file

The same Dashboard is also a file, with **Local** and **Clear Route** as buttons, the three chips
in place, and [the streets as points](#see-the-streets-as-points) in the 3D panel:

1. On the iPhone, tap [Autoware Core](dashboards/autoware-core.conduitdashboard){: download="Autoware Core.conduitdashboard" }
   and download the file.
2. In Conduit, open the **Dashboards** tab, tap **Open File…** beside **New Dashboard** and pick the
   file (Safari saves it in **Downloads**). Conduit shows the page **Add Dashboard**, with what the
   Dashboard shows and what each of its buttons sends.
3. Tap **Add**, then open the new card **Autoware Core** in **Dashboards**.

## Drive

1. Tap the flag. The 3D panel goes to **Top**, the view from above. Pinch to see more of the
   road, and move the picture with two fingers.
2. Touch a lane ahead of the car and drag in the direction the lane runs. The route appears, and
   the chip **state** says SET.
3. Hold **Autonomous** for a moment. The car drives to the goal. It stops for road users on its
   way, and the chip says ARRIVED at the end.

<div class="conduit-grid conduit-grid--shots">
<figure>
<img class="conduit-shot" src="../assets/img/robots-autoware-goal.png" alt="The Dashboard on an iPhone after a goal was set: the streets from above with the route in a lighter shade, the car on it and a green mark at the goal, the chips STOP and SET, and the buttons Autonomous and Stop below" loading="lazy">
<figcaption><strong>Set the goal</strong>Touch the lane and drag toward the heading.</figcaption>
</figure>
<figure>
<img class="conduit-shot" src="../assets/img/robots-autoware-drive.png" alt="The same Dashboard while the car drives: the chips say AUTONOMOUS and SET, and the car follows its trajectory toward a turn in 3D" loading="lazy">
<figcaption><strong>On the way</strong>The chips show the mode, the route and the speed.</figcaption>
</figure>
<figure>
<img class="conduit-shot" src="../assets/img/robots-autoware-3d.png" alt="The 3D panel full screen: the car at a crossing, its trajectory through the turn, the traffic lights of the map, and a pedestrian and a car as boxes, the pedestrian with the way it is expected to take" loading="lazy">
<figcaption><strong>Full screen</strong>Tap the 3D panel. The buttons stay at the top.</figcaption>
</figure>
</div>

Good to know:

- The demo moves a goal to the middle of its lane and turns it along the lane. Autoware refuses a
  goal beside the lanes, and one where a corner of the car would leave its lane. Conduit does not
  hear of that: it says that the goal was sent, and its arrow stays. When the chip says UNSET, set
  the goal again a little further along.
- After the car arrives its mode is STOP again. Set the next goal and hold **Autonomous** again.
- Autoware takes a new goal when the car stands. While it drives, tap **Stop** first.
- **Stop** stops the simulated car at once. So does **Local** of the Dashboard from the file, the
  mode for a driver at the car, because the demo has none.
- You do not need **Clear Route** before a new goal. It clears the state of the route only:
  Autoware's planner keeps the last trajectory, and the car drives along it when you hold
  **Autonomous**. So set a new goal first. While the car drives, Autoware refuses to clear the
  route.
- To put the car somewhere else, pick **Set Initial Pose…** in the 3D panel's menu, touch the
  middle of a lane and drag toward the heading. This one is not moved to the middle for you.
- To see it from behind again, pick **3D** in the panel's menu.

## See the streets as points

The demo's map has a point cloud of its streets: 1.76 million points with houses, trees and the road.

1. In the 3D panel's menu, pick **Topics…**.
2. Tap `/map/pointcloud_map`, then **Done**. The cloud comes once. It is 28 MB, which takes a few
   seconds over Wi-Fi.
3. In the same menu, set **Color** to **Height**. The road is blue, and the tops of the houses are
   red. On **Auto** the points have the map's own colors, which are shades of gray.

## With your own Autoware

**Vehicle** is in the list while a node publishes a topic of the type
`autoware_adapi_v1_msgs/msg/OperationModeState`. It looks for these names, and what the host lacks
is left out:

| Part | Name |
|---|---|
| Lanes | `/map/vector_map_marker` |
| Route | `/planning/mission_planning/route_marker` |
| Trajectory | `/planning/trajectory`, or `/planning/scenario_planning/trajectory` of earlier releases |
| Road users | `/perception/object_recognition/objects` |
| Goal | `/planning/mission_planning/goal` |
| **Autonomous**, **Stop** | `/api/operation_mode/change_to_autonomous` and `/api/operation_mode/change_to_stop` where the host has both, else `/system/operation_mode/change_operation_mode`. Conduit offers no **Autonomous** without a **Stop**. |
| **Clear Route** | `/api/routing/clear_route` |
| Mode, route, speed | `/api/operation_mode/state`, `/api/routing/state`, `/localization/kinematic_state` |

Anything else is a tap in **Add to Dashboard**: any topic a panel can show, such as the points of
your LiDARs, and any service as a button. A service that takes values, such as a mode, asks for
them once, and the button sends them from then on.

The Dashboard from the file has the names of Autoware Core 1.9, and in 3D the points of the map,
`/map/pointcloud_map`, too. With other names its 3D panel waits for its markers, a chip shows "—",
the flag says that nothing listens to the goal's topic, and a button says "Not found".

- **Over DDS**, the `cyclonedds.xml` of Autoware's setup guide keeps all topics on the computer
  itself (the interface `lo`), and your iPhone finds no car. Name the interface of your network in
  it, as Autoware describes for
  [several computers](https://docs.autoware.org/main/installation/additional-settings-for-developers/network-configuration/multiple-computers/).
- **Types of messages and services**: Conduit knows the ones Vehicle needs. The nodes describe the
  others, but not on Humble, and over DDS on Jazzy and Kilted not those of services. For these, and
  for the car's shape, run the [mesh helper](robot-shape.md) on the computer with Autoware.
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
- **The roads appear, but no car.** Autoware did not take its place at the start. Stop the car with the
  command above and run the script again.
- **There is no Vehicle under Controls.** Conduit shows it once it hears the car. Check that the
  app is online, and wait until the script says that the car is ready.
- **The car does not leave.** Look at the chips: the route must be SET and the mode AUTONOMOUS. If
  a road user stands in front of it, the car waits.
- For everything else see [Try the demo robots](demo.md#troubleshooting).

Autoware is a project of the [Autoware Foundation](https://autoware.org/). Conduit is not part of
it.
