# Docker Test Environments for Conduit

Two separate Docker environments are provided, one per transport:

| Environment | Transport | Use case |
|-------------|-----------|----------|
| `docker-compose.yml` (Zenoh) | `rmw_zenoh_cpp` | Test Conduit with Zenoh router; works on macOS and Linux. |
| `compose-dds.yml` (DDS) | `rmw_cyclonedds_cpp` | Test Conduit with DDS subscriber; **Linux hosts only** (Docker Desktop on macOS does not support host networking). |

Choose the one that matches your Conduit app's Transport setting. See [../docs/TRANSPORTS.md](../docs/TRANSPORTS.md) if you haven't decided yet.

---

## Overview

A unified Dockerfile supports each ROS 2 distribution via build arguments:
- **ros-lyrical**: ROS 2 Lyrical with rmw_zenoh_cpp
- **ros-jazzy**: ROS 2 Jazzy with rmw_zenoh_cpp
- **ros-humble**: ROS 2 Humble with rmw_zenoh_cpp

Each container provides:
- rmw_zenoh_cpp from apt packages
- Zenoh router (rmw_zenohd) running on port 7447
- Utility scripts for testing and verification

**Note:** Only run ONE container at a time since they share the same port (7447).

## Dockerfile Architecture

The unified `Dockerfile` uses `ARG ROS_DISTRO` to select the ROS distribution at build time:

```dockerfile
ARG ROS_DISTRO=lyrical
FROM ros:${ROS_DISTRO}
```

This builds the Lyrical, Jazzy and Humble images from a single Dockerfile.

## Architecture

```
┌─────────────────────────────────────────────────────┐
│                   macOS Host                        │
│                                                     │
│  ┌─────────────────┐      ┌──────────────────────┐│
│  │ iOS Simulator   │      │  Docker Container    ││
│  │                 │      │  (ROS Jazzy)         ││
│  │  iOS App        │      │                      ││
│  │  (Mock IMU)     │      │  rmw_zenohd          ││
│  │                 │      │  (port 7447)         ││
│  │  Zenoh Client   │◄────►│  Zenoh Router        ││
│  │                 │      │                      ││
│  │  localhost      │      │  ROS 2 Subscriber    ││
│  │  -> host.       │      │  (ros2 topic echo)   ││
│  │  docker.        │      │                      ││
│  │  internal       │      │                      ││
│  └─────────────────┘      └──────────────────────┘│
│                                                     │
│  Network: Bridge (macOS ←→ Docker)                 │
└─────────────────────────────────────────────────────┘
```

## Prerequisites

1. **Docker Desktop** (required)
   - Download from: https://www.docker.com/products/docker-desktop
   - Available for Mac, Windows, and Linux
   - Install and start Docker Desktop
   - Verify installation: `docker --version`

2. **Xcode** (already installed)
   - Version 26.1 or later
   - Command Line Tools installed

3. **iOS Simulator** (already available)
   - Any iOS 16+ simulator

## Quick Start (10 Minutes)

### 1. Install Docker Desktop (if not installed)

```bash
# Download and install Docker Desktop
# Visit: https://www.docker.com/products/docker-desktop
# After installation, start Docker Desktop

# Verify Docker is running
docker --version
docker ps
```

### 2. Build and Start Container

```bash
cd support/docker

# Build both Docker images (first time: ~10-15 minutes each)
docker compose build

# Start Lyrical container (for Lyrical testing)
docker compose up ros-lyrical -d

# OR Start Jazzy container (for Jazzy testing)
docker compose up ros-jazzy -d

# OR Start Humble container (for Humble testing)
docker compose up ros-humble -d

# Verify container is running
docker compose ps

# Check logs
docker compose logs -f
```

**Important:** Only run ONE container at a time. To switch between distros:
```bash
# Stop current container
docker compose down

# Start the other distro
docker compose up ros-humble -d   # or ros-lyrical / ros-jazzy
```

#### Configuring ROS_DOMAIN_ID

The Docker container supports configurable ROS 2 domain ID (0-232). The domain ID must match between the container and iOS app.

**Method 1: Using .env file (recommended for persistent configuration)**
```bash
# Copy example file
cp .env.example .env

# Edit .env and set your domain ID
echo "ROS_DOMAIN_ID=5" > .env

# Start container (will use domain ID from .env)
docker compose up ros-jazzy -d
```

