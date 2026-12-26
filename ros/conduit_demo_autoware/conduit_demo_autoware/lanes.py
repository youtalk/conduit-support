"""The lanes of a Lanelet2 map (lanelet2_map.osm), as centre lines in the map's frame.

The sample map holds latitudes and longitudes and names the MGRS projection
(map_projector_info.yaml), so x and y are the metres inside its 100 km square, as
Autoware's map loader projects them.
"""

import math
import xml.etree.ElementTree as ElementTree

# WGS84, and UTM's scale on the central meridian.
_SEMI_MAJOR = 6378137.0
_FLATTENING = 1.0 / 298.257223563
_SCALE = 0.9996
_SQUARE = 100000.0


def mgrs_metres(latitude, longitude):
    """(x, y) inside the 100 km MGRS square of a point on the northern hemisphere: the UTM
    projection (Krueger's series to the third order, below a millimetre)."""
    zone = int((longitude + 180.0) // 6.0) + 1
    from_meridian = math.radians(longitude - (zone * 6.0 - 183.0))
    phi = math.radians(latitude)
    n = _FLATTENING / (2.0 - _FLATTENING)
    radius = _SEMI_MAJOR / (1.0 + n) * (1.0 + n ** 2 / 4.0 + n ** 4 / 64.0)
    series = (n / 2.0 - 2.0 * n ** 2 / 3.0 + 5.0 * n ** 3 / 16.0,
              13.0 * n ** 2 / 48.0 - 3.0 * n ** 3 / 5.0,
              61.0 * n ** 3 / 240.0)
    e = 2.0 * math.sqrt(n) / (1.0 + n)
    t = math.sinh(math.atanh(math.sin(phi)) - e * math.atanh(e * math.sin(phi)))
    xi = math.atan2(t, math.cos(from_meridian))
    eta = math.atanh(math.sin(from_meridian) / math.sqrt(1.0 + t * t))
    easting = eta + sum(a * math.cos(2 * j * xi) * math.sinh(2 * j * eta)
                        for j, a in enumerate(series, 1))
    northing = xi + sum(a * math.sin(2 * j * xi) * math.cosh(2 * j * eta)
                        for j, a in enumerate(series, 1))
    return ((500000.0 + _SCALE * radius * easting) % _SQUARE,
            (_SCALE * radius * northing) % _SQUARE)


def length(line):
    return sum(math.dist(a[:2], b[:2]) for a, b in zip(line, line[1:]))


def resample(line, count):
    """`count` points at equal distances along a line, its ends included."""
    total = length(line)
    points, passed, index = [], 0.0, 0
    for step in range(count):
        wanted = total * step / (count - 1)
        while index < len(line) - 2 and passed + length(line[index:index + 2]) < wanted:
            passed += length(line[index:index + 2])
            index += 1
        a, b = line[index], line[index + 1]
        part = min(1.0, (wanted - passed) / (length([a, b]) or 1.0))
        points.append(tuple(p + (q - p) * part for p, q in zip(a, b)))
    return points


def centre_line(left, right):
    """The line between a lane's two bounds, in the lane's direction. A file may store
    either bound in either direction: the ends are paired by distance, and a lane has its
    left bound on its left."""
    if (math.dist(left[0][:2], right[0][:2]) + math.dist(left[-1][:2], right[-1][:2]) >
            math.dist(left[0][:2], right[-1][:2]) + math.dist(left[-1][:2], right[0][:2])):
        right = right[::-1]
    a, b, c = left[0], left[-1], right[0]
    if (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]) > 0.0:
        left, right = left[::-1], right[::-1]
    count = max(2, math.ceil(max(length(left), length(right))) + 1)
    return [tuple((p + q) / 2.0 for p, q in zip(l, r))
            for l, r in zip(resample(left, count), resample(right, count))]


def read_lanes(path, ids):
    """{lanelet id: centre line [(x, y, z), ...]} of the lanelets `ids` of a map file.
    KeyError names a lanelet the map does not have."""
    root = ElementTree.parse(path).getroot()

    def tags(element):
        return {tag.get('k'): tag.get('v') for tag in element.iter('tag')}

    nodes = {node.get('id'): node for node in root.iter('node')}
    ways = {way.get('id'): [nd.get('ref') for nd in way.iter('nd')]
            for way in root.iter('way')}
    relations = {relation.get('id'): relation for relation in root.iter('relation')}

    def point(ref):
        node = nodes[ref]
        return (*mgrs_metres(float(node.get('lat')), float(node.get('lon'))),
                float(tags(node).get('ele', 0.0)))

    lanes = {}
    for lane in ids:
        members = {member.get('role'): member.get('ref')
                   for member in relations[str(lane)].iter('member')
                   if member.get('type') == 'way'}
        lanes[lane] = centre_line(*([point(ref) for ref in ways[members[side]]]
                                    for side in ('left', 'right')))
    return lanes
