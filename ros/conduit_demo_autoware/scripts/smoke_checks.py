"""The checks of smoke_autoware.sh, run against a demo that is up: one rclpy node that
does what a person does with Conduit. Prints a line a check; exit 1 at the first that
fails.

  python3 smoke_checks.py [<seconds to wait for the start> [<check>...]]

The checks are start, road_users, lidar, drive, stop and place, in this order; without
names, all.
"""

import math
import sys
import time

from autoware_adapi_v1_msgs.srv import ClearRoute
from autoware_adapi_v1_msgs.msg import OperationModeState, RouteState
from autoware_perception_msgs.msg import PredictedObjects
from autoware_planning_msgs.msg import Trajectory
from autoware_system_msgs.srv import ChangeOperationMode
from geometry_msgs.msg import PoseStamped, PoseWithCovarianceStamped
from nav_msgs.msg import Odometry
import rclpy
from rclpy.qos import DurabilityPolicy, qos_profile_sensor_data, QoSProfile
from sensor_msgs.msg import PointCloud2
from sensor_msgs_py.point_cloud2 import read_points
from std_msgs.msg import String
from visualization_msgs.msg import MarkerArray

# The start of autoware.launch.xml, and a goal 94 m on, as a finger sets it: 0.7 m beside
# the middle of the lane, 9 degrees off its direction, on no height.
START = (3839.6, 73731.4)
GOAL = (3756.67, 73687.36, 0.0, -2.5)
# A place on another road, for the initial pose.
ELSEWHERE = (3800.0, 73761.0, -2.68)
LATCHED = QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL)


class Failed(Exception):
    pass


