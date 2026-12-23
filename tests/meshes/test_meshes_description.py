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


# ----- The white space at the two ends of an address -----

def naming(*filenames):
    """A description that names these addresses, each given as the text of the attribute in the XML."""
    links = "".join(
        "<link name='l{}'><visual><geometry><mesh filename='{}'/></geometry></visual></link>".format(count, name)
        for count, name in enumerate(filenames)
    )
    return "<robot name='r'>" + links + "</robot>"


def numbered(character):
    """A character as XML writes it by its number: the reader of the XML hands it on as it is."""
    return "&#x{:X};".format(ord(character))


def code(character):
    return "U+{:04X}".format(ord(character))


# What Conduit removes at the two ends of an address (trimmingCharacters(in: .whitespacesAndNewlines)):
# the members of Foundation's CharacterSet.whitespacesAndNewlines, listed with Swift 6.4.4 on Linux on
# 2026-12-23. The index names an address as the app does only while the two ends cut alike, so this
# list changes only together with the app.
CONDUIT_WHITE_SPACE = (
    [chr(value) for value in range(0x09, 0x0E)]
    + [chr(0x20), chr(0x85), chr(0xA0), chr(0x1680)]
    + [chr(value) for value in range(0x2000, 0x200C)]
    + [chr(0x2028), chr(0x2029), chr(0x202F), chr(0x205F), chr(0x3000)]
)
# XML 1.0 has no U+000B and no U+000C, written out or by number.
IN_XML = [character for character in CONDUIT_WHITE_SPACE if character not in "\x0b\x0c"]


def test_the_white_space_of_an_address_is_what_conduit_removes(meshes):
    assert sorted(meshes.ADDRESS_SPACE) == CONDUIT_WHITE_SPACE
    assert len(CONDUIT_WHITE_SPACE) == 26


def test_the_white_space_at_the_two_ends_of_an_address_is_removed_and_nothing_else(meshes):
    urdf = naming(
        " /tmp/a  b&amp;c.STL ",
        "\n      package://demo/meshes/a%20b.stl\n    ",  # on a line of its own, as xacro leaves it
        "file:///tmp/c.dae\t",
    )
    assert meshes.read_description(urdf)[1] == [
        "/tmp/a  b&c.STL", "package://demo/meshes/a%20b.stl", "file:///tmp/c.dae"]


@pytest.mark.parametrize("character", IN_XML, ids=code)
def test_each_white_space_is_removed_at_the_two_ends_and_kept_inside(meshes, character):
    written = numbered(character)
    urdf = naming(written + "/tmp/a" + written + "b.stl" + written + written)
    assert meshes.read_description(urdf)[1] == ["/tmp/a" + character + "b.stl"]


def test_the_zero_width_space_is_white_space_to_conduit_and_not_to_python(meshes):
    # The reason for a list of the helper's own: str.strip() alone would leave this address with the
    # character at its end, and the app would ask for the address without it and find nothing.
    assert "/tmp/a.stl\u200b".strip() == "/tmp/a.stl\u200b"
    assert meshes.read_description(naming("/tmp/a.stl&#x200B;"))[1] == ["/tmp/a.stl"]


@pytest.mark.parametrize("character", ["\u180e", "\u200c", "\u200d", "\u2060", "\ufeff"], ids=code)
def test_a_character_that_conduit_does_not_remove_stays(meshes, character):
    written = numbered(character)
    assert meshes.read_description(naming(written + "/tmp/a.stl" + written))[1] == [
        character + "/tmp/a.stl" + character]


@pytest.mark.parametrize("written", ["&#xB;", "&#xC;", "&#x1C;", "&#x1D;", "&#x1E;", "&#x1F;", "\x0b", "\x1c"])
def test_white_space_that_xml_cannot_hold_reaches_no_address(meshes, written):
    # str.strip() takes U+001C to U+001F and Conduit does not: no description can hold one of them.
    with pytest.raises(ValueError, match="it is not XML"):
        meshes.read_description(naming(written + "/tmp/a.stl"))


def test_an_address_of_white_space_alone_is_no_address(meshes):
    urdf = naming("", "   ", "&#9;&#10;&#x3000;", "/tmp/a.stl")
    assert meshes.read_description(urdf)[1] == ["/tmp/a.stl"]


def test_two_spellings_that_differ_in_the_white_space_at_their_ends_are_one_address(meshes):
    urdf = naming("/tmp/a.stl", " /tmp/a.stl", "/tmp/a.stl\n", "&#xA0;/tmp/a.stl&#x2028;", "/tmp/a .stl")
    assert meshes.read_description(urdf)[1] == ["/tmp/a.stl", "/tmp/a .stl"]


