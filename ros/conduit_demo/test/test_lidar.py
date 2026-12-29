"""The 3D LiDAR's cloud of an occupancy grid, tested without ROS."""

import math

import numpy as np

from conduit_demo.lidar import (FIELDS, FLOOR_INTENSITY, POINT_STEP, WALL_INTENSITY, Lidar,
                                cloud_bytes, scan)
from conduit_demo.raycast import GridView, Pose2D

HEIGHT = 0.2  # the sensor above the floor, metres
AHEAD = 360   # the point at azimuth 0 of a ring of 720
RIGHT = 180   # the point at azimuth -pi / 2


def make_grid(wall_x=1.5, width=20, height=20):
    """Cells of 0.1 m, with a wall column at ``wall_x`` metres (or none)."""
    data = [0] * (width * height)
    if wall_x is not None:
        col = int(wall_x / 0.1)
        for row in range(height):
            data[row * width + col] = 100
    return GridView(width, height, 0.1, 0.0, 0.0, data)


def ring_of(lidar, elevation_deg):
    """The index of the ring at ``elevation_deg``."""
    return int(np.argmin(np.abs(np.degrees(lidar.elevations()) - elevation_deg)))


def test_sixteen_rings_of_720_points_two_degrees_apart():
    lidar = Lidar()
    elevations = np.degrees(lidar.elevations())
    assert len(elevations) == 16
    assert math.isclose(elevations[0], -15.0) and math.isclose(elevations[-1], 15.0)
    assert np.allclose(np.diff(elevations), 2.0)
    azimuths = lidar.azimuths()
    assert len(azimuths) == 720
    assert math.isclose(azimuths[0], -math.pi) and abs(azimuths[AHEAD]) < 1e-12
    assert azimuths[-1] < math.pi


def test_the_cloud_is_one_row_a_ring():
    points = scan(make_grid(), Pose2D(0.5, 1.0, 0.0), HEIGHT)
    assert points.shape == (16, 720, 4)
    assert points.dtype == np.float32


def test_a_beam_meets_the_wall_ahead():
    lidar = Lidar()
    points = scan(make_grid(), Pose2D(0.5, 1.0, 0.0), HEIGHT, lidar)
    x, y, z, intensity = points[ring_of(lidar, 1.0), AHEAD]
    assert abs(x - 1.0) <= 0.1
    assert abs(y) <= 1e-6
    assert math.isclose(z, x * math.tan(math.radians(1.0)), rel_tol=1e-5)
    assert intensity > FLOOR_INTENSITY


def test_a_beam_that_looks_down_meets_the_floor_before_the_wall():
    lidar = Lidar()
    points = scan(make_grid(), Pose2D(0.5, 1.0, 0.0), HEIGHT, lidar)
    x, y, z, intensity = points[ring_of(lidar, -15.0), AHEAD]
    assert math.isclose(x, HEIGHT / math.tan(math.radians(15.0)), rel_tol=1e-5)
    assert abs(y) <= 1e-6
    assert math.isclose(z, -HEIGHT, rel_tol=1e-5)
    assert 0.0 < intensity <= FLOOR_INTENSITY


def test_a_beam_that_looks_down_meets_a_wall_that_is_nearer_than_the_floor():
    # At -5 degrees the floor is 2.3 m away and the wall 1 m: the beam is 0.11 m up there.
    lidar = Lidar()
    points = scan(make_grid(), Pose2D(0.5, 1.0, 0.0), HEIGHT, lidar)
    x, _, z, intensity = points[ring_of(lidar, -5.0), AHEAD]
    assert abs(x - 1.0) <= 0.1
    assert -HEIGHT < z < 0.0
    assert intensity > FLOOR_INTENSITY


def test_a_wall_returns_more_than_the_floor_and_less_from_afar():
    lidar = Lidar()
    near = scan(make_grid(), Pose2D(1.0, 1.0, 0.0), HEIGHT, lidar)[ring_of(lidar, 1.0), AHEAD]
    far = scan(make_grid(), Pose2D(0.2, 1.0, 0.0), HEIGHT, lidar)[ring_of(lidar, 1.0), AHEAD]
    assert FLOOR_INTENSITY < far[3] < near[3] <= WALL_INTENSITY


def test_a_beam_over_the_wall_has_no_return():
    # The wall is 1 m away: at +15 degrees the beam is 0.47 m up there, at +1 degree 0.22 m.
    lidar = Lidar(wall_height=0.3)
    points = scan(make_grid(), Pose2D(0.5, 1.0, 0.0), HEIGHT, lidar)
    over = points[ring_of(lidar, 15.0), AHEAD]
    assert np.all(np.isnan(over[:3]))
    assert over[3] == 0.0
    assert not np.any(np.isnan(points[ring_of(lidar, 1.0), AHEAD]))


def test_walls_are_one_metre_high():
    # 3.4 m from the wall a beam at +15 degrees is 1.11 m up there, one at +13 degrees 0.98 m.
    lidar = Lidar()
    grid = make_grid(wall_x=3.9, width=40, height=4)
    points = scan(grid, Pose2D(0.5, 0.2, 0.0), HEIGHT, lidar)
    assert np.all(np.isnan(points[ring_of(lidar, 15.0), AHEAD, :3]))
    top = points[ring_of(lidar, 13.0), AHEAD]
    assert abs(top[0] - 3.4) <= 0.1
    assert HEIGHT + top[2] <= 1.0


