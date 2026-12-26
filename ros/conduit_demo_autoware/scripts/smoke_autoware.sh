#!/bin/bash
# Smoke test of the Autoware demo image (Linux with Docker).
#
#   bash smoke_autoware.sh <image> <host-port>
#   bash smoke_autoware.sh conduit-demo-autoware:dev 7480
#
# Starts <image> in mode `standalone` with its Zenoh router published on <host-port>, and
# runs smoke_checks.py in a second container of the same image, a Zenoh client of that
# router on the host network, as a phone is. The demo starts SMOKE_STARTS times (default
# 5), and after each start the car must stand on the road with the maps there: a start that
# fails now and then is to fail here, not at a user's desk. After the last start come the
# road users, a goal, the drive, the stop and an initial pose. Then no node of the demo may
# have died, and the memory and the processor time the demo took are printed.
# Prints `SMOKE AUTOWARE PASS` or `SMOKE AUTOWARE FAIL: <check>`; exit 0 on pass. Both
# containers are removed on exit. SMOKE_STARTUP_S (default 180) bounds the wait for each
# start, the download of the map at the first one included.
set -u

if [ $# -ne 2 ]; then
  echo "usage: smoke_autoware.sh <image> <host-port>" >&2
  exit 2
fi
IMAGE="$1"
PORT="$2"
STARTS="${SMOKE_STARTS:-5}"
STARTUP_S="${SMOKE_STARTUP_S:-180}"
DEMO="conduit-demo-autoware-smoke-${PORT}"
CLIENT="conduit-demo-autoware-smoke-client-${PORT}"
HERE="$(cd "$(dirname "$0")" && pwd)"

cleanup() { docker rm -f "$DEMO" "$CLIENT" >/dev/null 2>&1 || true; }
trap cleanup EXIT

# The demo's log since its last start.
demo_log() { docker logs --since "$(docker inspect -f '{{.State.StartedAt}}' "$DEMO")" "$DEMO" 2>&1; }

in_demo() { timeout 30 docker exec "$DEMO" bash -c ". /opt/ros/\$ROS_DISTRO/setup.bash; $1" 2>&1; }

fail() {
  echo "SMOKE AUTOWARE FAIL: $*"
  echo "--- the demo's log since its start, each line once ---"
  # Nodes that wait say so every few seconds: a line that differs in its time only is left out.
  demo_log | awk '{ line = $0; gsub(/\[[0-9]+\.[0-9]+\]/, "", line) } !seen[line]++' | head -n 300
  echo "--- processes, nodes, and who is on the way of an initial pose ---"
  docker top "$DEMO" -eo pid,stat,time,args | cut -c1-150
  in_demo 'ros2 node list; ros2 topic info -v /initialpose; ros2 service list | grep -E "pointcloud_map_loader|initialize"'
  exit 1
}

# check <name>...: these checks of smoke_checks.py, or all of them.
check() {
  docker run --rm -i --name "$CLIENT" --network host \
    -e ZENOH_CONFIG_OVERRIDE="mode=\"client\";connect/endpoints=[\"tcp/127.0.0.1:${PORT}\"]" \
    "$IMAGE" python3 - "$STARTUP_S" "$@" < "$HERE/smoke_checks.py"
}

docker run -d --name "$DEMO" -p "127.0.0.1:${PORT}:7447" "$IMAGE" standalone >/dev/null ||
  fail "the demo container did not start"
for start in $(seq "$STARTS"); do
  if [ "$start" -gt 1 ]; then
    docker restart "$DEMO" >/dev/null || fail "the demo container did not start again"
  fi
  for _ in $(seq "$STARTUP_S"); do
    demo_log | grep -q 'Started Zenoh router' && break
    [ "$(docker inspect -f '{{.State.Running}}' "$DEMO")" = true ] || fail "the demo container ended"
    sleep 1
  done
  if [ "$start" -lt "$STARTS" ]; then
    check start || fail "start $start of $STARTS, see above"
  else
    check || fail "a check after start $start of $STARTS, see above"
  fi
done
echo "load while the car stands: $(docker stats --no-stream --format '{{.MemUsage}}, {{.CPUPerc}} of one processor' "$DEMO")"

if demo_log | grep 'process has died'; then
  fail "a node died"
fi
echo "SMOKE AUTOWARE PASS"
