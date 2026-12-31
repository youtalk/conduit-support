#include "scan.hpp"

#include <algorithm>
#include <cmath>
#include <limits>
#include <utility>

namespace conduit_demo_autoware_lidar
{

namespace
{

constexpr float kInfinity = std::numeric_limits<float>::infinity();
constexpr float kRadians = 3.14159265F / 180.0F;
// autoware::point_types::ReturnType::SINGLE_STRONGEST
constexpr std::uint8_t kSingleStrongest = 1;
// Intensity as a LiDAR gives it, 0 to 255: paint returns more than asphalt and leaves.
constexpr float kMapIntensity = 90.0F;
constexpr float kRoadUserIntensity = 200.0F;

// Where a ray enters a box, both in the box's frame.
Hit enter(const Vec3 & origin, const Vec3 & direction, const Vec3 & size)
{
  float in = 0.0F, out = kInfinity, cosine = 0.0F;
  for (int axis = 0; axis < 3; ++axis) {
    const float half = size[axis] / 2.0F;
    if (std::abs(direction[axis]) < 1e-9F) {
      if (std::abs(origin[axis]) > half) {
        return {kInfinity, 0.0F};
      }
      continue;
    }
    float a = (-half - origin[axis]) / direction[axis];
    float b = (half - origin[axis]) / direction[axis];
    if (a > b) {
      std::swap(a, b);
    }
    if (a > in) {
      in = a;
      cosine = std::abs(direction[axis]);
    }
    out = std::min(out, b);
  }
  return in > 0.0F && in <= out ? Hit{in, cosine} : Hit{kInfinity, 0.0F};
}

std::uint8_t strength(float of_surface, const Hit & hit, float farthest)
{
  const float faded = of_surface * (0.4F + 0.6F * hit.cosine) *
    (1.0F - 0.5F * hit.distance / farthest);
  return static_cast<std::uint8_t>(std::clamp(faded, 1.0F, 255.0F));
}

}  // namespace

Pose Pose::from_quaternion(double x, double y, double z, double w, const Vec3 & place)
{
  const double n = std::sqrt(x * x + y * y + z * z + w * w);
  if (!(n > 0.0)) {
    return {{1, 0, 0, 0, 1, 0, 0, 0, 1}, place};
  }
  x /= n, y /= n, z /= n, w /= n;
  const auto f = [](double v) {return static_cast<float>(v);};
  return {
    {f(1 - 2 * (y * y + z * z)), f(2 * (x * y - z * w)), f(2 * (x * z + y * w)),
      f(2 * (x * y + z * w)), f(1 - 2 * (x * x + z * z)), f(2 * (y * z - x * w)),
      f(2 * (x * z - y * w)), f(2 * (y * z + x * w)), f(1 - 2 * (x * x + y * y))},
    place};
}

Vec3 Pose::rotate(const Vec3 & v) const
{
  return {
    turn[0] * v[0] + turn[1] * v[1] + turn[2] * v[2],
    turn[3] * v[0] + turn[4] * v[1] + turn[5] * v[2],
    turn[6] * v[0] + turn[7] * v[1] + turn[8] * v[2]};
}

Vec3 Pose::rotate_back(const Vec3 & v) const
{
  return {
    turn[0] * v[0] + turn[3] * v[1] + turn[6] * v[2],
    turn[1] * v[0] + turn[4] * v[1] + turn[7] * v[2],
    turn[2] * v[0] + turn[5] * v[1] + turn[8] * v[2]};
}

std::vector<Return> scan(
  const Surface & surface, const std::vector<Box> & road_users, const Pose & car,
  const Lidar & lidar)
{
  Vec3 origin = car.rotate(lidar.place);
  for (int axis = 0; axis < 3; ++axis) {
    origin[axis] += car.place[axis];
  }
  // The road users that a beam can meet, and the LiDAR's place as each of them sees it.
  std::vector<std::pair<const Box *, Vec3>> near;
  for (const auto & user : road_users) {
    const Vec3 to = {
      origin[0] - user.pose.place[0], origin[1] - user.pose.place[1],
      origin[2] - user.pose.place[2]};
    if (std::hypot(to[0], to[1]) < lidar.farthest + user.size[0]) {
      near.emplace_back(&user, user.pose.rotate_back(to));
    }
  }

  std::vector<Return> returns;
  returns.reserve(static_cast<std::size_t>(lidar.rings) * lidar.columns);
  const float step = lidar.rings > 1 ?
    (lidar.highest_deg - lidar.lowest_deg) / static_cast<float>(lidar.rings - 1) : 0.0F;
  for (int column = 0; column < lidar.columns; ++column) {
    const float azimuth =
      360.0F * kRadians * static_cast<float>(column) / static_cast<float>(lidar.columns);
    const float forward = std::cos(azimuth), left = std::sin(azimuth);
    for (int ring = 0; ring < lidar.rings; ++ring) {
      const float elevation =
        (lidar.lowest_deg + step * static_cast<float>(ring)) * kRadians;
      const float flat = std::cos(elevation);
      const Vec3 beam = {flat * forward, flat * left, std::sin(elevation)};
      const Vec3 direction = car.rotate(beam);

      Hit hit = surface.cast(origin, direction, lidar.nearest, lidar.farthest);
      float of_surface = kMapIntensity;
      for (const auto & [user, from] : near) {
        const Hit there = enter(from, user->pose.rotate_back(direction), user->size);
        if (there.distance < hit.distance && there.distance <= lidar.farthest) {
          hit = there;
          of_surface = kRoadUserIntensity;
        }
      }
      if (!std::isfinite(hit.distance)) {
        continue;
      }
      returns.push_back(
        {lidar.place[0] + hit.distance * beam[0], lidar.place[1] + hit.distance * beam[1],
          lidar.place[2] + hit.distance * beam[2],
          strength(of_surface, hit, lidar.farthest), kSingleStrongest,
          static_cast<std::uint16_t>(ring)});
    }
  }
  return returns;
}

}  // namespace conduit_demo_autoware_lidar
