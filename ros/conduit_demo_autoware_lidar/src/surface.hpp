// The surface that the points of a map lie on, for rays to meet.
#pragma once

#include <array>
#include <cstddef>
#include <cstdint>
#include <vector>

namespace conduit_demo_autoware_lidar
{

using Vec3 = std::array<float, 3>;

struct Hit
{
  float distance;  // infinite when the ray meets nothing
  float cosine;    // of the angle between the ray and the surface's normal, 0 to 1
};

// A cloud has no surface: between two of its points a ray passes through. So the space is
// cut into voxels, and in each voxel the points stand for the plane that fits them best. A
// map of 0.2 m between the points is closed at voxels of 0.4 m, and its walls and its road
// stay flat to a few centimetres. Points without a plane stand for a small ball: poles,
// wires and leaves.
//
// Rays skip the empty air: blocks of 4 x 4 x 4 voxels know how far the next block with a
// point is.
class Surface
{
public:
  // `points` are x, y and z, one after the other, in metres.
  Surface(const std::vector<Vec3> & points, float voxel);

  // The first surface on the way from `origin` along the unit vector `direction`, between
  // `nearest` and `farthest` metres. `origin` is in the frame of the points.
  Hit cast(const Vec3 & origin, const Vec3 & direction, float nearest, float farthest) const;

  std::size_t voxels() const {return voxels_.size();}

private:
  struct Voxel
  {
    Vec3 centre;  // of its points, from the grid's corner
    Vec3 normal;  // zero for a ball
  };

  static constexpr int kBlock = 4;

  std::size_t block_of(const std::array<int, 3> & voxel) const;
  static int in_block(const std::array<int, 3> & voxel);
  Hit meet(
    const Voxel & voxel, const Vec3 & origin, const Vec3 & direction, float enter,
    float leave) const;

  float voxel_;
  Vec3 corner_{};
  std::array<int, 3> blocks_{};
  std::vector<std::uint8_t> clearance_;  // of a block, in blocks: 0 has points itself
  std::vector<std::int32_t> first_;      // of a block: where its voxels start in index_
  std::vector<std::int32_t> index_;      // into voxels_, -1 for a voxel without points
  std::vector<Voxel> voxels_;
};

}  // namespace conduit_demo_autoware_lidar
