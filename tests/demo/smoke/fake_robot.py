"""Stands in for the map server and the robot in the demo's LiDAR smoke test.

Publishes the scene's map latched on /map, as a map server does, and the transform
map -> base_scan on /tf thirty times a second, stamped with the wall time of its pose.

Usage: fake_robot.py
"""
import math
import time

from geometry_msgs.msg import TransformStamped
from nav_msgs.msg import OccupancyGrid
import rclpy
from rclpy.executors import ExternalShutdownException
from rclpy.qos import DurabilityPolicy, QoSProfile, ReliabilityPolicy
from tf2_msgs.msg import TFMessage

import scene


def stamp_of(seconds):
    from builtin_interfaces.msg import Time
    whole = int(seconds)
    return Time(sec=whole, nanosec=int((seconds - whole) * 1e9))


def main():
    rclpy.init()
    node = rclpy.create_node("fake_robot")
    latched = QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL,
                         reliability=ReliabilityPolicy.RELIABLE)
    map_publisher = node.create_publisher(OccupancyGrid, "/map", latched)
    tf_publisher = node.create_publisher(TFMessage, "/tf", 100)

    grid = OccupancyGrid()
    grid.header.frame_id = "map"
    grid.header.stamp = stamp_of(time.time())
    grid.info.resolution = scene.RESOLUTION
    grid.info.width = grid.info.height = scene.CELLS
    grid.info.origin.position.x = grid.info.origin.position.y = scene.ORIGIN
    grid.info.origin.orientation.w = 1.0
    grid.data = scene.grid()
    map_publisher.publish(grid)
    print("fake_robot: published the map", flush=True)

    def tick():
        now = time.time()
        x, y, yaw = scene.pose_at(now)
        transform = TransformStamped()
        transform.header.stamp = stamp_of(now)
        transform.header.frame_id = "map"
        transform.child_frame_id = scene.FRAME
        transform.transform.translation.x = x
        transform.transform.translation.y = y
        transform.transform.translation.z = scene.HEIGHT
        transform.transform.rotation.z = math.sin(yaw / 2.0)
        transform.transform.rotation.w = math.cos(yaw / 2.0)
        tf_publisher.publish(TFMessage(transforms=[transform]))

    node.create_timer(1.0 / 30.0, tick)
    try:
        rclpy.spin(node)
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    except Exception:
        if rclpy.ok():  # else the test's stop reached rclpy between two waits
            raise


if __name__ == "__main__":
    main()
