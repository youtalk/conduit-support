#!/bin/bash
# Smoke test of the Autoware demo image (Linux with Docker).
#
#   bash smoke_autoware.sh <image> <host-port>
#   bash smoke_autoware.sh conduit-demo-autoware:dev 7480
#
# Starts <image> in mode `standalone` with its Zenoh router published on <host-port>, and
# runs smoke_checks.py in a second container of the same image, a Zenoh client of that
# router on the host network, as a phone is: the maps, the road users, a goal, the drive,
# the stop and an initial pose. Then no node of the demo may have died, and the memory and
# the processor time the demo took are printed.
# Prints `SMOKE AUTOWARE PASS` or `SMOKE AUTOWARE FAIL: <check>`; exit 0 on pass. Both
# containers are removed on exit. SMOKE_STARTUP_S (default 180) bounds the wait for the
# start, the download of the map included.
set -u

if [ $# -ne 2 ]; then
  echo "usage: smoke_autoware.sh <image> <host-port>" >&2
  exit 2
fi
IMAGE="$1"
PORT="$2"
STARTUP_S="${SMOKE_STARTUP_S:-180}"
DEMO="conduit-demo-autoware-smoke-${PORT}"
CLIENT="conduit-demo-autoware-smoke-client-${PORT}"
HERE="$(cd "$(dirname "$0")" && pwd)"

cleanup() { docker rm -f "$DEMO" "$CLIENT" >/dev/null 2>&1 || true; }
trap cleanup EXIT

fail() {
  echo "SMOKE AUTOWARE FAIL: $*"
  echo "--- last lines of the demo container's log ---"
  docker logs --tail 60 "$DEMO" 2>&1 || true
  exit 1
}

docker run -d --name "$DEMO" -p "127.0.0.1:${PORT}:7447" "$IMAGE" standalone >/dev/null ||
  fail "the demo container did not start"
for _ in $(seq "$STARTUP_S"); do
  docker logs "$DEMO" 2>&1 | grep -q 'Started Zenoh router' && break
  [ "$(docker inspect -f '{{.State.Running}}' "$DEMO")" = true ] || fail "the demo container ended"
  sleep 1
done

began=$(date +%s)
docker run --rm -i --name "$CLIENT" --network host \
  -e ZENOH_CONFIG_OVERRIDE="mode=\"client\";connect/endpoints=[\"tcp/127.0.0.1:${PORT}\"]" \
  "$IMAGE" python3 - "$STARTUP_S" < "$HERE/smoke_checks.py" || fail "a check, see above (exit $?)"
echo "checks: $(($(date +%s) - began)) s"
echo "load while the car stands: $(docker stats --no-stream --format '{{.MemUsage}}, {{.CPUPerc}} of one processor' "$DEMO")"

if docker logs "$DEMO" 2>&1 | grep 'process has died'; then
  fail "a node died"
fi
echo "SMOKE AUTOWARE PASS"