def test_the_map_ends_at_its_edge():
    # No wall: ahead the map ends 1.5 m away. The floor is there up to the edge only.
    lidar = Lidar()
    points = scan(make_grid(wall_x=None), Pose2D(0.5, 1.0, 0.0), HEIGHT, lidar)
    assert np.all(np.isnan(points[ring_of(lidar, 1.0), AHEAD, :3]))
    assert np.all(np.isnan(points[ring_of(lidar, -5.0), AHEAD, :3]))  # floor at 2.3 m
    assert math.isclose(points[ring_of(lidar, -15.0), AHEAD, 2], -HEIGHT, rel_tol=1e-5)


def test_a_sensor_out_of_the_map_sees_nothing():
    points = scan(make_grid(), Pose2D(-5.0, -5.0, 0.0), HEIGHT)
    assert np.all(np.isnan(points[..., :3]))
    assert np.all(points[..., 3] == 0.0)


def test_nothing_returns_from_beyond_the_range_limit():
    grid = make_grid(wall_x=9.0, width=100, height=4)
    pose = Pose2D(0.5, 0.2, 0.0)
    near = Lidar(max_range=5.0)
    assert np.all(np.isnan(scan(grid, pose, HEIGHT, near)[ring_of(near, 1.0), AHEAD, :3]))
    far = Lidar(max_range=12.0)
    assert abs(scan(grid, pose, HEIGHT, far)[ring_of(far, 1.0), AHEAD, 0] - 8.5) <= 0.1


def test_the_range_limit_is_the_length_of_the_beam():
    # At -15 degrees the floor is 0.746 m away along the floor and 0.773 m along the beam.
    pose = Pose2D(0.5, 1.0, 0.0)
    short = Lidar(max_range=0.76)
    assert np.all(np.isnan(scan(make_grid(), pose, HEIGHT, short)[0, AHEAD, :3]))
    enough = Lidar(max_range=0.78)
    assert not np.any(np.isnan(scan(make_grid(), pose, HEIGHT, enough)[0, AHEAD]))


def test_the_points_are_in_the_sensors_frame():
    # Turned left by a quarter, the sensor has the wall on its right.
    lidar = Lidar()
    points = scan(make_grid(), Pose2D(0.5, 1.0, math.pi / 2.0), HEIGHT, lidar)
    x, y, _, _ = points[ring_of(lidar, 1.0), RIGHT]
    assert abs(x) <= 1e-6
    assert abs(y + 1.0) <= 0.1


def test_every_return_lies_on_its_beam():
    lidar = Lidar()
    points = scan(make_grid(), Pose2D(0.7, 1.1, 0.4), HEIGHT, lidar)
    valid = ~np.isnan(points[..., 0])
    assert valid.any() and not valid.all()
    flat = np.hypot(points[..., 0], points[..., 1])
    elevation = np.arctan2(points[..., 2], flat)
    azimuth = np.arctan2(points[..., 1], points[..., 0])
    expected_elevation = np.broadcast_to(lidar.elevations()[:, None], valid.shape)
    expected_azimuth = np.broadcast_to(lidar.azimuths()[None, :], valid.shape)
    assert np.allclose(elevation[valid], expected_elevation[valid], atol=1e-5)
    turn = np.angle(np.exp(1j * (azimuth[valid] - expected_azimuth[valid])))
    assert np.allclose(turn, 0.0, atol=1e-5)
    # No return is below the floor, above the walls or beyond the range limit.
    assert np.all(points[..., 2][valid] >= -HEIGHT - 1e-5)
    assert np.all(points[..., 2][valid] <= lidar.wall_height - HEIGHT + 1e-5)
    assert np.all(np.hypot(flat, points[..., 2])[valid] <= lidar.max_range + 1e-5)


def test_a_beam_without_a_return_is_nan_with_no_intensity():
    points = scan(make_grid(), Pose2D(0.7, 1.1, 0.4), HEIGHT)
    missing = np.isnan(points[..., 0])
    assert np.array_equal(missing, np.isnan(points[..., 1]))
    assert np.array_equal(missing, np.isnan(points[..., 2]))
    assert np.all(points[..., 3][missing] == 0.0)
    assert np.all(points[..., 3][~missing] > 0.0)


def test_the_data_is_x_y_z_and_intensity_as_little_endian_float32():
    points = scan(make_grid(), Pose2D(0.5, 1.0, 0.0), HEIGHT)
    data = cloud_bytes(points)
    assert FIELDS == ('x', 'y', 'z', 'intensity')
    assert POINT_STEP == 16
    assert len(data) == 16 * 720 * POINT_STEP
    read = np.frombuffer(data, dtype='<f4').reshape(16, 720, 4)
    assert np.array_equal(read, points, equal_nan=True)
    # The second point of the second ring starts 721 points in.
    offset = 721 * POINT_STEP
    assert np.frombuffer(data[offset:offset + POINT_STEP], dtype='<f4')[3] == points[1, 1, 3]
