"""Start Gazebo Harmonic with a TurtleBot 3 Waffle and the ROS 2 bridge.

The robot model, meshes and the sandbox world come from the Jazzy package
nav2_minimal_tb3_sim, the same files Nav2 uses for its own simulation. This
file adds three things: a choice of world, an RGB camera on the robot
(the upstream model only has a depth camera), and a switch to leave the
bridge out so that it can be started by hand.

Usage:
  ros2 launch course_bringup tb3_sim.launch.py
  ros2 launch course_bringup tb3_sim.launch.py world:=colour
  ros2 launch course_bringup tb3_sim.launch.py bridge:=false
  ros2 launch course_bringup tb3_sim.launch.py headless:=true

Arguments:
  world       sandbox (default), empty, colour, or a full path to an SDF file
  headless    true runs the Gazebo server only, without its window
  bridge      false skips ros_gz_bridge (Lab 5 starts it by hand)
  rgb_camera  false spawns the upstream model unchanged
  x_pose, y_pose, yaw   spawn pose; the default depends on the world
"""

import os
import tempfile
from pathlib import Path

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import (AppendEnvironmentVariable, DeclareLaunchArgument,
                            IncludeLaunchDescription, LogInfo, OpaqueFunction)
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch_ros.actions import Node
import xacro

ROBOT_NAME = 'turtlebot3_waffle'

# Spawn pose per world. The sandbox pose is the one nav2_bringup uses, so a
# map built here lines up with tb3_simulation_launch.py later (Lab 12).
DEFAULT_POSE = {
    'sandbox': ('-2.0', '-0.5', '0.0'),
    'empty': ('0.0', '0.0', '0.0'),
    'colour': ('0.0', '0.0', '0.0'),
}

# An RGB camera sensor, placed in the upstream model's camera_link.
RGB_CAMERA_SDF = """
        <sensor name="course_rgb_camera" type="camera">
          <always_on>1</always_on>
          <update_rate>10</update_rate>
          <visualize>false</visualize>
          <pose>0 0 0 0 0 0</pose>
          <topic>/camera/image_raw</topic>
          <gz_frame_id>camera_rgb_optical_frame</gz_frame_id>
          <camera name="course_rgb">
            <horizontal_fov>1.047</horizontal_fov>
            <image>
              <width>320</width>
              <height>240</height>
              <format>R8G8B8</format>
            </image>
            <clip>
              <near>0.05</near>
              <far>8.0</far>
            </clip>
          </camera>
        </sensor>
"""


def world_file(choice, tb3_dir, course_dir):
    """Return a path to a plain SDF world for the chosen name or path."""
    named = {
        'sandbox': os.path.join(tb3_dir, 'worlds', 'tb3_sandbox.sdf.xacro'),
        'empty': os.path.join(tb3_dir, 'worlds', 'tb3_empty_world.sdf.xacro'),
        'colour': os.path.join(course_dir, 'worlds', 'colour_targets.sdf'),
    }
    path = named.get(choice, choice)
    if not os.path.isfile(path):
        raise RuntimeError(
            f"world '{choice}' not found; use sandbox, empty, colour or a path")
    if not path.endswith('.xacro'):
        return path
    # The upstream worlds are xacro files with a 'headless' switch that drops
    # the scene broadcaster. The GUI needs it, so always expand with false.
    sdf = xacro.process_file(path, mappings={'headless': 'false'}).toxml()
    out = tempfile.NamedTemporaryFile(
        mode='w', prefix='course_world_', suffix='.sdf', delete=False)
    out.write(sdf)
    out.close()
    return out.name


def robot_sdf(tb3_dir, add_rgb_camera):
    """Expand the upstream robot model and optionally add the RGB camera."""
    path = os.path.join(tb3_dir, 'urdf', 'gz_waffle.sdf.xacro')
    sdf = xacro.process_file(path, mappings={'namespace': ''}).toxml()
    if not add_rgb_camera:
        return sdf
    anchor = sdf.find('intel_realsense_r200_depth')
    end = sdf.find('</sensor>', anchor)
    if anchor < 0 or end < 0:
        raise RuntimeError('camera_link not found in the TurtleBot 3 model')
    end += len('</sensor>')
    return sdf[:end] + RGB_CAMERA_SDF + sdf[end:]


def launch_setup(context):
    tb3_dir = get_package_share_directory('nav2_minimal_tb3_sim')
    course_dir = get_package_share_directory('course_bringup')

    def arg(name):
        return context.launch_configurations[name]

    def is_true(name):
        return arg(name).lower() in ('true', '1', 'yes')

    choice = arg('world')
    world = world_file(choice, tb3_dir, course_dir)
    x0, y0, yaw0 = DEFAULT_POSE.get(choice, ('0.0', '0.0', '0.0'))
    x = arg('x_pose') or x0
    y = arg('y_pose') or y0
    yaw = arg('yaw') or yaw0

    gz_args = f'-r -s {world}' if is_true('headless') else f'-r {world}'
    gazebo = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(os.path.join(
            get_package_share_directory('ros_gz_sim'),
            'launch', 'gz_sim.launch.py')),
        launch_arguments={'gz_args': gz_args,
                          'on_exit_shutdown': 'true'}.items(),
    )

    spawn = Node(
        package='ros_gz_sim',
        executable='create',
        output='screen',
        arguments=[
            '-name', ROBOT_NAME,
            '-string', robot_sdf(tb3_dir, is_true('rgb_camera')),
            '-x', x, '-y', y, '-z', '0.01', '-Y', yaw,
        ],
    )

    with open(os.path.join(tb3_dir, 'urdf', 'turtlebot3_waffle.urdf')) as f:
        urdf = f.read()
    state_publisher = Node(
        package='robot_state_publisher',
        executable='robot_state_publisher',
        output='screen',
        parameters=[{'robot_description': urdf, 'use_sim_time': True}],
    )

    actions = [
        LogInfo(msg=f'course_bringup: world {world}, spawn at ({x}, {y})'),
        gazebo, spawn, state_publisher,
    ]
    if is_true('bridge'):
        actions.append(Node(
            package='ros_gz_bridge',
            executable='parameter_bridge',
            output='screen',
            parameters=[{
                'config_file': os.path.join(
                    course_dir, 'config', 'tb3_bridge.yaml'),
                'use_sim_time': True,
            }],
        ))
    return actions


def generate_launch_description():
    tb3_dir = get_package_share_directory('nav2_minimal_tb3_sim')
    return LaunchDescription([
        DeclareLaunchArgument('world', default_value='sandbox'),
        DeclareLaunchArgument('headless', default_value='false'),
        DeclareLaunchArgument('bridge', default_value='true'),
        DeclareLaunchArgument('rgb_camera', default_value='true'),
        DeclareLaunchArgument('x_pose', default_value=''),
        DeclareLaunchArgument('y_pose', default_value=''),
        DeclareLaunchArgument('yaw', default_value=''),
        # Gazebo finds the TurtleBot meshes and the sandbox model through
        # this path, exactly as nav2_minimal_tb3_sim's own launch file does.
        AppendEnvironmentVariable(
            'GZ_SIM_RESOURCE_PATH', os.path.join(tb3_dir, 'models')),
        AppendEnvironmentVariable(
            'GZ_SIM_RESOURCE_PATH', str(Path(tb3_dir).parent.resolve())),
        OpaqueFunction(function=launch_setup),
    ])
