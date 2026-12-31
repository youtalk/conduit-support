// simulated_lidar: the LiDAR of a car that has none, for the planning simulator.
//
// The simulator moves the car and has no sensors. This node looks at the point cloud map
// from the car's place and publishes what a LiDAR on the car's roof would return:
//
// - /sensing/lidar/concatenated/pointcloud (sensor_msgs/PointCloud2, 10 Hz, in base_link):
//   64 rings of 1,200 beams, the road users of /perception/object_recognition/objects
//   included. Buildings and road users hide what is behind them.
//
// The name, the frame and the layout (PointXYZIRC) are those of Autoware's sensing, so
// Autoware's own ground filter takes it from here. A turn carries the stamp of the pose it
// was taken from, whose transform is there already. Nothing comes until the map and a pose
// have arrived.

#include <chrono>
#include <cmath>
#include <cstring>
#include <functional>
#include <memory>
#include <optional>
#include <string>
#include <vector>

#include <autoware_perception_msgs/msg/predicted_objects.hpp>
#include <nav_msgs/msg/odometry.hpp>
#include <rclcpp/rclcpp.hpp>
#include <sensor_msgs/msg/point_cloud2.hpp>
#include <sensor_msgs/msg/point_field.hpp>
#include <sensor_msgs/point_cloud2_iterator.hpp>

#include "scan.hpp"
#include "surface.hpp"

namespace conduit_demo_autoware_lidar
{

using autoware_perception_msgs::msg::PredictedObjects;
using nav_msgs::msg::Odometry;
using sensor_msgs::msg::PointCloud2;
using sensor_msgs::msg::PointField;

class SimulatedLidar : public rclcpp::Node
{
public:
  SimulatedLidar()
  : Node("simulated_lidar")
  {
    lidar_.rings = static_cast<int>(declare_parameter("rings", lidar_.rings));
    lidar_.columns = static_cast<int>(declare_parameter("columns", lidar_.columns));
    lidar_.lowest_deg = parameter("lowest_deg", lidar_.lowest_deg);
    lidar_.highest_deg = parameter("highest_deg", lidar_.highest_deg);
    lidar_.farthest = parameter("farthest", lidar_.farthest);
    lidar_.place = {
      parameter("x", lidar_.place[0]), parameter("y", lidar_.place[1]),
      parameter("z", lidar_.place[2])};
    voxel_ = parameter("voxel", 0.4F);
    const double rate = declare_parameter("rate_hz", 10.0);

    cloud_ = create_publisher<PointCloud2>(
      "/sensing/lidar/concatenated/pointcloud", rclcpp::SensorDataQoS());
    map_ = create_subscription<PointCloud2>(
      "/map/pointcloud_map", rclcpp::QoS(1).transient_local(),
      [this](const PointCloud2 & map) {take(map);});
    car_ = create_subscription<Odometry>(
      "/localization/kinematic_state", 1,
      [this](const Odometry::ConstSharedPtr & pose) {pose_ = pose;});
    objects_ = create_subscription<PredictedObjects>(
      "/perception/object_recognition/objects", 1,
      [this](const PredictedObjects::ConstSharedPtr & objects) {road_users_ = objects;});
    timer_ = create_wall_timer(
      std::chrono::duration<double>(1.0 / rate), [this] {turn();});
  }

private:
  float parameter(const std::string & name, float value)
  {
    return static_cast<float>(declare_parameter(name, static_cast<double>(value)));
  }

  // The map's coordinates go into the tens of thousands of metres, where a float is good to
  // a centimetre. So everything is counted from a corner of the map.
  Vec3 local(double x, double y, double z) const
  {
    return {
      static_cast<float>(x - corner_[0]), static_cast<float>(y - corner_[1]),
      static_cast<float>(z - corner_[2])};
  }

  Pose local(const geometry_msgs::msg::Pose & pose) const
  {
    const auto & q = pose.orientation;
    return Pose::from_quaternion(
      q.x, q.y, q.z, q.w, local(pose.position.x, pose.position.y, pose.position.z));
  }

