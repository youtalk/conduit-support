#!/usr/bin/env bash
# Smoke test of meshes.py against the sourced ROS 2 and RMW_IMPLEMENTATION, with
# fake_robot.py in place of the robot and fake_conduit.py in place of the app.
# meshes.py is read from standard input, as the one-line command runs it.
# Exits 0 when the index, every file and every type's definition read back match the files on
# the disk.
set -euo pipefail

here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
script="$here/../../../meshes/meshes.py"
work="$(mktemp -d)"
pids=()

# shellcheck disable=SC2329  # invoked by the trap
cleanup() {
  local pid
  for pid in "${pids[@]}"; do kill -INT "$pid" 2> /dev/null || true; done
  sleep 1
  for pid in "${pids[@]}"; do kill -KILL "$pid" 2> /dev/null || true; done
  # The sparse file reads as 64 MB: remove the scene before anything copies it.
  rm -rf "$work"
}
trap cleanup EXIT

python3 -c 'import sys; sys.path.insert(0, sys.argv[1]); import scene; scene.make(sys.argv[2])' "$here" "$work"
export AMENT_PREFIX_PATH="$work/prefix:${AMENT_PREFIX_PATH:-}"
export PYTHONUNBUFFERED=1

# rmw_zenoh_cpp needs its router.
if [[ "${RMW_IMPLEMENTATION:-}" == rmw_zenoh_cpp ]]; then
  ros2 run rmw_zenoh_cpp rmw_zenohd > "$work/router.log" 2>&1 &
  pids+=($!)
  sleep 3
fi

# The helper starts first, so the robot's descriptions appear while it runs. It gets a home
# folder of its own, where ROS would put its log file: the helper writes nothing.
mkdir "$work/helper-home"
env -u ROS_HOME -u ROS_LOG_DIR HOME="$work/helper-home" python3 - < "$script" > >(tee "$work/helper.log") 2>&1 &
helper=$!
pids+=("$helper")
sleep 2

python3 "$here/fake_robot.py" "$work" &
pids+=($!)

status=0
python3 "$here/fake_conduit.py" "$work" "${1:-120}" || status=$?

# What the helper printed is part of what it promises.
for line in \
  "Reading /robot_description (smoke_mobile)" \
  "Reading /arm/robot_description (smoke_arm)" \
  "not found: no package no_such_package in this ROS 2 environment" \
  "too large: 64.0 MB (a file can have 64 MB at most)" \
  "not served: it links to a file that is no mesh" \
  "Serving 5 files (3.0 MB) on /conduit/meshes, 6 files not served." \
  "B) on /conduit/types. Ctrl-C stops."; do
  if ! grep -qF -- "$line" "$work/helper.log"; then
    echo "meshes.py did not print: $line" >&2
    status=1
  fi
done
if grep -qF "Traceback" "$work/helper.log"; then
  echo "meshes.py printed a traceback." >&2
  status=1
fi
# An error in one of its callbacks does not end the helper: it says this line and goes on.
if grep -qF "Something went wrong" "$work/helper.log"; then
  echo "meshes.py skipped an error of its own." >&2
  status=1
fi

# Ctrl-C ends it without a traceback and with status 0. Twice in a row, as under
# ros2 launch, where the terminal and launch each send one.
kill -INT "$helper"
kill -INT "$helper" 2> /dev/null || true
helper_status=0
wait "$helper" || helper_status=$?
sleep 1 # tee writes the helper's last words
if [[ "$helper_status" -ne 0 ]] || grep -qF "Traceback" "$work/helper.log"; then
  echo "meshes.py did not stop cleanly on Ctrl-C (status $helper_status)." >&2
  status=1
fi

# It wrote nothing: no log file of ROS, no compiled Python, nothing else in its home folder.
written="$(find "$work/helper-home" -mindepth 1)"
if [[ -n "$written" ]]; then
  echo "meshes.py wrote into its home folder:" >&2
  echo "$written" >&2
  status=1
fi

echo "meshes smoke test exited with $status."
exit "$status"
