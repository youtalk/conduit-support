"""Reading lanes from a Lanelet2 map, tested without ROS and without the sample map."""

import math

from conduit_demo_autoware.lanes import centre_line, length, mgrs_metres, read_lanes, resample
import pytest


def test_mgrs_metres():
    # A node of the sample map, and the place of Autoware's own marker for it.
    assert mgrs_metres(35.90213113866, 139.93216783326) == pytest.approx(
        (3638.295, 73620.054), abs=0.005)
    # On the central meridian of a zone: 500 km east, so 0 in its square.
    assert mgrs_metres(35.0, 141.0)[0] == pytest.approx(0.0, abs=1e-6)


def test_resample_keeps_the_ends_and_the_distances():
    points = resample([(0.0, 0.0, 0.0), (1.0, 0.0, 0.0), (4.0, 0.0, 3.0)], 5)
    assert [point[0] for point in points] == pytest.approx([0.0, 1.0, 2.0, 3.0, 4.0])
    assert points[-1][2] == pytest.approx(3.0)
    assert length(points) == pytest.approx(4.0)


@pytest.mark.parametrize('turn_left', [False, True])
@pytest.mark.parametrize('turn_right', [False, True])
def test_a_lane_runs_with_its_left_bound_on_its_left(turn_left, turn_right):
    left = [(0.0, 3.0, 1.0), (10.0, 3.0, 1.0)]
    right = [(0.0, 0.0, 1.0), (5.0, 0.0, 1.0), (10.0, 0.0, 1.0)]
    line = centre_line(left[::-1] if turn_left else left, right[::-1] if turn_right else right)
    assert line[0] == pytest.approx((0.0, 1.5, 1.0))
    assert line[-1] == pytest.approx((10.0, 1.5, 1.0))
    # The other bound on the left: the lane runs the other way.
    assert centre_line(right, left)[0] == pytest.approx((10.0, 1.5, 1.0))


def test_read_lanes(tmp_path):
    def node(name, latitude, longitude, height):
        return (f"<node id='{name}' lat='{latitude}' lon='{longitude}'>"
                f"<tag k='ele' v='{height}'/></node>")

    # 3 m wide and 11 m long, to the east (0.0001 degrees of latitude are 11.1 m).
    south, north = 35.0, 35.0 + 3.0 / 111000.0
    path = tmp_path / 'lanelet2_map.osm'
    path.write_text(
        '<osm>' + node(1, north, 141.001, 5.0) + node(2, north, 141.00112, 6.0)
        + node(3, south, 141.001, 5.0) + node(4, south, 141.00112, 6.0)
        + "<way id='10'><nd ref='1'/><nd ref='2'/></way>"
        + "<way id='11'><nd ref='3'/><nd ref='4'/></way>"
        + "<relation id='7'><member type='way' role='left' ref='10'/>"
        + "<member type='way' role='right' ref='11'/>"
        + "<member type='relation' role='regulatory_element' ref='99'/></relation></osm>")
    line = read_lanes(str(path), [7])[7]
    assert length(line) == pytest.approx(10.95, abs=0.1)
    assert line[0][0] < line[-1][0]
    assert (line[0][2], line[-1][2]) == (5.0, 6.0)
    assert math.isclose(line[0][1], mgrs_metres((south + north) / 2.0, 141.001)[1], abs_tol=0.01)
    with pytest.raises(KeyError):
        read_lanes(str(path), [8])
