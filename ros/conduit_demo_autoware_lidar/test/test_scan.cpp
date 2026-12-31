// The simulated LiDAR's core, without ROS:
//
//   c++ -std=c++17 -Wall -Wextra -Isrc -o /tmp/test_scan \\
//     test/test_scan.cpp src/scan.cpp src/surface.cpp && /tmp/test_scan
//
// Prints what fails; exit 1 when anything does.

#include <algorithm>
#include <cmath>
#include <cstdio>
#include <vector>

#include "scan.hpp"
#include "surface.hpp"

using namespace conduit_demo_autoware_lidar;  // NOLINT

static int failures = 0;

#define CHECK(what) \
  do { \
    if (!(what)) { \
      std::printf("%s:%d: not true: %s\n", __FILE__, __LINE__, #what); \
      ++failures; \
    } \
  } while (false)

static bool near(float a, float b, float tolerance) {return std::abs(a - b) <= tolerance;}

// A flat road 80 m by 80 m at z 0 with a point every 0.2 m, and a wall 8 m high at x 20,
// which runs from y -10 to y 10.
static std::vector<Vec3> road_and_wall()
{
  std::vector<Vec3> points;
  for (int i = -200; i <= 200; ++i) {
    for (int j = -200; j <= 200; ++j) {
      points.push_back({0.2F * static_cast<float>(i), 0.2F * static_cast<float>(j), 0.0F});
    }
  }
  for (int j = -50; j <= 50; ++j) {
    for (int k = 0; k <= 40; ++k) {
      points.push_back({20.0F, 0.2F * static_cast<float>(j), 0.2F * static_cast<float>(k)});
    }
  }
  return points;
}

static Vec3 towards(float x, float y, float z)
{
  const float n = std::sqrt(x * x + y * y + z * z);
  return {x / n, y / n, z / n};
}

static void a_ray_meets_the_surface()
{
  const Surface surface(road_and_wall(), 0.4F);
  const Vec3 eye = {0.0F, 0.0F, 2.0F};

  const Hit wall = surface.cast(eye, towards(1, 0, 0), 0.0F, 100.0F);
  CHECK(near(wall.distance, 20.0F, 0.05F));
  CHECK(near(wall.cosine, 1.0F, 0.02F));

  const Hit road = surface.cast(eye, towards(-1, 0, -0.2F), 0.0F, 100.0F);
  CHECK(near(road.distance, 10.0F * std::sqrt(1.04F), 0.1F));

  CHECK(std::isinf(surface.cast(eye, towards(-1, 0, 0.1F), 0.0F, 100.0F).distance));
  CHECK(std::isinf(surface.cast(eye, towards(1, 0, 0), 0.0F, 19.0F).distance));  // too far
  // From below the road and from outside the grid.
  CHECK(near(surface.cast({3, 3, -1}, towards(0, 0, 1), 0.0F, 9.0F).distance, 1.0F, 0.05F));
  CHECK(std::isinf(surface.cast({500, 0, 2}, towards(1, 0, 0), 0.0F, 100.0F).distance));
}

static void no_ray_slips_through()
{
  const Surface surface(road_and_wall(), 0.4F);
  int missed = 0, off = 0, rays = 0;
  for (int i = 0; i < 400; ++i) {
    for (int j = 0; j < 40; ++j) {
      const float y = -9.0F + 0.045F * static_cast<float>(i);
      const float z = 0.6F + 0.17F * static_cast<float>(j);
      const Hit hit = surface.cast({0, 0, 2}, towards(20, y, z - 2), 0.0F, 100.0F);
      ++rays;
      missed += std::isinf(hit.distance);
      off += !near(
        hit.distance, std::sqrt(400.0F + y * y + (z - 2) * (z - 2)), 0.1F);
    }
  }
  CHECK(rays == 16000);
  CHECK(missed == 0);
  CHECK(off == 0);
}

static void a_thin_pole_is_met()
{
  std::vector<Vec3> points = {{-30, -30, 0}, {30, 30, 10}};
  for (int k = 0; k < 12; ++k) {
    points.push_back({10.0F, 0.0F, 0.35F * static_cast<float>(k)});
  }
  const Surface surface(points, 0.4F);
  CHECK(near(surface.cast({0, 0, 1.4F}, towards(1, 0, 0), 0.0F, 50.0F).distance, 10.0F, 0.3F));
  CHECK(std::isinf(surface.cast({0, 0, 1.4F}, towards(1, 0.1F, 0), 0.0F, 50.0F).distance));
}

static void a_turn_of_the_lidar()
{
  const Surface surface(road_and_wall(), 0.4F);
  // The car stands at (2, 1), and looks along +y: the wall is on its right.
  const float half = std::sqrt(0.5F);
  const Pose car = Pose::from_quaternion(0, 0, half, half, {2.0F, 1.0F, 0.0F});
  Lidar lidar;
  lidar.rings = 32;
  lidar.columns = 720;
  const auto returns = scan(surface, {}, car, lidar);
  CHECK(returns.size() > 10000);
  CHECK(returns.size() < 32U * 720U);  // the beams into the sky leave no point

  int wall = 0, road = 0, nowhere = 0;
  for (const auto & point : returns) {
    // The wall is the plane y = -18 in the car's frame, the road the plane z = 0.
    if (near(point.y, -18.0F, 0.15F) && point.z > 0.1F) {
      ++wall;
    } else if (near(point.z, 0.0F, 0.1F)) {
      ++road;
    } else {
      ++nowhere;
    }
    CHECK(point.channel < 32);
    CHECK(point.intensity > 0);
    CHECK(point.return_type == 1);
  }
  CHECK(wall > 500);
  CHECK(road > 5000);
  CHECK(nowhere < 10);  // in the corner of the wall and the road
}

static void road_users_are_seen_and_hide_what_is_behind_them()
{
  const Surface surface(road_and_wall(), 0.4F);
  const Pose car;  // at the origin, along +x
  const Box truck = {
    Pose::from_quaternion(0, 0, 0, 1, {10.0F, 0.0F, 1.5F}), {7.5F, 2.3F, 3.0F}};
  const Lidar lidar;
  const auto alone = scan(surface, {}, car, lidar);
  const auto together = scan(surface, {truck}, car, lidar);

  const auto on_its_back = [](const Return & p) {
      return near(p.x, 6.25F, 0.02F) && std::abs(p.y) < 1.16F && p.z > 0.1F && p.z < 3.01F;
    };
  const auto behind = [](const Return & p) {
      return p.x > 14.0F && std::abs(p.y) < 1.0F && p.z < 2.0F;
    };
  CHECK(std::count_if(alone.begin(), alone.end(), on_its_back) == 0);
  CHECK(std::count_if(together.begin(), together.end(), on_its_back) > 200);
  CHECK(std::count_if(alone.begin(), alone.end(), behind) > 100);
  CHECK(std::count_if(together.begin(), together.end(), behind) == 0);
}

static void a_map_without_points()
{
  const Surface surface({}, 0.4F);
  CHECK(surface.voxels() == 0);
  CHECK(std::isinf(surface.cast({0, 0, 0}, towards(1, 0, 0), 0.0F, 100.0F).distance));
  CHECK(scan(surface, {}, Pose(), Lidar()).empty());
}

int main()
{
  a_ray_meets_the_surface();
  no_ray_slips_through();
  a_thin_pole_is_met();
  a_turn_of_the_lidar();
  road_users_are_seen_and_hide_what_is_behind_them();
  a_map_without_points();
  std::printf(failures ? "%d checks failed\n" : "all checks passed\n", failures);
  return failures ? 1 : 0;
}
