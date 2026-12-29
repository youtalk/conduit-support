import pytest

from conduit_demo.mesh_addresses import with_found_meshes

PACKAGE = 'nav2_minimal_tb3_sim'


@pytest.fixture
def share(tmp_path):
    for path in ('models/turtlebot3_model/meshes/tire.dae',
                 'models/turtlebot3_model/meshes/lds.dae',
                 'models/turtlebot3_model/model.config',
                 'models/turtlebot3_world/model.config'):
        (tmp_path / path).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / path).write_text('')
    return str(tmp_path)


def mesh(path, package=PACKAGE):
    return f'<mesh filename="package://{package}/{path}" scale="0.001 0.001 0.001"/>'


def test_the_addresses_of_jazzys_release_name_the_installed_files(share):
    released = mesh('models/tire.dae') + '\n' + mesh('models/lds.dae')
    assert with_found_meshes(released, PACKAGE, share) == (
        mesh('models/turtlebot3_model/meshes/tire.dae') + '\n'
        + mesh('models/turtlebot3_model/meshes/lds.dae'))


def test_an_address_that_names_a_file_stays(share):
    later = mesh('models/turtlebot3_model/meshes/tire.dae')
    assert with_found_meshes(later, PACKAGE, share) == later


def test_a_name_no_file_has_or_two_files_have_stays(share):
    for path in ('models/r200.dae', 'model.config'):
        assert with_found_meshes(mesh(path), PACKAGE, share) == mesh(path)


def test_other_packages_and_the_rest_of_the_description_stay(share):
    other = '<robot name="tb3">' + mesh('models/tire.dae', 'another_robot') + '</robot>'
    assert with_found_meshes(other, PACKAGE, share) == other
