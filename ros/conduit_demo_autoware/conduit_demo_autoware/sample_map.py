"""sample_map: fetch the sample map of the Autoware documentation's planning simulation.

The image does not carry the map: the container downloads it at its first start, from the
address and with the checksum of Autoware's own setup (ansible/roles/demo_artifacts in
autowarefoundation/autoware), and unpacks it into <directory>/sample-map-planning. A
container that is started again finds it there.

  sample_map [<directory>]   (default /opt/conduit/maps); exit 1 when it cannot be had
"""

import hashlib
import io
import os
import sys
import time
import urllib.request
import zipfile

MAP_URL = ('https://autoware-files.s3.us-west-2.amazonaws.com/maps/demos/'
           'sample-map-planning.zip')
MAP_SHA256 = '5536fce7bb8db7688fdf94ec004118b898637ad0d5b6175108b10989dd6e93b9'
MAP_NAME = 'sample-map-planning'
MAP_DIRECTORY = '/opt/conduit/maps'
ATTEMPTS = 3


def fetch(url, timeout_s=30.0):
    with urllib.request.urlopen(url, timeout=timeout_s) as response:
        return response.read()


def unpack(archive, sha256, directory):
    """Unpacks the bytes of a zip into `directory`, or raises ValueError when they are not
    the file the checksum names. The map appears under its name only once it is whole."""
    found = hashlib.sha256(archive).hexdigest()
    if found != sha256:
        raise ValueError(f'the file has the checksum {found}, not {sha256}')
    partial = os.path.join(directory, f'.{MAP_NAME}.partial')
    with zipfile.ZipFile(io.BytesIO(archive)) as files:
        files.extractall(partial)
    os.replace(os.path.join(partial, MAP_NAME), os.path.join(directory, MAP_NAME))
    os.rmdir(partial)


def get_map(directory, url=MAP_URL, sha256=MAP_SHA256, fetch=fetch, pause_s=2.0):
    """The path of the unpacked map, downloaded when it is not there yet."""
    path = os.path.join(directory, MAP_NAME)
    if os.path.isdir(path):
        return path
    os.makedirs(directory, exist_ok=True)
    print('sample_map: getting the sample map of the Autoware documentation (16 MB)',
          flush=True)
    for attempt in range(1, ATTEMPTS + 1):
        try:
            unpack(fetch(url), sha256, directory)
            return path
        except (OSError, ValueError, zipfile.BadZipFile) as error:
            print(f'sample_map: attempt {attempt} of {ATTEMPTS}: {error}', file=sys.stderr,
                  flush=True)
            if attempt < ATTEMPTS:
                time.sleep(pause_s)
    return None


def main(argv=None):
    args = sys.argv[1:] if argv is None else argv
    path = get_map(args[0] if args else MAP_DIRECTORY)
    if path is None:
        print(f'sample_map: could not get the sample map from {MAP_URL}', file=sys.stderr)
        return 1
    print(f'sample_map: {path}', flush=True)
    return 0


if __name__ == '__main__':
    sys.exit(main())