class Checks:

    def __init__(self, startup_s):
        self.startup_s = startup_s
        self.node = rclpy.create_node('smoke_autoware')
        self.last, self.count = {}, {}
        for name, kind, topic, qos in (
                ('cloud', PointCloud2, '/map/pointcloud_map', LATCHED),
                ('lanes', MarkerArray, '/map/vector_map_marker', LATCHED),
                ('description', String, '/robot_description', LATCHED),
                ('meshes', String, '/conduit/meshes/index', LATCHED),
                ('types', String, '/conduit/types', LATCHED),
                ('mode', OperationModeState, '/api/operation_mode/state', LATCHED),
                ('route', RouteState, '/api/routing/state', LATCHED),
                ('car', Odometry, '/localization/kinematic_state', 1),
                ('objects', PredictedObjects, '/perception/object_recognition/objects', 1),
                ('trajectory', Trajectory, '/planning/trajectory', 1),
                ('lidar', PointCloud2, '/sensing/lidar/concatenated/pointcloud',
                 qos_profile_sensor_data),
                ('obstacles', PointCloud2, '/perception/obstacle_segmentation/pointcloud',
                 qos_profile_sensor_data)):
            self.node.create_subscription(kind, topic, self._keep(name), qos)
        self.goal = self.node.create_publisher(
            PoseStamped, '/planning/mission_planning/goal', 1)
        self.initial = self.node.create_publisher(
            PoseWithCovarianceStamped, '/initialpose', 1)
        self.change_mode = self.node.create_client(
            ChangeOperationMode, '/system/operation_mode/change_operation_mode')
        self.clear_route = self.node.create_client(ClearRoute, '/api/routing/clear_route')

    def _keep(self, name):
        def keep(message):
            self.last[name] = message
            self.count[name] = self.count.get(name, 0) + 1
        return keep

    def until(self, what, condition, seconds):
        deadline = time.monotonic() + seconds
        while not condition():
            if time.monotonic() > deadline:
                raise Failed(f'{what} (waited {seconds:.0f} s)')
            rclpy.spin_once(self.node, timeout_sec=0.05)

    def spin(self, seconds):
        deadline = time.monotonic() + seconds
        while time.monotonic() < deadline:
            rclpy.spin_once(self.node, timeout_sec=0.05)

    def call(self, client, request):
        self.until(f'no service {client.srv_name}', client.service_is_ready, 10.0)
        answer = client.call_async(request)
        self.until(f'{client.srv_name} did not answer', answer.done, 10.0)
        return answer.result().status

    def ask_for(self, mode):
        status = self.call(self.change_mode, ChangeOperationMode.Request(mode=mode))
        if not status.success:
            raise Failed(f'mode {mode} was refused: {status.message}')

    @property
    def speed(self):
        return abs(self.last['car'].twist.twist.linear.x)

    def distance(self, x, y):
        at = self.last['car'].pose.pose.position
        return math.dist((at.x, at.y), (x, y))

    def start(self):
        names = ('car', 'mode', 'cloud', 'lanes', 'description', 'meshes', 'types')
        try:
            self.until('', lambda: all(name in self.last for name in names), self.startup_s)
        except Failed:
            missing = ', '.join(name for name in names if name not in self.last)
            raise Failed(f'no message of {missing} (waited {self.startup_s:.0f} s)')
        if self.distance(*START) > 1.0:
            raise Failed(f'the car starts {self.distance(*START):.1f} m from its place')
        if self.last['mode'].mode != OperationModeState.STOP:
            raise Failed(f'the mode is {self.last["mode"].mode} at the start, not STOP')
        points = self.last['cloud'].width * self.last['cloud'].height
        if points < 1000000:
            raise Failed(f'the point cloud map has {points} points')
        for name, part in (('meshes', '.dae'), ('types', 'autoware_planning_msgs/msg/Path')):
            self.until(f'{name} without {part}', lambda: part in self.last[name].data, 20.0)
        return (f'{points} points, {len(self.last["lanes"].markers)} lane markers, '
                "the car's shape and the types")

    def road_users(self):
        def places():
            return {bytes(user.object_id.uuid): user.kinematics.initial_pose_with_covariance
                    .pose.position for user in self.last['objects'].objects}
        self.until('no road users', lambda: 'objects' in self.last, 10.0)
        before, seen = places(), self.count['objects']
        self.spin(6.0)
        rate, after = (self.count['objects'] - seen) / 6.0, places()
        moved = [math.dist((before[user].x, before[user].y), (at.x, at.y))
                 for user, at in after.items()]
        if len(moved) != 4 or min(moved) < 2.0 or rate < 8.0:
            raise Failed(f'road users at {rate:.1f} Hz moved {moved} m in 6 s')
        return f'{rate:.1f} Hz, moved {min(moved):.0f} to {max(moved):.0f} m in 6 s'

    def lidar(self):
        """The LiDAR sees the street, and the ground filter leaves the lane empty."""
        clouds = ('lidar', 'obstacles')
        self.until('no cloud of the LiDAR, or none without the ground',
                   lambda: all(name in self.last for name in clouds), 20.0)
        before = [self.count[name] for name in clouds]
        self.spin(6.0)
        rates = [(self.count[name] - seen) / 6.0 for name, seen in zip(clouds, before)]
        points = [self.last[name].width * self.last[name].height for name in clouds]
        if min(rates) < 5.0:
            raise Failed(f'the clouds come at {rates[0]:.1f} and {rates[1]:.1f} Hz')
        if points[0] < 30000 or not 5000 < points[1] < points[0] / 2:
            raise Failed(f'{points[0]} points, and {points[1]} without the ground')
        # The lane before the bumper, in the car's frame: the road, and nothing on it.
        ahead = []
        for name in clouds:
            at = read_points(self.last[name], ('x', 'y'))
            ahead.append(int(((at['x'] > 6) & (at['x'] < 20) & (abs(at['y']) < 1)).sum()))
        if ahead[0] < 200 or ahead[1] > ahead[0] / 50:
            raise Failed(f'the lane ahead has {ahead[0]} points, and {ahead[1]} without the ground')
        return (f'{points[0]} points at {rates[0]:.1f} Hz, {points[1]} without the ground; '
                f'the lane ahead {ahead[0]} and {ahead[1]}')

    def drive(self):
        x, y, z, yaw = GOAL
        goal = PoseStamped()
        goal.header.frame_id = 'map'
        goal.header.stamp = self.node.get_clock().now().to_msg()
        goal.pose.position.x, goal.pose.position.y, goal.pose.position.z = x, y, z
        goal.pose.orientation.z, goal.pose.orientation.w = math.sin(yaw / 2), math.cos(yaw / 2)
        self.goal.publish(goal)
        self.until('the goal made no route',
                   lambda: 'route' in self.last and self.last['route'].state == RouteState.SET,
                   15.0)
        self.until('no trajectory', lambda: 'trajectory' in self.last
                   and len(self.last['trajectory'].points) > 10, 15.0)
        self.ask_for(ChangeOperationMode.Request.AUTONOMOUS)
        self.until('the car did not drive 30 m', lambda: self.distance(*START) > 30.0, 40.0)
        speed = self.speed
        refused = self.call(self.clear_route, ClearRoute.Request())
        if refused.success:
            raise Failed('the route was cleared under the moving car')
        return f'{speed:.1f} m/s after 30 m; clearing the route: "{refused.message}"'

    def stop(self):
        self.ask_for(ChangeOperationMode.Request.STOP)
        self.until('the car did not stop', lambda: self.speed < 0.05, 20.0)
        status = self.call(self.clear_route, ClearRoute.Request())
        if not status.success:
            raise Failed(f'the route was not cleared: {status.message}')
        self.until('the route is still set',
                   lambda: self.last['route'].state == RouteState.UNSET, 5.0)
        return f'stands {self.distance(*START):.0f} m from the start, route cleared'

    def place(self):
        x, y, yaw = ELSEWHERE
        pose = PoseWithCovarianceStamped()
        pose.header.frame_id = 'map'
        pose.header.stamp = self.node.get_clock().now().to_msg()
        pose.pose.pose.position.x, pose.pose.pose.position.y = x, y
        pose.pose.pose.orientation.z = math.sin(yaw / 2)
        pose.pose.pose.orientation.w = math.cos(yaw / 2)
        self.initial.publish(pose)
        self.until('the car did not go to the initial pose',
                   lambda: self.distance(x, y) < 1.0, 15.0)
        height = self.last['car'].pose.pose.position.z
        if not 18.0 < height < 21.0:
            raise Failed(f'the car stands at z {height:.1f}, not on the ground')
        return f'on the ground at z {height:.1f}'


def main():
    rclpy.init()
    checks = Checks(float(sys.argv[1]) if len(sys.argv) > 1 else 120.0)
    names = sys.argv[2:] or ('start', 'road_users', 'lidar', 'drive', 'stop', 'place')
    try:
        for check in (getattr(checks, name) for name in names):
            began = time.monotonic()
            try:
                found = check()
            except Failed as failure:
                print(f'{check.__name__}: {failure}', flush=True)
                return 1
            print(f'{check.__name__}: {found} ({time.monotonic() - began:.0f} s)', flush=True)
        return 0
    finally:
        # A Zenoh session that is still open as the interpreter ends can crash it.
        checks.node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    sys.exit(main())
