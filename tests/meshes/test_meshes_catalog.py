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
# ----- A file whose topic did not start -----

def test_a_file_whose_topic_did_not_start_is_forgotten_and_read_again(meshes, package):
    catalog = meshes.Catalog(package)
    base, wheel = b"solid base\nendsolid base\n", b"<COLLADA/>"
    catalog.update([BASE, WHEEL, "/a/absent.dae"])
    # The server could publish the base alone.
    assert catalog.keep({topic_of(base)}) == [WHEEL]
    index = catalog.index()
    assert [entry["uri"] for entry in index["files"]] == [BASE]
    assert [entry["uri"] for entry in index["missing"]] == ["/a/absent.dae"]
    assert catalog.find(WHEEL) is None
    # The next time the wheel is read again and comes with its bytes; the base does not start twice.
    assert catalog.update([BASE, WHEEL, "/a/absent.dae"]) == ([(topic_of(wheel), "wheel.dae", wheel)], [])
    assert [entry["uri"] for entry in catalog.index()["files"]] == [BASE, WHEEL]


def test_an_obj_whose_material_file_was_forgotten_is_served_and_brings_it_again(meshes, package):
    catalog = meshes.Catalog(package)
    obj, mtl = b"mtllib arm.mtl\nv 0 0 0\n", b"newmtl grey\nKd 0.5 0.5 0.5\n"
    catalog.update([ARM])
    assert catalog.keep({topic_of(obj)}) == [ARM_MTL]
    assert [entry["uri"] for entry in catalog.index()["files"]] == [ARM]
    assert catalog.update([ARM]) == ([(topic_of(mtl), "arm.mtl", mtl)], [])
    assert [entry["uri"] for entry in catalog.index()["files"]] == [ARM_MTL, ARM]
    # And the other way round: the material file is published and the OBJ is not.
    assert catalog.keep({topic_of(mtl)}) == [ARM]
    assert [entry["uri"] for entry in catalog.index()["files"]] == [ARM_MTL]
    assert catalog.update([ARM]) == ([(topic_of(obj), "arm.obj", obj)], [])
    assert [entry["uri"] for entry in catalog.index()["files"]] == [ARM_MTL, ARM]


def test_a_topic_that_did_not_stop_is_stopped_the_next_time(meshes, package):
    catalog = meshes.Catalog(package)
    base, wheel = b"solid base\nendsolid base\n", b"<COLLADA/>"
    catalog.update([BASE, WHEEL])
    assert catalog.update([BASE]) == ([], [topic_of(wheel)])
    # The wheel's topic is still there: the catalog is told so and names it again.
    assert catalog.keep({topic_of(base), topic_of(wheel)}) == []
    assert catalog.update([BASE]) == ([], [topic_of(wheel)])


def test_with_twins_one_topic_that_did_not_start_forgets_both(meshes, package):
    twin = package.path / "meshes" / "twin.stl"
    twin.write_bytes((package.path / "meshes" / "base.stl").read_bytes())
    catalog = meshes.Catalog(package)
    data = b"solid base\nendsolid base\n"
    catalog.update([BASE, "package://demo_robot/meshes/twin.stl"])
    assert catalog.keep(set()) == [BASE, "package://demo_robot/meshes/twin.stl"]
    start, stop = catalog.update([BASE, "package://demo_robot/meshes/twin.stl"])
    assert [(topic, data) for topic, _, data in start] == [(topic_of(data), data)]
    assert stop == []


def test_an_error_in_the_middle_of_an_update_leaves_the_catalog_as_it_was(meshes, package, monkeypatch):
    catalog = meshes.Catalog(package)
    wheel = b"<COLLADA/>"
    catalog.update([BASE])
    before = catalog.index()
    read_file = meshes.read_file

    def broken(real, limit=meshes.MAX_FILE_BYTES):
        if real.endswith("wheel.dae"):
            raise RuntimeError("the disk is gone")
        return read_file(real, limit)

    monkeypatch.setattr(meshes, "read_file", broken)
    try:
        catalog.update([ARM, BASE, WHEEL])
    except RuntimeError:
        pass
    else:
        raise AssertionError("the error did not come out")
    assert catalog.index() == before
    monkeypatch.setattr(meshes, "read_file", read_file)
    # Nothing of the broken update is kept: the three files that are new all come with their bytes.
    start, stop = catalog.update([ARM, BASE, WHEEL])
    assert sorted(filename for _, filename, _ in start) == ["arm.mtl", "arm.obj", "wheel.dae"]
    assert (topic_of(wheel), "wheel.dae", wheel) in start and stop == []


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


# ----- the limits: how long an address is, how many the index holds, how often a file is read -----

def test_an_address_that_is_too_long_is_in_neither_list(meshes, package):
    catalog = meshes.Catalog(package)
    long = "/" + "a" * 1020 + ".stl"
    catalog.update([BASE, long])
    index = catalog.index()
    assert [entry["uri"] for entry in index["files"]] == [BASE]
    assert index["missing"] == []
    assert catalog.find(long) is None