def test_the_length_of_an_address_is_counted_without_the_white_space_at_its_ends(meshes):
    longest = "/" + "a" * (meshes.MAX_ADDRESS_BYTES - 5) + ".stl"
    assert len(longest) == meshes.MAX_ADDRESS_BYTES
    addresses = meshes.read_description(naming("   " + longest + "   ", " " + longest + "b "))[1]
    assert addresses == [longest, longest + "b"]
    assert meshes.kept_addresses(addresses) == ([longest], 1, 0)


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
    # elements: 100 MB from 170 kB.
    text = '<robot xmlns="{}" name="r">{}</robot>'.format(
        "u" * 2000, "".join("<a{}/>".format(i % 100) for i in range(20000)))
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
    filled = "<a/>" * (padding // 4) + " " * (padding % 4)
    assert len(fits.format(filled)) == meshes.MAX_DESCRIPTION_CHARS
    assert meshes.read_description(fits.format(filled)) == ("r", [])
    with pytest.raises(ValueError) as error:
        meshes.read_description(fits.format(filled + " "))
    assert str(error.value) == "it is too long: 8000001 characters (a description can have 8000000 at most)"


# ----- What the parser keeps: every name it has met, and all the attributes of a tag at once -----

def peak_of(work):
    """What work() returns or raises, and the most memory that was held while it ran, in bytes.
    The parser's own memory is counted: Python hands it the allocator."""
    tracemalloc.start()
    try:
        try:
            result = work()
        except ValueError as error:
            result = error
        return result, tracemalloc.get_traced_memory()[1]
    finally:
        tracemalloc.stop()


def test_a_description_has_so_many_different_names_at_most(meshes):
    assert meshes.MAX_DESCRIPTION_NAMES == 10000

    def named(count):  # "robot", "name" and count - 2 more, half of them elements and half attributes
        more = "".join("<e{0}/><a b{0}=''/>".format(i) for i in range((count - 3) // 2))
        return "<robot name='r'>" + more + ("<last/>" if count % 2 == 0 else "") + "</robot>"

    assert meshes.read_description(named(10000)) == ("r", [])
    with pytest.raises(ValueError) as error:
        meshes.read_description(named(10001))
    assert str(error.value) == "it has more than 10,000 different names of elements and attributes"


def test_different_names_without_end_are_refused_after_the_first_ten_thousand(meshes):
    # The parser keeps every name it has met: 8 MB of different element names took 180 MB.
    text = "<robot name='r'>" + "".join("<e{:07d}/>".format(i) for i in range(700000)) + "</robot>"
    result, peak = peak_of(lambda: meshes.read_description(text))
    assert str(result) == "it has more than 10,000 different names of elements and attributes"
    assert peak < 8000000


def test_a_tag_without_end_is_refused_before_the_parser_has_all_of_it(meshes):
    # The parser holds a tag until it is whole and then every attribute of it at once: one tag of
    # 8 MB took 140 MB. It is refused while it is still growing.
    text = "<robot name='r'" + "".join(' a{:07d}=""'.format(i) for i in range(650000)) + "/>"
    assert len(text) > 7800000
    result, peak = peak_of(lambda: meshes.read_description(text))
    assert str(result) == "one of its tags, comments or texts is longer than 1,000,000 bytes"
    assert peak < 16000000


def test_the_largest_tag_that_gets_through_is_refused_for_its_names(meshes):
    # The most that a description can make the parser hold: a tag of three times the limit.
    text = "<robot name='r'" + "".join(' a{:07d}=""'.format(i) for i in range(270000)) + "/>"
    assert 3 * meshes.MAX_DESCRIPTION_PIECE < len(text) < 3 * meshes.MAX_DESCRIPTION_PIECE + 4 * 65536
    result, peak = peak_of(lambda: meshes.read_description(text))
    assert str(result) == "it has more than 10,000 different names of elements and attributes"
    assert peak < 80000000


def test_a_tag_a_comment_and_a_text_of_the_limit_are_read(meshes):
    # Whatever the parser does with a piece before it hands it on: what is within the limit is read.
    assert meshes.MAX_DESCRIPTION_PIECE == 1000000
    most = meshes.MAX_DESCRIPTION_PIECE
    mesh = "<link name='a'><visual><geometry><mesh filename='/tmp/a.stl'/></geometry></visual></link>"
    comment = "<!--" + "c" * (most - 7) + "-->"
    instruction = "<?about " + "i" * (most - 10) + "?>"
    tag = "<a b='" + "v" * (most - 9) + "'/>"
    assert len(comment) == len(instruction) == len(tag) == most
    for pieces in (
        [comment, " " * most, tag],
        [" " * most, tag, " " * most, comment, " " * most, instruction],
        [comment, comment, instruction, instruction, tag, tag, tag],
        ["é" * (most // 2), "<a b='" + "é" * ((most - 9) // 2) + "'/>"],
        # The limit is in bytes, and the text goes to the parser in steps of characters.
        ["\U0001F916" * (most // 4), "<a b='" + "\U0001F916" * ((most - 9) // 4) + "'/>", "<!--" + "\u30ed" * 333331 + "-->"],
    ):
        urdf = "<robot name='r'>" + "".join(pieces) + mesh + "</robot>"
        assert meshes.read_description(urdf) == ("r", ["/tmp/a.stl"])


def test_a_text_or_a_comment_far_over_the_limit_is_refused(meshes):
    for piece in (" " * 4000000, "<!--" + "c" * 4000000 + "-->", "é" * 2000000):
        with pytest.raises(ValueError) as error:
            meshes.read_description("<robot name='r'>" + piece + "</robot>")
        assert str(error.value) == "one of its tags, comments or texts is longer than 1,000,000 bytes"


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
