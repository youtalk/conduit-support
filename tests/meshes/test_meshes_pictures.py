"""The pictures that lie on a mesh: which a mesh file names, which are served, and what the index says."""
import json
import os

import pytest

PACKAGE = "package://demo_robot/"
CAR = PACKAGE + "meshes/car.dae"
PAINT = PACKAGE + "meshes/paint.jpg"


def collada(*images, version="1.4.1"):
    """A Collada file with a material a picture, as Blender writes them: texture, sampler, surface, image."""
    library = "".join(
        '<image id="i{0}" name="i{0}"><init_from>{1}</init_from></image>'.format(number, name)
        for number, name in enumerate(images))
    effects = "".join(
        '<effect id="e{0}"><profile_COMMON>'
        '<newparam sid="f{0}-surface"><surface type="2D"><init_from>i{0}</init_from></surface></newparam>'
        '<newparam sid="f{0}-sampler"><sampler2D><source>f{0}-surface</source></sampler2D></newparam>'
        '<technique sid="common"><lambert><emission><color>0 0 0 1</color></emission>'
        '<diffuse><texture texture="f{0}-sampler" texcoord="UVMap"/></diffuse></lambert></technique>'
        '</profile_COMMON></effect>'.format(number) for number in range(len(images)))
    return (
        '<?xml version="1.0" encoding="utf-8"?>\n<COLLADA xmlns="http://www.collada.org/2005/11/COLLADASchema" '
        'version="{}"><library_images>{}</library_images><library_effects>{}</library_effects></COLLADA>\n'
    ).format(version, library, effects).encode("utf-8")


@pytest.fixture
def car(package):
    """demo_robot with a car.dae whose colour is paint.jpg beside it, and a package.xml."""
    (package.path / "package.xml").write_text("<package/>")
    (package.path / "textures").mkdir()
    (package.path / "meshes" / "car.dae").write_bytes(collada("paint.jpg"))
    (package.path / "meshes" / "paint.jpg").write_bytes(b"\xff\xd8 paint")
    return package


def pictures(catalog):
    return {entry["uri"]: entry["pictures"] for entry in catalog.index()["files"] if "pictures" in entry}


def uris(catalog):
    return [entry["uri"] for entry in catalog.index()["files"]]


# ----- what a Collada file names -----

@pytest.mark.parametrize("written, name", [
    ("paint.jpg", "paint.jpg"),
    ("\n   paint.jpg \n", "paint.jpg"),
    ("./paint.jpg", "paint.jpg"),
    (".\\skins\\paint.jpg", "skins/paint.jpg"),
    ("../textures/paint%20one.jpg", "../textures/paint one.jpg"),
    ("file://../textures/paint.jpg", "../textures/paint.jpg"),
    ("file:///home/me/paint.jpg", "/home/me/paint.jpg"),
    ("%E6%9C%A8.png", "\u6728.png"),
    ("a&amp;b.png", "a&b.png"),
])
def test_a_collada_name_is_the_one_conduit_looks_up(meshes, written, name):
    assert meshes.collada_pictures(collada(written)) == [name]


def test_a_colour_leads_to_its_image_with_and_without_a_sampler(meshes):
    plain = b"""<COLLADA version="1.4.1"><library_images>
      <image id="skin"><init_from>skin.png</init_from></image>
      <image id="bumps"><init_from>bumps.png</init_from></image></library_images>
      <library_effects><effect id="e"><profile_COMMON><technique sid="t"><phong>
      <diffuse><texture texture="skin" texcoord="A"/></diffuse>
      <bump><texture texture="bumps" texcoord="A"/></bump></phong></technique></profile_COMMON></effect>
      </library_effects></COLLADA>"""
    assert meshes.collada_pictures(plain) == ["skin.png"]  # not the normal map, which Conduit does not draw
    newer = b"""<COLLADA version="1.5.0"><library_images>
      <image id="skin"><init_from><ref>skin.png</ref></init_from></image></library_images>
      <library_effects><effect id="e"><profile_COMMON>
      <newparam sid="s"><sampler2D><instance_image url="#skin"/></sampler2D></newparam>
      <technique sid="t"><phong><diffuse><texture texture="s" texcoord="A"/></diffuse></phong></technique>
      </profile_COMMON></effect></library_effects></COLLADA>"""
    assert meshes.collada_pictures(newer) == ["skin.png"]


def test_two_materials_with_one_picture_name_it_once(meshes):
    assert meshes.collada_pictures(collada("a.png", "b.png", "a.png")) == ["a.png", "b.png"]


@pytest.mark.parametrize("data", [
    b"", b"<COLLADA/>", b"not XML", collada("a.png")[:-20], collada(""), b"<a>" * 1200,
    b'<!DOCTYPE COLLADA [<!ENTITY a "a.png">]>' + collada("&a;").split(b"\n", 1)[1],
])
def test_a_collada_file_that_names_none_or_cannot_be_read(meshes, data):
    assert meshes.collada_pictures(data) == []