def test_the_index_holds_so_many_addresses_the_first_in_the_order_of_their_text(meshes, package):
    assert meshes.MAX_INDEX_ENTRIES == 1024
    catalog = meshes.Catalog(package, room=3)
    start, _ = catalog.update(["/z/9.stl", WHEEL, "/a/1.stl", BASE, "/a/0.dae"])
    index = catalog.index()
    # "/" comes before "p": the three paths are the first, and they are not on the disk.
    assert [entry["uri"] for entry in index["missing"]] == ["/a/0.dae", "/a/1.stl", "/z/9.stl"]
    assert index["files"] == [] and start == []
    assert catalog.find(BASE) is None and catalog.find(WHEEL) is None
    # One of the first goes: the next one moves up, and its file starts.
    start, stop = catalog.update(["/z/9.stl", WHEEL, BASE, "/a/0.dae"])
    assert [name for _, name, _ in start] == ["base.stl"] and stop == []
    assert [entry["uri"] for entry in catalog.index()["files"]] == [BASE]
    assert [entry["uri"] for entry in catalog.index()["missing"]] == ["/a/0.dae", "/z/9.stl"]
    # And back: the file's topic stops.
    start, stop = catalog.update(["/z/9.stl", WHEEL, "/a/1.stl", BASE, "/a/0.dae"])
    assert start == [] and stop == [topic_of(b"solid base\nendsolid base\n")]


def test_an_obj_takes_room_for_its_material_files_too(meshes, package):
    catalog = meshes.Catalog(package, room=2)
    start, _ = catalog.update([ARM, BASE])
    assert [entry["uri"] for entry in catalog.index()["files"]] == [ARM_MTL, ARM]
    assert catalog.find(BASE) is None and len(start) == 2
    # With room for one, the OBJ and its material file are left out and the next address fits.
    catalog = meshes.Catalog(package, room=1)
    start, _ = catalog.update([ARM, BASE])
    assert [entry["uri"] for entry in catalog.index()["files"]] == [BASE]
    assert catalog.find(ARM) is None and catalog.find(ARM_MTL) is None
    assert [name for _, name, _ in start] == ["base.stl"]


def test_the_largest_index_is_one_that_conduit_reads(meshes, package):
    # Conduit reads an index of up to 4 MiB. A quote takes two bytes in JSON.
    quotes = ['/{:04}{}.stl'.format(number, '"' * 1015) for number in range(2000)]
    assert not meshes.too_long(quotes[0]) and meshes.too_long(quotes[0] + "x")
    catalog = meshes.Catalog(package)
    catalog.update(quotes)
    assert len(catalog.index()["missing"]) == 1024
    assert len(catalog.index_text().encode("utf-8")) < 2400000
    # Served entries are the larger ones: an address, a hash, a size and a topic.
    base = str(package.path / "meshes")
    served = [base + "/." * ((1010 - len(base)) // 2 - number % 2) + "/base.stl" for number in range(2)]
    served += ["file://" + base + "/%2E" * number + "/base.stl" for number in range(1, 1200)]
    served = [address for address in served if not meshes.too_long(address)]
    catalog = meshes.Catalog(package)
    start, _ = catalog.update(served)
    assert len(start) == 1
    assert len(catalog.index()["files"]) == min(len(served), 1024)
    assert len(catalog.index_text().encode("utf-8")) < 4 * 1024 * 1024


class Reads:
    """Counts the bytes read from the disk."""

    def __init__(self, meshes, monkeypatch):
        self.count = 0
        real = meshes.os.read

        def read(descriptor, size):
            chunk = real(descriptor, size)
            self.count += len(chunk)
            return chunk

        monkeypatch.setattr(meshes.os, "read", read)


def test_a_file_is_read_once_however_many_addresses_lead_to_it(meshes, package, monkeypatch):
    # 200 spellings of one 4 MB file were 800 MB read and hashed.
    reads = Reads(meshes, monkeypatch)
    folder = str(package.path / "meshes")
    spellings = [folder + "/." * number + "/base.stl" for number in range(200)]
    catalog = meshes.Catalog(package)
    start, _ = catalog.update(spellings)
    assert len(start) == 1 and reads.count == 25
    files = catalog.index()["files"]
    assert len(files) == 200 and len({entry["topic"] for entry in files}) == 1


def test_an_obj_under_two_addresses_is_read_once_with_its_material_file(meshes, package, monkeypatch):
    reads = Reads(meshes, monkeypatch)
    other = "package://demo_robot/meshes/./arm.obj"
    catalog = meshes.Catalog(package)
    start, _ = catalog.update([ARM, other])
    assert len(start) == 2 and reads.count == 23 + 27
    assert [entry["uri"] for entry in catalog.index()["files"]] == [
        "package://demo_robot/meshes/./arm.mtl", "package://demo_robot/meshes/./arm.obj", ARM_MTL, ARM]
    assert catalog.entry(other)["materials"] == ["package://demo_robot/meshes/./arm.mtl"]


def test_a_new_address_of_a_file_that_is_served_reads_nothing(meshes, package, monkeypatch):
    catalog = meshes.Catalog(package)
    catalog.update([BASE])
    reads = Reads(meshes, monkeypatch)
    (package.path / "meshes" / "base.stl").write_bytes(b"changed on the disk")
    other = "package://demo_robot/meshes/./base.stl"
    assert catalog.update([BASE, other]) == ([], [])
    assert reads.count == 0
    assert catalog.entry(other)["sha256"] == catalog.entry(BASE)["sha256"]
    # Once no address names the file, the next one reads it again.
    catalog.update([])
    start, _ = catalog.update([other])
    assert start == [(topic_of(b"changed on the disk"), "base.stl", b"changed on the disk")]
