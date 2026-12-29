---
title: The map panel
description: Your robot on its map, with the laser scan, Nav2's plans, costmaps and particles found by themselves, and its initial pose set with one drag.
---

# The map panel

A **map** panel draws an `OccupancyGrid`, the robot on it and a LaserScan over it. From Conduit 3.2
it also draws what Nav2 publishes around the map, and tells the robot where it is. With
**Mobile robot** controls you send the robot to a place on it: see
[Navigation goals](mobile-robot.md#navigation-goals).

## Add a map panel

In **Add to Dashboard**, tap a topic whose row says **Map** (`nav_msgs/OccupancyGrid`), or pick
**Map** under **Suggested** in the list of **Mobile robot**. A row that says **Scan**
(`sensor_msgs/LaserScan`) goes onto the Dashboard's map, or without a map into a panel that shows the
scan alone around the robot.

- **The robot** is placed by the transform from the map's frame to the robot's frame, read from
  `/tf` and `/tf_static` at the latest time. Without it the panel says so, for example "No TF map →
  base_link", and the map still shows.
- **The LaserScan** is found by itself: the host's one LaserScan topic, or among several `/scan`.
  It is placed with TF at the scan's own stamp. Pick another one, or **None**, under **LaserScan:**
  in the map's menu.
- **Frames…** in the map's menu sets the **Map frame** and the **Robot frame**. Leave a field
  empty and the panel finds the frame: the frame the map names (`map` if it names none), and the
  `child_frame_id` of the robot's Odometry topic (the host's one Odometry topic, or `/odom`;
  `base_link` until one has arrived).

Pinch to zoom between 0.5× and 20×, drag to move, and double-tap to fit the whole map. Conduit
keeps where each map panel was left on this device. In a tile, a tap shows the map full screen.

## Nav2's layers

From Conduit 3.2 a map shows what Nav2 publishes around it. **Layers** in the map's menu switches
each one, and the choice is saved with the panel:

| Layer | Drawn as | At first | Topic beside `/map` |
| --- | --- | --- | --- |
| **Plan** | A green line: the way to the goal | On | `/plan` |
| **Local Plan** | A thicker orange line: what the controller follows now | On | `/local_plan`, `/controller_server/optimal_path` or `/optimal_trajectory` |
| **Footprint** | A red outline of the robot | On | `/local_costmap/published_footprint` or `/global_costmap/published_footprint` |
| **Global Costmap** | A picture over the map | Off | `/global_costmap/costmap` |
| **Local Costmap** | A picture around the robot | Off | `/local_costmap/costmap` |
| **Particles** | Short pink arrows: where AMCL holds the robot to be | Off | `/particle_cloud` |

- There is nothing to set up: Conduit finds the topics by Nav2's names, in the namespace of the
  map's topic. For a map on `/tb3/map` it looks for `/tb3/plan`. A row that says "None found" has
  no such topic on the host.
- A costmap has the colors of RViz's costmap view: a cost goes from blue to red, cyan is where the
  robot would touch an obstacle, and purple is the obstacle. The map shows through.
- A costmap and the particles are read only while they are switched on. A costmap follows Nav2's
  `costmap_updates` too, so `always_send_full_costmap: false` works.
- A corner window shows the plan and the footprint only.

<div class="conduit-grid conduit-grid--shots">
<figure>
<img class="conduit-shot" src="../assets/img/robots-map-layers.png" alt="A map that fills an iPhone's screen while the robot drives to a goal: the plan in green, the local plan in orange, the footprint around the robot, the global costmap over the map and the local costmap around the robot" loading="lazy">
<figcaption><strong>Layers</strong>The plan, the local plan, the footprint and both costmaps, on the way to a goal.</figcaption>
</figure>
</div>

## Set the robot's initial pose

A robot that localizes on a map, with AMCL for example, has to be told once where it is. From
Conduit 3.2 you can do that on the map panel, as with RViz's **2D Pose Estimate**:

1. In the map's menu, choose **Set Initial Pose…**. While the robot's place is not known, the map
   says "Robot's pose is unknown" and has the same button beside it.
2. Touch where the robot is and drag toward its heading. A dimmed arrow stays there until the robot
   appears on the map.

Conduit publishes one `geometry_msgs/PoseWithCovarianceStamped` on `/initialpose`, in the namespace
of the map's topic. Nothing moves, so a Dashboard that only watches can do it too.

<div class="conduit-grid conduit-grid--shots">
<figure>
<img class="conduit-shot" src="../assets/img/robots-initial-pose.png" alt="A map full screen on an iPhone with a blue arrow being dragged from where the robot is toward its heading, and the line: Touch where the robot is and drag toward its heading" loading="lazy">
<figcaption><strong>Initial pose</strong>Touch where the robot is, and drag toward its heading.</figcaption>
</figure>
</div>

The menu has the item while a node of the host listens to `/initialpose` beside the map's topic, as
AMCL and slam_toolbox do, or while the host lists AMCL's `/amcl_pose`. From Conduit 3.4 a
[3D panel](panel-3d.md) has it too.

## When something is wrong

| What you see | What to check |
| --- | --- |
| "No TF map → base_link" (with your frames) | The transform from the map's frame to the robot's is not published, or the panel found the wrong frame: set it in **Frames…** |
| "Robot's pose is unknown" | The robot's localizer does not know yet where the robot is: [set its initial pose](#set-the-robots-initial-pose) |
| **Set Initial Pose…** is not in the map's menu | No node of the host listens to `/initialpose` in the namespace of the map's topic: the localizer is not running, or it takes no initial pose |
| "Plan: None found" (or another layer) in the map's menu | The host lists no topic of [that name](#nav2s-layers) and type in the namespace of the map's topic |
| **Particles** is on and shows nothing | AMCL sends its particles when the robot has moved. Drive a little |
