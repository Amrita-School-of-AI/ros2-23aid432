"""Show a URDF or xacro file in RViz with sliders for its movable joints.

Usage:
  ros2 launch course_bringup view_urdf.launch.py model:=/full/path/robot.urdf.xacro
  ros2 launch course_bringup view_urdf.launch.py model:=... gui:=false

Starts robot_state_publisher (URDF to TF), joint_state_publisher_gui
(sliders that publish /joint_states) and RViz with urdf_tutorial's
configuration, whose fixed frame is base_link.
"""

import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.conditions import IfCondition, UnlessCondition
from launch.substitutions import Command, LaunchConfiguration
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue


def generate_launch_description():
    model = LaunchConfiguration('model')
    gui = LaunchConfiguration('gui')
    rviz_config = os.path.join(
        get_package_share_directory('urdf_tutorial'), 'rviz', 'urdf.rviz')

    robot_description = ParameterValue(
        Command(['xacro ', model]), value_type=str)

    return LaunchDescription([
        DeclareLaunchArgument(
            'model', description='Full path to a .urdf or .urdf.xacro file'),
        DeclareLaunchArgument('gui', default_value='true'),
        Node(
            package='robot_state_publisher',
            executable='robot_state_publisher',
            parameters=[{'robot_description': robot_description}],
        ),
        Node(
            package='joint_state_publisher_gui',
            executable='joint_state_publisher_gui',
            condition=IfCondition(gui),
        ),
        Node(
            package='joint_state_publisher',
            executable='joint_state_publisher',
            condition=UnlessCondition(gui),
        ),
        Node(
            package='rviz2',
            executable='rviz2',
            arguments=['-d', rviz_config],
        ),
    ])
