"""Fetching the sample map, tested with a map of its own and no network."""

import hashlib
import io
import zipfile

from conduit_demo_autoware.sample_map import MAP_NAME, get_map, unpack
import pytest


def archive(name=MAP_NAME):
    data = io.BytesIO()
    with zipfile.ZipFile(data, 'w') as files:
        files.writestr(f'{name}/lanelet2_map.osm', '<osm/>')
    return data.getvalue()


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def test_the_map_is_unpacked_under_its_name(tmp_path):
    unpack(archive(), sha256(archive()), str(tmp_path))
    assert [entry.name for entry in tmp_path.iterdir()] == [MAP_NAME]
    assert (tmp_path / MAP_NAME / 'lanelet2_map.osm').read_text() == '<osm/>'


def test_another_file_is_refused(tmp_path):
    with pytest.raises(ValueError, match='checksum'):
        unpack(archive(), sha256(b'the map'), str(tmp_path))
    assert not list(tmp_path.iterdir())


def test_a_map_that_is_there_is_not_downloaded_again(tmp_path):
    fetched = []

    def fetch(url):
        fetched.append(url)
        return archive()

    for _ in range(2):
        path = get_map(str(tmp_path / 'maps'), sha256=sha256(archive()), fetch=fetch)
        assert path == str(tmp_path / 'maps' / MAP_NAME)
    assert len(fetched) == 1


def test_a_download_that_fails_is_tried_again(tmp_path, capsys):
    answers = [OSError('no route to host'), b'half a file', archive()]

    def fetch(_url):
        answer = answers.pop(0)
        if isinstance(answer, Exception):
            raise answer
        return answer

    assert get_map(str(tmp_path), sha256=sha256(archive()), fetch=fetch, pause_s=0.0)
    assert 'attempt 1 of 3: no route to host' in capsys.readouterr().err


def test_no_map_after_three_attempts(tmp_path):
    tried = []

    def fetch(url):
        tried.append(url)
        raise OSError('no route to host')

    assert get_map(str(tmp_path), fetch=fetch, pause_s=0.0) is None
    assert len(tried) == 3
