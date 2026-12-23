"""The catalog: what is served, the index Conduit reads, and which topics start and stop."""
import hashlib
import json

BASE = "package://demo_robot/meshes/base.stl"
WHEEL = "package://demo_robot/meshes/wheel.dae"
ARM = "package://demo_robot/meshes/arm.obj"
ARM_MTL = "package://demo_robot/meshes/arm.mtl"


def topic_of(data):
    return "/conduit/meshes/f/h" + hashlib.sha256(data).hexdigest()[:16]


def test_the_index_of_nothing(meshes, package):
    catalog = meshes.Catalog(package)
    assert catalog.index() == {"version": 1, "files": [], "missing": []}
    assert json.loads(catalog.index_text()) == catalog.index()


def test_a_served_file(meshes, package):
    catalog = meshes.Catalog(package)
    data = b"solid base\nendsolid base\n"
    start, stop = catalog.update([BASE])
    assert start == [(topic_of(data), "base.stl", data)]
    assert stop == []
    assert catalog.index() == {
        "version": 1,
        "files": [
            {"uri": BASE, "sha256": hashlib.sha256(data).hexdigest(), "bytes": len(data), "topic": topic_of(data)}
        ],
        "missing": [],
    }


def test_the_index_is_sorted_by_address_and_names_each_address_once(meshes, package):
    catalog = meshes.Catalog(package)
    catalog.update([WHEEL, BASE, WHEEL, "package://demo_robot/meshes/absent.stl", "/a/absent.dae"])
    index = catalog.index()
    assert [entry["uri"] for entry in index["files"]] == [BASE, WHEEL]
    assert [entry["uri"] for entry in index["missing"]] == ["/a/absent.dae", "package://demo_robot/meshes/absent.stl"]


def test_the_three_reasons(meshes, package, tmp_path):
    big = tmp_path / "big.stl"
    big.write_bytes(b"x" * 11)
    catalog = meshes.Catalog(package, limit=10)
    start, _ = catalog.update([str(big), "package://demo_robot/urdf/robot.urdf", "package://nowhere/a.stl"])
    assert start == []
    assert catalog.index()["missing"] == [
        {"uri": str(big), "reason": "too_large", "bytes": 11},
        {"uri": "package://demo_robot/urdf/robot.urdf", "reason": "unsupported"},
        {"uri": "package://nowhere/a.stl", "reason": "not_found"},
    ]
    assert catalog.index()["files"] == []


def test_the_index_text_is_compact_utf8_json_and_stable(meshes, package, tmp_path):
    name = tmp_path / "ロボット.stl"
    name.write_bytes(b"solid")
    catalog = meshes.Catalog(package)
    catalog.update([str(name), BASE])
    text = catalog.index_text()
    assert "ロボット.stl" in text
    assert ", " not in text and ": " not in text
    again = meshes.Catalog(package)
    again.update([BASE, str(name)])
    assert again.index_text() == text


def test_an_obj_brings_its_material_file(meshes, package):
    catalog = meshes.Catalog(package)
    start, _ = catalog.update([ARM])
    obj = b"mtllib arm.mtl\nv 0 0 0\n"
    mtl = b"newmtl grey\nKd 0.5 0.5 0.5\n"
    assert sorted(start) == sorted([(topic_of(obj), "arm.obj", obj), (topic_of(mtl), "arm.mtl", mtl)])
    assert [entry["uri"] for entry in catalog.index()["files"]] == [ARM_MTL, ARM]
    assert catalog.entry(ARM)["materials"] == [ARM_MTL]


def test_a_material_file_that_is_not_there_is_left_out(meshes, package):
    (package.path / "meshes" / "bare.obj").write_bytes(b"mtllib gone.mtl\nmtllib ../urdf/robot.urdf\nv 0 0 0\n")
    catalog = meshes.Catalog(package)
    catalog.update(["package://demo_robot/meshes/bare.obj"])
    index = catalog.index()
    assert [entry["uri"] for entry in index["files"]] == ["package://demo_robot/meshes/bare.obj"]
    assert index["missing"] == []
    notes = catalog.entry("package://demo_robot/meshes/bare.obj")["material_notes"]
    assert notes == ["gone.mtl", "../urdf/robot.urdf"]


def test_a_material_name_with_spaces_and_a_line_of_two_files(meshes, package):
    folder = package.path / "meshes"
    (folder / "my materials.mtl").write_bytes(b"newmtl a\n")
    (folder / "materials.mtl").write_bytes(b"newmtl never\n")
    (folder / "one.mtl").write_bytes(b"newmtl one\n")
    (folder / "two.mtl").write_bytes(b"newmtl two\n")
    (folder / "spaces.obj").write_bytes(b"mtllib my materials.mtl\nmtllib one.mtl two.mtl\n")
    catalog = meshes.Catalog(package)
    catalog.update(["package://demo_robot/meshes/spaces.obj"])
    assert catalog.entry("package://demo_robot/meshes/spaces.obj")["materials"] == [
        "package://demo_robot/meshes/my materials.mtl",
        "package://demo_robot/meshes/one.mtl",
        "package://demo_robot/meshes/two.mtl",
    ]


