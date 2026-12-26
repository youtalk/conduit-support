"""check_conflicts: does the ROS 2 graph already use a name of the Autoware demo?

The check of the Robots demo (conduit_demo.check_conflicts, with its options and exit
status) with the names of this one. Autoware has some hundred names, all in namespaces of
its own, so the namespaces are listed: another Autoware on the graph, or a robot with the
frames `map` or `base_link`, would be disturbed by the demo's car and is a conflict.
"""

import sys

from conduit_demo import check_conflicts
from conduit_demo.names import is_node_service

NAMESPACES = (
    '/adapi/',
    '/api/',
    '/conduit/meshes/',
    '/control/',
    '/default_adapi/',
    '/localization/',
    '/map/',
    '/perception/',
    '/planning/',
    '/sensing/',
    '/simulation/',
    '/system/',
    '/vehicle/',
)
TOPICS = frozenset({
    '/conduit/types',
    '/initialpose',
    '/initialpose3d',
    '/joint_states',
    '/robot_description',
})
FRAMES = frozenset({'base_link', 'map'})


def find_conflicts(topics, services, actions, frames):
    """The names of a graph that the demo uses too, sorted and unique."""
    conflicts = {name for name in topics if name in TOPICS or name.startswith(NAMESPACES)}
    conflicts.update(name for name in services
                     if name.startswith(NAMESPACES) and not is_node_service(name))
    conflicts.update(name for name in actions if name.startswith(NAMESPACES))
    conflicts.update(frame for frame in (frame.lstrip('/') for frame in frames)
                     if frame in FRAMES)
    return sorted(conflicts)


def main(argv=None):
    return check_conflicts.main(argv, find_conflicts, 'Conduit Autoware demo')


if __name__ == '__main__':
    sys.exit(main())
