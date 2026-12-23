"""Loads meshes/meshes.py as a module: it is one file, in no package, and needs no ROS to import."""
import importlib.util
import pathlib

import pytest

SCRIPT = pathlib.Path(__file__).resolve().parents[2] / "meshes" / "meshes.py"


@pytest.fixture(scope="session")
def meshes():
    spec = importlib.util.spec_from_file_location("conduit_meshes_helper", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def package(tmp_path):
    """A package's share directory with a few small mesh files, and the lookup that finds it."""
    share = tmp_path / "share" / "demo_robot"
    (share / "meshes").mkdir(parents=True)
    (share / "meshes" / "base.stl").write_bytes(b"solid base\nendsolid base\n")
    (share / "meshes" / "wheel.dae").write_bytes(b"<COLLADA/>")
    (share / "meshes" / "arm.obj").write_bytes(b"mtllib arm.mtl\nv 0 0 0\n")
    (share / "meshes" / "arm.mtl").write_bytes(b"newmtl grey\nKd 0.5 0.5 0.5\n")
    (share / "urdf").mkdir()
    (share / "urdf" / "robot.urdf").write_text("<robot name='demo'/>")

    def share_of(name):
        return str(share) if name == "demo_robot" else None

    share_of.path = share
    return share_of
