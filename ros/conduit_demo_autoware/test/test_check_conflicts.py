"""The names of the Autoware demo, tested without ROS."""

from conduit_demo_autoware.check_conflicts import find_conflicts


def test_what_only_a_phone_or_every_node_has_is_no_conflict():
    assert find_conflicts(
        ['/conduit/imu', '/rosout', '/tf', '/tf_static', '/parameter_events'],
        ['/talker/get_parameters', '/map/server/get_parameters'], [],
        ['conduit_base_link', 'odom']) == []


def test_another_autoware_or_robot_is():
    assert find_conflicts(
        ['/planning/trajectory', '/initialpose', '/map', '/robot_description'],
        ['/api/routing/clear_route', '/map/server/get_parameters'], ['/navigate_to_pose'],
        ['/map', 'base_link', 'odom']) == [
            '/api/routing/clear_route', '/initialpose', '/planning/trajectory',
            '/robot_description', 'base_link', 'map']


def test_a_helper_that_runs_already_is():
    assert find_conflicts(['/conduit/meshes/index', '/conduit/types'], [], [], []) == [
        '/conduit/meshes/index', '/conduit/types']
