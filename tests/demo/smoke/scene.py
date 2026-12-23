"""The scene of the demo's LiDAR smoke test: a square room and a robot that drives a
circle in it. fake_robot.py publishes it and read_cloud.py checks the clouds against it.
"""
import math

# The room: walls one cell thick around a square, the map's origin in its middle.
CELLS = 120
RESOLUTION = 0.05
ORIGIN = -3.0
HALF = 3.0
OCCUPIED = 100

# The LiDAR: base_scan above the floor as on a TurtleBot3 Waffle, on a circle around the
# origin, looking along its way.
FRAME = "base_scan"
HEIGHT = 0.132
RADIUS = 1.0
TURN = 0.3  # rad/s


def grid():
    """The room as OccupancyGrid data: row-major, 100 on the border, 0 inside."""
    last = CELLS - 1
    return [
        OCCUPIED if row in (0, last) or col in (0, last) else 0
        for row in range(CELLS) for col in range(CELLS)
    ]


def pose_at(seconds):
    """The sensor's (x, y, yaw) in the map at a wall time in seconds."""
    angle = TURN * seconds
    return RADIUS * math.cos(angle), RADIUS * math.sin(angle), angle + math.pi / 2.0