**Method 2: Command-line override (one-time use)**
```bash
# Start with custom domain ID
ROS_DOMAIN_ID=5 docker compose up ros-jazzy -d
```

**Method 3: Export environment variable (affects all commands in current shell)**
```bash
# Set domain ID for current shell session
export ROS_DOMAIN_ID=5

# Start container
docker compose up ros-jazzy -d
```

**Important:**
- Domain ID must match between Docker container and iOS app
- Valid range: 0-232
- Default is 0 if not specified
- Topics will only be visible when domain IDs match on both sides

You should see output like:
```
========================================
ROS 2 Lyrical + rmw_zenoh_cpp Container   (or Jazzy / Humble)
========================================
ROS_DISTRO: lyrical
RMW_IMPLEMENTATION: rmw_zenoh_cpp
ROS_DOMAIN_ID: 0
Container IP: 172.17.0.2
Zenoh router port: 7447

Starting rmw_zenohd router...
```

### 3. Get Container IP Address

```bash
# For Lyrical container:
docker inspect -f '{{range.NetworkSettings.Networks}}{{.IPAddress}}{{end}}' ros_lyrical_zenoh

# For Jazzy container:
docker inspect -f '{{range.NetworkSettings.Networks}}{{.IPAddress}}{{end}}' ros_jazzy_zenoh

# For Humble container:
docker inspect -f '{{range.NetworkSettings.Networks}}{{.IPAddress}}{{end}}' ros_humble_zenoh
```

**Example output:** `172.17.0.2`

### 4. Configure iOS App

In the Conduit app, open **Settings**:

- **Transport:** Zenoh
- **Router Address:** the container IP from step 3 (e.g. `172.17.0.2`), not `localhost`
- **Router Port:** `7447`
- **Distribution:** the container's ROS 2 release (Lyrical for `ros-lyrical`, Jazzy for `ros-jazzy`, Humble for `ros-humble`)

### 5. Build and Run iOS Simulator

```bash
# Open Xcode project
open Conduit.xcodeproj

# Or use xcodebuild command line
```

In Xcode:
1. Select **iPhone 17 Pro (Simulator)** as target
2. Click **Run** (⌘R)
3. Wait for simulator to launch
4. Tap **Start Publishing** in the app

### 6. Verify Data Flow

Open a new terminal and run:

```bash
# Terminal 2: Echo IMU messages (ros_jazzy_zenoh / ros_humble_zenoh for the other containers)
docker exec -it ros_lyrical_zenoh /usr/local/bin/echo-imu.sh
```

You should see IMU messages streaming:
```yaml
header:
  stamp:
    sec: 1699564823
    nanosec: 123456789
  frame_id: ios_imu
orientation:
  x: 0.0
  y: 0.0
  z: 0.049979169
  w: 0.998750260
# ...
```

### 7. Check Publishing Rate

```bash
# Terminal 3: Check rate (for Jazzy / Humble, use that container name and /opt/ros/<distro>)
docker exec -it ros_lyrical_zenoh bash -c "source /opt/ros/lyrical/setup.bash && source /ros2_ws/install/setup.bash && export RMW_IMPLEMENTATION=rmw_zenoh_cpp && ros2 topic hz /conduit/imu"
```

**Expected:** `average rate: 100.000`

## Docker Commands Reference

### Container Management

```bash
# Start Jazzy container
docker compose up ros-jazzy -d

# Start Humble container
docker compose up ros-humble -d

# Stop all containers
docker compose down

# Restart specific container
docker compose restart ros-jazzy  # or ros-humble

# View logs
docker compose logs -f ros-jazzy  # or ros-humble

# Check status
docker compose ps
```

### ROS 2 Commands in Container

**For Jazzy:**
```bash
# List all topics
docker exec -it ros_jazzy_zenoh bash -c "source /opt/ros/jazzy/setup.bash && export RMW_IMPLEMENTATION=rmw_zenoh_cpp && ros2 topic list"

# Echo IMU topic
docker exec -it ros_jazzy_zenoh /usr/local/bin/echo-imu.sh

# Check topic info
docker exec -it ros_jazzy_zenoh /usr/local/bin/check-topics.sh

# Interactive bash session
docker exec -it ros_jazzy_zenoh bash
```

