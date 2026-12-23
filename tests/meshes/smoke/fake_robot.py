"""Stands in for the robot in the meshes.py smoke test.

Publishes the scene's two descriptions latched, as robot_state_publisher does, and
publishes the mobile robot's changed description once the file WORK/phase2 appears.
Runs on the Python 3.6 of RHEL 8 (ROS 2 Humble) too.

Usage: fake_robot.py WORK
"""
import os
import sys

import rclpy
from rclpy.executors import ExternalShutdownException
from rclpy.qos import DurabilityPolicy, QoSProfile, ReliabilityPolicy
from std_msgs.msg import String

import scene


def main():
    work = sys.argv[1]
    rclpy.init()
    node = rclpy.create_node("fake_robot")
    qos = QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL,
                     reliability=ReliabilityPolicy.RELIABLE)
    publishers = {}
    state = {"phase": 0}

    def publish(phase):
        for topic, urdf in scene.descriptions(work, phase).items():
            if topic not in publishers:
                publishers[topic] = node.create_publisher(String, topic, qos)
            publishers[topic].publish(String(data=urdf))
        state["phase"] = phase
        print("fake_robot: published the descriptions of phase %d" % phase, flush=True)

    def tick():
        if state["phase"] == 1 and os.path.exists(os.path.join(work, "phase2")):
            publish(2)

    publish(1)
    node.create_timer(0.2, tick)
    try:
        rclpy.spin(node)
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    except Exception:
        if rclpy.ok():  # else the test's stop reached rclpy between two waits
            raise


if __name__ == "__main__":
    main()
