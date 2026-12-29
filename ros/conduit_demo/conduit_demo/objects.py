"""The objects on the demo arm's table: their shapes from the world file, where they are, and
when a view has to hear of them again. Pure Python; object_markers is the node."""

import math
from dataclasses import dataclass
from xml.etree import ElementTree

IDENTITY = ((0.0, 0.0, 0.0), (0.0, 0.0, 0.0, 1.0))
# What counts as a move: more than the jitter of a cube at rest, and less than a view shows.
MOVED_M = 0.0002
MOVED_RAD = 0.002
REST_PERIOD_S = 1.0


@dataclass(frozen=True)
class Box:
    """A box visual of a model: its pose in the model's frame, its size and its colour."""

    model: str
    pose: tuple
    size: tuple
    rgba: tuple


@dataclass(frozen=True)
class Model:
    """A model of the world file: where it starts, whether it stays there, and its boxes."""

    name: str
    pose: tuple
    static: bool
    boxes: tuple


def rotate(q, v):
    """The vector ``v`` turned by the quaternion ``q`` (x, y, z, w)."""
    x, y, z, w = q
    tx = 2.0 * (y * v[2] - z * v[1])
    ty = 2.0 * (z * v[0] - x * v[2])
    tz = 2.0 * (x * v[1] - y * v[0])
    return (v[0] + w * tx + y * tz - z * ty,
            v[1] + w * ty + z * tx - x * tz,
            v[2] + w * tz + x * ty - y * tx)


def multiply(a, b):
    """The quaternion product ``a`` * ``b`` (x, y, z, w)."""
    ax, ay, az, aw = a
    bx, by, bz, bw = b
    return (aw * bx + ax * bw + ay * bz - az * by,
            aw * by - ax * bz + ay * bw + az * bx,
            aw * bz + ax * by - ay * bx + az * bw,
            aw * bw - ax * bx - ay * by - az * bz)


def compose(parent, child):
    """The pose ``child``, given in ``parent``, in the frame ``parent`` is given in."""
    offset = rotate(parent[1], child[0])
    position = tuple(p + o for p, o in zip(parent[0], offset))
    return position, multiply(parent[1], child[1])


def quaternion(roll, pitch, yaw):
    """SDF's fixed-axis roll, pitch and yaw as a quaternion (x, y, z, w)."""
    cr, sr = math.cos(roll / 2), math.sin(roll / 2)
    cp, sp = math.cos(pitch / 2), math.sin(pitch / 2)
    cy, sy = math.cos(yaw / 2), math.sin(yaw / 2)
    return (sr * cp * cy - cr * sp * sy,
            cr * sp * cy + sr * cp * sy,
            cr * cp * sy - sr * sp * cy,
            cr * cp * cy + sr * sp * sy)


def _numbers(text, count):
    values = tuple(float(value) for value in (text or '').split())
    if len(values) != count:
        raise ValueError(f'expected {count} numbers, got {text!r}')
    return values


def _pose(element):
    text = element.findtext('pose')
    if text is None:
        return IDENTITY
    values = _numbers(text, 6)
    return values[:3], quaternion(*values[3:])


def load_models(world_file, names):
    """The models ``names`` of an SDF world, in that order, with their box visuals."""
    world = ElementTree.parse(world_file).getroot().find('world')
    found = {model.get('name'): model for model in world.findall('model')}
    missing = [name for name in names if name not in found]
    if missing:
        raise ValueError(f'{world_file} has no model {", ".join(missing)}')
    models = []
    for name in names:
        element = found[name]
        boxes = []
        for link in element.findall('link'):
            for visual in link.findall('visual'):
                size = visual.findtext('geometry/box/size')
                if size is None:
                    continue
                boxes.append(Box(
                    model=name, pose=compose(_pose(link), _pose(visual)),
                    size=_numbers(size, 3),
                    rgba=_numbers(visual.findtext('material/diffuse'), 4)))
        models.append(Model(
            name=name, pose=_pose(element), boxes=tuple(boxes),
            static=element.findtext('static', 'false').strip() in ('true', '1')))
    return models


def moved(before, after):
    """Whether two poses differ by more than a body at rest does."""
    if math.dist(before[0], after[0]) > MOVED_M:
        return True
    dot = abs(sum(a * b for a, b in zip(before[1], after[1])))
    return 2.0 * math.acos(min(1.0, dot)) > MOVED_RAD


class Scene:
    """Where the models are, and when they are due to be published again."""

    def __init__(self, models, rest_period_s=REST_PERIOD_S):
        self._models = models
        self._rest_period_s = rest_period_s
        self._poses = {model.name: model.pose for model in models if model.static}
        self._published = None
        self._published_at = None

    @property
    def awaited(self):
        """The models whose pose is not known yet."""
        return [model.name for model in self._models if model.name not in self._poses]

    def update(self, poses):
        """Takes Gazebo's poses by name; the names of other models and links are passed over."""
        for model in self._models:
            if not model.static and model.name in poses:
                self._poses[model.name] = poses[model.name]

    def due(self, now_s):
        """The boxes with their poses in the world, or None while there is nothing to say: a
        pose is not known yet, or nothing moved and the last message is young."""
        if self.awaited:
            return None
        if self._published is not None and now_s - self._published_at < self._rest_period_s \
                and not any(moved(self._published[name], pose)
                            for name, pose in self._poses.items()):
            return None
        self._published = dict(self._poses)
        self._published_at = now_s
        return [(box, compose(self._poses[model.name], box.pose))
                for model in self._models for box in model.boxes]
