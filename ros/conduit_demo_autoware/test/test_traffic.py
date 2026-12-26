"""The road users' motion, tested without ROS."""

import math

from conduit_demo_autoware.traffic import GIVES_WAY_S, Body, Loop, RoadUser, step_all
import pytest

STEP_S = 0.1


def square(size, at=(0.0, 0.0)):
    x, y = at
    corners = [(x, y), (x + size, y), (x + size, y + size), (x, y + size)]
    return Loop([[(*a, 1.0), (*b, 1.0)] for a, b in zip(corners, corners[1:] + corners[:1])])


def car(loop, name='car', start=0.0, speed=5.0):
    return RoadUser(name, 'CAR', (4.0, 1.8, 1.5), speed, loop, start)


def drive(users, seconds, blocker=()):
    for _ in range(round(seconds / STEP_S)):
        step_all(users, STEP_S, blocker)


def test_a_loop_has_no_end():
    loop = square(10.0)
    assert loop.length == pytest.approx(40.0)
    assert loop.point(5.0) == pytest.approx((5.0, 0.0, 1.0))
    assert loop.point(45.0) == pytest.approx(loop.point(5.0))
    assert loop.point(-5.0) == pytest.approx((0.0, 5.0, 1.0))
    assert loop.heading(5.0, 1.0) == pytest.approx(0.0)
    assert loop.heading(15.0, 1.0) == pytest.approx(math.pi / 2.0)


def test_a_road_user_keeps_its_speed_and_says_where_it_will_be():
    user = car(square(100.0))
    drive([user], 10.0)
    assert user.speed == 5.0
    x, y, z, heading = user.pose()
    ahead = user.pose(2.0)
    assert (y, z, heading) == pytest.approx((0.0, 1.0, 0.0))
    assert ahead[0] - x == pytest.approx(10.0)


def test_it_stops_behind_the_car_and_goes_on_when_the_car_is_gone():
    user = car(square(100.0))
    drive([user], 20.0, [Body(50.0, 0.0, 0.0, 3.8, 1.1, 0.95)])
    assert user.speed == 0.0
    # Its front is behind the car's rear at x 48.9, and not far.
    assert 1.0 < 48.9 - (user.pose()[0] + 2.0) < 4.0
    drive([user], 5.0)
    assert user.speed == 5.0


def test_a_car_on_the_next_lane_stops_nobody():
    user = car(square(100.0))
    drive([user], 20.0, [Body(50.0, 3.0, math.pi, 3.8, 1.1, 0.95)])
    assert user.pose()[0] > 60.0


def test_where_ways_cross_the_later_one_gives_way():
    # Both reach the crossing at (50, 0) at the same time without the other.
    first = car(square(100.0), 'first')
    second = car(Loop([[(50.0, -50.0, 0.0), (50.0, 50.0, 0.0)],
                       [(50.0, 50.0, 0.0), (150.0, 0.0, 0.0), (50.0, -50.0, 0.0)]]), 'second')
    closest, slowest_first, slowest_second = 100.0, 5.0, 5.0
    for step in range(200):
        step_all([first, second], STEP_S)
        closest = min(closest, math.dist(first.pose()[:2], second.pose()[:2]))
        if step > 50:
            slowest_first = min(slowest_first, first.speed)
            slowest_second = min(slowest_second, second.speed)
    assert slowest_first == 5.0
    assert slowest_second == 0.0
    assert closest > 2.9
    assert second.pose()[1] > 0.0


def test_a_road_user_gives_way_to_the_car_that_is_coming():
    user = car(square(100.0), start=45.0)
    # The car comes from the side at 5 m/s, now 12 m before the way of the road user.
    coming = [Body(50.0, -12.0 + 5.0 * ahead_s, math.pi / 2.0, 3.8, 1.1, 0.95)
              for ahead_s in (0.0, *GIVES_WAY_S)]
    step_all([user], STEP_S, coming)
    assert user.speed == 0.0
