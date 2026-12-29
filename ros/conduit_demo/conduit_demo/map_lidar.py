"""map_lidar: a 3D LiDAR for a robot that has none.

Casts rays into the occupancy map from the sensor's pose (TF ``map`` -> ``base_scan``)
and publishes each turn as ``/points`` (``sensor_msgs/msg/PointCloud2``): sixteen rings
between -15 and +15 degrees, 720 points a ring, ten times a second, in the frame
``base_scan``, with the fields x, y, z and intensity. The cloud is laid out as the LiDAR
scans (height 16, width 720), and a beam with no return within 8 m is NaN. Walls stand
one metre high. A cloud carries the stamp of the pose it was cast from. Publishes nothing
until both the map and the pose exist. While nothing subscribes it casts no rays and reads
no TF.
"""

from array import array
import math

from nav_msgs.msg import OccupancyGrid
import numpy as np
import rclpy
from rclpy.clock import Clock, ClockType
from rclpy.duration import Duration
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from rclpy.qos import DurabilityPolicy, QoSProfile, ReliabilityPolicy, qos_profile_sensor_data
from rclpy.time import Time
from sensor_msgs.msg import PointCloud2, PointField
from tf2_ros import Buffer, TransformException, TransformListener

from conduit_demo.lidar import FIELDS, POINT_STEP, Lidar, cloud_bytes, scan
from conduit_demo.raycast import GridView, Pose2D


class MapLidar(Node):

    def __init__(self):
        super().__init__('map_lidar')
        rate_hz = self.declare_parameter('rate_hz', 10.0).value
        self._frame_id = self.declare_parameter('frame_id', 'base_scan').value
        self._lidar = Lidar(
            rings=int(self.declare_parameter('rings', 16).value),
            points=int(self.declare_parameter('points_per_ring', 720).value),
            elevation_min_deg=self.declare_parameter('elevation_min_deg', -15.0).value,
            elevation_max_deg=self.declare_parameter('elevation_max_deg', 15.0).value,
            max_range=self.declare_parameter('max_range', 8.0).value,
            wall_height=self.declare_parameter('wall_height', 1.0).value)
        self._fields = [
            PointField(name=name, offset=4 * index, datatype=PointField.FLOAT32, count=1)
            for index, name in enumerate(FIELDS)]
        self._grid = None
        # Wall time whatever use_sim_time says: stamps and the timer ignore /clock.
        self._clock = Clock(clock_type=ClockType.SYSTEM_TIME)
        # Both are there only while something reads the cloud (_follow_reader).
        self._tf_buffer = None
        self._tf_listener = None
        map_qos = QoSProfile(
            depth=1, reliability=ReliabilityPolicy.RELIABLE,
            durability=DurabilityPolicy.TRANSIENT_LOCAL)
        self.create_subscription(OccupancyGrid, '/map', self._on_map, map_qos)
        # The sensor QoS of a LiDAR driver: best effort, so a slow reader loses clouds
        # instead of holding the publisher up.
        self._pub = self.create_publisher(PointCloud2, '/points', qos_profile_sensor_data)
        self.create_timer(1.0 / rate_hz, self._tick, clock=self._clock)

    def _on_map(self, msg):
        info = msg.info
        # Converted once: the caster reads the cells as an array on every turn.
        self._grid = GridView(
            info.width, info.height, info.resolution,
            info.origin.position.x, info.origin.position.y,
            np.asarray(msg.data, dtype=np.int16))

    def _follow_reader(self):
        """Listens to TF exactly while the cloud has a subscriber, and says whether it has.

        The loopback simulator sends two hundred transform messages a second, and taking
        them costs a Python node about as much as casting the rays. A new reader gets a new
        buffer, so its first cloud is not cast from the pose the last reader left at.
        """
        read = self._pub.get_subscription_count() > 0
        if read and self._tf_listener is None:
            self._tf_buffer = Buffer()
            self._tf_listener = TransformListener(self._tf_buffer, self)
        elif not read and self._tf_listener is not None:
            self._tf_listener.unregister()
            self._tf_listener = self._tf_buffer = None
        return read

    def _tick(self):
        if not self._follow_reader() or self._grid is None:
            return
        try:
            tf = self._tf_buffer.lookup_transform(
                'map', self._frame_id, Time(), timeout=Duration(seconds=0.0))
        except TransformException:
            return
        t, q = tf.transform.translation, tf.transform.rotation
        yaw = math.atan2(2.0 * (q.w * q.z + q.x * q.y), 1.0 - 2.0 * (q.y * q.y + q.z * q.z))
        # The sensor's height above the map's floor is its z in the map.
        points = scan(self._grid, Pose2D(t.x, t.y, yaw), max(t.z, 0.0), self._lidar)
        msg = PointCloud2()
        # The cloud is as old as the pose it was cast from, so a reader that places it
        # with the transform of its stamp gets that very pose. Transforms that are all
        # static have no time.
        msg.header.stamp = tf.header.stamp
        if msg.header.stamp.sec == 0 and msg.header.stamp.nanosec == 0:
            msg.header.stamp = self._clock.now().to_msg()
        msg.header.frame_id = self._frame_id
        msg.height, msg.width = points.shape[:2]
        msg.fields = self._fields
        msg.is_bigendian = False
        msg.point_step = POINT_STEP
        msg.row_step = POINT_STEP * msg.width
        # As an array: the message takes it as it is, where bytes are checked one by one.
        msg.data = array('B', cloud_bytes(points))
        msg.is_dense = False  # a beam with no return is NaN
        self._pub.publish(msg)


def main():
    rclpy.init()
    node = MapLidar()
    try:
        rclpy.spin(node)
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    except Exception:
        # Ctrl-C shuts the context down from another thread. Where that falls between two
        # waits, the executor of ROS 2 Lyrical fails to make its next wait set (an RCLError)
        # before it raises one of the two above. With the context gone that is the same end.
        if rclpy.ok():
            raise
    finally:
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == '__main__':
    main()
