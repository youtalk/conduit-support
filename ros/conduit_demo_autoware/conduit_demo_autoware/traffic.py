"""The road users' motion, without ROS: each goes round a loop of lanes and gives way.

A road user stops when anybody is on the next metres of its way, and goes on when they are
clear. Where two ways cross it also stops for the car, or for a road user listed before it,
that is about to get there: only one of two gives way, so they do not wait for each other.
"""

import bisect
import math

# Metres per second per second: how fast a road user speeds up and slows down.
SPEED_UP = 1.5
SLOW_DOWN = 4.0
# Metres kept free around the bodies on the way, and to the first of them.
SIDE_GAP = 0.4
FRONT_GAP = 2.5
# Seconds ahead at which a road user looks for those it gives way to.
GIVES_WAY_S = (1.0, 2.0, 3.0)


class Loop:
    """A closed way through the centre lines of lanes that follow each other."""

    def __init__(self, lines):
        points = []
        for line in lines:
            for point in line:
                if not points or math.dist(points[-1][:2], point[:2]) > 0.05:
                    points.append(tuple(point))
        if math.dist(points[-1][:2], points[0][:2]) > 0.05:
            points.append(points[0])
        self._points = points
        self._at = [0.0]
        for a, b in zip(points, points[1:]):
            self._at.append(self._at[-1] + math.dist(a[:2], b[:2]))
        self.length = self._at[-1]

    def point(self, distance):
        """(x, y, z) at a distance along the way, which has no end."""
        distance %= self.length
        index = min(bisect.bisect_right(self._at, distance), len(self._at) - 1)
        a, b = self._points[index - 1], self._points[index]
        part = (distance - self._at[index - 1]) / (self._at[index] - self._at[index - 1])
        return tuple(p + (q - p) * part for p, q in zip(a, b))

    def heading(self, distance, reach):
        """The direction in radians between the points `reach` metres behind and ahead."""
        a, b = self.point(distance - reach), self.point(distance + reach)
        return math.atan2(b[1] - a[1], b[0] - a[0])


class Body:
    """A box on the ground: a pose, and how far it reaches from there."""

    def __init__(self, x, y, heading, front, rear, half_width):
        self.x, self.y = x, y
        self._cos, self._sin = math.cos(heading), math.sin(heading)
        self._front, self._rear, self._half_width = front, rear, half_width

    def is_near(self, x, y, gap):
        """Whether a point is in the box or within `gap` metres of its sides."""
        along = (x - self.x) * self._cos + (y - self.y) * self._sin
        across = (y - self.y) * self._cos - (x - self.x) * self._sin
        return (-self._rear - gap <= along <= self._front + gap
                and abs(across) <= self._half_width + gap)


class RoadUser:

    def __init__(self, name, label, size, speed, loop, start=0.0):
        self.name, self.label = name, label
        self.length, self.width, self.height = size
        self.cruise = speed
        self.speed = 0.0
        self.travelled = start
        self._loop = loop

    def pose(self, ahead_s=0.0):
        """(x, y, z, heading) now, or where the present speed takes it in `ahead_s`; z is
        the ground's."""
        distance = self.travelled + self.speed * ahead_s
        return (*self._loop.point(distance),
                self._loop.heading(distance, max(0.5, self.length / 3.0)))

    def body(self, ahead_s=0.0):
        x, y, _, heading = self.pose(ahead_s)
        return Body(x, y, heading, self.length / 2.0, self.length / 2.0, self.width / 2.0)

    def is_blocked(self, bodies):
        """Whether one of `bodies` is on the way it needs to stop, and a gap more."""
        reach = FRONT_GAP + self.speed ** 2 / (2.0 * SLOW_DOWN)
        steps = math.ceil(reach / 0.5)
        ways = [self._loop.point(self.travelled + self.length / 2.0 + reach * step / steps)
                for step in range(steps + 1)]
        return any(body.is_near(x, y, self.width / 2.0 + SIDE_GAP)
                   for body in bodies for x, y, _ in ways)

    def step(self, seconds, bodies):
        if self.is_blocked(bodies):
            self.speed = max(0.0, self.speed - SLOW_DOWN * seconds)
        else:
            self.speed = min(self.cruise, self.speed + SPEED_UP * seconds)
        self.travelled += self.speed * seconds


def step_all(users, seconds, car=()):
    """Moves every road user. `car` is the car's body now and at GIVES_WAY_S from now."""
    coming = list(car)
    for user in users:
        user.step(seconds, coming + [other.body() for other in users if other is not user])
        coming += [user.body(ahead_s) for ahead_s in GIVES_WAY_S]
