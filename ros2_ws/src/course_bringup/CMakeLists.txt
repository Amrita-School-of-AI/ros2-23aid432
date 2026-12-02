cmake_minimum_required(VERSION 3.8)
project(course_bringup)

find_package(ament_cmake REQUIRED)

install(
  DIRECTORY launch config worlds
  DESTINATION share/${PROJECT_NAME}
)

install(
  PROGRAMS scripts/move_target.py
  DESTINATION lib/${PROJECT_NAME}
)

ament_package()
