---
title: Send a vehicle
description: Send a car that runs Autoware from a Conduit Dashboard, with a goal on a lane in 3D and buttons to start and stop it.
---

# Send a vehicle

!!! note "Needs Conduit 3.4 or later"
    Settings → **About** shows your version.

A [Dashboard](dashboards.md) with **Vehicle** controls sends a car that runs the open-source stack
Autoware. It has no stick: you set a goal on a lane in a [3D panel](panel-3d.md), and hold
**Autonomous** to start the car.

## Make a vehicle Dashboard

Start as in [Make a Dashboard](dashboards.md#make-a-dashboard).

In **Add to Dashboard**, **Controls · optional** has the button **Vehicle** while the host publishes the mode
of a car that runs Autoware (`autoware_adapi_v1_msgs/msg/OperationModeState`). It opens a list of what
sends the car. Tap a row to add it:

- **Navigation goal** adds the goal and the 3D panel it is placed on, with the lanes and the car. Tap
  the flag, touch a lane and drag toward the heading. The car plans its route.
- **Autonomous, Stop** adds two buttons. Autonomous starts the car, so it is
  [Hold to Send](panels.md#buttons). Stop answers to a tap. Conduit adds the two together or, where
  the host does not offer both, neither.
- **Clear Route** adds a button that clears the route of a car that stands.

**Suggested** then lists the lanes, route and objects in 3D, and **Mode**, **Route** and **Speed** as
chips.

The red minus on a row takes that control out, and the panels stay. The car keeps the mode it is in
([Safety](#safety)).

## Safety

!!! warning "Conduit is not an emergency stop"
    The car drives by itself and keeps the mode it is in. Letting go, closing the Dashboard, leaving
    the app or losing the network does not stop it. Tap **Stop**, and keep the car's own emergency
    stop within reach.
