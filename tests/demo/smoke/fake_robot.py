"""Stands in for the map server and the robot in the demo's LiDAR smoke test.

Publishes the scene's map latched on /map, as a map server does, and the robot's transforms
as Nav2's loopback simulator and robot_state_publisher do: map -> odom and odom -> base_link
on /tf, each a message of its own a hundred times a second, stamped with the wall time of
the pose, and base_link -> base_scan latched on /tf_static.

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

# How often the loopback simulator sends its two transforms (its update_duration).
TF_HZ = 100.0


def stamp_of(seconds):
    from builtin_interfaces.msg import Time
    whole = int(seconds)
    return Time(sec=whole, nanosec=int((seconds - whole) * 1e9))


def transform_of(stamp, parent, child, x=0.0, y=0.0, z=0.0, yaw=0.0):
    transform = TransformStamped()
    transform.header.stamp = stamp
    transform.header.frame_id = parent
    transform.child_frame_id = child
    transform.transform.translation.x = x
    transform.transform.translation.y = y
    transform.transform.translation.z = z
    transform.transform.rotation.z = math.sin(yaw / 2.0)
    transform.transform.rotation.w = math.cos(yaw / 2.0)
    return TFMessage(transforms=[transform])


def main():
    rclpy.init()
    node = rclpy.create_node("fake_robot")
    latched = QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL,
                         reliability=ReliabilityPolicy.RELIABLE)
    map_publisher = node.create_publisher(OccupancyGrid, "/map", latched)
    tf_publisher = node.create_publisher(TFMessage, "/tf", 100)
    static_publisher = node.create_publisher(TFMessage, "/tf_static", latched)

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

    static_publisher.publish(transform_of(
        stamp_of(time.time()), "base_link", scene.FRAME, z=scene.HEIGHT))

    def tick():
        now = time.time()
        x, y, yaw = scene.pose_at(now)
        tf_publisher.publish(transform_of(stamp_of(now), "map", "odom"))
        tf_publisher.publish(transform_of(stamp_of(now), "odom", "base_link", x, y, yaw=yaw))

    node.create_timer(1.0 / TF_HZ, tick)
    try:
        rclpy.spin(node)
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    except Exception:
        if rclpy.ok():  # else the test's stop reached rclpy between two waits
            raise


if __name__ == "__main__":
    main()
