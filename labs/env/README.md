# Setting up ROS 2 Jazzy for the labs

Every lab runs on **ROS 2 Jazzy** with **Gazebo Harmonic**, on your own laptop: there
are no lab PCs. The step-by-step guide for every kind of laptop (native Ubuntu or
dual boot, WSL 2, VirtualBox, UTM on a Mac) is `handbook/ros2-setup-guide.pdf`. This
folder holds the files for a scripted install and two more routes (Docker and
RoboStack).

| Your machine | Route | Files |
|---|---|---|
| Ubuntu 24.04 (or Linux Mint 22, Pop!_OS 24.04) | A: native install | `install-ubuntu.sh`, `ros-packages.txt` |
| Windows 10 or 11 | A inside WSL 2 (preferred), or B | as for A, or `Dockerfile`, `compose.yaml` |
| Intel Mac, or any other Linux | B: Docker with a browser desktop | `Dockerfile`, `compose.yaml`, `start-desktop.sh` |
| Apple-silicon Mac (M1 to M4) | UTM virtual machine with Ubuntu 24.04, then A (setup guide, Route 4); C until week 5 | as for A; `pixi.toml` for C |

`ros-packages.txt` is the one list of packages the labs need. Route A installs it
with apt, route B installs the same list inside the image, and `pixi.toml` mirrors it
under conda names.

Plan for about 15 GB of free disk space and 8 GB of RAM (16 GB is more comfortable
once Gazebo, RViz and Nav2 run together).

## Route A: Ubuntu 24.04, native

```bash
git clone https://github.com/Amrita-School-of-AI/ros2-23aid432.git ~/ros2-23aid432
cd ~/ros2-23aid432/labs/env
./install-ubuntu.sh
```

The script prints each command before it runs it, skips anything already done, and
can be run again at any time to pick up packages added later in the semester. It
adds the ROS 2 apt repository, installs every package in `ros-packages.txt`, sets up
`rosdep`, adds `source /opt/ros/jazzy/setup.bash` to `~/.bashrc` and creates
`~/ros2_ws/src`. Use `--dry-run` to see what it would do without changing anything.

**Windows with WSL 2.** In PowerShell run `wsl --install -d Ubuntu-24.04`, restart,
open the Ubuntu terminal and follow route A. Windows 11 shows Gazebo and RViz windows
directly (WSLg). On Windows 10, use route B instead.

## Route B: Docker, desktop in the browser

Install Docker Desktop (Windows, macOS) or Docker Engine (Linux). Then, from this
folder:

```bash
mkdir -p ros2_ws/src          # your workspace, kept on your machine
docker compose up --build     # first run builds the image: 20 to 40 minutes
```

Open <http://localhost:6080/vnc.html> and click **Connect**. You get an XFCE desktop
with a terminal (Applications, Terminal Emulator) in which ROS 2 is already sourced.
`ros2_ws` in this folder appears inside the container as `~/ros2_ws`, so your code
stays on your machine when the container stops. Stop with `Ctrl+C`, start again
with `docker compose up`.

The desktop has no password, so `compose.yaml` publishes port 6080 on your own
machine only. The window size is set by `VNC_GEOMETRY` (default `1600x900`):
`VNC_GEOMETRY=1920x1080 docker compose up`.

## Route C: RoboStack with pixi (macOS, or Windows without WSL)

On a Mac this route covers the first four weeks. Gazebo support is partial, so move to a
UTM virtual machine (setup guide, Route 4) before week 5.

