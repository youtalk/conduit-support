#!/usr/bin/env bash
# Smoke test of the demo's 3D LiDAR (map_lidar of ros/conduit_demo) against the sourced
# ROS 2 and RMW_IMPLEMENTATION, with fake_robot.py in place of the map server and the
# robot and read_cloud.py in place of the app. The node runs from the package's sources,
# so nothing is built. Exits 0 when the clouds read back are what the node promises, for a
# first reader and for a later one, and the node rests before, between and after them.
#
#   bash tests/demo/smoke/run.sh [seconds to read, default 10]
set -euo pipefail

here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
package="$here/../../../ros/conduit_demo"
seconds="${1:-10}"
work="$(mktemp -d)"
pids=()

# shellcheck disable=SC2329  # invoked by the trap
cleanup() {
  local pid
  for pid in "${pids[@]}"; do kill -INT "$pid" 2> /dev/null || true; done
  sleep 1
  for pid in "${pids[@]}"; do kill -KILL "$pid" 2> /dev/null || true; done
  rm -rf "$work"
}
trap cleanup EXIT

# The processor time a process has used so far, in clock ticks.
ticks() {
  awk '{ print $14 + $15 }' "/proc/$1/stat"
}

# The share of one processor that <ticks> are of <seconds>, in percent.
share() {
  awk -v ticks="$1" -v hz="$(getconf CLK_TCK)" -v seconds="$2" \
    'BEGIN { printf "%.1f", 100 * ticks / hz / seconds }'
}

export PYTHONPATH="$package:${PYTHONPATH:-}"
export PYTHONUNBUFFERED=1

# rmw_zenoh_cpp needs its router.
if [[ "${RMW_IMPLEMENTATION:-}" == rmw_zenoh_cpp ]]; then
  ros2 run rmw_zenoh_cpp rmw_zenohd > "$work/router.log" 2>&1 &
  pids+=($!)
  sleep 3
fi

python3 "$here/fake_robot.py" &
pids+=($!)
python3 -m conduit_demo.map_lidar > >(tee "$work/lidar.log") 2>&1 &
lidar=$!
pids+=("$lidar")

status=0

# Measures the node for five seconds while nothing reads its cloud.
# $1: when, for the messages.
rest() {
  local before
  before="$(ticks "$lidar")"
  sleep 5
  idle="$(share "$(($(ticks "$lidar") - before))" 5)"
  echo "map_lidar used ${idle} % of a processor $1."
}

# Reads the cloud for $1 seconds and measures the node meanwhile.
read_cloud() {
  local before started
  before="$(ticks "$lidar")"
  started="$(date +%s.%N)"
  python3 "$here/read_cloud.py" "$1" || status=$?
  busy="$(share "$(($(ticks "$lidar") - before))" \
    "$(awk -v a="$started" -v b="$(date +%s.%N)" 'BEGIN { print b - a }')")"
  echo "map_lidar used ${busy} % of a processor while its cloud was read."
}

# Fails the test when the last rest cost more than a quarter of the last reading.
check_rest() {
  if ! awk -v idle="$idle" -v busy="$busy" 'BEGIN { exit !(4 * idle < busy) }'; then
    echo "map_lidar did not rest $1." >&2
    status=1
  fi
}

# The node has started and has the map after a few seconds. Nothing reads its cloud yet.
sleep 5
rest "before the first reader"
read_cloud "$seconds"
check_rest "before the first reader"
# The reader is gone: the node rests again after its next turns, and a later reader gets
# clouds from the pose of that moment.
sleep 2
rest "after the first reader left"
check_rest "after the first reader left"
read_cloud 3
sleep 2
rest "after the second reader left"
check_rest "after the second reader left"

if ! kill -0 "$lidar" 2> /dev/null || grep -qF "Traceback" "$work/lidar.log"; then
  echo "map_lidar stopped or printed a traceback." >&2
  status=1
fi

# Ctrl-C ends it without a traceback and with status 0.
kill -INT "$lidar" 2> /dev/null || true
lidar_status=0
wait "$lidar" || lidar_status=$?
sleep 1 # tee writes the node's last words
if [[ "$lidar_status" -ne 0 ]] || grep -qF "Traceback" "$work/lidar.log"; then
  echo "map_lidar did not stop cleanly on Ctrl-C (status $lidar_status)." >&2
  status=1
fi

echo "demo LiDAR smoke test exited with $status."
exit "$status"
