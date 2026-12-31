// One turn of a spinning LiDAR on the car.
#pragma once

#include <cstdint>
#include <vector>

#include "surface.hpp"

namespace conduit_demo_autoware_lidar
{

// A frame in another one: its axes as the columns of `turn`, row by row, and its place.
struct Pose
{
  std::array<float, 9> turn = {1, 0, 0, 0, 1, 0, 0, 0, 1};
  Vec3 place{};

  static Pose from_quaternion(double x, double y, double z, double w, const Vec3 & place);

  Vec3 rotate(const Vec3 & v) const;
  Vec3 rotate_back(const Vec3 & v) const;
};

// A road user: a box around `pose`, the middle of it.
struct Box
{
  Pose pose;
  Vec3 size;  // length, width, height
};

struct Lidar
{
  int rings = 64;
  int columns = 1200;
  float lowest_deg = -25.0F;
  float highest_deg = 15.0F;
  float nearest = 2.5F;  // the car itself is nearer than this
  float farthest = 100.0F;
  Vec3 place = {0.9F, 0.0F, 2.0F};  // on the car, from the middle of the rear axle
};

// The layout of autoware::point_types::PointXYZIRC, which Autoware's nodes read.
struct Return
{
  float x, y, z;  // in the car's frame
  std::uint8_t intensity;
  std::uint8_t return_type;
  std::uint16_t channel;  // the ring, from the lowest
};
static_assert(sizeof(Return) == 16);

// What the LiDAR on a car at `car` sees of the map and of the road users, column by column.
// `car` and the boxes are in the frame of the surface's points. A beam that meets nothing
// leaves no point.
std::vector<Return> scan(
  const Surface & surface, const std::vector<Box> & road_users, const Pose & car,
  const Lidar & lidar);

}  // namespace conduit_demo_autoware_lidar
