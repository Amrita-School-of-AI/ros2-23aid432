---
title: "Lab PC Requirements"
kicker: Lab setup · For the systems administrator
subtitle: What each lab PC needs for the fifteen labs of Introduction to ROS2, and how to keep sixty machines on one network from seeing each other's ROS traffic.
footer: "23AID432 · Lab PC Requirements"
meta:
  - {k: "Machines", v: "60 per lab, one student each"}
  - {k: "OS", v: "Ubuntu 24.04 LTS, 64-bit"}
  - {k: "Install", v: "06-labs/env/install-ubuntu.sh"}
  - {k: "Needed by", v: "Week 1"}
  - {k: "Network", v: "github.com reachable from every PC"}
---


## Software

Ubuntu 24.04 LTS (amd64) with ROS 2 Jazzy. Run `install-ubuntu.sh` (course repository)
as a user with sudo rights, on each PC or in the master image; it is idempotent. It installs the 24 packages of `ros-packages.txt`:
`ros-jazzy-` followed by `desktop`, `tf2-tools`, `rqt-tf-tree`, `turtle-tf2-py`, `xacro`,
`joint-state-publisher-gui`, `urdf-tutorial`, `rosbag2-storage-mcap`,
`launch-testing-ros`, `ros-gz`, `nav2-minimal-tb3-sim`, `navigation2`, `nav2-bringup`,
`slam-toolbox`, `cv-bridge`, `rqt-image-view`, `moveit`,
`moveit-resources-panda-moveit-config`, `ros2-control`, `ros2-controllers`, `pymoveit2`; and
`ros-dev-tools`, `python3-pytest`, `python3-opencv`; plus `git` and `mesa-utils`.
Gazebo Harmonic comes with `ros-jazzy-ros-gz`: no OSRF Gazebo repository is needed.

## Hardware

| | Minimum | Recommended |
|---|---|---|
| CPU, RAM | 4 cores, 8 GB | 6 cores, 16 GB |
| Disk | 15 GB for ROS, plus 2 GB per student account | 25 GB |
| Graphics | OpenGL 3.3 (Intel UHD 620 or AMD Vega or newer, Mesa) | NVIDIA GPU, proprietary driver |

Gazebo renders the camera and laser on the GPU (OGRE 2): `glxinfo -B` must show a
hardware renderer and OpenGL 3.3 or higher; thin clients and remote X sessions are not
suitable. Test: `gz sim -r shapes.sdf`.

## `ROS_DOMAIN_ID`: isolating sixty machines

PCs on one network with the same domain ID form one ROS graph: one student's teleop
would drive every turtle in the room. The ID sets the UDP ports (7400 + 250 × ID
and up). Valid IDs are 0 to 232, but on Linux only **0 to 101** stay clear of the
ephemeral ports (32768 to 60999). Unconfigured machines use 0.

**Scheme: one ID per bench, equal to the bench number**, 1 to 60, and 100 for the
instructor (two labs on one network: 50 benches each, second lab 51 to 100). Write the
number to `/etc/ros_domain_id`, put these lines in `/etc/profile.d/ros2-lab.sh` and
source it from `/etc/bash.bashrc`; the last line keeps discovery on the PC itself.
Check: with `ros2 run demo_nodes_cpp talker` on one PC, `ros2 topic list` on the next
must not show `/chatter`.

```bash
source /opt/ros/jazzy/setup.bash
export ROS_DOMAIN_ID=$(cat /etc/ros_domain_id 2>/dev/null || echo 0)
export ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST
```
