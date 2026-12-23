"""Reading a robot's description: which mesh addresses it names."""
import pytest

URDF = """<?xml version="1.0" encoding="utf-8"?>
<robot name="demo_robot">
  <material name="grey"><color rgba="0.5 0.5 0.5 1"/></material>
  <link name="base_link">
    <visual>
      <geometry><mesh filename="package://demo_robot/meshes/base.stl" scale="0.001 0.001 0.001"/></geometry>
    </visual>
    <collision><geometry><box size="0.2 0.2 0.1"/></geometry></collision>
  </link>
  <link name="left_wheel">
    <visual><geometry><mesh filename="package://demo_robot/meshes/wheel.dae"/></geometry></visual>
    <collision><geometry><mesh filename="file:///opt/robot/wheel_hull.stl"/></geometry></collision>
  </link>
  <link name="right_wheel">
    <visual><geometry><mesh filename="package://demo_robot/meshes/wheel.dae"/></geometry></visual>
  </link>
  <joint name="left" type="continuous"><parent link="base_link"/><child link="left_wheel"/></joint>
  <gazebo reference="base_link">
    <visual><geometry><mesh filename="package://demo_robot/meshes/gazebo_only.dae"/></geometry></visual>
  </gazebo>
</robot>
"""


def test_names_the_meshes_of_visuals_and_collisions_once_in_order(meshes):
    assert meshes.read_description(URDF) == (
        "demo_robot",
        [
            "package://demo_robot/meshes/base.stl",
            "package://demo_robot/meshes/wheel.dae",
            "file:///opt/robot/wheel_hull.stl",
        ],
    )


def test_a_description_without_meshes_names_none(meshes):
    assert meshes.read_description("<robot name='box'><link name='a'/></robot>") == ("box", [])


def test_a_robot_without_a_name(meshes):
    assert meshes.read_description("<robot><link name='a'/></robot>") == ("", [])


def test_the_address_is_kept_as_written(meshes):
    urdf = (
        "<robot name='r'><link name='a'><visual><geometry>"
        "<mesh filename=' /tmp/a b&amp;c.STL '/></geometry></visual></link></robot>"
    )
    assert meshes.read_description(urdf)[1] == [" /tmp/a b&c.STL "]


def test_reads_a_description_with_a_namespace(meshes):
    urdf = (
        "<robot xmlns='http://example.org/urdf' name='r'><link name='a'><visual><geometry>"
        "<mesh filename='/tmp/a.stl'/></geometry></visual></link></robot>"
    )
    assert meshes.read_description(urdf) == ("r", ["/tmp/a.stl"])


@pytest.mark.parametrize(
    "text, reason",
    [
        ("not xml", "it is not XML"),
        ("<robot><link></robot>", "it is not XML"),
        ("<sdf version='1.9'/>", "its root element is not <robot>"),
        ("", "it is not XML"),
    ],
)
def test_a_description_that_cannot_be_read_says_why(meshes, text, reason):
    with pytest.raises(ValueError) as error:
        meshes.read_description(text)
    assert str(error.value).startswith(reason)


def test_a_description_that_declares_entities_is_not_read(meshes):
    bomb = (
        '<?xml version="1.0"?><!DOCTYPE robot [<!ENTITY a "aaaaaaaaaa"><!ENTITY b "&a;&a;&a;&a;&a;&a;&a;&a;">]>'
        "<robot name='&b;'/>"
    )
    with pytest.raises(ValueError) as error:
        meshes.read_description(bomb)
    assert str(error.value) == "it declares XML entities"


@pytest.mark.parametrize(
    "name, types, expected",
    [
        ("/robot_description", ["std_msgs/msg/String"], True),
        ("/turtlebot3/robot_description", ["std_msgs/msg/String"], True),
        ("/a/b/robot_description", ["std_msgs/msg/String", "other/msg/Type"], True),
        ("/robot_description_semantic", ["std_msgs/msg/String"], False),
        ("/robot_description/extra", ["std_msgs/msg/String"], False),
        ("/my_robot_description", ["std_msgs/msg/String"], False),
        ("/robot_description", ["std_msgs/msg/Header"], False),
    ],
)
def test_which_topics_are_descriptions(meshes, name, types, expected):
    assert meshes.is_description_topic(name, types) is expected
