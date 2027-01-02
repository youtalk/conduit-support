---
title: The connection
description: Conduit connects to your ROS 2 host by itself. What the Online tag says, how to disconnect and stay offline, and what happens when the connection is lost.
---

# The connection

From Conduit 3.4 the app connects by itself when it opens, once it knows your ROS 2 host from the
[QR code](pair.md) or from [Settings](transports.md#settings). Connecting sends nothing: this
device's sensors are sent only after you tap **Publish** in Sensors, and a robot's controls send only
once you touch them. Being online uses none of the week's free time.

The small tag in the corner of every screen says **Online** or **Offline**: at the top left on an
iPhone, at the bottom left on an iPad and a Mac, and under the name of an open Dashboard, where it
says how many panels are live ("4 of 4 live"). Without a host Conduit goes on looking for it by itself.
A turning ring says so while sensors publish or a Dashboard with the host's topics is open. Tap the
tag for the host's address, the reason when it is offline, and these buttons:

- **Disconnect** takes Conduit offline until you tap **Connect** or **Publish**, also after you
  close and open the app. It ends publishing too. A recording goes on.
- **Stay Offline** does the same while Conduit is still looking for the host.
- **Connection Settings…** and **Scan QR Code** change the host.

## When the connection is lost

Conduit looks for the host again by itself, with no limit. A Dashboard stays open, and its panels and
controls say "Offline" until the connection is back. A recording goes on. Publishing goes on too
after a short loss, and ends when the device loses its network entirely: tap **Publish** to send
again. See [Troubleshooting](troubleshooting.md#connection-drops-and-reconnects).

If this week's free time is used up, Conduit stays offline until the week starts over
([Conduit Plus](plus.md)).

!!! note "Conduit 3.3 and earlier"
    The **Start** button was the app's one online switch: it connected, sent the sensors that were
    on, and opening a robot's Dashboard did the same.
