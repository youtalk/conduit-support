"""Reading a robot's description: which mesh addresses it names."""
import tracemalloc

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


DOCTYPE = "it has a document type (<!DOCTYPE …>), which the helper does not read"


def test_a_description_that_declares_entities_is_not_read(meshes):
    bomb = (
        '<?xml version="1.0"?><!DOCTYPE robot [<!ENTITY a "aaaaaaaaaa"><!ENTITY b "&a;&a;&a;&a;&a;&a;&a;&a;">]>'
        "<robot name='&b;'/>"
    )
    with pytest.raises(ValueError) as error:
        meshes.read_description(bomb)
    assert str(error.value) == DOCTYPE


def test_a_document_type_is_refused_before_what_it_declares_is_used(meshes):
    # A default value of 2,000 characters that every one of 20,000 elements would get: 40 MB from 80 kB.
    text = '<!DOCTYPE robot [<!ATTLIST m x CDATA "{}">]><robot name="r">{}</robot>'.format("v" * 2000, "<m/>" * 20000)
    tracemalloc.start()
    try:
        with pytest.raises(ValueError) as error:
            meshes.read_description(text)
        peak = tracemalloc.get_traced_memory()[1]
    finally:
        tracemalloc.stop()
    assert str(error.value) == DOCTYPE
    assert peak < 2000000
    # Also one that declares nothing.
    with pytest.raises(ValueError):
        meshes.read_description("<!DOCTYPE robot><robot name='r'/>")


def test_a_namespace_is_not_spelled_out_into_every_name(meshes):
    # As a tree with full names this takes the namespace's 2,000 characters for each of 20,000
    # names: 100 MB from 170 kB.
    text = '<robot xmlns="{}" name="r">{}</robot>'.format(
        "u" * 2000, "".join("<a{}/>".format(i) for i in range(20000)))
    tracemalloc.start()
    try:
        assert meshes.read_description(text) == ("r", [])
        peak = tracemalloc.get_traced_memory()[1]
    finally:
        tracemalloc.stop()
    assert peak < 16000000


def test_reads_a_description_whose_names_have_a_prefix(meshes):
    urdf = (
        "<u:robot xmlns:u='http://example.org/urdf' name='r'><u:link name='a'><u:collision><u:geometry>"
        "<u:mesh filename='/tmp/a.stl'/></u:geometry></u:collision></u:link></u:robot>"
    )
    assert meshes.read_description(urdf) == ("r", ["/tmp/a.stl"])


def test_only_a_mesh_of_a_links_visual_or_collision_is_an_address(meshes):
    def nest(*names):
        return "".join("<{}>".format(n) for n in names[:-1]) + "<{} filename='/tmp/{}.stl'/>".format(
            names[-1], "_".join(names)) + "".join("</{}>".format(n) for n in reversed(names[:-1]))

    urdf = "<robot name='r'>{}</robot>".format("".join([
        nest("link", "visual", "geometry", "mesh"),
        nest("link", "collision", "geometry", "mesh"),
        nest("link", "inertial", "geometry", "mesh"),
        nest("link", "visual", "mesh"),
        nest("link", "visual", "geometry", "box"),
        nest("gazebo", "visual", "geometry", "mesh"),
        nest("link", "visual", "geometry", "extra", "mesh"),
        nest("link", "link", "visual", "geometry", "mesh"),
        nest("link", "visual", "geometry", "mesh"),
    ]))
    assert meshes.read_description(urdf)[1] == [
        "/tmp/link_visual_geometry_mesh.stl", "/tmp/link_collision_geometry_mesh.stl"]


def test_a_description_has_a_longest_length(meshes):
    assert meshes.MAX_DESCRIPTION_CHARS == 8000000
    fits = "<robot name='r'>{}</robot>"
    padding = meshes.MAX_DESCRIPTION_CHARS - len(fits.format(""))
    assert meshes.read_description(fits.format(" " * padding)) == ("r", [])
    with pytest.raises(ValueError) as error:
        meshes.read_description(fits.format(" " * (padding + 1)))
    assert str(error.value) == "it is too long: 8000001 characters (a description can have 8000000 at most)"


def test_a_description_has_a_deepest_nesting(meshes):
    # The parser keeps about 150 bytes for an open element, and "<a>" is three.
    def nested(count):
        return "<robot name='r'>" + "<a>" * (count - 1) + "</a>" * (count - 1) + "</robot>"

    assert meshes.MAX_DESCRIPTION_DEPTH == 64
    assert meshes.read_description(nested(64)) == ("r", [])
    with pytest.raises(ValueError) as error:
        meshes.read_description(nested(65))
    assert str(error.value) == "its elements are nested more than 64 deep"
    with pytest.raises(ValueError):
        meshes.read_description("<robot>" + "<a>" * 1000000)


def test_a_description_with_very_many_addresses_is_read_in_one_pass(meshes):
    # Looking each address up in a list took minutes for a description of a few megabytes.
    count = 60000
    urdf = "<robot name='r'>{}</robot>".format("".join(
        "<link><visual><geometry><mesh filename='/m/{}.stl'/></geometry></visual></link>".format(i % (count // 2))
        for i in range(count)))
    name, addresses = meshes.read_description(urdf)
    assert len(addresses) == count // 2
    assert addresses[:2] == ["/m/0.stl", "/m/1.stl"]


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
