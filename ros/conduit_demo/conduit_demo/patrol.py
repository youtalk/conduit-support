"""patrol: the demo's mobile robot drives laps by itself while nobody else drives it.

A robot that stands still shows a still camera picture, and a still picture does not show
that it is live. With the launch argument ``patrol:=true`` this node drives the robot
around the pillars of tb3_sandbox, on a circle in the map frame (``Lap``), so the map
camera, the scan and the pose keep changing.

It gives way to everyone else and drives only the demo's own simulator:

- While ``/joy`` carries messages (Conduit's drive view sends Joy at 50 Hz while it is
  open, held or not) or Nav2 sends velocities on ``/cmd_vel_nav`` (a goal from the map),
  it stops, and it starts again ``idle_s`` after the last of them (``GiveWay``).
- It commands a velocity on ``/cmd_vel`` only while that topic has exactly one
  subscription, the loopback simulator's. A second subscriber may be a real robot that
  came up on the same graph, so the patrol stops for as long as there is one
  (``ros2 topic echo /cmd_vel`` pauses it too).

Every stop is one zero command, because the simulator keeps the last command for a while.

``lap_command`` steers from the pose (TF ``map`` -> ``base_link``), so the robot finds the
lap again from wherever it was left. The loopback simulator has no collisions: on the way
back the robot goes through a pillar that stands in between, as it does under a stick.

``Lap``, ``lap_command`` and ``GiveWay`` are pure; the node is in ``main``.
"""

from dataclasses import dataclass
import math


@dataclass(frozen=True)
class Lap:
    """A circle in the map frame, driven counter-clockwise at ``speed`` m/s."""

    centre_x: float
    centre_y: float
    radius: float
    speed: float


# Around tb3_sandbox's nine pillars and inside its walls: at least 0.3 m from both, and
# through the robot's starting point (mobile.launch.py: -2.0, -0.5), 44 s a lap.
TB3_SANDBOX_LAP = Lap(centre_x=0.0, centre_y=0.0, radius=2.05, speed=0.3)

APPROACH_GAIN = 2.0  # rad of lean toward the lap per metre off it, before the arctangent
TURN_GAIN = 2.0      # rad/s of turn per rad of course error
MAX_TURN = 1.0       # rad/s, teleop_twist_joy's turn at full stick


def wrap(angle):
    """``angle`` in (-pi, pi]."""
    return math.atan2(math.sin(angle), math.cos(angle))


def lap_command(lap, x, y, yaw):
    """(linear m/s, angular rad/s) that takes a robot at (x, y, yaw) onto ``lap`` and around it.

    On the circle the course is the tangent. Off it the course leans toward the circle, up
    to straight at it from far away. The robot turns toward the course and moves only as
    far as it already faces it, so it turns on the spot when it faces the wrong way.
    """
    dx, dy = x - lap.centre_x, y - lap.centre_y
    distance = math.hypot(dx, dy)
    # At the centre every direction leads to the circle: straight ahead.
    bearing = math.atan2(dy, dx) if distance > 1e-6 else yaw
    course = bearing + math.pi / 2.0 + math.atan(APPROACH_GAIN * (distance - lap.radius))
    error = wrap(course - yaw)
    linear = lap.speed * max(0.0, math.cos(error))
    angular = linear / lap.radius + TURN_GAIN * error
    return linear, max(-MAX_TURN, min(MAX_TURN, angular))


class GiveWay:
    """Whether the patrol may drive: not while someone else does, nor for ``idle_s`` after."""

    def __init__(self, idle_s):
        self._idle_s = idle_s
        self._last_other = None

    def other_drove(self, now):
        self._last_other = now

    def may_drive(self, now):
        return self._last_other is None or now - self._last_other >= self._idle_s


def main():
    import time

    from geometry_msgs.msg import Twist, TwistStamped
    import rclpy
    from rclpy.clock import Clock, ClockType
    from rclpy.duration import Duration
    from rclpy.executors import ExternalShutdownException
    from rclpy.node import Node
    from rclpy.qos import qos_profile_sensor_data
    from rclpy.time import Time
    from sensor_msgs.msg import Joy
    from tf2_ros import Buffer, TransformException, TransformListener

    class Patrol(Node):

        def __init__(self):
            super().__init__('patrol')
            default = TB3_SANDBOX_LAP
            self._lap = Lap(
                centre_x=float(self.declare_parameter('centre_x', default.centre_x).value),
                centre_y=float(self.declare_parameter('centre_y', default.centre_y).value),
                radius=float(self.declare_parameter('radius', default.radius).value),
                speed=float(self.declare_parameter('speed', default.speed).value))
            # Nav2's cmd_vel type: TwistStamped from Kilted on, Twist before.
            self._stamped = bool(self.declare_parameter('stamped', True).value)
            rate_hz = float(self.declare_parameter('rate_hz', 10.0).value)
            self._give_way = GiveWay(float(self.declare_parameter('idle_s', 5.0).value))
            self._driving = False
            self._subscribers = None
            # Wall time whatever use_sim_time says: stamps and the timer ignore /clock.
            self._clock = Clock(clock_type=ClockType.SYSTEM_TIME)
            self._tf_buffer = Buffer()
            self._tf_listener = TransformListener(self._tf_buffer, self)
            twist_type = TwistStamped if self._stamped else Twist
            self._pub = self.create_publisher(twist_type, '/cmd_vel', 10)
            self.create_subscription(Joy, '/joy', self._on_other, qos_profile_sensor_data)
            self.create_subscription(
                twist_type, '/cmd_vel_nav', self._on_other, qos_profile_sensor_data)
            self.create_timer(1.0 / rate_hz, self._tick, clock=self._clock)

        def _on_other(self, _msg):
            self._give_way.other_drove(time.monotonic())

        def _pose(self):
            try:
                tf = self._tf_buffer.lookup_transform(
                    'map', 'base_link', Time(), timeout=Duration(seconds=0.0))
            except TransformException:
                return None
            t, q = tf.transform.translation, tf.transform.rotation
            yaw = math.atan2(
                2.0 * (q.w * q.z + q.x * q.y), 1.0 - 2.0 * (q.y * q.y + q.z * q.z))
            return t.x, t.y, yaw

        def _publish(self, linear, angular):
            if self._stamped:
                msg = TwistStamped()
                msg.header.stamp = self._clock.now().to_msg()
                msg.header.frame_id = 'base_link'
                twist = msg.twist
            else:
                msg = Twist()
                twist = msg
            twist.linear.x = float(linear)
            twist.angular.z = float(angular)
            self._pub.publish(msg)

        def _only_the_simulator_listens(self):
            subscribers = self._pub.get_subscription_count()
            if subscribers != self._subscribers:
                self._subscribers = subscribers
                if subscribers > 1:
                    self.get_logger().warning(
                        f'/cmd_vel has {subscribers} subscribers: the patrol drives only '
                        'the demo\'s simulator, so it stops while there is another one')
                elif subscribers == 1:
                    self.get_logger().info('/cmd_vel has the simulator alone: patrolling')
            return subscribers == 1

        def _stop(self):
            if self._driving:
                # The simulator keeps the last command for a while: stop at once.
                self._publish(0.0, 0.0)
                self._driving = False

        def _tick(self):
            pose = self._pose()
            if (not self._only_the_simulator_listens()
                    or not self._give_way.may_drive(time.monotonic()) or pose is None):
                self._stop()
                return
            self._publish(*lap_command(self._lap, *pose))
            self._driving = True

    rclpy.init()
    node = Patrol()
    try:
        rclpy.spin(node)
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    finally:
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == '__main__':
    main()
