"""A 3D LiDAR's point cloud of an occupancy grid, from one ray an azimuth.

Pure numpy, no ROS: the ``map_lidar`` node converts its messages to these types.

The map is flat, so one ray an azimuth is enough: it gives the distance to the nearest
wall, and each ring reads off where its beam ends from that. A beam that looks down meets
the floor when the floor is nearer than the wall, a beam that looks up passes over a wall
that is lower than the beam is there, and the map says nothing of what is beyond its
edge. Walls stand ``wall_height`` high on a floor at the map's z 0.
"""

from dataclasses import dataclass
import math

import numpy as np

from conduit_demo.raycast import cast_rays

# The cloud's fields, each a little-endian float32, in this order.
FIELDS = ('x', 'y', 'z', 'intensity')
POINT_STEP = 4 * len(FIELDS)

# Intensity on the scale of 0 to 255 that LiDAR drivers use: a wall returns more than
# the floor, and a return loses RANGE_FALLOFF of its intensity at the range limit.
WALL_INTENSITY = 200.0
FLOOR_INTENSITY = 60.0
RANGE_FALLOFF = 0.5


@dataclass(frozen=True)
class Lidar:
    """A spinning LiDAR: ``rings`` beams between two elevations, ``points`` a turn."""

    rings: int = 16
    points: int = 720
    elevation_min_deg: float = -15.0
    elevation_max_deg: float = 15.0
    max_range: float = 8.0  # as far as the map camera sees
    wall_height: float = 1.0

    def elevations(self):
        """Each ring's angle above the horizon in radians, from the lowest ring up."""
        return np.radians(
            np.linspace(self.elevation_min_deg, self.elevation_max_deg, self.rings))

    def azimuths(self):
        """Each point's angle about z in radians: a full turn from -pi, counter-clockwise."""
        return -math.pi + 2.0 * math.pi * np.arange(self.points) / self.points


def scan(grid, pose, height, lidar=Lidar()):
    """One turn as a (rings, points, 4) float32 array of x, y, z and intensity.

    ``pose`` is the sensor's pose in the map and ``height`` its height above the floor.
    The points are in the sensor's frame (x forward, y left, z up), ring by ring from the
    lowest, each ring from azimuth -pi counter-clockwise. A beam with no return within
    ``max_range`` (over the wall, out of the map, nothing there) has NaN for x, y and z
    and intensity 0.
    """
    azimuths = lidar.azimuths()
    elevations = lidar.elevations()[:, None]
    tangent = np.tan(elevations)
    # How far a ring reaches along the floor: max_range is the length of the beam.
    reach = lidar.max_range * np.cos(elevations)

    distance, wall, edge = cast_rays(
        grid, pose.x, pose.y, pose.yaw + azimuths, lidar.max_range)
    to_wall = np.where(wall, distance, np.inf)[None, :]
    to_edge = np.where(edge, distance, np.inf)[None, :]
    with np.errstate(divide='ignore'):
        to_floor = np.where(tangent < 0.0, height / -tangent, np.inf)

    # Where the beam is when it reaches the wall's face: below the top of the wall is a
    # return. A beam that looks down is above the floor there when the wall is nearer
    # than its floor point.
    rise = np.where(wall[None, :], to_wall, 0.0) * tangent
    on_wall = (to_wall <= np.minimum(to_floor, reach)) & (height + rise <= lidar.wall_height)
    on_floor = (to_floor < to_wall) & (to_floor < to_edge) & (to_floor <= reach)

    flat = np.where(on_wall, to_wall, np.where(on_floor, to_floor, np.nan))
    strength = np.where(on_wall, WALL_INTENSITY, FLOOR_INTENSITY) * (
        1.0 - RANGE_FALLOFF * flat / reach)
    points = np.empty((lidar.rings, lidar.points, len(FIELDS)), dtype=np.float32)
    points[..., 0] = flat * np.cos(azimuths)[None, :]
    points[..., 1] = flat * np.sin(azimuths)[None, :]
    points[..., 2] = flat * tangent
    points[..., 3] = np.where(on_wall | on_floor, strength, 0.0)
    return points


def cloud_bytes(points):
    """The data of a PointCloud2 for ``points``: FIELDS as little-endian float32."""
    return np.ascontiguousarray(points, dtype='<f4').tobytes()
