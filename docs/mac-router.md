# Zenoh router on a Mac

Conduit for Mac can run a Zenoh router itself. Phones and ROS 2 computers on the same network connect to the Mac, so nobody has to start `rmw_zenohd` or a router container. The router is free on every plan, and it does not count toward the free plan's weekly time.

The Mac must stay on the network that the phones and the ROS 2 computers use, with Conduit open.

## Turn it on

1. In Conduit on the Mac, open Settings (gear icon).
2. Under **Zenoh Router**, turn on **Run a Zenoh router on this Mac**.

The status line reads **Running on port 7447**, and the rows below it show the Mac's address. The Mac's own connection now goes to its router: **Router Address** reads **This Mac**. When you turn the switch off, the address you had before comes back.

- **Port**: 7447 unless you change it. Turn the router off to change it; any number from 1024 to 65535 works.
- The switch cannot change while the Mac is online. Stop publishing first, and close a robot or a Dashboard that shows topics of the ROS 2 host.
- The router runs while Conduit is open, whether or not the Mac itself publishes, and starts again by itself the next time Conduit opens.
- Turning the router off while devices are connected asks first. They lose their connection until a router runs again, and reconnect by themselves when it does.

### When the port is taken

| Status line | What it means |
|---|---|
| Another Zenoh router is running on port 7447. Conduit uses it. | A Zenoh router already listens on the port, for example `rmw_zenohd` or the `conduit-router` container from [Without ROS 2 on the PC](pair.md#without-ros-2-on-the-pc). Conduit does not start a second one: the Mac connects to that router, and everything on this page works through it except the **Connected** list. |
| Port 7447 is used by another program. Choose another port. | Something that is not a Zenoh router holds the port. Turn the switch off, change **Port**, and turn it on again. |

## Pair a phone

1. On the Mac, open Settings → Zenoh Router → **Pair a Phone**. It shows a QR code.
2. Scan the code with the Camera app on the iPhone or iPad. Conduit opens there and fills in the Mac's address and port, the Distribution and the Domain ID.
3. Tap Start on the phone. It shows up under **Connected** on the Mac.

The phone needs Conduit 2.6.0 or later. If the Mac is on more than one network (Wi-Fi and Ethernet, for example), pick the address the phone can reach above the code.

To set up the phone by hand instead: Transport **Zenoh**, **Router Address** the Mac's address from the Zenoh Router section, **Router Port** the router's port, and the same **Domain ID** and **Distribution** as on the Mac.

## Connect ROS 2

Settings → Zenoh Router → **Connect ROS 2** shows the lines for a ROS 2 computer. Run them in every shell that starts ROS 2 nodes, with the Mac's address in place of `<mac-address>` (and the router's port, if you changed it):

```bash
export RMW_IMPLEMENTATION=rmw_zenoh_cpp
export ZENOH_CONFIG_OVERRIDE='connect/endpoints=["tcp/<mac-address>:7447"]'
```

Do not start `rmw_zenohd` on that computer: the Mac is the router. It needs `rmw_zenoh_cpp` (on Ubuntu, `sudo apt install ros-<distro>-rmw-zenoh-cpp`).

- If Conduit's Domain ID is not 0, also set `ROS_DOMAIN_ID` to the same number.
- Set the Mac's **Distribution** to the computer's ROS 2 release before you pair a phone: the phone takes it from the Mac.
- Restart nodes that were already running, and run `ros2 daemon stop` once, so the `ros2` command picks up the new settings.

### A container on the same Mac

A ROS 2 container in Docker Desktop on the same Mac reaches the router at `host.docker.internal`. The `ros:lyrical` image does not have `rmw_zenoh_cpp`, so this installs it first:

```bash
docker run --rm -it \
  -e RMW_IMPLEMENTATION=rmw_zenoh_cpp \
  -e ZENOH_CONFIG_OVERRIDE='connect/endpoints=["tcp/host.docker.internal:7447"]' \
  ros:lyrical \
  bash -c 'apt-get update && apt-get install -y ros-lyrical-rmw-zenoh-cpp &&
    source /opt/ros/lyrical/setup.bash && exec bash'
```

Then, in the container, `ros2 topic echo /conduit/imu` shows a paired iPhone's IMU.

## Keep in mind

- **Anyone on the network can reach the router.** It has no password and no encryption. Turn it off on networks you do not trust, such as a café's or a conference's Wi-Fi.
- **The Mac stays awake.** While the router runs, the Mac does not go to sleep by itself. Closing a MacBook's lid or choosing Sleep still puts it to sleep; the phones reconnect once it wakes.
- **Over the internet**, use a ROS 2 computer's router and [Tailscale](pair.md#tailscale) instead. The QR code only offers the Mac's Wi-Fi and Ethernet addresses.

## Troubleshooting

**The phone does not connect**

- The status line on the Mac must read **Running on port …** or **Another Zenoh router is running on port …**.
- The phone must be on the same Wi-Fi as the Mac. Guest and office Wi-Fi often isolate clients from each other; try another network or a hotspot.
- Allow Local Network access for Conduit on the phone: Settings > Privacy & Security > Local Network.
- If the macOS firewall is on (System Settings > Network > Firewall), open **Options** and check that Conduit may receive incoming connections.

**The ROS 2 computer sees no topics of the phone**

- Both `export` lines must be set in the shell that runs the node or the `ros2` command.
- The Domain ID and the Distribution must match on the Mac, the phone and the computer.
- The computer must reach the Mac's port: `nc -vz <mac-address> 7447` tells you.

See also [Zenoh or DDS](transports.md) and [Connect with a QR code](pair.md).
