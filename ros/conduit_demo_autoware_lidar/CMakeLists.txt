cmake_minimum_required(VERSION 3.14)
project(conduit_demo_autoware_lidar)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
# A turn takes tens of milliseconds, and several times that without optimisation.
if(NOT CMAKE_BUILD_TYPE)
  set(CMAKE_BUILD_TYPE Release)
endif()
add_compile_options(-Wall -Wextra -Wpedantic)

find_package(ament_cmake REQUIRED)
find_package(autoware_perception_msgs REQUIRED)
find_package(nav_msgs REQUIRED)
find_package(rclcpp REQUIRED)
find_package(sensor_msgs REQUIRED)

add_executable(simulated_lidar src/simulated_lidar.cpp src/scan.cpp src/surface.cpp)
target_link_libraries(simulated_lidar
  ${autoware_perception_msgs_TARGETS} ${nav_msgs_TARGETS} ${sensor_msgs_TARGETS} rclcpp::rclcpp)
install(TARGETS simulated_lidar DESTINATION lib/${PROJECT_NAME})

ament_package()
