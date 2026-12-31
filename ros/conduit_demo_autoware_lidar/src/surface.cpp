#include "surface.hpp"

#include <algorithm>
#include <cmath>
#include <limits>

namespace conduit_demo_autoware_lidar
{

namespace
{

constexpr float kInfinity = std::numeric_limits<float>::infinity();
// Points that spread less than this on their second axis, in voxels, lie on a line: they
// have no plane.
constexpr double kLine = 0.12;
// A plane is met a little beyond its voxel too, or rays slip through where two voxels join.
constexpr float kOverlap = 0.35F;
// The radius of the ball that stands for points without a plane, in voxels.
constexpr float kBall = 0.4F;

float dot(const Vec3 & a, const Vec3 & b) {return a[0] * b[0] + a[1] * b[1] + a[2] * b[2];}

// The sums of some points, from a corner of their own.
struct Sums
{
  double count = 0.0;
  std::array<double, 3> sum{};
  std::array<double, 6> square{};  // xx, yy, zz, xy, xz, yz

  void add(double x, double y, double z)
  {
    count += 1.0;
    sum[0] += x, sum[1] += y, sum[2] += z;
    square[0] += x * x, square[1] += y * y, square[2] += z * z;
    square[3] += x * y, square[4] += x * z, square[5] += y * z;
  }

  // Takes the points of `other`, whose corner is at (x, y, z) from this one.
  void add(const Sums & other, double x, double y, double z)
  {
    const auto & s = other.sum;
    const double n = other.count;
    count += n;
    sum[0] += s[0] + n * x, sum[1] += s[1] + n * y, sum[2] += s[2] + n * z;
    square[0] += other.square[0] + 2.0 * x * s[0] + n * x * x;
    square[1] += other.square[1] + 2.0 * y * s[1] + n * y * y;
    square[2] += other.square[2] + 2.0 * z * s[2] + n * z * z;
    square[3] += other.square[3] + x * s[1] + y * s[0] + n * x * y;
    square[4] += other.square[4] + x * s[2] + z * s[0] + n * x * z;
    square[5] += other.square[5] + y * s[2] + z * s[1] + n * y * z;
  }