  void take(const PointCloud2 & map)
  {
    if (surface_) {
      return;
    }
    std::vector<Vec3> points;
    points.reserve(static_cast<std::size_t>(map.width) * map.height);
    sensor_msgs::PointCloud2ConstIterator<float> x(map, "x"), y(map, "y"), z(map, "z");
    for (; x != x.end(); ++x, ++y, ++z) {
      if (!std::isfinite(*x) || !std::isfinite(*y) || !std::isfinite(*z)) {
        continue;
      }
      if (points.empty()) {
        corner_ = {std::floor(*x), std::floor(*y), std::floor(*z)};
      }
      points.push_back(local(*x, *y, *z));
    }
    if (points.empty()) {
      RCLCPP_WARN(get_logger(), "the point cloud map is empty");
      return;
    }
    surface_.emplace(points, voxel_);
    RCLCPP_INFO(
      get_logger(), "%zu points of the map in %zu voxels", points.size(), surface_->voxels());
  }

  void turn()
  {
    // The simulator sends a pose more often than this. The same one twice means that it
    // stands still, and a second cloud of it would say nothing.
    if (!surface_ || !pose_ || pose_ == seen_from_) {
      return;
    }
    seen_from_ = pose_;
    std::vector<Box> boxes;
    if (road_users_) {
      for (const auto & object : road_users_->objects) {
        const auto & size = object.shape.dimensions;
        boxes.push_back(
          {local(object.kinematics.initial_pose_with_covariance.pose),
            {static_cast<float>(size.x), static_cast<float>(size.y),
              static_cast<float>(size.z)}});
      }
    }
    const auto returns = scan(*surface_, boxes, local(pose_->pose.pose), lidar_);

    auto cloud = std::make_unique<PointCloud2>();
    cloud->header.stamp = pose_->header.stamp;
    cloud->header.frame_id = "base_link";
    cloud->height = 1;
    cloud->width = static_cast<std::uint32_t>(returns.size());
    const auto field = [&cloud](const char * name, std::size_t offset, std::uint8_t type) {
        PointField made;
        made.name = name;
        made.offset = static_cast<std::uint32_t>(offset);
        made.datatype = type;
        made.count = 1;
        cloud->fields.push_back(made);
      };
    field("x", offsetof(Return, x), PointField::FLOAT32);
    field("y", offsetof(Return, y), PointField::FLOAT32);
    field("z", offsetof(Return, z), PointField::FLOAT32);
    field("intensity", offsetof(Return, intensity), PointField::UINT8);
    field("return_type", offsetof(Return, return_type), PointField::UINT8);
    field("channel", offsetof(Return, channel), PointField::UINT16);
    cloud->is_bigendian = false;
    cloud->point_step = sizeof(Return);
    cloud->row_step = cloud->point_step * cloud->width;
    cloud->data.resize(cloud->row_step);
    if (!returns.empty()) {
      std::memcpy(cloud->data.data(), returns.data(), cloud->data.size());
    }
    cloud->is_dense = true;
    cloud_->publish(std::move(cloud));
  }

  Lidar lidar_;
  float voxel_ = 0.4F;
  std::array<double, 3> corner_{};
  std::optional<Surface> surface_;
  Odometry::ConstSharedPtr pose_, seen_from_;
  PredictedObjects::ConstSharedPtr road_users_;

  rclcpp::Publisher<PointCloud2>::SharedPtr cloud_;
  rclcpp::Subscription<PointCloud2>::SharedPtr map_;
  rclcpp::Subscription<Odometry>::SharedPtr car_;
  rclcpp::Subscription<PredictedObjects>::SharedPtr objects_;
  rclcpp::TimerBase::SharedPtr timer_;
};

}  // namespace conduit_demo_autoware_lidar

int main(int argc, char ** argv)
{
  rclcpp::init(argc, argv);
  rclcpp::spin(std::make_shared<conduit_demo_autoware_lidar::SimulatedLidar>());
  rclcpp::shutdown();
  return 0;
}