def test_parameters_that_lead_to_each_other_come_to_an_end(meshes):
    surface = b"<init_from>%s</init_from></surface>"
    loop = collada("a.png").replace(surface % b"i0", surface % b"f0-sampler")
    assert loop != collada("a.png")
    assert meshes.collada_pictures(loop) == []


# ----- what an OBJ's material file names -----

@pytest.mark.parametrize("line, name", [
    (b"map_Kd wood.png", "wood.png"),
    (b"\tmap_Kd   wood one.png  \r", "wood one.png"),
    (b"map_kd\twood.png", "wood.png"),
    (b"map_Kd -s 1 1 1 -o 0 0 0 wood one.png", "wood one.png"),
    (b"map_Kd -clamp on -mm 0 1 wood.png", "wood.png"),
    (b"map_Kd ..\\textures\\wood.png", "..\\textures\\wood.png"),
])
def test_a_material_files_picture(meshes, line, name):
    assert meshes.material_pictures(b"newmtl a\nKd 1 1 1\n" + line + b"\nmap_Bump bumps.png\n") == [name]


def test_a_material_file_without_a_picture(meshes):
    assert meshes.material_pictures(b"newmtl a\nKd 1 1 1\n#map_Kd no.png\nmap_Kd -s 1 1\nmap_Kd \xff.png\n") == []


# ----- where a picture may lie -----

@pytest.mark.parametrize("name, address", [
    ("paint.jpg", "package://p/meshes/car/paint.jpg"),
    ("skins/paint.jpg", "package://p/meshes/car/skins/paint.jpg"),
    ("../paint.jpg", "package://p/meshes/paint.jpg"),
    ("../../textures/paint.jpg", "package://p/textures/paint.jpg"),
    ("skins/./../../paint.jpg", "package://p/meshes/paint.jpg"),
])
def test_a_pictures_address_goes_on_from_its_meshs(meshes, name, address):
    assert meshes.picture_address("package://p/meshes/car/car.dae", name) == address


def test_a_picture_stays_in_the_package_of_its_mesh(meshes, car, tmp_path):
    (tmp_path / "share" / "private.jpg").write_bytes(b"private")
    mesh = str(car.path / "meshes" / "car.dae")
    inside = meshes.picture_path(mesh, "../textures/a.png")
    assert inside == (str(car.path / "textures" / "a.png"), None)
    for name in ("../../private.jpg", "../../demo_robot2/a.jpg", str(tmp_path / "share" / "private.jpg"), "/etc/a.jpg"):
        path, problem = meshes.picture_path(mesh, name)
        assert path is None and problem["detail"] == meshes.PICTURE_OUTSIDE, name
    # A mesh in no package has the pictures beside it and below it.
    (car.path / "package.xml").unlink()
    assert meshes.picture_path(mesh, "skins/a.png")[0] == str(car.path / "meshes" / "skins" / "a.png")
    assert meshes.picture_path(mesh, "../textures/a.png")[1]["detail"] == meshes.PICTURE_OUTSIDE


@pytest.mark.parametrize("name", ["paint.txt", "paint", "paint.dds", "../package.xml", "a\n.jpg"])
def test_only_pictures_are_sent_as_pictures(meshes, car, name):
    assert meshes.picture_path(str(car.path / "meshes" / "car.dae"), name)[1]["detail"] == meshes.NO_PICTURE


# ----- the catalog -----

def test_a_mesh_brings_its_picture(meshes, car):
    catalog = meshes.Catalog(car)
    start, _ = catalog.update([CAR])
    assert sorted(name for _, name, _ in start) == ["car.dae", "paint.jpg"]
    assert uris(catalog) == [CAR, PAINT]
    assert pictures(catalog) == {CAR: {"paint.jpg": PAINT}}
    assert json.loads(catalog.index_text()) == catalog.index()
    assert catalog.update([CAR]) == ([], [])
    assert pictures(catalog) == {CAR: {"paint.jpg": PAINT}}
    _, stop = catalog.update([])
    assert len(stop) == 2 and uris(catalog) == []


def test_an_objs_pictures_have_the_names_conduit_uses(meshes, car):
    folder = car.path / "meshes"
    (folder / "materials").mkdir()
    (folder / "box.obj").write_bytes(b"mtllib ./materials/box.mtl\nv 0 0 0\n")
    (folder / "materials" / "box.mtl").write_bytes(
        b"newmtl a\nmap_Kd ../../textures/wood.png\nnewmtl b\nmap_Kd b.png\n")
    (folder / "materials" / "b.png").write_bytes(b"b")
    (car.path / "textures" / "wood.png").write_bytes(b"wood")
    catalog = meshes.Catalog(car)
    catalog.update([PACKAGE + "meshes/box.obj"])
    assert pictures(catalog) == {PACKAGE + "meshes/box.obj": {
        "materials/../../textures/wood.png": PACKAGE + "textures/wood.png",
        "materials/b.png": PACKAGE + "meshes/materials/b.png",
    }}


