"""The cubes and the tray as markers, tested without ROS and without Gazebo: the shapes come
from the demo's own world file."""

import math
import os

import pytest

from conduit_demo.objects import Scene, compose, load_models, moved, quaternion, rotate

PACKAGE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WORLD = os.path.join(PACKAGE, 'worlds', 'demo_table.sdf')
CUBES = ('red_cube', 'green_cube', 'blue_cube')
UPRIGHT = (0.0, 0.0, 0.0, 1.0)


def models():
    return load_models(WORLD, [*CUBES, 'tray'])


def starts():
    """The cubes' poses as the world file has them, as Gazebo reports them by name."""
    return {model.name: model.pose for model in models() if not model.static}


def close(a, b):
    return all(math.isclose(x, y, abs_tol=1e-9) for x, y in zip(a, b, strict=True))


def test_the_world_files_cubes_and_tray():
    found = {model.name: model for model in models()}
    assert list(found) == [*CUBES, 'tray']
    for name, y, channel in zip(CUBES, (-0.12, 0.0, 0.12), range(3), strict=True):
        cube = found[name]
        assert not cube.static
        assert cube.pose == ((0.5, y, 0.015), UPRIGHT)
        (box,) = cube.boxes
        assert box.size == (0.03, 0.03, 0.03)
        assert max(range(3), key=lambda i: box.rgba[i]) == channel, 'red, green, blue'
        assert box.rgba[3] == 1.0
    tray = found['tray']
    assert tray.static
    assert len(tray.boxes) == 5, 'the bottom and four walls'
    assert {box.rgba for box in tray.boxes} == {(0.95, 0.75, 0.2, 1.0)}


def test_a_model_the_world_does_not_have_is_an_error():
    with pytest.raises(ValueError, match='no model plate'):
        load_models(WORLD, ['tray', 'plate'])


def test_a_pose_in_a_turned_parent():
    quarter = quaternion(0.0, 0.0, math.pi / 2)
    assert close(rotate(quarter, (1.0, 0.0, 0.0)), (0.0, 1.0, 0.0))
    position, orientation = compose(((1.0, 2.0, 3.0), quarter), ((0.1, 0.0, 0.5), quarter))
    assert close(position, (1.0, 2.1, 3.5))
    assert close(rotate(orientation, (1.0, 0.0, 0.0)), (-1.0, 0.0, 0.0)), 'half a turn in all'


def test_roll_pitch_and_yaw_are_about_fixed_axes():
    turned = quaternion(math.pi / 2, 0.0, math.pi / 2)
    # Roll first: y goes to z, which the yaw leaves where it is.
    assert close(rotate(turned, (0.0, 1.0, 0.0)), (0.0, 0.0, 1.0))
    assert close(rotate(turned, (1.0, 0.0, 0.0)), (0.0, 1.0, 0.0))


def test_a_move_is_more_than_the_jitter_of_a_cube_at_rest():
    rest = ((0.5, 0.0, 0.015), UPRIGHT)
    assert not moved(rest, rest)
    assert not moved(rest, ((0.5, 0.0, 0.0151), UPRIGHT))
    assert moved(rest, ((0.5, 0.0, 0.016), UPRIGHT))
    assert moved(rest, (rest[0], quaternion(0.0, 0.0, 0.01)))
    assert not moved(rest, (rest[0], (-0.0, 0.0, 0.0, -1.0))), 'the same turn, written the other way'


def test_nothing_is_published_before_gazebo_named_every_cube():
    scene = Scene(models())
    assert scene.awaited == list(CUBES), 'the tray stands where the world file has it'
    assert scene.due(0.0) is None
    poses = starts()
    scene.update({'red_cube': poses['red_cube'], 'panda': ((0.0, 0.0, 0.0), UPRIGHT)})
    assert scene.awaited == ['green_cube', 'blue_cube']
    assert scene.due(0.1) is None
    scene.update(poses)
    boxes = scene.due(0.2)
    assert [box.model for box, _ in boxes] == [*CUBES, *['tray'] * 5]


def test_the_boxes_are_where_their_models_are():
    scene = Scene(models())
    lifted = ((0.4, 0.1, 0.3), quaternion(0.0, 0.0, math.pi / 4))
    scene.update({**starts(), 'green_cube': lifted})
    boxes = scene.due(0.0)
    green = next(pose for box, pose in boxes if box.model == 'green_cube')
    assert close(green[0], lifted[0]) and close(green[1], lifted[1])
    bottom = next(pose for box, pose in boxes if box.model == 'tray')
    assert close(bottom[0], (0.35, 0.38, 0.0025))


def test_all_go_out_with_every_move_and_once_a_second_at_rest():
    scene = Scene(models())
    scene.update(starts())
    assert scene.due(10.0) is not None
    assert scene.due(10.05) is None
    scene.update(starts())
    assert scene.due(10.95) is None, 'at rest'
    assert scene.due(11.0) is not None
    height = 0.02
    for tick in range(1, 4):
        height += 0.01
        scene.update({'red_cube': ((0.5, -0.12, height), UPRIGHT)})
        assert len(scene.due(11.0 + tick * 0.05)) == 8
    assert scene.due(11.2) is None


def test_a_slow_move_adds_up():
    scene = Scene(models(), rest_period_s=1000.0)
    scene.update(starts())
    scene.due(0.0)
    height, sent = 0.015, 0
    for tick in range(1, 101):
        height += 0.00005
        scene.update({'red_cube': ((0.5, -0.12, height), UPRIGHT)})
        sent += scene.due(tick * 0.05) is not None
    assert 15 <= sent <= 25, 'each 0.2 mm, though no tick moved that far'


def test_gazebo_does_not_move_a_static_model():
    scene = Scene(models())
    scene.update({**starts(), 'tray': ((9.0, 9.0, 9.0), UPRIGHT)})
    bottom = next(pose for box, pose in scene.due(0.0) if box.model == 'tray')
    assert close(bottom[0], (0.35, 0.38, 0.0025))
