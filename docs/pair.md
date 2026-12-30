# Connect with a QR code

<a class="conduit-badge" href="https://apps.apple.com/app/apple-store/id6757171237?pt=1392401&amp;ct=conduit-direct&amp;mt=8">
<img class="conduit-badge__img" src="../assets/img/app-store-badge.svg" width="120" height="40" alt="Download on the App Store">
</a>

<div id="open-in-conduit" hidden>
<p><a class="md-button md-button--primary" href="conduit://pair">Open in Conduit</a></p>
<p>Conduit is installed but didn't open? Tap the button.</p>
</div>

<script>
  // The pairing values stay in the URL fragment, which browsers never send to the server.
  // The only use of it here is the conduit:// link, which hands it to the app on this phone.
  (function () {
    function showOpenButton() {
      var box = document.getElementById("open-in-conduit");
      if (!box) return;
      var fragment = window.location.hash;
      var isPairingLink = /^#v=\d/.test(fragment);
      box.hidden = !isPairingLink;
      if (isPairingLink) box.querySelector("a").href = "conduit://pair" + fragment;
    }
    if (window.document$) { window.document$.subscribe(showOpenButton); } else { showOpenButton(); }
  })();
</script>

**Conduit not installed?** Install Conduit 2.6.0 or later from the [App Store](https://apps.apple.com/app/apple-store/id6757171237?pt=1392401&ct=conduit-direct&mt=8), then scan the QR code again. The script on your PC keeps waiting.

A script on your ROS 2 PC checks the setup, shows a QR code, and waits for Conduit to check in. Scan the code with the iPhone's Camera app and Conduit fills in the connection settings for you.

!!! note "Needs Conduit 2.6.0 or later"
    QR pairing arrives in Conduit 2.6.0. Settings → **About** shows your version (Settings → About & Help before Conduit 3.1). With an
    older version, set up the connection by hand: see [Zenoh or DDS](transports.md).

## Watch it first {: #pair-video }

<div class="conduit-video conduit-video--short"><iframe src="https://www.youtube.com/embed/S23PFpgd2is" title="Pair your iPhone with a QR code" loading="lazy" allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share" referrerpolicy="strict-origin-when-cross-origin" allowfullscreen></iframe></div>

## Requirements

Either a PC with ROS 2 installed, or a Mac or Linux PC with Docker (see [Without ROS 2 on the PC](#without-ros-2-on-the-pc)). On Windows, run the script in WSL (see [Windows (WSL)](#windows-wsl)).

With ROS 2 on the PC:

- A PC (native, or [WSL](#windows-wsl) on Windows, but not inside a container) running Ubuntu, RHEL or Fedora, with ROS 2 sourced in the shell you run the script from:

    | System | ROS 2 |
    |---|---|
    | Ubuntu | Humble, Jazzy, Kilted, Lyrical, Rolling |
    | RHEL 8 | Humble |
    | RHEL 9 | Jazzy, Kilted |
    | RHEL 10 | Lyrical |
    | Fedora | Lyrical |

    RHEL rebuilds such as Rocky Linux and AlmaLinux count as RHEL. Install ROS 2 with the [official instructions](https://docs.ros.org/en/lyrical/Get-Started/Installation.html).

- `RMW_IMPLEMENTATION` set to `rmw_zenoh_cpp` or `rmw_cyclonedds_cpp`. With Fast DDS (the default when it is unset) the iPhone connects and topics arrive, but high-rate topics such as the camera and LiDAR may drop or lag, and a robot's buttons, navigation goals and arm controls get no answer ([why](troubleshooting.md#buttons-goals-and-arm-controls-get-no-answer-fast-dds)).
- The iPhone and the PC on the same Wi-Fi, or on the same Tailscale tailnet.

## Run it

```bash
curl -fsSL https://conduit.direct/pair.sh | bash
```

Options go after `bash -s --`, for example `curl -fsSL https://conduit.direct/pair.sh | bash -s -- --tailscale`. Run `bash -s -- --help` to list them.

### Read it first

The script is a single file. To read it before running it:

```bash
curl -fsSL https://conduit.direct/pair.sh | less
```

It installs nothing and never uses `sudo`. It asks before it changes anything outside its own run (for example before adding the iPhone to `~/.bashrc`, or before starting the router container), and the only things it leaves running are the ones it asked about: a Zenoh router it started for you, or the router container. On WSL 2 it may also ask to change Windows' network settings, which Windows asks you to approve as administrator (see [Windows (WSL)](#windows-wsl)).

## What it asks

- Whether to continue with Fast DDS, if that is your RMW. CycloneDDS is recommended, and a Dashboard that calls services or sends goals needs it (or Zenoh).
- Whether to add the iPhone as a discovery peer on this PC (DDS), and whether to add the matching line to `~/.bashrc`. The default answer to both is no.

For Zenoh, if the router is not running, the script offers to start it in the background. The router keeps running after the script ends; the script prints its log file and the `kill` command that stops it. Answer no to start it yourself (`ros2 run rmw_zenoh_cpp rmw_zenohd`); the script then waits for it.

## Without ROS 2 on the PC

On a Mac, or a Linux PC without ROS 2, the script pairs the iPhone with a Zenoh router that runs in Docker, in a container called `conduit-router`. Your own ROS 2 nodes, in Docker too, connect to the same router. On a Linux PC whose own ROS 2 is not the one your nodes use, add `--container` to get the same.

What you need:

- On a Mac, [Docker Desktop](https://www.docker.com/products/docker-desktop/). On Linux, Docker Engine, with your user in the `docker` group.
- About 1 GB of disk for the router image, downloaded the first time.
- The iPhone on the same Wi-Fi as the computer, or on the same Tailscale tailnet.

The script asks before it starts the router, then shows the QR code and waits for Conduit, as on a PC with ROS 2. It always uses Zenoh, ROS 2 Lyrical and domain 0. Pass `--distro jazzy` for a Jazzy router (Humble and Kilted are not offered). DDS does not work this way: Docker Desktop runs containers in a VM whose network carries no DDS discovery.

When Conduit is connected, the script prints how to use the iPhone's topics:

```bash
# From your own ROS 2 container: share the router container's network.
# It needs rmw_zenoh_cpp, which the ros:lyrical image does not have.
docker run --rm -it --network container:conduit-router \
  -e RMW_IMPLEMENTATION=rmw_zenoh_cpp ros:lyrical \
  bash -c 'apt-get update && apt-get install -y ros-lyrical-rmw-zenoh-cpp &&
    source /opt/ros/lyrical/setup.bash && exec bash'

# Or from anywhere that reaches this computer: connect to its router port.
export RMW_IMPLEMENTATION=rmw_zenoh_cpp
export ZENOH_CONFIG_OVERRIDE='connect/endpoints=["tcp/<this computer's address>:7447"]'

# Check right now, in the router container:
docker exec -it conduit-router with-ros ros2 topic echo /conduit/imu
```

The router keeps running after the script ends, and starts again with Docker, so Conduit reconnects without a new QR code. Run the script again to pair another iPhone with the same router. Stop it with `docker stop conduit-router`.

!!! tip "On a Mac, without Docker"
    Conduit for Mac can run the Zenoh router itself and shows its own QR code for the iPhone: see [Zenoh router on a Mac](mac-router.md).

## Tailscale

To pair over the internet or across subnets, put the iPhone and the PC on one tailnet and run the script with `--tailscale`. Tailscale works with Zenoh only, so set `RMW_IMPLEMENTATION=rmw_zenoh_cpp` first.

<div class="conduit-video conduit-video--short"><iframe src="https://www.youtube.com/embed/cSFEgzGbak8" title="Pair your iPhone over Tailscale" loading="lazy" allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share" referrerpolicy="strict-origin-when-cross-origin" allowfullscreen></iframe></div>

## Windows (WSL) {: #windows-wsl }

On Windows, run the script in a WSL terminal, with ROS 2 installed in WSL as on Ubuntu (or with Docker, as in [Without ROS 2 on the PC](#without-ros-2-on-the-pc)). The iPhone reaches Windows, not WSL, so what works depends on WSL's networking mode:

| WSL | Zenoh | DDS | What the script sets up on Windows |
|---|---|---|---|
| WSL 2, NAT networking (the default) | Yes | No | Forwards Conduit's TCP ports from Windows to WSL, and allows them in Windows' firewall |
| WSL 2, mirrored networking | Yes | Yes | Allows Conduit's ports in the Hyper-V firewall |

DDS discovery cannot cross NAT networking. To use DDS, switch WSL to mirrored networking (Windows 11 22H2 or later): in `%UserProfile%\.wslconfig` on Windows, set

```ini
[wsl2]
networkingMode=mirrored
```

then run `wsl --shutdown` in Windows and open WSL again.

The script shows the PowerShell commands it needs and offers to run them; Windows asks you to approve them as administrator. You can also run them yourself in an administrator PowerShell. They open the ports on Private and Domain networks only: if Windows treats your Wi-Fi as Public, set it to Private (Settings > Network & internet > Wi-Fi), or the iPhone cannot connect. A Tailscale network that Windows treats as Public needs the same. With Fast DDS, the script also allows UDP 7000-7399, where Fast DDS listens for the node list.

The settings stay on Windows after the script ends, and the script prints the commands that remove them. With NAT networking, WSL's address changes when WSL restarts: run the script again to forward the ports to the new address.

After a switch from NAT to mirrored networking, the script finds the port forwarding that NAT left on Windows and offers to remove it: with mirrored networking it would hold Conduit's ports.

With mirrored networking, a `ros2` command that finds no ros2 daemon running (for example `ros2 topic list`) can wait about 2 minutes before it answers. Add `--no-daemon` to skip the daemon:

```bash
ros2 topic list --no-daemon
```

## Troubleshooting

If nothing happens after you scan the QR code, the script prints what to check. In short:

**Conduit never checks in**

- If the firewall (`ufw` on Ubuntu, `firewalld` on RHEL and Fedora) is on, allow the check-in port (7449 by default, TCP) and Conduit's ports: TCP 7447 for Zenoh, or UDP `7400 + 250 x domain` through the next 249 ports for DDS. With Fast DDS, also allow UDP 7000-7399: Fast DDS gives the reader of the node list (`ros_discovery_info`) its own port there, and without it Conduit's data arrives but its node never shows up. The script prints the exact commands when the iPhone does not show up.
- The iPhone must be on the same Wi-Fi as the PC. Guest and office Wi-Fi often isolate clients from each other; try another network or a hotspot.
- Allow Local Network access for Conduit: iPhone Settings > Privacy & Security > Local Network.
- With Tailscale, open the Tailscale app on the iPhone and connect it to the same tailnet as the PC.
- Scan the QR code again if Conduit did not open from it.

**Conduit checked in but did not appear in the ROS 2 graph**

- Does the tag in the corner of Conduit say **Online**? If not, tap it: it says why.
- For Zenoh, the router must keep running.
- If the iPhone's address changed, run the script again.

**Conduit is in the graph but no message arrived on `/tf_static`**

- For DDS, shells that run ROS 2 nodes need the `export` line the script prints (or a new shell after adding it to `~/.bashrc`). Restart ROS 2 nodes that were already running and run `ros2 daemon stop`.
- With Fast DDS, switch to CycloneDDS: `export RMW_IMPLEMENTATION=rmw_cyclonedds_cpp`. Topics can arrive with Fast DDS while buttons, goals and the arm's controls [get no answer](troubleshooting.md#buttons-goals-and-arm-controls-get-no-answer-fast-dds).
- If the iPhone's address changed, run the script again.

No robot to try a Dashboard's controls with? See [Try the demo robots](demo.md).

See also [Zenoh or DDS](transports.md) and [Troubleshooting](troubleshooting.md).