**For Humble:**
```bash
# List all topics
docker exec -it ros_humble_zenoh bash -c "source /opt/ros/humble/setup.bash && export RMW_IMPLEMENTATION=rmw_zenoh_cpp && ros2 topic list"

# Echo IMU topic
docker exec -it ros_humble_zenoh /usr/local/bin/echo-imu.sh

# Check topic info
docker exec -it ros_humble_zenoh /usr/local/bin/check-topics.sh

# Interactive bash session
docker exec -it ros_humble_zenoh bash
```

### Inside Container

Once inside the container:

```bash
# Environment is already set up
ros2 topic list
ros2 topic echo /conduit/imu
ros2 topic hz /conduit/imu
ros2 topic info /conduit/imu -v
ros2 topic bw /conduit/imu
```

## Network Configuration

### iOS Simulator → Docker Container

The iOS Simulator can access the Docker container using the container's bridge network IP address.

**Key Points:**
- iOS Simulator runs in a separate network namespace
- Use Docker container's bridge IP (e.g., `172.17.0.2`)
- Do NOT use `localhost` or `127.0.0.1`
- Port 7447 is exposed from container to host

### Getting Container IP

```bash
# Method 1: Docker inspect
docker inspect -f '{{range.NetworkSettings.Networks}}{{.IPAddress}}{{end}}' ros_jazzy_zenoh

# Method 2: Inside container
docker exec -it ros_jazzy_zenoh hostname -I

# Method 3: Docker network inspect
docker network inspect bridge | grep -A 5 ros_jazzy_zenoh
```

### Testing Network Connectivity

From the host terminal:

```bash
# Test if port 7447 is reachable
nc -zv 172.17.0.2 7447

# Or use telnet
telnet 172.17.0.2 7447
```

## Troubleshooting

### Problem: Container Won't Start

**Symptoms:**
- `docker compose up` fails
- Container exits immediately

**Solutions:**
```bash
# Check logs
docker compose logs

# Rebuild image
docker compose build --no-cache

# Check Docker Desktop is running
open -a Docker
```

### Problem: iOS App Can't Connect

**Symptoms:**
- App shows "Connection failed"
- Timeout errors

**Solutions:**
1. Verify container is running:
   ```bash
   docker compose ps
   ```

2. Check container IP:
   ```bash
   docker inspect -f '{{range.NetworkSettings.Networks}}{{.IPAddress}}{{end}}' ros_jazzy_zenoh
   ```

3. Test connectivity from host:
   ```bash
   nc -zv <container-ip> 7447
   ```

4. Verify Settings → Router Address is the container IP

5. Check firewall settings on the host system

### Problem: Topics Not Visible or Domain Mismatch

**Symptoms:**
- `ros2 topic list` doesn't show iOS topics
- Topics appear in one domain but not another
- App connects but topics don't appear

**Solutions:**
1. Verify domain ID in container:
   ```bash
   docker exec -it ros_jazzy_zenoh bash -c "echo \$ROS_DOMAIN_ID"
   ```

2. Check domain ID in iOS app:
   - Open Settings in the app
   - Verify "Domain ID" field matches container

3. Restart container with matching domain ID:
   ```bash
   # Stop container
   docker compose down

   # Start with matching domain ID
   ROS_DOMAIN_ID=5 docker compose up ros-jazzy -d
   ```

4. Verify both sides use the same domain:
   ```bash
   # In container
   docker exec -it ros_jazzy_zenoh bash
   echo "Container domain: $ROS_DOMAIN_ID"

   # Check if topics appear
   ros2 topic list
   ```

**Important:** ROS 2 uses domain IDs for network isolation. Topics will only be visible when both publisher (iOS app) and subscriber (Docker container) use the same domain ID (0-232).

### Problem: No Messages on Topic

**Symptoms:**
- `ros2 topic echo /conduit/imu` shows nothing
- App says "Publishing" but no data

**Solutions:**
1. Check topic exists:
   ```bash
   docker exec -it ros_jazzy_zenoh bash -c "source /opt/ros/jazzy/setup.bash && source /ros2_ws/install/setup.bash && export RMW_IMPLEMENTATION=rmw_zenoh_cpp && ros2 topic list | grep imu"
   ```

2. Verify domain IDs match:
   - Check container: `docker exec -it ros_jazzy_zenoh bash -c "echo \$ROS_DOMAIN_ID"`
   - Check app: Open Settings → verify Domain ID field matches

3. Verify the distribution:
   - Settings → Distribution should match the container's ROS 2 release

