"""object_markers: the cubes and the tray on the demo arm's table, as markers.

Gazebo knows where the cubes are, and nothing on the ROS graph says so but the cameras'
pictures and the head camera's cloud. This node publishes them as a
visualization_msgs/MarkerArray, so a 3D view of the arm shows what there is to pick up and
where to put it:

- the shapes, sizes and colours are the box visuals of the models in the world file
  (`world_file`, `models`), one CUBE marker a visual, in the namespace of its model;
- the poses are Gazebo's own, read with gz-transport from `/world/<world>/pose/info`, in the
  frame `frame_id` (default world, which robot_state_publisher joins to the arm's base). A
  static model (the tray) stands where the world file puts it;
- every message has all the markers, latched (transient local), so a view that opens late has
  them at once. While a model moves they go out at `rate` (default 20 Hz), and once a second
  while everything rests.

The markers are stamped with the wall clock, as the arm's /tf is (see Clocks in
launch/arm.launch.py).
"""

from importlib import import_module
import threading

import rclpy
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from rclpy.qos import DurabilityPolicy, QoSProfile, ReliabilityPolicy
from visualization_msgs.msg import Marker, MarkerArray

from conduit_demo.objects import Scene, load_models


def gz_bindings():
    """Gazebo's Python bindings, (Node, Pose_V). Before Jetty (Lyrical) the packages have
    their version in their names: Ionic (Kilted), Harmonic (Jazzy)."""
    for transport, messages in (('gz.transport', 'gz.msgs'),
                                ('gz.transport14', 'gz.msgs11'),
                                ('gz.transport13', 'gz.msgs10')):
        try:
            return (import_module(transport).Node,
                    import_module(messages + '.pose_v_pb2').Pose_V)
        except ImportError:
            continue
    raise ImportError("Gazebo's Python bindings (gz.transport, gz.msgs) are not installed")


class GazeboPoses:
    """The latest poses of the world's models and links, by name, from Gazebo."""

    def __init__(self, world):
        gz_node, self._message_type = gz_bindings()
        self.topic = f'/world/{world}/pose/info'
        self._latest = None
        self._lock = threading.Lock()
        self._node = gz_node()
        if not self._node.subscribe(self._message_type, self.topic, self._on_message):
            raise RuntimeError(f'cannot subscribe to {self.topic}')

    def close(self):
        """Unsubscribes: a gz-transport subscriber left at interpreter exit segfaults."""
        self._node.unsubscribe(self.topic)

    def _on_message(self, message):
        # On a thread of gz-transport's, 60 times a second: the message is only kept.
        with self._lock:
            self._latest = message

    def take(self):
        """The poses of the last message that was not taken yet; empty without one."""
        with self._lock:
            message, self._latest = self._latest, None
        if message is None:
            return {}
        return {pose.name: ((pose.position.x, pose.position.y, pose.position.z),
                            (pose.orientation.x, pose.orientation.y,
                             pose.orientation.z, pose.orientation.w))
                for pose in message.pose}


class ObjectMarkers(Node):

    def __init__(self):
        super().__init__('object_markers')
        world_file = self.declare_parameter('world_file', '').value
        world = self.declare_parameter('world', 'demo_table').value
        names = self.declare_parameter(
            'models', ['red_cube', 'green_cube', 'blue_cube', 'tray']).value
        topic = self.declare_parameter('topic', '/object_markers').value
        self._frame_id = self.declare_parameter('frame_id', 'world').value
        rate = self.declare_parameter('rate', 20.0).value
        self._scene = Scene(load_models(world_file, names))
        self._publisher = self.create_publisher(
            MarkerArray, topic,
            QoSProfile(depth=1, reliability=ReliabilityPolicy.RELIABLE,
                       durability=DurabilityPolicy.TRANSIENT_LOCAL))
        self._poses = GazeboPoses(world)
        self._said_first = False
        self.create_timer(1.0 / rate, self._on_timer)
        self.get_logger().info(f'{self._poses.topic} (Gazebo) -> {topic}: {", ".join(names)}')

    def close(self):
        self._poses.close()

    def _on_timer(self):
        self._scene.update(self._poses.take())
        boxes = self._scene.due(self.get_clock().now().nanoseconds / 1e9)
        if boxes is None:
            if self._scene.awaited:
                self.get_logger().info(
                    f'waiting for {", ".join(self._scene.awaited)} from Gazebo',
                    throttle_duration_sec=10.0)
            return
        if not self._said_first:
            self._said_first = True
            self.get_logger().info(f'{len(boxes)} markers')
        self._publisher.publish(self._message(boxes))

    def _message(self, boxes):
        message = MarkerArray()
        stamp = self.get_clock().now().to_msg()
        counts = {}
        for box, (position, orientation) in boxes:
            marker = Marker()
            marker.header.frame_id = self._frame_id
            marker.header.stamp = stamp
            marker.ns = box.model
            marker.id = counts.get(box.model, 0)
            counts[box.model] = marker.id + 1
            marker.type = Marker.CUBE
            marker.action = Marker.ADD
            pose = marker.pose
            pose.position.x, pose.position.y, pose.position.z = position
            (pose.orientation.x, pose.orientation.y,
             pose.orientation.z, pose.orientation.w) = orientation
            marker.scale.x, marker.scale.y, marker.scale.z = box.size
            marker.color.r, marker.color.g, marker.color.b, marker.color.a = box.rgba
            message.markers.append(marker)
        return message


def main():
    rclpy.init()
    node = ObjectMarkers()
    try:
        rclpy.spin(node)
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    finally:
        node.close()
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == '__main__':
    main()
