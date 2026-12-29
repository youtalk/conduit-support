#!/bin/bash
# Conduit Autoware demo: entrypoint.sh <mode> [launch arguments...]
#
#   standalone  a Zenoh router on port 7447 inside the container, then Autoware Core with
#               its planning simulator (autoware.launch.xml; launch arguments go to it).
#               Publish the router's port.
#   join        the same on the graph of a Zenoh router that runs already, for pair.sh: the
#               network of the router's container, and ZENOH_CONFIG_OVERRIDE as its client.
#               check_conflicts reads that graph first: when it already uses a name of the
#               demo, the container prints a `CONFLICT <name>` line for each and exits 3.
#
# Both download the sample map first, when the container does not have it yet (exit 4 when
# it cannot be had), and start the mesh helper, so that Conduit shows the car's shape.
#
# Anything else runs as a command with ROS 2 and the demo's workspace sourced, for
# example: docker run --rm -it conduit-demo-autoware:dev bash
#
# set -e only: the setup scripts read unset variables, so no -u.
set -e
# shellcheck source=/dev/null
source "/opt/ros/${ROS_DISTRO}/setup.bash"
# shellcheck source=/dev/null
source /ros2_ws/install/setup.bash

ROUTER_PORT=7447
MAPS=/opt/conduit/maps

# Starts rmw_zenohd in the background and waits until it accepts connections. The point
# cloud map is one message of 28 MB: over Wi-Fi it takes longer than the 5 s the router
# waits by default before it closes a phone's connection, so this one waits a minute.
start_router() {
  ZENOH_CONFIG_OVERRIDE='transport/link/tx/queue/congestion_control/block/wait_before_close=60000000' \
    ros2 run rmw_zenoh_cpp rmw_zenohd &
  for _ in $(seq 1 50); do
    if (exec 3<>"/dev/tcp/127.0.0.1/${ROUTER_PORT}") 2>/dev/null; then
      return 0
    fi
    sleep 0.2
  done
  echo "entrypoint: the Zenoh router did not start on port ${ROUTER_PORT}" >&2
  exit 1
}

get_map() {
  ros2 run conduit_demo_autoware sample_map "$MAPS" || exit 4
}

# The mesh helper and the router are children of ros2 launch after the exec, and end with
# the container. A helper that fails must not stop the demo: the car is then a plain box.
start_demo() {
  python3 /opt/conduit/meshes.py &
  exec ros2 launch conduit_demo_autoware autoware.launch.xml "map:=$MAPS/sample-map-planning" "$@"
}

mode="${1:-}"
case "$mode" in
  standalone)
    shift
    get_map
    start_router
    start_demo "$@"
    ;;
  join)
    shift
    get_map
    ros2 run conduit_demo_autoware check_conflicts || exit $?
    start_demo "$@"
    ;;
  "")
    echo "usage: entrypoint.sh standalone|join [launch arguments...] | <command>" >&2
    exit 2
    ;;
  *)
    exec "$@"
    ;;
esac
