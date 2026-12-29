"""Runs what meshes.py does without ROS on the interpreter that runs this file: CI runs it
with RHEL 8's Python 3.6, the python3 of ROS 2 Humble on RHEL 8, which has no pytest.

It reads the smoke test's two descriptions, serves their files into a catalog and
compares the index with the files on the disk.

Usage: python3 py36.py PATH/TO/meshes.py
"""
import importlib.util
import io
import json
import os
import shutil
import sys
import tempfile
from contextlib import redirect_stdout

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import scene  # noqa: E402


def main():
    spec = importlib.util.spec_from_file_location("conduit_meshes_helper", sys.argv[1])
    meshes = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(meshes)

    work = tempfile.mkdtemp()
    try:
        scene.make(work)
        catalog = meshes.Catalog(lambda package: scene.share(work) if package == scene.PACKAGE else None)
        addresses = []
        lines = []
        named = {}
        for topic, urdf in sorted(scene.descriptions(work, 1).items()):
            named[topic] = meshes.read_description(urdf)
            addresses.extend(named[topic][1])
        start, stop = catalog.update(addresses)
        for topic, (name, own) in sorted(named.items()):
            lines.extend(meshes.description_lines(catalog, topic, name, own))
        lines.append(meshes.serving_line(catalog.index()))

        files, missing = scene.expected(work, 1)
        index = catalog.index()
        if sorted(entry["uri"] for entry in index["files"]) != sorted(files):
            sys.exit("files: %r" % index["files"])
        for entry in index["files"]:
            if entry["sha256"] != scene.sha256(files[entry["uri"]]):
                sys.exit("sha256 of %s" % entry["uri"])
            if entry["topic"] != "/conduit/meshes/f/h" + entry["sha256"][:16]:
                sys.exit("topic of %s" % entry["uri"])
        if dict((entry["uri"], entry["reason"]) for entry in index["missing"]) != missing:
            sys.exit("missing: %r" % index["missing"])
        if len(start) != 5 or stop:
            sys.exit("topics to start and stop: %d, %r" % (len(start), stop))
        if lines[-1] != "Serving 5 files (3.0 MB) on /conduit/meshes, 6 files not served. Ctrl-C stops.":
            sys.exit("last line: %r" % lines[-1])
        if json.loads(catalog.index_text()) != index:
            sys.exit("the index text is not the index")
    finally:
        shutil.rmtree(work)

    printed = io.StringIO()
    with redirect_stdout(printed):
        status = meshes.main(["--help"])
    if status != 0 or not printed.getvalue().startswith("Usage: meshes.py\n"):
        sys.exit("--help: %r %r" % (status, printed.getvalue()[:40]))
    print("meshes.py on Python %d.%d: ok" % sys.version_info[:2])


if __name__ == "__main__":
    main()