def test_two_meshes_with_one_picture_read_and_send_it_once(meshes, car):
    (car.path / "meshes" / "door.dae").write_bytes(collada("./paint.jpg", "gone.jpg"))
    catalog = meshes.Catalog(car)
    start, _ = catalog.update([CAR, PACKAGE + "meshes/door.dae"])
    assert len(start) == 3
    assert pictures(catalog) == {CAR: {"paint.jpg": PAINT}, PACKAGE + "meshes/door.dae": {"paint.jpg": PAINT}}
    # The picture stays for as long as one of the two is named.
    _, stop = catalog.update([PACKAGE + "meshes/door.dae"])
    assert len(stop) == 1 and uris(catalog) == [PACKAGE + "meshes/door.dae", PAINT]


def test_a_description_cannot_name_a_picture(meshes, car):
    catalog = meshes.Catalog(car)
    catalog.update([PAINT])
    assert catalog.index()["missing"] == [{"uri": PAINT, "reason": "unsupported"}]
    # With the mesh that has it, it is the mesh's; without the mesh it is not served again.
    catalog.update([PAINT, CAR])
    assert uris(catalog) == [CAR, PAINT] and catalog.index()["missing"] == []
    catalog.update([PAINT, CAR])
    assert uris(catalog) == [CAR, PAINT] and pictures(catalog) == {CAR: {"paint.jpg": PAINT}}
    catalog.update([PAINT])
    assert uris(catalog) == [] and catalog.index()["missing"] == [{"uri": PAINT, "reason": "unsupported"}]


def test_a_link_that_is_named_like_a_picture_is_judged_by_its_file(meshes, car, tmp_path):
    (tmp_path / "secret.txt").write_bytes(b"secret")
    (car.path / "meshes" / "paint.jpg").unlink()
    os.symlink(str(tmp_path / "secret.txt"), str(car.path / "meshes" / "paint.jpg"))
    catalog = meshes.Catalog(car)
    catalog.update([CAR])
    assert uris(catalog) == [CAR] and pictures(catalog) == {}
    assert catalog.entry(CAR)["picture_notes"] == [
        ("paint.jpg", "not served: it links to a file that is no picture")]


def test_a_picture_whose_topic_did_not_start_is_not_named_and_comes_again(meshes, car):
    catalog = meshes.Catalog(car)
    start, _ = catalog.update([CAR])
    mesh = [topic for topic, name, _ in start if name == "car.dae"]
    assert catalog.keep(mesh) == [PAINT]
    assert uris(catalog) == [CAR] and pictures(catalog) == {}
    start, stop = catalog.update([CAR])
    assert [name for _, name, _ in start] == ["paint.jpg"] and stop == []
    assert pictures(catalog) == {CAR: {"paint.jpg": PAINT}}


def test_no_mesh_is_left_out_for_a_picture(meshes, car):
    catalog = meshes.Catalog(car, room=2)
    catalog.update([CAR, PACKAGE + "meshes/wheel.dae"])
    assert uris(catalog) == [CAR, PACKAGE + "meshes/wheel.dae"] and pictures(catalog) == {}
    lines = meshes.description_lines(catalog, "/robot_description", "", [CAR])
    assert lines[2].endswith("paint.jpg  left out: the index has no room for it")
    # Once there is room, it is there.
    catalog.update([CAR])
    assert pictures(catalog) == {CAR: {"paint.jpg": PAINT}}


def test_a_mesh_has_64_pictures_and_the_index_names_so_many(meshes, car):
    folder = car.path / "meshes"
    names = ["{:03}.png".format(number) for number in range(70)]
    for name in names:
        (folder / name).write_bytes(name.encode())
    many = []
    for number in range(5):
        (folder / "many{}.dae".format(number)).write_bytes(collada(*names) + b" " * number)
        many.append(PACKAGE + "meshes/many{}.dae".format(number))
    catalog = meshes.Catalog(car)
    catalog.update(many)
    named = pictures(catalog)
    assert [len(own) for own in named.values()] == [64] * 4  # 256 in all: the fifth mesh has none
    assert sorted(named[many[0]]) == names[:64]
    assert catalog.entry(many[0])["picture_notes"] == [
        ("064.png", "left out, with all after it: a mesh can have 64 pictures")]


def test_what_is_printed(meshes, car):
    (car.path / "meshes" / "car.dae").write_bytes(
        collada("paint.jpg", "gone.png", "../../x.png", "skin.dds"))
    catalog = meshes.Catalog(car)
    catalog.update([CAR])
    size = "{:.1f} kB".format(os.path.getsize(str(car.path / "meshes" / "car.dae")) / 1000.0)
    assert meshes.description_lines(catalog, "/robot_description", "demo", [CAR]) == [
        "Reading /robot_description (demo)",
        "  package://demo_robot/meshes/car.dae      {}".format(size),
        "  package://demo_robot/meshes/paint.jpg       8 B",
        "  package://demo_robot/meshes/../../x.png  not served: the mesh names a picture outside its own package",
        "  package://demo_robot/meshes/gone.png     not found on this computer",
        "  package://demo_robot/meshes/skin.dds     not served: not a .jpg, .png, .bmp, .tga or .tif picture",
    ]
