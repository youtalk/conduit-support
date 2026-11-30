"""The patrol's steering and its give-way rule, tested without ROS."""

import math

from conduit_demo.patrol import (GiveWay, Lap, MAX_TURN, TB3_SANDBOX_LAP, lap_command, wrap)

LAP = Lap(centre_x=1.0, centre_y=-2.0, radius=2.0, speed=0.3)


def drive(lap, x, y, yaw, seconds, dt=0.1):
    """The poses of a robot that follows lap_command for ``seconds``, as the loopback
    simulator moves it: the command is held for ``dt``."""
    poses = []
    for _ in range(int(seconds / dt)):
        linear, angular = lap_command(lap, x, y, yaw)
        assert 0.0 <= linear <= lap.speed + 1e-12
        assert abs(angular) <= MAX_TURN + 1e-12
        x += linear * math.cos(yaw) * dt
        y += linear * math.sin(yaw) * dt
        yaw = wrap(yaw + angular * dt)
        poses.append((x, y, yaw))
    return poses


def off_lap(lap, pose):
    return math.hypot(pose[0] - lap.centre_x, pose[1] - lap.centre_y) - lap.radius


def test_wrap():
    assert wrap(0.0) == 0.0
    assert abs(wrap(3.0 * math.pi / 2.0) + math.pi / 2.0) <= 1e-12
    assert abs(wrap(-3.0 * math.pi / 2.0) - math.pi / 2.0) <= 1e-12
    assert abs(abs(wrap(5.0 * math.pi)) - math.pi) <= 1e-12


def test_on_the_lap_the_command_is_the_circle():
    # East of the centre and facing north: on the circle, along its tangent.
    linear, angular = lap_command(LAP, LAP.centre_x + LAP.radius, LAP.centre_y, math.pi / 2.0)
    assert abs(linear - LAP.speed) <= 1e-12
    assert abs(angular - LAP.speed / LAP.radius) <= 1e-12


def test_outside_the_lap_it_steers_toward_the_centre():
    _, on_it = lap_command(LAP, LAP.centre_x + LAP.radius, LAP.centre_y, math.pi / 2.0)
    _, outside = lap_command(LAP, LAP.centre_x + LAP.radius + 0.5, LAP.centre_y, math.pi / 2.0)
    _, inside = lap_command(LAP, LAP.centre_x + LAP.radius - 0.5, LAP.centre_y, math.pi / 2.0)
    assert outside > on_it > inside


def test_facing_the_wrong_way_it_turns_on_the_spot():
    linear, angular = lap_command(LAP, LAP.centre_x + LAP.radius, LAP.centre_y, -math.pi / 2.0)
    assert linear == 0.0
    assert abs(angular) == MAX_TURN


def test_at_the_centre_it_has_a_command():
    linear, angular = lap_command(LAP, LAP.centre_x, LAP.centre_y, 0.7)
    assert linear > 0.0
    assert math.isfinite(angular)


def test_it_reaches_the_lap_from_anywhere_and_stays():
    starts = [
        (LAP.centre_x, LAP.centre_y, 0.0),                       # the centre
        (LAP.centre_x + 0.3, LAP.centre_y - 0.4, 2.0),           # inside
        (LAP.centre_x - 3.5, LAP.centre_y + 1.0, -1.0),          # outside
        (LAP.centre_x + LAP.radius, LAP.centre_y, -math.pi / 2.0),  # on it, the wrong way
        (LAP.centre_x, LAP.centre_y + LAP.radius, math.pi / 2.0),   # on it, facing out
    ]
    for start in starts:
        poses = drive(LAP, *start, seconds=120.0)
        settled = poses[len(poses) // 2:]
        assert max(abs(off_lap(LAP, pose)) for pose in settled) <= 0.02, start
        # Counter-clockwise: the bearing from the centre grows.
        (x0, y0, _), (x1, y1, _) = settled[0], settled[1]
        turned = wrap(math.atan2(y1 - LAP.centre_y, x1 - LAP.centre_x)
                      - math.atan2(y0 - LAP.centre_y, x0 - LAP.centre_x))
        assert turned > 0.0, start


def test_a_lap_takes_its_length_over_its_speed():
    lap = TB3_SANDBOX_LAP
    seconds = 2.0 * math.pi * lap.radius / lap.speed
    start = (lap.centre_x + lap.radius, lap.centre_y, math.pi / 2.0)
    poses = drive(lap, *start, seconds=seconds, dt=0.01)
    assert math.hypot(poses[-1][0] - start[0], poses[-1][1] - start[1]) <= 0.05
    half = poses[len(poses) // 2]
    assert math.hypot(half[0] - (lap.centre_x - lap.radius), half[1] - lap.centre_y) <= 0.05


def test_the_demo_lap_starts_at_the_spawn_point():
    # mobile.launch.py places the robot at (-2.0, -0.5), facing +x.
    assert abs(off_lap(TB3_SANDBOX_LAP, (-2.0, -0.5, 0.0))) <= 0.05
    poses = drive(TB3_SANDBOX_LAP, -2.0, -0.5, 0.0, seconds=60.0)
    # tb3_sandbox leaves 0.3 m on each side of the lap. The robot starts facing the
    # pillars, so it cuts 0.12 m inside while it turns onto the lap, and no further.
    assert max(abs(off_lap(TB3_SANDBOX_LAP, pose)) for pose in poses) <= 0.15


def test_give_way_until_the_others_have_been_quiet():
    give_way = GiveWay(idle_s=5.0)
    assert give_way.may_drive(100.0)
    give_way.other_drove(100.0)
    assert not give_way.may_drive(100.0)
    assert not give_way.may_drive(104.9)
    assert give_way.may_drive(105.0)
    give_way.other_drove(104.0)
    assert not give_way.may_drive(105.0)
    assert give_way.may_drive(109.0)
