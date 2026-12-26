"""start: put the car on the road and bring Autoware to its first state.

The planning simulator publishes no odometry and no `map` -> `base_link` until it has a
pose, and Autoware's command gate publishes no operation mode until somebody asks for one.
This node publishes the pose of its `x`, `y`, `z` and `yaw` parameters on /initialpose, as
a person does with RViz or Conduit, once a second until /localization/kinematic_state
arrives. (Autoware puts a pose on the ground of the point cloud map, but takes `z` as it
is while it still loads the map.) Then it asks for the mode STOP and exits, so it never
moves the car afterwards. While the car has no place it says every 20 seconds what is missing.
"""

from conduit_demo.initial_pose import yaw_to_quaternion

# Seconds between two warnings that the car has no place. A start takes 4 to 10 seconds.
WARN_EVERY = 20


def main():
    from autoware_system_msgs.srv import ChangeOperationMode
    from geometry_msgs.msg import PoseWithCovarianceStamped
    from nav_msgs.msg import Odometry
    import rclpy
    from rclpy.executors import ExternalShutdownException
    from rclpy.node import Node

    class Start(Node):

        def __init__(self):
            super().__init__('start')
            self._x = float(self.declare_parameter('x', 0.0).value)
            self._y = float(self.declare_parameter('y', 0.0).value)
            self._z = float(self.declare_parameter('z', 0.0).value)
            self._yaw = float(self.declare_parameter('yaw', 0.0).value)
            self.placed = False
            self._ticks = 0
            self._pub = self.create_publisher(PoseWithCovarianceStamped, '/initialpose', 1)
            self.create_subscription(
                Odometry, '/localization/kinematic_state', self._on_odometry, 1)
            self.mode = self.create_client(
                ChangeOperationMode, '/system/operation_mode/change_operation_mode')
            self.create_timer(1.0, self._tick)

        def _on_odometry(self, _msg):
            self.placed = True

        def _tick(self):
            if self.placed:
                return
            msg = PoseWithCovarianceStamped()
            msg.header.stamp = self.get_clock().now().to_msg()
            msg.header.frame_id = 'map'
            msg.pose.pose.position.x = self._x
            msg.pose.pose.position.y = self._y
            msg.pose.pose.position.z = self._z
            msg.pose.pose.orientation.z, msg.pose.pose.orientation.w = yaw_to_quaternion(
                self._yaw)
            self._pub.publish(msg)
            self._ticks += 1
            if self._ticks % WARN_EVERY == 0:
                self.get_logger().warning(
                    f'the car has no place on the road after {self._ticks} s '
                    f'(readers of /initialpose: {self._pub.get_subscription_count()}, '
                    f'of /initialpose3d: {self.count_subscribers("/initialpose3d")}). '
                    'If this stays, stop the demo and start it again')

    rclpy.init()
    node = Start()
    try:
        while rclpy.ok() and not (node.placed and node.mode.service_is_ready()):
            rclpy.spin_once(node, timeout_sec=0.5)
        answer = node.mode.call_async(
            ChangeOperationMode.Request(mode=ChangeOperationMode.Request.STOP))
        rclpy.spin_until_future_complete(node, answer)
        node.get_logger().info('the car is on the road and takes a goal')
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    finally:
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == '__main__':
    main()