4. Check the Xcode console for errors

5. Restart both app and container:
   ```bash
   docker compose restart
   ```

### Problem: Build Fails

**Symptoms:**
- `docker compose build` fails
- rmw_zenoh build errors

**Solutions:**
```bash
# Clean everything and rebuild
docker compose down -v
docker system prune -a
docker compose build --no-cache
```

### Problem: Low Publishing Rate

**Symptoms:**
- `ros2 topic hz` shows < 95 Hz

**Solutions:**
1. Check host CPU usage
2. Reduce load on simulator
3. Verify network latency
4. Check Config.plist rate_hz setting

## Testing Checklist

- [ ] Docker Desktop installed and running
- [ ] Container built successfully
- [ ] Container is running (docker compose ps)
- [ ] Container IP obtained
- [ ] ROS_DOMAIN_ID configured (in .env or environment variable)
- [ ] Domain ID matches between container and iOS app
- [ ] Settings → Router Address set to the container IP
- [ ] iOS Simulator app built and running
- [ ] App shows "Publishing" status
- [ ] `ros2 topic list` shows `/conduit/imu`
- [ ] `ros2 topic echo /conduit/imu` receives messages
- [ ] Messages have correct format
- [ ] Publishing rate is ~100 Hz
- [ ] Sequence numbers are monotonic
- [ ] Timestamps are UNIX epoch

## Performance Metrics

Expected performance:

| Metric | Expected | Typical |
|--------|----------|---------|
| Container startup | < 5 sec | 2-3 sec |
| App connection time | < 2 sec | < 1 sec |
| Publishing rate | 100 Hz ±5% | 100.0 Hz |
| Message latency | < 10 ms | 3-5 ms |
| Container CPU | < 5% | 2-3% |
| Container memory | < 500 MB | 350 MB |

## Cleanup

```bash
# Stop and remove container
docker compose down

# Remove image
docker rmi docker_ros-jazzy

# Clean up all Docker resources
docker system prune -a --volumes
```

## Advanced Usage

### Custom Router Configuration

Edit `docker compose.yml` to add custom Zenoh router configuration:

```yaml
services:
  ros-jazzy:
    volumes:
      - ./zenoh-config.json:/etc/zenoh/zenoh-config.json
    environment:
      - ZENOH_ROUTER_CONFIG=/etc/zenoh/zenoh-config.json
```

### Running Both Distros Simultaneously

To test Humble and Jazzy at the same time (different ports):

1. Edit `docker-compose.yml` to use different ports:
```yaml
services:
  ros-jazzy:
    ports:
      - "7447:7447"  # Keep default

  ros-humble:
    ports:
      - "7448:7447"  # Use different host port
```

2. Start both:
```bash
docker compose up -d
```

3. Configure iOS app to connect to appropriate port:
   - Jazzy: `tcp/172.17.0.x:7447`
   - Humble: `tcp/172.17.0.y:7448`

### Persistent Logs

```yaml
services:
  ros-jazzy:
    volumes:
      - ./logs:/var/log/ros
```

## Next Steps

After successful Docker testing:
1. Test with physical iOS device
2. Test with native ROS 2 installation (non-Docker)
3. Deploy to production environment
4. Implement monitoring and alerts

## DDS Environment

### Prerequisites

- **Linux host** — macOS Docker Desktop does not support true host networking and will not receive DDS traffic from iOS devices. Use a Linux box, a Parallels/UTM VM, or install CycloneDDS natively on macOS instead.
- iOS device and Linux host on the same LAN subnet.

### Build & Start

```bash
cd support/docker

# Default domain (0), Lyrical host
docker compose -f compose-dds.yml up ros-lyrical-dds -d

# OR a Jazzy host
docker compose -f compose-dds.yml up ros-jazzy-dds -d

# Custom domain
ROS_DOMAIN_ID=5 docker compose -f compose-dds.yml up ros-jazzy-dds -d
```

The container runs with `network_mode: host` and stays idle (`sleep infinity`) — exec in to run subscribers:

```bash
docker exec -it ros_lyrical_dds bash   # or ros_jazzy_dds / ros_humble_dds
# Inside the container:
source /opt/ros/lyrical/setup.bash     # or the distro you started
source /ros2_ws/install/setup.bash
ros2 topic list
ros2 topic echo /conduit/imu --qos-reliability best_effort
ros2 topic hz /conduit/imu
```

