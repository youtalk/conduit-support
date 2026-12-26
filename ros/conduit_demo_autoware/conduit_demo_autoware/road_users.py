"""road_users: four road users that go round the sample map, in the place of perception.

The planning simulator moves the car and has no sensors, so nothing perceives and the
planner would wait for ever. This node publishes what it waits for:

- /perception/object_recognition/objects (autoware_perception_msgs/PredictedObjects,
  10 Hz): the road users of config/road_users.yaml with their size, class, speed and the
  way of their next five seconds. They follow lanes of the map and give way to the car
  (conduit_demo_autoware.traffic), and the car's planner stops behind them.
- /perception/obstacle_segmentation/pointcloud (sensor_msgs/PointCloud2, 10 Hz): the
  points of obstacles that are no road user, always none.

Parameters: `map` (the directory of the map) and `road_users` (the YAML file).
"""

import math
import os
import uuid

import yaml

from conduit_demo_autoware.lanes import read_lanes
from conduit_demo_autoware.traffic import GIVES_WAY_S, Body, Loop, RoadUser, step_all

RATE_HZ = 10.0
# The way ahead: PREDICTED points, PREDICTED_STEP_S apart.
PREDICTED = 11
PREDICTED_STEP_S = 0.5

# The sample vehicle from its rear axle, where its pose is
# (autoware_sample_vehicle_description, config/vehicle_info.param.yaml).
CAR_FRONT = 3.79
CAR_REAR = 1.1
CAR_HALF_WIDTH = 0.95


def load_road_users(map_directory, config_file):
    """The road users of a config file, on the lanes of a map."""
    with open(config_file, encoding='utf-8') as config:
        entries = yaml.safe_load(config)['road_users']
    lanes = read_lanes(os.path.join(map_directory, 'lanelet2_map.osm'),
                       {lane for entry in entries for lane in entry['lanes']})
    return [RoadUser(entry['name'], entry['label'], entry['size'], entry['speed'],
                     Loop([lanes[lane] for lane in entry['lanes']]), entry['start'])
            for entry in entries]


def main():
    from autoware_perception_msgs.msg import (ObjectClassification, PredictedObject,
                                              PredictedObjects, PredictedPath, Shape)
    from builtin_interfaces.msg import Duration
    from geometry_msgs.msg import Pose
    from nav_msgs.msg import Odometry
    import rclpy
    from rclpy.executors import ExternalShutdownException
    from rclpy.node import Node
    from rclpy.qos import qos_profile_sensor_data
    from sensor_msgs.msg import PointCloud2, PointField

    def ros_pose(x, y, z, heading):
        pose = Pose()
        pose.position.x, pose.position.y, pose.position.z = x, y, z
        pose.orientation.z = math.sin(heading / 2.0)
        pose.orientation.w = math.cos(heading / 2.0)
        return pose

    class RoadUsers(Node):

        def __init__(self):
            super().__init__('road_users')
            self._users = load_road_users(self.declare_parameter('map', '').value,
                                          self.declare_parameter('road_users', '').value)
            self._car = ()
            self._objects = self.create_publisher(
                PredictedObjects, '/perception/object_recognition/objects', 1)
            self._points = self.create_publisher(
                PointCloud2, '/perception/obstacle_segmentation/pointcloud',
                qos_profile_sensor_data)
            self.create_subscription(
                Odometry, '/localization/kinematic_state', self._on_car, 1)
            self._stepped = self.get_clock().now()
            self.create_timer(1.0 / RATE_HZ, self._tick)
            self.get_logger().info(
                'on the road: ' + ', '.join(user.name for user in self._users))

        def _on_car(self, msg):
            pose, speed = msg.pose.pose, msg.twist.twist.linear.x
            heading = 2.0 * math.atan2(pose.orientation.z, pose.orientation.w)
            self._car = [
                Body(pose.position.x + speed * ahead_s * math.cos(heading),
                     pose.position.y + speed * ahead_s * math.sin(heading),
                     heading, CAR_FRONT, CAR_REAR, CAR_HALF_WIDTH)
                for ahead_s in (0.0, *GIVES_WAY_S)]

        def _tick(self):
            now = self.get_clock().now()
            # A computer that slept or hangs moves nobody by more than one second.
            seconds = min(1.0, max(0.0, (now - self._stepped).nanoseconds / 1e9))
            self._stepped = now
            step_all(self._users, seconds, self._car)
            objects = PredictedObjects()
            objects.header.stamp = now.to_msg()
            objects.header.frame_id = 'map'
            objects.objects = [self._object(user) for user in self._users]
            self._objects.publish(objects)
            points = PointCloud2(height=1, point_step=12, is_dense=True)
            points.header.stamp = now.to_msg()
            points.header.frame_id = 'base_link'
            points.fields = [
                PointField(name=name, offset=4 * index, datatype=PointField.FLOAT32, count=1)
                for index, name in enumerate('xyz')]
            self._points.publish(points)

        def _object(self, user):
            def body(ahead_s):
                x, y, z, heading = user.pose(ahead_s)
                return ros_pose(x, y, z + user.height / 2.0, heading)

            message = PredictedObject()
            message.object_id.uuid = list(uuid.uuid5(uuid.NAMESPACE_URL, user.name).bytes)
            message.existence_probability = 1.0
            message.classification = [ObjectClassification(
                label=getattr(ObjectClassification, user.label), probability=1.0)]
            message.kinematics.initial_pose_with_covariance.pose = body(0.0)
            message.kinematics.initial_twist_with_covariance.twist.linear.x = user.speed
            message.kinematics.predicted_paths = [PredictedPath(
                path=[body(step * PREDICTED_STEP_S) for step in range(PREDICTED)],
                time_step=Duration(nanosec=int(PREDICTED_STEP_S * 1e9)), confidence=1.0)]
            message.shape.type = Shape.BOUNDING_BOX
            message.shape.dimensions.x = user.length
            message.shape.dimensions.y = user.width
            message.shape.dimensions.z = user.height
            return message

    rclpy.init()
    node = RoadUsers()
    try:
        rclpy.spin(node)
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    finally:
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == '__main__':
    main()
