# ROS 2 Jazzy with every lab package and a desktop you open in a web browser.
# Build and start with:  docker compose up --build
# Then open:              http://localhost:6080/vnc.html
#
# The image is amd64 only (the upstream osrf/ros image has no arm64 build).
# On an Apple-silicon Mac, use the pixi route instead.

FROM osrf/ros:jazzy-desktop

ENV DEBIAN_FRONTEND=noninteractive \
    LANG=C.UTF-8 \
    LC_ALL=C.UTF-8 \
    DISPLAY=:1 \
    LIBGL_ALWAYS_SOFTWARE=1

# Lab packages: the same list install-ubuntu.sh uses.
COPY ros-packages.txt /tmp/ros-packages.txt
RUN apt-get update \
 && sed -e 's/#.*//' -e 's/[[:space:]]//g' /tmp/ros-packages.txt \
    | grep -v '^$' | xargs apt-get install -y \
 && rm -rf /var/lib/apt/lists/*

# Browser desktop: TigerVNC server, noVNC web client, a light XFCE session.
RUN apt-get update \
 && apt-get install -y --no-install-recommends \
      tigervnc-standalone-server novnc websockify \
      xfce4 xfce4-terminal dbus-x11 x11-xserver-utils \
      mesa-utils sudo nano less git \
 && rm -rf /var/lib/apt/lists/*

# Work as the image's normal user (ubuntu, uid 1000), with sudo for apt.
RUN echo 'ubuntu ALL=(ALL) NOPASSWD:ALL' > /etc/sudoers.d/ubuntu \
 && chmod 0440 /etc/sudoers.d/ubuntu

COPY start-desktop.sh /usr/local/bin/start-desktop.sh
RUN chmod +x /usr/local/bin/start-desktop.sh

USER ubuntu
WORKDIR /home/ubuntu
RUN rosdep update \
 && mkdir -p /home/ubuntu/ros2_ws/src \
 && echo 'source /opt/ros/jazzy/setup.bash' >> /home/ubuntu/.bashrc \
 && echo '[ -f ~/ros2_ws/install/setup.bash ] && source ~/ros2_ws/install/setup.bash' \
      >> /home/ubuntu/.bashrc

EXPOSE 6080
CMD ["/usr/local/bin/start-desktop.sh"]