def test_a_material_link_to_another_file_is_not_served(meshes, package):
    import os

    folder = package.path / "meshes"
    os.symlink(str(package.path / "urdf" / "robot.urdf"), str(folder / "sly.mtl"))
    (folder / "sly.obj").write_bytes(b"mtllib sly.mtl\n")
    catalog = meshes.Catalog(package)
    catalog.update(["package://demo_robot/meshes/sly.obj"])
    assert [entry["uri"] for entry in catalog.index()["files"]] == ["package://demo_robot/meshes/sly.obj"]


def test_two_addresses_with_the_same_bytes_share_a_topic(meshes, package):
    twin = package.path / "meshes" / "twin.stl"
    twin.write_bytes(b"solid base\nendsolid base\n")
    catalog = meshes.Catalog(package)
    start, _ = catalog.update([BASE, "package://demo_robot/meshes/twin.stl"])
    assert len(start) == 1
    files = catalog.index()["files"]
    assert len(files) == 2
    assert files[0]["topic"] == files[1]["topic"] == start[0][0]


def test_a_file_is_read_once_and_its_bytes_are_handed_out_once(meshes, package):
    catalog = meshes.Catalog(package)
    first, _ = catalog.update([BASE])
    (package.path / "meshes" / "base.stl").write_bytes(b"changed on the disk")
    again, stop = catalog.update([BASE, WHEEL])
    assert [item[1] for item in first] == ["base.stl"]
    assert [item[1] for item in again] == ["wheel.dae"]
    assert stop == []
    assert "data" not in catalog.entry(BASE)


def test_an_address_that_is_named_no_more_stops_its_topic(meshes, package):
    catalog = meshes.Catalog(package)
    start, _ = catalog.update([BASE, WHEEL, ARM])
    assert len(start) == 4
    start, stop = catalog.update([WHEEL])
    assert start == []
    assert stop == sorted([topic_of(b"solid base\nendsolid base\n"), topic_of(b"mtllib arm.mtl\nv 0 0 0\n"),
                           topic_of(b"newmtl grey\nKd 0.5 0.5 0.5\n")])
    assert [entry["uri"] for entry in catalog.index()["files"]] == [WHEEL]


def test_a_topic_stays_while_another_address_still_has_its_bytes(meshes, package):
    twin = package.path / "meshes" / "twin.stl"
    twin.write_bytes(b"solid base\nendsolid base\n")
    catalog = meshes.Catalog(package)
    catalog.update([BASE])
    start, stop = catalog.update(["package://demo_robot/meshes/twin.stl"])
    assert (start, stop) == ([], [])


def test_a_file_that_comes_back_is_read_again(meshes, package):
    catalog = meshes.Catalog(package)
    catalog.update([BASE])
    catalog.update([])
    (package.path / "meshes" / "base.stl").write_bytes(b"new")
    start, _ = catalog.update([BASE])
    assert start == [(topic_of(b"new"), "base.stl", b"new")]


def test_a_material_file_that_a_description_names_too_is_one_entry(meshes, package):
    catalog = meshes.Catalog(package)
    start, _ = catalog.update([ARM_MTL, ARM])
    assert len(start) == 2
    assert [entry["uri"] for entry in catalog.index()["files"]] == [ARM_MTL, ARM]
    start, stop = catalog.update([ARM])
    assert (start, stop) == ([], [])


# "meshes%2Farm.obj" is one path component, so the address of arm.obj's material file is
# package://demo_robot/arm.mtl. As an address of its own that names a file in the package's folder.
SLY_OBJ = "package://demo_robot/meshes%2Farm.obj"
SLY_MTL = "package://demo_robot/arm.mtl"


def test_an_address_that_is_missing_by_itself_and_is_an_objs_material_address(meshes, package):
    for order in ([SLY_MTL, SLY_OBJ], [SLY_OBJ, SLY_MTL]):
        catalog = meshes.Catalog(package)
        start, stop = catalog.update(order)
        index = catalog.index()
        # One entry an address: the file beside the OBJ is it, and "not found" is not said as well.
        assert [entry["uri"] for entry in index["files"]] == [SLY_MTL, SLY_OBJ]
        assert index["missing"] == []
        assert sorted(topic for topic, _, _ in start) == sorted(entry["topic"] for entry in index["files"])
        assert stop == []
        assert catalog.update(order) == ([], [])
        assert catalog.index() == index
        # The OBJ goes: its topic stops, and the address that stays keeps what it had.
        assert catalog.update([SLY_MTL]) == ([], [topic_of(b"mtllib arm.mtl\nv 0 0 0\n")])


def test_a_file_that_was_read_and_is_no_entry_starts_no_topic(meshes, package):
    # The address names a file of its own here, with other bytes than the file beside the OBJ.
    (package.path / "arm.mtl").write_bytes(b"newmtl other\n")
    catalog = meshes.Catalog(package)
    start, _ = catalog.update([SLY_MTL, SLY_OBJ])
    files = catalog.index()["files"]
    assert [entry["uri"] for entry in files] == [SLY_MTL, SLY_OBJ]
    assert files[0]["topic"] == topic_of(b"newmtl other\n")
    assert sorted(topic for topic, _, _ in start) == sorted(entry["topic"] for entry in files)
    # Nothing is left running when the two go.
    _, stop = catalog.update([])
    assert stop == sorted(entry["topic"] for entry in files)
