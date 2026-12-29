"""The road users of the demo's config, tested without ROS."""

import os

from conduit_demo_autoware import road_users
import yaml

CONFIG = os.path.join(os.path.dirname(__file__), '..', 'config', 'road_users.yaml')
# The constants of autoware_perception_msgs/msg/ObjectClassification.
LABELS = {'UNKNOWN', 'CAR', 'TRUCK', 'BUS', 'TRAILER', 'MOTORCYCLE', 'BICYCLE', 'PEDESTRIAN'}


def test_the_config(monkeypatch):
    with open(CONFIG, encoding='utf-8') as config:
        entries = yaml.safe_load(config)['road_users']
    asked = {}

    def read_lanes(path, ids):
        asked['path'] = path
        return {lane: [(float(lane), 0.0, 0.0), (float(lane), 9.0, 0.0)] for lane in ids}

    monkeypatch.setattr(road_users, 'read_lanes', read_lanes)
    users = road_users.load_road_users('/maps/sample', CONFIG)
    assert asked['path'] == '/maps/sample/lanelet2_map.osm'
    assert [user.name for user in users] == ['pedestrian', 'bicycle', 'car', 'truck']
    assert {user.label for user in users} <= LABELS
    assert all(user.length >= user.width for user in users)
    # No lane has two road users, so nobody ever drives behind another.
    lanes = [lane for entry in entries for lane in entry['lanes']]
    assert len(lanes) == len(set(lanes))
