"""The arm's cameras in its description and in the bridge's configuration, read as text
(no ROS, no xacro): what Gazebo publishes must be what ros_gz_bridge reads."""

import os
from xml.etree import ElementTree

import pytest

from conduit_demo.names import DEMO_FRAMES, DEMO_TOPICS

yaml = pytest.importorskip('yaml')

PACKAGE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
XACRO = '{http://www.ros.org/wiki/xacro}'


def bridge():
    """The bridge's entries by ROS topic."""
    with open(os.path.join(PACKAGE, 'config', 'gz_bridge.yaml')) as file:
        return {entry['ros_topic_name']: entry for entry in yaml.safe_load(file)}


def description():
    return ElementTree.parse(os.path.join(PACKAGE, 'urdf', 'panda_gz.urdf.xacro')).getroot()


def sensors(link):
    """The Gazebo sensors on ``link`` by name."""
    return {
        sensor.get('name'): sensor
        for gazebo in description().findall('gazebo') if gazebo.get('reference') == link
        for sensor in gazebo.findall('sensor')}


def value(name):
    """A xacro property of the description."""
    return {prop.get('name'): prop.get('value')
            for prop in description().findall(XACRO + 'property')}[name]


def test_the_head_cameras_pictures_stay_as_they_are():
    camera = sensors('head_camera_link')['head_camera']
    assert camera.get('type') == 'camera'
    assert camera.findtext('topic') == 'head_camera/image_raw'
    assert camera.findtext('camera/camera_info_topic') == 'head_camera/camera_info'
    assert camera.findtext('frame_id') == 'head_camera_optical_frame'
    assert camera.findtext('gz_frame_id') == 'head_camera_optical_frame'
    entries = bridge()
    for topic, ros_type, gz_type in (
            ('/head_camera/image_raw', 'sensor_msgs/msg/Image', 'gz.msgs.Image'),
            ('/head_camera/camera_info', 'sensor_msgs/msg/CameraInfo', 'gz.msgs.CameraInfo'),
            ('/wrist_camera/image_raw', 'sensor_msgs/msg/Image', 'gz.msgs.Image'),
            ('/wrist_camera/camera_info', 'sensor_msgs/msg/CameraInfo', 'gz.msgs.CameraInfo')):
        assert entries[topic]['gz_topic_name'] == topic
        assert entries[topic]['ros_type_name'] == ros_type
        assert entries[topic]['gz_type_name'] == gz_type
        assert 'lazy' not in entries[topic]


def test_the_head_camera_has_a_depth_sensor_in_the_same_place():
    depth = sensors('head_camera_link')['head_depth']
    camera = sensors('head_camera_link')['head_camera']
    # A colour and depth camera: its cloud has a colour a point.
    assert depth.get('type') == 'rgbd_camera'
    for path in ('camera/horizontal_fov', 'camera/clip/near', 'camera/clip/far'):
        assert depth.findtext(path) == camera.findtext(path)


def test_the_cloud_is_320_by_240_points_five_times_a_second():
    depth = sensors('head_camera_link')['head_depth']
    assert depth.findtext('update_rate') == '${head_cloud_rate}'
    assert depth.findtext('camera/image/width') == '${head_cloud_width}'
    assert depth.findtext('camera/image/height') == '${head_cloud_height}'
    assert (value('head_cloud_width'), value('head_cloud_height')) == ('320', '240')
    assert value('head_cloud_rate') == '5'


def test_the_cloud_is_in_the_frame_with_x_along_the_view():
    # Gazebo's cloud has x forward, y left and z up: the camera's link, not its optical
    # frame, in every Gazebo release's name for the element.
    depth = sensors('head_camera_link')['head_depth']
    assert depth.findtext('frame_id') == 'head_camera_link'
    assert depth.findtext('gz_frame_id') == 'head_camera_link'
    assert 'head_camera_link' in DEMO_FRAMES


def test_the_bridge_reads_the_cloud_where_gazebo_publishes_it():
    depth = sensors('head_camera_link')['head_depth']
    cloud = bridge()['/head_camera/points']
    # An rgbd_camera publishes <topic>/points (and image, depth_image and camera_info).
    assert cloud['gz_topic_name'] == '/' + depth.findtext('topic') + '/points'
    assert cloud['ros_type_name'] == 'sensor_msgs/msg/PointCloud2'
    assert cloud['gz_type_name'] == 'gz.msgs.PointCloudPacked'
    assert cloud['direction'] == 'GZ_TO_ROS'


def test_the_depth_sensor_is_rendered_only_while_the_cloud_is_read():
    assert bridge()['/head_camera/points']['lazy'] is True
    # No other entry reads the depth sensor's topics, so nothing keeps it rendering.
    depth = sensors('head_camera_link')['head_depth']
    prefix = '/' + depth.findtext('topic') + '/'
    readers = [entry['ros_topic_name'] for entry in bridge().values()
               if entry['gz_topic_name'].startswith(prefix)]
    assert readers == ['/head_camera/points']


def test_no_two_sensors_publish_on_one_topic():
    topics = [sensor.findtext('topic')
              for gazebo in description().findall('gazebo') for sensor in gazebo.findall('sensor')]
    assert sorted(topics) == ['head_camera/depth', 'head_camera/image_raw',
                              'wrist_camera/image_raw']
    # The depth sensor's own picture topics are under its topic, beside no camera's.
    assert not any(topic.startswith('head_camera/depth/') for topic in topics)


def test_every_bridged_topic_is_a_name_of_the_demo():
    assert set(bridge()) <= DEMO_TOPICS
