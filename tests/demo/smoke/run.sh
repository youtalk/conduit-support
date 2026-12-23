#!/usr/bin/env bash
# Smoke test of the demo's 3D LiDAR (map_lidar of ros/conduit_demo) against the sourced
# ROS 2 and RMW_IMPLEMENTATION, with fake_robot.py in place of the map server and the
# robot and read_cloud.py in place of the app. The node runs from the package's sources,
# so nothing is built. Exits 0 when the clouds read back are what the node promises and
# the node rests while nothing reads them.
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

# The node has the map and the pose after a few seconds. Nothing reads its cloud yet.
sleep 5
idle_seconds=5
before="$(ticks "$lidar")"
sleep "$idle_seconds"
idle="$(share "$(($(ticks "$lidar") - before))" "$idle_seconds")"

status=0
before="$(ticks "$lidar")"
started="$(date +%s.%N)"
python3 "$here/read_cloud.py" "$seconds" || status=$?
busy="$(share "$(($(ticks "$lidar") - before))" \
  "$(awk -v a="$started" -v b="$(date +%s.%N)" 'BEGIN { print b - a }')")"

echo "map_lidar used ${busy} % of a processor while its cloud was read" \
  "and ${idle} % while nothing read it."
if ! awk -v idle="$idle" -v busy="$busy" 'BEGIN { exit !(2 * idle < busy) }'; then
  echo "map_lidar did not rest while nothing read its cloud." >&2
  status=1
fi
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