  // The normal of the plane that fits the points best, or zero when they have none.
  // `line` is the spread under which they lie on a line.
  Vec3 normal(double line) const
  {
    constexpr Vec3 kNone = {0.0F, 0.0F, 0.0F};
    if (count < 3.0) {
      return kNone;
    }
    const double x = sum[0] / count, y = sum[1] / count, z = sum[2] / count;
    // Points in one exact plane have no inverse without this.
    constexpr double kFloor = 1e-6;
    const double xx = square[0] / count - x * x + kFloor;
    const double yy = square[1] / count - y * y + kFloor;
    const double zz = square[2] / count - z * z + kFloor;
    const double xy = square[3] / count - x * y, xz = square[4] / count - x * z;
    const double yz = square[5] / count - y * z;
    // The adjugate of the covariance. Its trace over the covariance's is close to the
    // second largest variance when the least one is small.
    const double a = yy * zz - yz * yz, b = xz * yz - xy * zz, c = xy * yz - yy * xz;
    const double d = xx * zz - xz * xz, e = xy * xz - xx * yz, f = xx * yy - xy * xy;
    if (a + d + f < line * line * (xx + yy + zz)) {
      return kNone;
    }
    // The direction in which the points spread least, by power iteration on the adjugate.
    double p = 0.31, q = 0.42, r = 0.85;
    for (int turn = 0; turn < 24; ++turn) {
      const double u = a * p + b * q + c * r, v = b * p + d * q + e * r;
      const double w = c * p + e * q + f * r, length = std::sqrt(u * u + v * v + w * w);
      if (!(length > 0.0)) {
        return kNone;
      }
      p = u / length, q = v / length, r = w / length;
    }
    return {static_cast<float>(p), static_cast<float>(q), static_cast<float>(r)};
  }
};

}  // namespace

Surface::Surface(const std::vector<Vec3> & points, float voxel)
: voxel_(voxel)
{
  if (points.empty()) {
    return;
  }
  Vec3 low = points.front(), high = points.front();
  for (const auto & point : points) {
    for (int axis = 0; axis < 3; ++axis) {
      low[axis] = std::min(low[axis], point[axis]);
      high[axis] = std::max(high[axis], point[axis]);
    }
  }
  const float block = voxel_ * kBlock;
  for (int axis = 0; axis < 3; ++axis) {
    // One empty block around the points, so that a ray leaves the grid through air.
    corner_[axis] = low[axis] - block;
    blocks_[axis] = static_cast<int>((high[axis] - corner_[axis]) / block) + 2;
  }
  const std::size_t count = static_cast<std::size_t>(blocks_[0]) * blocks_[1] * blocks_[2];
  first_.assign(count, -1);

  std::vector<Sums> sums;
  std::vector<std::array<int, 3>> places;
  for (const auto & point : points) {
    std::array<int, 3> at;
    Vec3 from;
    for (int axis = 0; axis < 3; ++axis) {
      from[axis] = point[axis] - corner_[axis];
      at[axis] = static_cast<int>(from[axis] / voxel_);
    }
    auto & first = first_[block_of(at)];
    if (first < 0) {
      first = static_cast<std::int32_t>(index_.size());
      index_.resize(index_.size() + kBlock * kBlock * kBlock, -1);
    }
    auto & index = index_[first + in_block(at)];
    if (index < 0) {
      index = static_cast<std::int32_t>(sums.size());
      sums.emplace_back();
      places.push_back(at);
    }
    sums[index].add(
      from[0] - at[0] * voxel_, from[1] - at[1] * voxel_, from[2] - at[2] * voxel_);
  }
  voxels_.reserve(sums.size());
  for (std::size_t i = 0; i < sums.size(); ++i) {
    const auto & place = places[i];
    Voxel made;
    for (int axis = 0; axis < 3; ++axis) {
      made.centre[axis] = static_cast<float>(place[axis]) * voxel_ +
        static_cast<float>(sums[i].sum[axis] / sums[i].count);
    }
    made.normal = sums[i].normal(kLine * voxel_);
    if (made.normal == Vec3{}) {
      // The edge of a voxel cuts a row of points off a wall or a road: its plane is that of
      // the points around it too. A pole or a wire has none there either.
      Sums around;
      for (int n = 0; n < 27; ++n) {
        const std::array<int, 3> step = {n % 3 - 1, n / 3 % 3 - 1, n / 9 - 1};
        const std::array<int, 3> at = {
          place[0] + step[0], place[1] + step[1], place[2] + step[2]};
        const auto first = first_[block_of(at)];
        const auto index = first < 0 ? -1 : index_[first + in_block(at)];
        if (index >= 0) {
          around.add(sums[index], step[0] * voxel_, step[1] * voxel_, step[2] * voxel_);
        }
      }
      made.normal = around.normal(kLine * voxel_);
    }
    voxels_.push_back(made);
  }

  // How many steps of a chess king it is to the next block with points: two passes, each
  // over the half of the neighbours that the pass has been at.
  clearance_.assign(count, 255);
  for (std::size_t i = 0; i < count; ++i) {
    if (first_[i] >= 0) {
      clearance_[i] = 0;
    }
  }
  const auto pass = [this](int sign) {
      const auto range = [sign](int n, auto && body) {
          for (int i = 0; i < n; ++i) {
            body(sign > 0 ? i : n - 1 - i);
          }
        };
      range(
        blocks_[2], [&](int z) {
          range(
            blocks_[1], [&](int y) {
              range(
                blocks_[0], [&](int x) {
                  auto & here = clearance_[
                    (static_cast<std::size_t>(z) * blocks_[1] + y) * blocks_[0] + x];
                  for (int i = 0; i < 13; ++i) {
                    const int nx = x + sign * (i % 3 - 1), ny = y + sign * (i / 3 % 3 - 1);
                    const int nz = z + sign * (i / 9 - 1);
                    if (nx < 0 || ny < 0 || nz < 0 || nx >= blocks_[0] || ny >= blocks_[1] ||
                    nz >= blocks_[2])
                    {
                      continue;
                    }
                    const auto there = clearance_[
                      (static_cast<std::size_t>(nz) * blocks_[1] + ny) * blocks_[0] + nx];
                    here = std::min<int>(here, there + 1);
                  }
                });
            });
        });
    };
  pass(1);
  pass(-1);
}

std::size_t Surface::block_of(const std::array<int, 3> & voxel) const
{
  return (static_cast<std::size_t>(voxel[2] / kBlock) * blocks_[1] + voxel[1] / kBlock) *
         blocks_[0] + voxel[0] / kBlock;
}

int Surface::in_block(const std::array<int, 3> & voxel)
{
  return (voxel[2] % kBlock * kBlock + voxel[1] % kBlock) * kBlock + voxel[0] % kBlock;
}

Hit Surface::meet(
  const Voxel & voxel, const Vec3 & origin, const Vec3 & direction, float enter,
  float leave) const
{
  const Vec3 to = {
    voxel.centre[0] - origin[0], voxel.centre[1] - origin[1], voxel.centre[2] - origin[2]};
  const float along = dot(voxel.normal, direction);
  const float slack = kOverlap * voxel_;
  if (dot(voxel.normal, voxel.normal) > 0.5F) {
    if (std::abs(along) < 1e-3F) {
      return {kInfinity, 0.0F};
    }
    const float distance = dot(voxel.normal, to) / along;
    if (distance < enter - slack || distance > leave + slack) {
      return {kInfinity, 0.0F};
    }
    return {distance, std::abs(along)};
  }
  const float closest = dot(to, direction);
  if (dot(to, to) - closest * closest > kBall * kBall * voxel_ * voxel_) {
    return {kInfinity, 0.0F};
  }
  return {closest, 1.0F};
}

Hit Surface::cast(
  const Vec3 & origin, const Vec3 & direction, float nearest, float farthest) const
{
  constexpr Hit kNothing = {kInfinity, 0.0F};
  if (voxels_.empty()) {
    return kNothing;
  }
  const float block = voxel_ * kBlock;
  const Vec3 from = {
    origin[0] - corner_[0], origin[1] - corner_[1], origin[2] - corner_[2]};
  std::array<int, 3> step;
  Vec3 per_metre, per_voxel;
  for (int axis = 0; axis < 3; ++axis) {
    const bool still = std::abs(direction[axis]) < 1e-9F;
    step[axis] = still ? 0 : (direction[axis] > 0.0F ? 1 : -1);
    per_metre[axis] = still ? kInfinity : 1.0F / direction[axis];
    per_voxel[axis] = std::abs(per_metre[axis]) * voxel_;
  }
  const float nudge = 1e-3F * voxel_;

  float at = nearest;
  while (at < farthest) {
    std::array<int, 3> block_at;
    for (int axis = 0; axis < 3; ++axis) {
      block_at[axis] =
        static_cast<int>(std::floor((from[axis] + at * direction[axis]) / block));
      if (block_at[axis] < 0 || block_at[axis] >= blocks_[axis]) {
        return kNothing;
      }
    }
    const std::size_t here =
      (static_cast<std::size_t>(block_at[2]) * blocks_[1] + block_at[1]) * blocks_[0] +
      block_at[0];
    if (clearance_[here] > 1) {
      at += (clearance_[here] - 1) * block;
      continue;
    }
    float leave_block = kInfinity;
    for (int axis = 0; axis < 3; ++axis) {
      if (step[axis] != 0) {
        const float side = static_cast<float>(block_at[axis] + (step[axis] > 0)) * block;
        leave_block = std::min(leave_block, (side - from[axis]) * per_metre[axis]);
      }
    }
    if (clearance_[here] == 0) {
      // From voxel to voxel through the block: `next` is where the ray leaves the present
      // one on each axis.
      std::array<int, 3> in;
      Vec3 next;
      for (int axis = 0; axis < 3; ++axis) {
        const float place = (from[axis] + at * direction[axis]) / voxel_;
        in[axis] = std::clamp(
          static_cast<int>(place) - block_at[axis] * kBlock, 0, kBlock - 1);
        const int side = block_at[axis] * kBlock + in[axis] + (step[axis] > 0);
        next[axis] = step[axis] == 0 ? kInfinity :
          (static_cast<float>(side) * voxel_ - from[axis]) * per_metre[axis];
      }
      const std::int32_t * index = &index_[first_[here]];
      while (true) {
        const int axis = next[0] < next[1] ? (next[0] < next[2] ? 0 : 2) :
          (next[1] < next[2] ? 1 : 2);
        const float leave = next[axis];
        const auto voxel = index[(in[2] * kBlock + in[1]) * kBlock + in[0]];
        if (voxel >= 0) {
          const Hit hit = meet(voxels_[voxel], from, direction, at, leave);
          if (hit.distance >= nearest && hit.distance <= farthest) {
            return hit;
          }
        }
        at = std::max(at, leave);
        in[axis] += step[axis];
        if (in[axis] < 0 || in[axis] >= kBlock) {
          break;
        }
        next[axis] += per_voxel[axis];
      }
    }
    // A step past the side, or the next look is in the same block again.
    at = std::max(at, leave_block) + nudge;
  }
  return kNothing;
}

}  // namespace conduit_demo_autoware_lidar
