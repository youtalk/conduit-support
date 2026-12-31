# Conduit Autoware demo: Autoware Core's map, planning, control and API from the ROS
# packages, the planning simulator built from its source (it has no package), and four road
# users and a simulated LiDAR of our own, behind their own Zenoh router or on the graph of
# the router pair.sh starts. No localization, no detection, no GPU. Jazzy only: the
# newest distribution Autoware Core is released for. Built from the repository root
# (docker/demo-autoware/README.md):
#   docker build -f docker/demo-autoware/Dockerfile -t conduit-demo-autoware:dev .
#   docker run --rm -p 7447:7447 conduit-demo-autoware:dev
FROM ros:jazzy

ENV DEBIAN_FRONTEND=noninteractive

# The launch packages (autoware-core-*) bring the nodes they start.
RUN apt-get update && apt-get install -y --no-install-recommends \
    ros-jazzy-rmw-zenoh-cpp \
    ros-jazzy-autoware-core-api \
    ros-jazzy-autoware-core-control \
    ros-jazzy-autoware-core-map \
    ros-jazzy-autoware-core-planning \
    ros-jazzy-autoware-core-vehicle \
    ros-jazzy-autoware-global-parameter-loader \
    ros-jazzy-autoware-ground-filter \
    ros-jazzy-autoware-pose-initializer \
    ros-jazzy-autoware-sample-sensor-kit-description \
    ros-jazzy-autoware-sample-vehicle-description \
    ros-jazzy-autoware-cmake \
    ros-jazzy-autoware-lanelet2-extension \
    ros-jazzy-pybind11-vendor \
    python3-dev \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /ros2_ws

# autoware_simple_planning_simulator 1.2.0 (Apache 2.0). Its dummy perception needs the
# trackers this image does not have. ament_cmake refuses the unused EXPORT_LIBRARY_TARGETS.
ARG SIMULATOR=1f083a36766363b047505d1ee501d2d218951a6c
RUN mkdir -p src/simulator \
    && curl -fsSL "https://github.com/autowarefoundation/autoware_simple_planning_simulator/archive/${SIMULATOR}.tar.gz" \
    | tar -xz --strip-components=1 -C src/simulator \
    && rm -r src/simulator/autoware_dummy_perception_publisher \
    && sed -i 's/(EXPORT_LIBRARY_TARGETS)/()/' \
      src/simulator/autoware_learning_based_vehicle_model/CMakeLists.txt \
    && . /opt/ros/jazzy/setup.sh \
    && colcon build --event-handlers console_direct- \
      --cmake-args -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=OFF \
    && mv src/simulator/LICENSE install/autoware_simple_planning_simulator/ \
    && rm -rf build log src

# conduit_demo for its name check; its own robots are not in this image.
COPY ros/conduit_demo src/conduit_demo
COPY ros/conduit_demo_autoware src/conduit_demo_autoware
COPY ros/conduit_demo_autoware_lidar src/conduit_demo_autoware_lidar
RUN . /opt/ros/jazzy/setup.sh \
    && colcon build --event-handlers console_direct- \
      --cmake-args -DCMAKE_BUILD_TYPE=Release \
    && rm -rf build log

# The mesh helper, as the site serves it.
COPY meshes/meshes.py /opt/conduit/meshes.py

ENV RMW_IMPLEMENTATION=rmw_zenoh_cpp
COPY docker/demo-autoware/entrypoint.sh /entrypoint.sh
RUN chmod +x /entrypoint.sh
ENTRYPOINT ["/entrypoint.sh"]
CMD ["standalone"]
# ros2 launch, PID 1 after the entrypoint, shuts its nodes down on SIGINT but ignores
# SIGTERM, so `docker stop` would wait out its timeout and kill everything.
STOPSIGNAL SIGINT