Install pixi (<https://pixi.sh>): on macOS `curl -fsSL https://pixi.sh/install.sh | bash`,
on Windows `winget install prefix-dev.pixi`. On Windows also install Visual Studio
2022 with the "Desktop development with C++" workload. Then make a workspace folder
and put `pixi.toml` in it:

```bash
mkdir -p ~/ros2_ws/src && cp pixi.toml ~/ros2_ws/
cd ~/ros2_ws
pixi install        # downloads several GB the first time
pixi shell          # a shell with ROS 2 active; use it for every lab command
```

Inside `pixi shell`, `ros2`, `colcon`, `rviz2` and `gz` behave as on Ubuntu. Build
with `colcon build --symlink-install` (Windows: `colcon build --merge-install`) and
source `install/setup.bash` (Windows: `install\setup.bat`) as the lab sheets say.

**Gazebo on macOS** cannot run its server and its window in one process. Start the
simulation without the window, then open the window in a second `pixi shell`:

```bash
ros2 launch course_bringup tb3_sim.launch.py headless:=true
gz sim -g          # in a second terminal
```

## Course packages

The labs use one course package, `course_bringup` (the TurtleBot 3 world, a world
with coloured targets, a URDF viewer). It lives in the course repository under
`ros2_ws/src/`. Copy it into your workspace and build it once:

```bash
git clone https://github.com/Amrita-School-of-AI/ros2-23aid432.git ~/ros2-23aid432   # if not done
cp -r ~/ros2-23aid432/ros2_ws/src/course_bringup ~/ros2_ws/src/
cd ~/ros2_ws
colcon build --symlink-install --packages-select course_bringup
source install/setup.bash
```

When the course package is updated, `git -C ~/ros2-23aid432 pull`, copy it again and
rebuild.

## Check your installation

Open a new terminal and run these one at a time. Each should open a window or print
without errors.

```bash
printenv ROS_DISTRO                                   # jazzy
ros2 run turtlesim turtlesim_node                     # a window with a turtle
gz sim --versions                                     # 8.x (Harmonic)
ros2 launch course_bringup tb3_sim.launch.py        # Gazebo with a TurtleBot 3
ros2 launch moveit_resources_panda_moveit_config demo.launch.py   # RViz with the Panda arm
```

## What each route lacks

| Route | Missing or different |
|---|---|
| A, native Ubuntu 24.04 | Nothing. This is the reference setup. |
| B, Docker | Nothing is missing from the package list. Graphics are software-rendered, so Gazebo runs slower (expect a real-time factor of 0.3 to 0.8, and a slow camera in Lab 13). The image is amd64 only: on Apple silicon it runs under emulation and is too slow for Gazebo, so use a UTM virtual machine there (setup guide, Route 4). |
| C, RoboStack | `pymoveit2` is not packaged by RoboStack; `pixi.toml` installs it from PyPI instead. `rqt_tf_tree` has no Windows build: use `ros2 run tf2_tools view_frames`. On macOS the Gazebo window must be started separately (above). Gazebo on native Windows is the least tested combination: if it fails, use WSL 2. |

## Keep ROS 2 on your own laptop

ROS 2 nodes find each other by multicast on the local network. Two laptops with the
same `ROS_DOMAIN_ID` on the same Wi-Fi see each other's topics, which in a classroom
of fifty laptops means driving someone else's turtle. Every laptop in this course
limits discovery to itself (`install-ubuntu.sh` adds this line for you):

```bash
echo "export ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST" >> ~/.bashrc
```

Docker containers are isolated anyway. A project team that needs to share topics
between its own laptops agrees on one `ROS_DOMAIN_ID` and sets the range to `SUBNET`
in those terminals only.

## When something goes wrong

| Symptom | Fix |
|---|---|
| `ros2: command not found` | Open a new terminal, or `source /opt/ros/jazzy/setup.bash`. |
| `Package 'course_bringup' not found` | `source ~/ros2_ws/install/setup.bash` in this terminal. |
| Gazebo window is black or crashes at start (VMs, old laptops) | `export LIBGL_ALWAYS_SOFTWARE=1` and launch again. |
| You see topics you did not create | `ROS_AUTOMATIC_DISCOVERY_RANGE` is not `LOCALHOST` in this terminal. |
| `docker compose up` says port 6080 is in use | Another container is running: `docker ps`, then `docker stop <name>`. |
| Files in `ros2_ws` are owned by root (Docker on Linux) | You started compose before creating `ros2_ws`; `sudo chown -R $USER ros2_ws`. |