### Unicast Discovery

If multicast is blocked (corporate/consumer WiFi):

1. Edit `cyclonedds.xml` and uncomment the `<Peers>` block; add the iOS device IP.
2. Restart the container: `docker compose -f compose-dds.yml restart`.
3. In Conduit Settings → Transport → DDS → Discovery Mode: **Unicast** and add the host IP to Unicast Peers.

### Configure Conduit App (DDS)

- Settings → Transport: **DDS**
- Discovery Mode: **Hybrid** (recommended)
- Unicast Peers: add the Linux host IP
- Network Interface: **en0** (do not use auto)
- Domain ID: match `ROS_DOMAIN_ID`

### Troubleshooting DDS in Docker

- **No topics visible:** Confirm `--network host` is in effect (`docker inspect ros_jazzy_dds | grep NetworkMode`) and the host firewall allows UDP on `7400 + 250 * domain_id` and adjacent ports.
- **Topics visible but no data:** Use `--qos-reliability best_effort` on the subscriber.
- **Works from host but not from iOS:** Check AP isolation on your WiFi; try Unicast mode.

## Reference

- Docker Documentation: https://docs.docker.com
- ROS 2 Jazzy: https://docs.ros.org/en/jazzy/
- rmw_zenoh: https://github.com/ros2/rmw_zenoh

## Robot harness (Conduit 3.0)

`compose-robot-harness.yml` runs test robots for Conduit's Dashboards on a Linux host (host networking; not Docker Desktop on macOS):

- **mobile** — a fake mobile robot (`/fake_robot/...` camera, scan, odometry, battery; `/map`, `/diagnostics`, `/tf`, `/tf_static`) behind `conduit_teleop` (`/joy` → `teleop_twist_joy` → `joy_watchdog` → `/cmd_vel`). The robot drives from `/cmd_vel` and stops 0.5 s after the last command.
- **arm** — MoveIt Servo with the Panda on mock hardware (`/servo_node/delta_twist_cmds`, `/servo_node/switch_command_type`, `/servo_node/status`), Conduit's Servo overlay from `conduit_teleop` (`ros/conduit_teleop/config/servo_overlay.yaml`: `incoming_command_timeout: 0.5`, `command_in_type: speed_units`; the same file real robots load), and the Panda hand's own `panda_hand_controller` (`position_controllers/GripperActionController` on `panda_finger_joint1`), whose `control_msgs/action/GripperCommand` server is `/panda_hand_controller/gripper_cmd`. The finger joint moves in `/joint_states`, as on a real Panda, so a profile's gripper joint reads the opening.
- **probe** — `conduit_gate_probe`, which times `/joy` → `/cmd_vel`, stops, Servo twists and Servo output on the host clock and answers the clock echo on `/conduit/gate/ping`. Ctrl-C writes `robot-harness/reports/gate-<time>.json`.

```bash
cd docker
docker compose -f compose-robot-harness.yml build shell   # one image for every profile
ROS_DOMAIN_ID=123 CONDUIT_PHONE_IP=<phone-ip> docker compose -f compose-robot-harness.yml --profile mobile up -d
```

In Conduit: Settings → Transport DDS, Domain ID 123, Distribution Jazzy, and the host's IP as a DDS peer (or Zenoh with router `tcp/<host-ip>:7447` and `HARNESS_RMW=rmw_zenoh_cpp ... --profile zenoh`). The harness's `conduit_teleop` listens to one Joy topic: a Dashboard with Mobile robot controls publishes `/joy`, the default; Conduit's Game Controller sensor publishes `/conduit/joy`, so start the harness with `JOY_TOPIC=/conduit/joy` to drive with the sensor.

- **DDS interface:** the harness binds CycloneDDS to the interface that routes to `CONDUIT_PHONE_IP` (or the default route's). Set `HARNESS_DDS_INTERFACE` (for example `wlp130s0f0`) to choose it yourself; CycloneDDS's automatic choice can be a wired port without a cable or a VPN, which the phone cannot reach.
- **Zenoh:** the `zenoh` profile's router listens on TCP 7447, so stop any other router on that port first (for example this directory's `docker-compose.yml` containers).
- **Gate probe:** `gate-probe` runs the probe as the container's main process and stops it with SIGINT, so Ctrl-C on `up`, `docker compose ... stop` and `docker kill -s INT conduit_harness_probe` all write the report.
