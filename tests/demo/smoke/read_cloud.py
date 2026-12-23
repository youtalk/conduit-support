"""Stands in for the app in the demo's LiDAR smoke test.

Reads /points for SECONDS (default 10) and checks every cloud: the layout map_lidar
promises (16 rows of 720 points, x, y, z and intensity as float32, frame base_scan), its
rate, and its points against the scene, placed with the pose of the cloud's stamp: a
return is on the floor of the room or on one of its walls, at most a metre up.

Usage: read_cloud.py [SECONDS]
"""
import math
import sys
import time

import numpy as np
import rclpy
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import PointCloud2, PointField

import scene

TOPIC = "/points"
ROWS, COLUMNS = 16, 720
FIELDS = [(name, 4 * index, PointField.FLOAT32, 1)
          for index, name in enumerate(("x", "y", "z", "intensity"))]
MIN_HZ = 8.0
# A wall is found half a cell at a time and is a cell thick.
WALL_TOLERANCE = 2.5 * scene.RESOLUTION
WALL_HEIGHT = 1.0


def layout_problem(msg):
    """What is wrong with a cloud's layout, or None."""
    fields = [(f.name, f.offset, f.datatype, f.count) for f in msg.fields]
    expected = {
        "frame": (msg.header.frame_id, scene.FRAME),
        "height": (msg.height, ROWS),
        "width": (msg.width, COLUMNS),
        "fields": (fields, FIELDS),
        "is_bigendian": (msg.is_bigendian, False),
        "point_step": (msg.point_step, 16),
        "row_step": (msg.row_step, 16 * COLUMNS),
        "data": (len(msg.data), 16 * COLUMNS * ROWS),
        "is_dense": (msg.is_dense, False),
    }
    for name, (found, wanted) in expected.items():
        if found != wanted:
            return "{} is {}, expected {}".format(name, found, wanted)
    return None


def points_problem(msg):
    """(What is wrong with a cloud's points or None, its number of returns)."""
    points = np.frombuffer(bytes(msg.data), dtype="<f4").reshape(ROWS, COLUMNS, 4)
    x, y, z, intensity = (points[..., index].astype(np.float64) for index in range(4))
    missing = np.isnan(x)
    returns = int((~missing).sum())
    if not (np.array_equal(missing, np.isnan(y)) and np.array_equal(missing, np.isnan(z))):
        return "x, y and z are not NaN together", returns
    if np.isinf(points[..., :3]).any():
        return "a point is infinite", returns
    if not missing.any() or returns < ROWS * COLUMNS // 2:
        return "{} of {} beams returned".format(returns, ROWS * COLUMNS), returns
    if (intensity[missing] != 0.0).any() or (intensity[~missing] <= 0.0).any():
        return "intensity is not 0 for no return and above 0 for a return", returns

    stamp = msg.header.stamp.sec + msg.header.stamp.nanosec * 1e-9
    px, py, yaw = scene.pose_at(stamp)
    map_x = (px + x * math.cos(yaw) - y * math.sin(yaw))[~missing]
    map_y = (py + x * math.sin(yaw) + y * math.cos(yaw))[~missing]
    up = (z + scene.HEIGHT)[~missing]
    strength = intensity[~missing]
    reach = np.maximum(np.abs(map_x), np.abs(map_y))
    floor = np.abs(up) < 1e-4
    if not floor.any() or floor.all():
        return "{} of {} returns are on the floor".format(int(floor.sum()), returns), returns
    if (reach[floor] > scene.HALF).any():
        return "a floor return is outside the room", returns
    inner = scene.HALF - scene.RESOLUTION
    off = np.abs(reach[~floor] - inner)
    if (off > WALL_TOLERANCE).any():
        return "a wall return is {:.2f} m from a wall".format(float(off.max())), returns
    if (up[~floor] < 0.0).any() or (up[~floor] > WALL_HEIGHT + 1e-4).any():
        return "a wall return is {:.2f} to {:.2f} m up".format(
            float(up[~floor].min()), float(up[~floor].max())), returns
    if strength[~floor].min() <= strength[floor].max():
        return "a wall returns no more than the floor", returns
    # The lowest ring is all floor here: a circle of one radius around the sensor.
    ring = np.hypot(x[0], y[0])
    radius = scene.HEIGHT / math.tan(math.radians(15.0))
    if missing[0].any() or np.abs(ring - radius).max() > 1e-3:
        return "the lowest ring is not the floor circle of {:.3f} m".format(radius), returns
    return None, returns


def main():
    seconds = float(sys.argv[1]) if len(sys.argv) > 1 else 10.0
    rclpy.init()
    node = rclpy.create_node("read_cloud")
    clouds = []
    node.create_subscription(
        PointCloud2, TOPIC, lambda msg: clouds.append((time.time(), msg)),
        qos_profile_sensor_data)

    deadline = time.monotonic() + 60.0
    while not clouds and time.monotonic() < deadline:
        rclpy.spin_once(node, timeout_sec=0.1)
    if not clouds:
        print("read_cloud: no cloud on {} within 60 s".format(TOPIC))
        return 1
    clouds.clear()
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        rclpy.spin_once(node, timeout_sec=0.05)
    node.destroy_node()
    rclpy.try_shutdown()

    if len(clouds) < 2:
        print("read_cloud: {} clouds in {:.0f} s".format(len(clouds), seconds))
        return 1
    hz = (len(clouds) - 1) / (clouds[-1][0] - clouds[0][0])
    problems = []
    if hz < MIN_HZ:
        problems.append("{:.1f} Hz, below {:.0f} Hz".format(hz, MIN_HZ))
    returns = []
    stamps = []
    for received, msg in clouds:
        stamp = msg.header.stamp.sec + msg.header.stamp.nanosec * 1e-9
        stamps.append(stamp)
        problem = layout_problem(msg)
        if problem is None and not 0.0 <= received - stamp < 1.0:
            problem = "its stamp is {:.2f} s before it arrived".format(received - stamp)
        if problem is None:
            problem, count = points_problem(msg)
            returns.append(count)
        if problem is not None:
            problems.append("cloud {}: {}".format(len(stamps), problem))
    if any(later < earlier for earlier, later in zip(stamps, stamps[1:])):
        problems.append("the stamps go back")

    print("read_cloud: {} clouds in {:.0f} s ({:.1f} Hz), {} x {} points in {}, {} bytes each, "
          "{} to {} returns".format(
              len(clouds), seconds, hz, ROWS, COLUMNS, scene.FRAME, len(clouds[0][1].data),
              min(returns) if returns else 0, max(returns) if returns else 0))
    for problem in problems[:10]:
        print("read_cloud: " + problem)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
